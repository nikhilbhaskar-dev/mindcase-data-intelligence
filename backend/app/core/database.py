import logging
from typing import Generator, Dict, Any
from sqlalchemy import create_engine, text, event
from sqlalchemy.orm import sessionmaker, declarative_base, Session

from app.core.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

Base = declarative_base()

ACTIVE_DB_BACKEND = "SQLite (Local Fallback)"
ACTIVE_DB_URL = f"sqlite:///{settings.SQLITE_PATH}"


def _build_engine():
    """Initialize PostgreSQL 16 engine if reachable, otherwise fall back to local SQLite."""
    global ACTIVE_DB_BACKEND, ACTIVE_DB_URL

    candidate_url = settings.DATABASE_URL
    if candidate_url and candidate_url.startswith("postgresql"):
        try:
            pg_engine = create_engine(
                candidate_url,
                pool_pre_ping=True,
                pool_size=10,
                max_overflow=20,
                connect_args={"connect_timeout": 2},
            )
            with pg_engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            ACTIVE_DB_BACKEND = "PostgreSQL 16"
            ACTIVE_DB_URL = candidate_url
            logger.info("Connected to PostgreSQL 16 database.")
            return pg_engine
        except Exception as exc:
            logger.warning(
                "PostgreSQL unavailable (%s). Falling back seamlessly to local SQLite (%s).",
                exc,
                settings.SQLITE_PATH,
            )

    sqlite_url = f"sqlite:///{settings.SQLITE_PATH}"
    sqlite_engine = create_engine(
        sqlite_url,
        connect_args={"check_same_thread": False},
        pool_pre_ping=True,
    )

    @event.listens_for(sqlite_engine, "connect")
    def _set_sqlite_pragma(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA journal_mode=WAL;")
        cursor.execute("PRAGMA synchronous=NORMAL;")
        cursor.execute("PRAGMA cache_size=-64000;")
        cursor.close()

    ACTIVE_DB_BACKEND = "SQLite (Local Fallback)"
    ACTIVE_DB_URL = sqlite_url
    return sqlite_engine


engine = _build_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Generator[Session, None, None]:
    """Yield a SQLAlchemy session per FastAPI request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_db_status() -> Dict[str, Any]:
    """Return active database backend metadata for health and navbar status."""
    return {
        "backend": ACTIVE_DB_BACKEND,
        "is_postgres": ACTIVE_DB_BACKEND.startswith("PostgreSQL"),
        "status": "connected",
    }
