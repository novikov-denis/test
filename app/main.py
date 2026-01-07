import json
import os
import re
import secrets
import smtplib
import ssl
from datetime import datetime, timezone
from email.message import EmailMessage
from typing import Any

from fastapi import Depends, FastAPI, Form, HTTPException, Request, Response
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text, create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, relationship, sessionmaker


DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./data/app.db")
ADMIN_USER = os.getenv("ADMIN_USER", "admin")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "admin")
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET", "")

SMTP_HOST = os.getenv("SMTP_HOST", "")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("SMTP_USER", "")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
SMTP_FROM = os.getenv("SMTP_FROM", SMTP_USER)


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    email: Mapped[str] = mapped_column(String(320), unique=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    notifications: Mapped[list["Notification"]] = relationship(back_populates="user")


class Group(Base):
    __tablename__ = "groups"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(200), unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    members: Mapped[list["GroupMember"]] = relationship(back_populates="group", cascade="all, delete-orphan")
    rules: Mapped[list["NotificationRule"]] = relationship(back_populates="group")


class GroupMember(Base):
    __tablename__ = "group_members"

    group_id: Mapped[int] = mapped_column(ForeignKey("groups.id"), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    group: Mapped[Group] = relationship(back_populates="members")
    user: Mapped[User] = relationship()


class IncomingEvent(Base):
    __tablename__ = "incoming_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    source: Mapped[str] = mapped_column(String(100), default="yandex-tracker")

    issue_key: Mapped[str | None] = mapped_column(String(100), nullable=True)
    issue_queue: Mapped[str | None] = mapped_column(String(100), nullable=True)
    issue_type: Mapped[str | None] = mapped_column(String(100), nullable=True)
    issue_summary: Mapped[str | None] = mapped_column(String(2000), nullable=True)
    author: Mapped[str | None] = mapped_column(String(400), nullable=True)

    raw_json: Mapped[str] = mapped_column(Text)

    notifications: Mapped[list["Notification"]] = relationship(back_populates="event")


class NotificationRule(Base):
    __tablename__ = "notification_rules"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    match_queue: Mapped[str | None] = mapped_column(String(100), nullable=True)
    match_type: Mapped[str | None] = mapped_column(String(100), nullable=True)
    match_text_regex: Mapped[str | None] = mapped_column(String(2000), nullable=True)

    channel: Mapped[str] = mapped_column(String(50), default="email")  # email | webhook (MVP)
    group_id: Mapped[int] = mapped_column(ForeignKey("groups.id"))

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    group: Mapped[Group] = relationship(back_populates="rules")
    notifications: Mapped[list["Notification"]] = relationship(back_populates="rule")


class Notification(Base):
    __tablename__ = "notifications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    event_id: Mapped[int] = mapped_column(ForeignKey("incoming_events.id"))
    rule_id: Mapped[int] = mapped_column(ForeignKey("notification_rules.id"))
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))

    channel: Mapped[str] = mapped_column(String(50), default="email")
    subject: Mapped[str] = mapped_column(String(500))
    body: Mapped[str] = mapped_column(Text)

    status: Mapped[str] = mapped_column(String(50), default="pending")  # pending | sent | failed
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    event: Mapped[IncomingEvent] = relationship(back_populates="notifications")
    rule: Mapped[NotificationRule] = relationship(back_populates="notifications")
    user: Mapped[User] = relationship(back_populates="notifications")


def _ensure_sqlite_dir() -> None:
    if DATABASE_URL.startswith("sqlite:///./"):
        path = DATABASE_URL.removeprefix("sqlite:///./")
        folder = os.path.dirname(path)
        if folder:
            os.makedirs(folder, exist_ok=True)


_ensure_sqlite_dir()
engine = create_engine(DATABASE_URL, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)


def init_db() -> None:
    Base.metadata.create_all(engine)


def get_db() -> Session:
    with SessionLocal() as session:
        yield session


security = HTTPBasic()


def require_admin(credentials: HTTPBasicCredentials = Depends(security)) -> str:
    ok_user = secrets.compare_digest(credentials.username, ADMIN_USER)
    ok_pass = secrets.compare_digest(credentials.password, ADMIN_PASSWORD)
    if not (ok_user and ok_pass):
        raise HTTPException(status_code=401, detail="Unauthorized", headers={"WWW-Authenticate": "Basic"})
    return credentials.username


def extract_event_fields(payload: dict[str, Any]) -> dict[str, Any]:
    issue = payload.get("issue") or {}
    if not isinstance(issue, dict):
        issue = {}

    issue_key = issue.get("key") or payload.get("issue_key") or payload.get("key")
    issue_queue = issue.get("queue") or payload.get("queue")
    issue_type = issue.get("type") or payload.get("type")
    issue_summary = issue.get("summary") or payload.get("summary") or payload.get("title")

    tags = issue.get("tags") or payload.get("tags") or []
    if isinstance(tags, list):
        tags_text = ", ".join([str(x) for x in tags if x is not None])
    else:
        tags_text = str(tags)

    author = payload.get("author") or payload.get("user") or payload.get("createdBy") or None
    text = payload.get("text") or payload.get("message") or payload.get("comment") or ""

    combined_text = " \n".join([str(x) for x in [issue_summary, text, tags_text] if x])

    return {
        "issue_key": str(issue_key) if issue_key is not None else None,
        "issue_queue": str(issue_queue) if issue_queue is not None else None,
        "issue_type": str(issue_type) if issue_type is not None else None,
        "issue_summary": str(issue_summary) if issue_summary is not None else None,
        "author": str(author) if author is not None else None,
        "combined_text": combined_text,
    }


def rule_matches(rule: NotificationRule, extracted: dict[str, Any]) -> bool:
    if not rule.is_active:
        return False
    if rule.match_queue and (extracted.get("issue_queue") or "") != rule.match_queue:
        return False
    if rule.match_type and (extracted.get("issue_type") or "") != rule.match_type:
        return False
    if rule.match_text_regex:
        try:
            if not re.search(rule.match_text_regex, extracted.get("combined_text") or "", flags=re.IGNORECASE):
                return False
        except re.error:
            return False
    return True


def can_send_email() -> bool:
    return bool(SMTP_HOST and SMTP_FROM)


def send_email(to_email: str, subject: str, body: str) -> None:
    msg = EmailMessage()
    msg["From"] = SMTP_FROM
    msg["To"] = to_email
    msg["Subject"] = subject
    msg.set_content(body)

    context = ssl.create_default_context()
    with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=20) as server:
        server.starttls(context=context)
        if SMTP_USER:
            server.login(SMTP_USER, SMTP_PASSWORD)
        server.send_message(msg)


BASE_DIR = os.path.dirname(__file__)
TEMPLATES_DIR = os.path.join(BASE_DIR, "templates")
STATIC_DIR = os.path.join(BASE_DIR, "static")

templates = Jinja2Templates(directory=TEMPLATES_DIR)

app = FastAPI(title="Tracker Bot + Admin")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.on_event("startup")
def _startup() -> None:
    init_db()


@app.get("/", include_in_schema=False)
def root() -> RedirectResponse:
    return RedirectResponse(url="/admin/", status_code=302)


@app.post("/tracker/webhook")
async def tracker_webhook(request: Request, db: Session = Depends(get_db)) -> dict[str, Any]:
    if WEBHOOK_SECRET:
        secret = request.headers.get("X-Webhook-Secret", "")
        if not secrets.compare_digest(secret, WEBHOOK_SECRET):
            raise HTTPException(status_code=401, detail="Bad webhook secret")

    payload = await request.json()
    if not isinstance(payload, dict):
        raise HTTPException(status_code=400, detail="JSON object expected")

    extracted = extract_event_fields(payload)
    event = IncomingEvent(
        issue_key=extracted["issue_key"],
        issue_queue=extracted["issue_queue"],
        issue_type=extracted["issue_type"],
        issue_summary=extracted["issue_summary"],
        author=extracted["author"],
        raw_json=json.dumps(payload, ensure_ascii=False),
    )
    db.add(event)
    db.flush()

    rules = db.scalars(select(NotificationRule).where(NotificationRule.is_active == True)).all()  # noqa: E712
    matched_rule_ids: list[int] = []
    created_notifications = 0

    for rule in rules:
        if not rule_matches(rule, extracted):
            continue
        matched_rule_ids.append(rule.id)

        member_rows = db.scalars(select(GroupMember).where(GroupMember.group_id == rule.group_id)).all()
        if not member_rows:
            continue

        users = db.scalars(
            select(User).where(User.id.in_([m.user_id for m in member_rows]), User.is_active == True)  # noqa: E712
        ).all()
        for user in users:
            subject = f"[{extracted.get('issue_queue') or '-'}] {extracted.get('issue_summary') or 'New request'}"
            body = "\n".join(
                [
                    f"Rule: {rule.name}",
                    f"Issue: {extracted.get('issue_key') or '-'}",
                    f"Queue: {extracted.get('issue_queue') or '-'}",
                    f"Type: {extracted.get('issue_type') or '-'}",
                    f"Author: {extracted.get('author') or '-'}",
                    "",
                    "Text:",
                    extracted.get("combined_text") or "",
                ]
            )
            notif = Notification(
                event_id=event.id,
                rule_id=rule.id,
                user_id=user.id,
                channel=rule.channel,
                subject=subject[:500],
                body=body,
                status="pending",
            )
            db.add(notif)
            created_notifications += 1

    db.commit()
    return {
        "ok": True,
        "event_id": event.id,
        "matched_rules": matched_rule_ids,
        "created_notifications": created_notifications,
    }


@app.get("/admin/", include_in_schema=False, response_class=HTMLResponse)
def admin_root(request: Request, _: str = Depends(require_admin)) -> Response:
    return RedirectResponse(url="/admin/requests", status_code=302)


@app.get("/admin/requests", include_in_schema=False, response_class=HTMLResponse)
def admin_requests(request: Request, db: Session = Depends(get_db), _: str = Depends(require_admin)) -> Response:
    events = db.scalars(select(IncomingEvent).order_by(IncomingEvent.id.desc()).limit(200)).all()
    return templates.TemplateResponse("requests.html", {"request": request, "events": events})


@app.get("/admin/requests/{event_id}", include_in_schema=False, response_class=HTMLResponse)
def admin_request_details(
    request: Request, event_id: int, db: Session = Depends(get_db), _: str = Depends(require_admin)
) -> Response:
    event = db.get(IncomingEvent, event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Not found")
    notifications = db.scalars(select(Notification).where(Notification.event_id == event_id)).all()
    return templates.TemplateResponse(
        "request_details.html", {"request": request, "event": event, "notifications": notifications}
    )


@app.get("/admin/users", include_in_schema=False, response_class=HTMLResponse)
def admin_users(request: Request, db: Session = Depends(get_db), _: str = Depends(require_admin)) -> Response:
    users = db.scalars(select(User).order_by(User.id.desc())).all()
    return templates.TemplateResponse("users.html", {"request": request, "users": users})


@app.post("/admin/users", include_in_schema=False)
def admin_users_create(
    name: str = Form(...),
    email: str = Form(...),
    db: Session = Depends(get_db),
    _: str = Depends(require_admin),
) -> Response:
    email_norm = email.strip().lower()
    if not email_norm:
        raise HTTPException(status_code=400, detail="Email required")
    exists = db.scalar(select(User).where(User.email == email_norm))
    if exists:
        raise HTTPException(status_code=400, detail="User already exists")
    user = User(name=name.strip() or email_norm, email=email_norm, is_active=True)
    db.add(user)
    db.commit()
    return RedirectResponse(url="/admin/users", status_code=303)


@app.post("/admin/users/{user_id}/toggle", include_in_schema=False)
def admin_users_toggle(user_id: int, db: Session = Depends(get_db), _: str = Depends(require_admin)) -> Response:
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="Not found")
    user.is_active = not user.is_active
    db.commit()
    return RedirectResponse(url="/admin/users", status_code=303)


@app.get("/admin/groups", include_in_schema=False, response_class=HTMLResponse)
def admin_groups(request: Request, db: Session = Depends(get_db), _: str = Depends(require_admin)) -> Response:
    groups = db.scalars(select(Group).order_by(Group.id.desc())).all()
    users = db.scalars(select(User).where(User.is_active == True).order_by(User.id.desc())).all()  # noqa: E712
    members = db.scalars(select(GroupMember)).all()
    members_map: dict[int, set[int]] = {}
    for m in members:
        members_map.setdefault(m.group_id, set()).add(m.user_id)
    return templates.TemplateResponse(
        "groups.html",
        {"request": request, "groups": groups, "users": users, "members_map": members_map},
    )


@app.post("/admin/groups", include_in_schema=False)
def admin_groups_create(
    name: str = Form(...), db: Session = Depends(get_db), _: str = Depends(require_admin)
) -> Response:
    n = name.strip()
    if not n:
        raise HTTPException(status_code=400, detail="Name required")
    exists = db.scalar(select(Group).where(Group.name == n))
    if exists:
        raise HTTPException(status_code=400, detail="Group already exists")
    g = Group(name=n)
    db.add(g)
    db.commit()
    return RedirectResponse(url="/admin/groups", status_code=303)


@app.post("/admin/groups/{group_id}/add_member", include_in_schema=False)
def admin_groups_add_member(
    group_id: int,
    user_id: int = Form(...),
    db: Session = Depends(get_db),
    _: str = Depends(require_admin),
) -> Response:
    if not db.get(Group, group_id) or not db.get(User, user_id):
        raise HTTPException(status_code=404, detail="Not found")
    exists = db.scalar(select(GroupMember).where(GroupMember.group_id == group_id, GroupMember.user_id == user_id))
    if not exists:
        db.add(GroupMember(group_id=group_id, user_id=user_id))
        db.commit()
    return RedirectResponse(url="/admin/groups", status_code=303)


@app.post("/admin/groups/{group_id}/remove_member", include_in_schema=False)
def admin_groups_remove_member(
    group_id: int,
    user_id: int = Form(...),
    db: Session = Depends(get_db),
    _: str = Depends(require_admin),
) -> Response:
    m = db.scalar(select(GroupMember).where(GroupMember.group_id == group_id, GroupMember.user_id == user_id))
    if m:
        db.delete(m)
        db.commit()
    return RedirectResponse(url="/admin/groups", status_code=303)


@app.get("/admin/rules", include_in_schema=False, response_class=HTMLResponse)
def admin_rules(request: Request, db: Session = Depends(get_db), _: str = Depends(require_admin)) -> Response:
    rules = db.scalars(select(NotificationRule).order_by(NotificationRule.id.desc())).all()
    groups = db.scalars(select(Group).order_by(Group.name.asc())).all()
    return templates.TemplateResponse("rules.html", {"request": request, "rules": rules, "groups": groups})


@app.post("/admin/rules", include_in_schema=False)
def admin_rules_create(
    name: str = Form(...),
    group_id: int = Form(...),
    match_queue: str = Form(""),
    match_type: str = Form(""),
    match_text_regex: str = Form(""),
    db: Session = Depends(get_db),
    _: str = Depends(require_admin),
) -> Response:
    if not db.get(Group, group_id):
        raise HTTPException(status_code=404, detail="Group not found")
    rule = NotificationRule(
        name=name.strip() or "Rule",
        group_id=group_id,
        match_queue=(match_queue.strip() or None),
        match_type=(match_type.strip() or None),
        match_text_regex=(match_text_regex.strip() or None),
        is_active=True,
        channel="email",
    )
    db.add(rule)
    db.commit()
    return RedirectResponse(url="/admin/rules", status_code=303)


@app.post("/admin/rules/{rule_id}/toggle", include_in_schema=False)
def admin_rules_toggle(rule_id: int, db: Session = Depends(get_db), _: str = Depends(require_admin)) -> Response:
    rule = db.get(NotificationRule, rule_id)
    if not rule:
        raise HTTPException(status_code=404, detail="Not found")
    rule.is_active = not rule.is_active
    db.commit()
    return RedirectResponse(url="/admin/rules", status_code=303)


@app.get("/admin/notifications", include_in_schema=False, response_class=HTMLResponse)
def admin_notifications(request: Request, db: Session = Depends(get_db), _: str = Depends(require_admin)) -> Response:
    notifs = db.scalars(select(Notification).order_by(Notification.id.desc()).limit(500)).all()
    return templates.TemplateResponse(
        "notifications.html", {"request": request, "notifications": notifs, "smtp_enabled": can_send_email()}
    )


def _try_send_notification(db: Session, notif: Notification) -> None:
    if notif.status == "sent":
        return
    if notif.channel != "email":
        notif.status = "failed"
        notif.error = f"Unsupported channel: {notif.channel}"
        return
    if not can_send_email():
        notif.status = "failed"
        notif.error = "SMTP is not configured"
        return
    try:
        send_email(notif.user.email, notif.subject, notif.body)
        notif.status = "sent"
        notif.error = None
        notif.sent_at = datetime.now(timezone.utc)
    except Exception as e:  # noqa: BLE001
        notif.status = "failed"
        notif.error = str(e)


@app.post("/admin/notifications/{notification_id}/send", include_in_schema=False)
def admin_notification_send(
    notification_id: int, db: Session = Depends(get_db), _: str = Depends(require_admin)
) -> Response:
    notif = db.get(Notification, notification_id)
    if not notif:
        raise HTTPException(status_code=404, detail="Not found")
    _try_send_notification(db, notif)
    db.commit()
    return RedirectResponse(url="/admin/notifications", status_code=303)


@app.post("/admin/notifications/send_pending", include_in_schema=False)
def admin_notification_send_pending(db: Session = Depends(get_db), _: str = Depends(require_admin)) -> Response:
    pending = db.scalars(select(Notification).where(Notification.status == "pending").order_by(Notification.id.asc())).all()
    for n in pending[:200]:
        _try_send_notification(db, n)
    db.commit()
    return RedirectResponse(url="/admin/notifications", status_code=303)

