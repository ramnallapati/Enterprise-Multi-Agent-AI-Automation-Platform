
"""Database engine and session management."""

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from src.core.config import get_settings


def create_database_engine(database_url: str) -> Engine:
    """Create a SQLAlchemy engine."""

    options: dict = {
        "pool_pre_ping": True,
        "echo": False,
    }

    if database_url.startswith("sqlite"):
        options["connect_args"] = {
            "check_same_thread": False,
        }

    return create_engine(
        database_url,
        **options,
    )


settings = get_settings()

engine = create_database_engine(settings.database_url)

SessionLocal = sessionmaker(
    bind=engine,
    class_=Session,
    autocommit=False,
    autoflush=False,
    expire_on_commit=False,
)


def get_db() -> Generator[Session, None, None]:
    """Provide a database session to application dependencies."""

    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()


def dispose_database_engine() -> None:
    """Dispose database connection pool."""

    engine.dispose()
