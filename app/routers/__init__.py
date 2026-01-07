from app.routers.auth import router as auth_router
from app.routers.users import router as users_router
from app.routers.groups import router as groups_router
from app.routers.notification_rules import router as notification_rules_router
from app.routers.tracker_requests import router as tracker_requests_router
from app.routers.webhook import router as webhook_router

__all__ = [
    "auth_router",
    "users_router",
    "groups_router",
    "notification_rules_router",
    "tracker_requests_router",
    "webhook_router",
]
