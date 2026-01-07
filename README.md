# Yandex Tracker Notification Bot

Telegram бот для отправки уведомлений о событиях из Яндекс Трекера с веб-интерфейсом администратора.

## Возможности

### Telegram Бот
- Автоматическая регистрация пользователей при старте
- Получение уведомлений о событиях из Яндекс Трекера
- Управление настройками уведомлений
- Просмотр своих групп

### Админ-панель
- Управление пользователями бота
- Создание и управление группами пользователей
- Настройка правил уведомлений (фильтры по типу события, очереди, приоритету и т.д.)
- Просмотр истории входящих запросов из трекера
- Статистика по уведомлениям

## Быстрый старт

### С Docker Compose (рекомендуется)

1. Склонируйте репозиторий:
```bash
git clone <repo-url>
cd tracker-bot
```

2. Создайте файл `.env` на основе примера:
```bash
cp .env.example .env
```

3. Заполните переменные окружения:
```env
TELEGRAM_BOT_TOKEN=your_bot_token_here
ADMIN_SECRET_KEY=your_secret_key_here
ADMIN_USERNAME=admin
ADMIN_PASSWORD=your_secure_password
```

4. Запустите приложение:
```bash
docker-compose up -d
```

5. Откройте админ-панель: http://localhost:8000

### Для разработки

1. Запустите базу данных:
```bash
docker-compose -f docker-compose.dev.yml up db -d
```

2. Установите зависимости Python:
```bash
python -m venv venv
source venv/bin/activate  # Linux/Mac
# или venv\Scripts\activate  # Windows
pip install -r requirements.txt
```

3. Установите зависимости фронтенда:
```bash
cd admin-ui
npm install
```

4. Создайте `.env` файл:
```bash
cp .env.example .env
# Заполните переменные
```

5. Запустите бэкенд:
```bash
python -m uvicorn app.main:app --reload
```

6. В отдельном терминале запустите фронтенд:
```bash
cd admin-ui
npm run dev
```

## Настройка Яндекс Трекера

1. Перейдите в настройки очереди в Яндекс Трекере
2. Создайте новый вебхук
3. Укажите URL: `https://your-domain.com/api/webhook/yandex-tracker`
4. Выберите события для отслеживания

## API Endpoints

### Аутентификация
- `POST /api/auth/login` - Вход в систему
- `GET /api/auth/me` - Информация о текущем пользователе

### Пользователи
- `GET /api/users` - Список пользователей
- `GET /api/users/{id}` - Получить пользователя
- `POST /api/users` - Создать пользователя
- `PUT /api/users/{id}` - Обновить пользователя
- `DELETE /api/users/{id}` - Удалить пользователя
- `POST /api/users/{id}/groups/{group_id}` - Добавить в группу
- `DELETE /api/users/{id}/groups/{group_id}` - Удалить из группы

### Группы
- `GET /api/groups` - Список групп
- `GET /api/groups/{id}` - Получить группу
- `POST /api/groups` - Создать группу
- `PUT /api/groups/{id}` - Обновить группу
- `DELETE /api/groups/{id}` - Удалить группу
- `GET /api/groups/{id}/users` - Пользователи группы

### Правила уведомлений
- `GET /api/notification-rules` - Список правил
- `GET /api/notification-rules/{id}` - Получить правило
- `POST /api/notification-rules` - Создать правило
- `PUT /api/notification-rules/{id}` - Обновить правило
- `DELETE /api/notification-rules/{id}` - Удалить правило

### Запросы трекера
- `GET /api/tracker-requests` - Список запросов
- `GET /api/tracker-requests/stats` - Статистика
- `GET /api/tracker-requests/{id}` - Получить запрос
- `DELETE /api/tracker-requests/{id}` - Удалить запрос

### Вебхуки
- `POST /api/webhook/yandex-tracker` - Получение вебхуков от Яндекс Трекера
- `POST /api/webhook/test` - Тестовый вебхук

## Структура проекта

```
├── app/
│   ├── bot/              # Telegram бот
│   ├── models/           # SQLAlchemy модели
│   ├── routers/          # FastAPI роутеры
│   ├── schemas/          # Pydantic схемы
│   ├── services/         # Бизнес-логика
│   ├── config.py         # Конфигурация
│   ├── database.py       # База данных
│   └── main.py           # Точка входа
├── admin-ui/             # React фронтенд
│   ├── src/
│   │   ├── components/   # Компоненты
│   │   ├── hooks/        # React хуки
│   │   ├── pages/        # Страницы
│   │   ├── services/     # API сервисы
│   │   └── types/        # TypeScript типы
│   └── ...
├── docker-compose.yml    # Продакшен конфигурация
├── docker-compose.dev.yml # Dev конфигурация
├── Dockerfile            # Продакшен образ
└── requirements.txt      # Python зависимости
```

## Команды бота

- `/start` - Регистрация в системе
- `/help` - Справка по командам
- `/status` - Статус уведомлений
- `/on` - Включить уведомления
- `/off` - Выключить уведомления
- `/mygroups` - Мои группы
- `/info` - Информация о боте

## Типы событий Яндекс Трекера

- `issue.created` - Создана задача
- `issue.updated` - Задача обновлена
- `issue.deleted` - Задача удалена
- `comment.created` - Добавлен комментарий
- `comment.updated` - Комментарий изменён
- `comment.deleted` - Комментарий удалён

## Переменные окружения

| Переменная | Описание | По умолчанию |
|------------|----------|--------------|
| `TELEGRAM_BOT_TOKEN` | Токен Telegram бота | - |
| `DATABASE_URL` | URL базы данных | sqlite:///./tracker_bot.db |
| `ADMIN_SECRET_KEY` | Секретный ключ для JWT | - |
| `ADMIN_USERNAME` | Логин администратора | admin |
| `ADMIN_PASSWORD` | Пароль администратора | changeme |
| `FRONTEND_URL` | URL фронтенда (для CORS) | http://localhost:3000 |
| `DEBUG` | Режим отладки | false |

## Лицензия

MIT
