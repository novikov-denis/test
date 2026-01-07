# Yandex Tracker Bot & Admin Interface

This project implements a Telegram bot and an Admin Dashboard to manage notifications from Yandex Tracker.

## Features

- **Telegram Bot**: Registers users and sends notifications.
- **Yandex Tracker Webhook**: Receives events from Yandex Tracker.
- **Admin Dashboard**: 
    - Manage Users and Groups.
    - Configure Notification Rules (routing rules based on Tracker event data).
    - View Request Logs.

## Setup

1. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Configuration**:
   Create a `.env` file in the root directory:
   ```env
   BOT_TOKEN=your_telegram_bot_token
   ```

3. **Run the Application**:
   ```bash
   uvicorn app.main:app --host 0.0.0.0 --port 8000
   ```

## Usage

- **Admin Interface**: Open [http://localhost:8000/admin](http://localhost:8000/admin).
- **Telegram Bot**: Start the bot (`/start`) to register.
- **Yandex Tracker**: Configure webhooks to point to `http://your-server-url/webhook`.

## Notification Logic

1. **Users** join the bot and are saved in the database.
2. **Admins** create **Groups** (e.g., "BizDev", "Content") and assign Users to them.
3. **Admins** create **Rules** for each Group.
   - Example Rule: `queue` = `CONTENT` -> Send to "Content" Group.
   - Example Rule: `summary` contains `Urgent` -> Send to "BizDev" Group.
4. When a webhook arrives, the system matches the payload against rules and routes notifications to the correct users.
