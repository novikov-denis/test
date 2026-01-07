import asyncio
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, BackgroundTasks
from fastapi.staticfiles import StaticFiles
from app.database import init_db
from app.bot import start_bot, bot, dp
from app.services import process_tracker_webhook
from app.admin_routes import router as admin_router

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    await init_db()
    
    # Start bot as a background task
    # Note: In a production environment with multiple workers, 
    # running the bot in the same process might cause issues (multiple polling instances).
    # For a single instance deployment, this is fine.
    # We check if token is valid inside start_bot
    bot_task = asyncio.create_task(start_bot())
    
    yield
    
    # Shutdown
    await bot.session.close()
    # Cancel bot task if needed, though stopping the loop usually handles it

app = FastAPI(lifespan=lifespan)

app.include_router(admin_router, prefix="/admin", tags=["admin"])

@app.post("/webhook")
async def tracker_webhook(request: Request, background_tasks: BackgroundTasks):
    try:
        payload = await request.json()
        logger.info(f"Received webhook: {payload}")
        background_tasks.add_task(process_tracker_webhook, payload)
        return {"status": "received"}
    except Exception as e:
        logger.error(f"Error parsing webhook: {e}")
        return {"status": "error", "detail": str(e)}

@app.get("/")
async def root():
    return {"message": "Tracker Bot API is running. Go to /admin for the interface."}
