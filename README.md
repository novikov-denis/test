## Бот для Яндекс Трекера + админка

Проект принимает входящие запросы (webhook) от бота в Яндекс Трекере, классифицирует их по правилам и создает уведомления нужным людям (через группы).

### Что внутри

- **Webhook API**: `POST /tracker/webhook` — принимает события, сохраняет их в БД, применяет правила, создает уведомления.
- **Админ-интерфейс**: `/admin/*` — управление пользователями/группами/правилами, просмотр входящих запросов и уведомлений.
- **Хранилище**: SQLite (файл по умолчанию `./data/app.db`).

### Быстрый старт (локально)

1) Установить зависимости:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

2) Запустить:

```bash
export ADMIN_USER=admin
export ADMIN_PASSWORD=admin
export DATABASE_URL="sqlite:///./data/app.db"
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

3) Открыть:
- Админка: `http://localhost:8000/admin/` (Basic Auth)
- Swagger: `http://localhost:8000/docs`

### Настройка webhook

Webhook endpoint:

- `POST /tracker/webhook`
- Заголовок опционально: `X-Webhook-Secret: <секрет>` (если задан `WEBHOOK_SECRET`)

Полезно передавать JSON с полями (поддерживаются как “как есть”, так и вложенно/частично):
- `issue.key`, `issue.summary`, `issue.queue`, `issue.type`, `issue.tags`
- `author`, `created_at`
- `text`/`message`/`summary` — для правил по regex

### Как работают правила

Правило матчится по любому из критериев (если задан):
- queue (точное совпадение)
- type (точное совпадение)
- regex по “тексту” события (summary/message)

Если правило сработало — создаются уведомления для всех пользователей в целевой группе.

### Переменные окружения

- **ADMIN_USER / ADMIN_PASSWORD**: Basic Auth для админки (и для API управления, если понадобится).
- **WEBHOOK_SECRET**: если задан, webhook требует `X-Webhook-Secret`.
- **DATABASE_URL**: по умолчанию `sqlite:///./data/app.db`
- **SMTP_HOST/SMTP_PORT/SMTP_USER/SMTP_PASSWORD/SMTP_FROM**: опционально для отправки email (в MVP можно не настраивать — уведомления просто будут в БД).

