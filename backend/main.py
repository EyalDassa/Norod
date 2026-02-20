import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from database import engine, SessionLocal
from models import Base
from routers import preferences, search, settings
from services import scheduler_service
from services.scheduler_service import scheduler

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # --- Startup ---
    logger.info("Creating database tables...")
    Base.metadata.create_all(bind=engine)

    logger.info("Loading scheduled preferences...")
    db = SessionLocal()
    try:
        scheduler_service.init_scheduler(search.run_search)
        scheduler_service.load_all_preferences(db)
    finally:
        db.close()

    logger.info("Starting APScheduler...")
    scheduler.start()

    yield

    # --- Shutdown ---
    logger.info("Shutting down scheduler...")
    scheduler.shutdown(wait=False)

    from services.brightdata_mcp import reset_mcp_client
    await reset_mcp_client()
    logger.info("Bright Data MCP client disconnected.")


app = FastAPI(
    title="Yad2 Apartment Finder",
    description="Search yad2.co.il apartments with Bright Data MCP + Telegram notifications",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(preferences.router)
app.include_router(search.router)
app.include_router(settings.router)


@app.get("/api/health")
def health():
    return {"status": "ok"}
