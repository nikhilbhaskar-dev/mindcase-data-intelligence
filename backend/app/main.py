import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import func

from app.api.analytics_routes import router as analytics_router
from app.api.pipeline_routes import router as pipeline_router
from app.api.report_routes import router as report_router
from app.core.config import get_settings
from app.core.database import Base, SessionLocal, engine, get_db_status
from app.ml_engine.sentiment import get_trained_sentiment_artifacts
from app.models.db_models import WebRecord
from app.pipeline.seed_100k import seed_database

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)
settings = get_settings()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize schema, warm ML sentiment model, and auto-seed 100K+ records if DB is empty."""
    Base.metadata.create_all(bind=engine)
    get_trained_sentiment_artifacts()

    if settings.AUTO_SEED:
        db = SessionLocal()
        try:
            count = int(db.query(func.count(WebRecord.id)).scalar() or 0)
            if count == 0:
                logger.info("Empty database detected. Auto-seeding %d+ records...", settings.SEED_TARGET_COUNT)
                seeded = seed_database(db, target_count=settings.SEED_TARGET_COUNT)
                logger.info("Startup auto-seed completed: %d records indexed.", seeded)
        finally:
            db.close()

    yield


app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="AI-Powered Web Data Intelligence Platform for MindCase",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(analytics_router)
app.include_router(pipeline_router)
app.include_router(report_router)


@app.get("/api/health")
def health_check():
    """Return service health and active database backend status."""
    db_info = get_db_status()
    return {
        "status": "healthy",
        "service": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "database": db_info,
    }
