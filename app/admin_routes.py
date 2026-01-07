from fastapi import APIRouter, Depends, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import select, func, desc
from sqlalchemy.orm import selectinload
from app.database import get_session
from app.models import User, Group, NotificationRule, RequestLog, UserGroupLink

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")

@router.get("/", response_class=HTMLResponse)
async def dashboard(request: Request):
    async for session in get_session():
        user_count = await session.scalar(select(func.count(User.id)))
        group_count = await session.scalar(select(func.count(Group.id)))
        request_count = await session.scalar(select(func.count(RequestLog.id)))
        
        return templates.TemplateResponse("index.html", {
            "request": request,
            "user_count": user_count,
            "group_count": group_count,
            "request_count": request_count
        })

@router.get("/users", response_class=HTMLResponse)
async def list_users(request: Request):
    async for session in get_session():
        stmt = select(User).options(selectinload(User.groups))
        result = await session.execute(stmt)
        users = result.scalars().all()
        
        return templates.TemplateResponse("users.html", {
            "request": request,
            "users": users
        })

@router.get("/groups", response_class=HTMLResponse)
async def list_groups(request: Request):
    async for session in get_session():
        stmt = select(Group).options(selectinload(Group.users), selectinload(Group.rules))
        result = await session.execute(stmt)
        groups = result.scalars().all()
        
        # Get all users for the dropdown
        stmt_users = select(User)
        result_users = await session.execute(stmt_users)
        all_users = result_users.scalars().all()
        
        return templates.TemplateResponse("groups.html", {
            "request": request,
            "groups": groups,
            "all_users": all_users
        })

@router.post("/groups/create")
async def create_group(name: str = Form(...)):
    async for session in get_session():
        group = Group(name=name)
        session.add(group)
        await session.commit()
    return RedirectResponse(url="/admin/groups", status_code=303)

@router.post("/groups/delete")
async def delete_group(group_id: int = Form(...)):
    async for session in get_session():
        stmt = select(Group).where(Group.id == group_id)
        result = await session.execute(stmt)
        group = result.scalar_one_or_none()
        if group:
            await session.delete(group)
            await session.commit()
    return RedirectResponse(url="/admin/groups", status_code=303)

@router.post("/groups/add_user")
async def add_user_to_group(group_id: int = Form(...), user_id: int = Form(...)):
    async for session in get_session():
        # Check if link exists
        stmt = select(UserGroupLink).where(UserGroupLink.group_id == group_id, UserGroupLink.user_id == user_id)
        result = await session.execute(stmt)
        link = result.scalar_one_or_none()
        
        if not link:
            link = UserGroupLink(group_id=group_id, user_id=user_id)
            session.add(link)
            await session.commit()
    return RedirectResponse(url="/admin/groups", status_code=303)

@router.post("/groups/remove_user")
async def remove_user_from_group(group_id: int = Form(...), user_id: int = Form(...)):
    async for session in get_session():
        stmt = select(UserGroupLink).where(UserGroupLink.group_id == group_id, UserGroupLink.user_id == user_id)
        result = await session.execute(stmt)
        link = result.scalar_one_or_none()
        if link:
            await session.delete(link)
            await session.commit()
    return RedirectResponse(url="/admin/groups", status_code=303)

@router.post("/rules/create")
async def create_rule(group_id: int = Form(...), field: str = Form(...), value: str = Form(...)):
    async for session in get_session():
        rule = NotificationRule(name=f"{field}={value}", condition_field=field, condition_value=value, group_id=group_id)
        session.add(rule)
        await session.commit()
    return RedirectResponse(url="/admin/groups", status_code=303)

@router.post("/rules/delete")
async def delete_rule(rule_id: int = Form(...)):
    async for session in get_session():
        stmt = select(NotificationRule).where(NotificationRule.id == rule_id)
        result = await session.execute(stmt)
        rule = result.scalar_one_or_none()
        if rule:
            await session.delete(rule)
            await session.commit()
    return RedirectResponse(url="/admin/groups", status_code=303)

@router.get("/requests", response_class=HTMLResponse)
async def list_requests(request: Request):
    async for session in get_session():
        stmt = select(RequestLog).order_by(desc(RequestLog.created_at)).limit(50)
        result = await session.execute(stmt)
        requests_log = result.scalars().all()
        
        return templates.TemplateResponse("requests.html", {
            "request": request,
            "requests": requests_log
        })
