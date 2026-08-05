"""
Database Connection Management
PostgreSQL connection via SQLAlchemy

Connection string format:
postgresql://user:password@host:port/database
"""

import logging
from typing import Generator

from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import NullPool

from src.app.config import get_settings

logger = logging.getLogger(__name__)


def get_database_url() -> str:
    """
    Build PostgreSQL connection string

    Returns:
        Connection URL for SQLAlchemy

    Security:
    - Never hardcode credentials
    - Always use environment variables
    - Connection string never logged
    """
    settings = get_settings()

    if not settings.rds_host:
        logger.warning("RDS_HOST not configured")
        return "sqlite:///./test.db"  # Fallback for testing

    # Build connection string
    url = (
        f"postgresql://{settings.rds_user}:{settings.rds_password}"
        f"@{settings.rds_host}:{settings.rds_port}/{settings.rds_database}"
    )

    return url


# Create SQLAlchemy engine
settings = get_settings()
DATABASE_URL = get_database_url()

engine = create_engine(
    DATABASE_URL,
    poolclass=NullPool,  # Don't maintain connection pool (Lambda doesn't need it)
    echo=settings.debug,  # Log SQL queries in debug mode
    connect_args={
        "connect_timeout": 10,
        "application_name": "saas-platform",
    },
)


# SQLAlchemy session factory
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)


def get_db() -> Generator[Session, None, None]:
    """
    Get database session for dependency injection

    Usage in route handlers:
        def my_route(db: Session = Depends(get_db)):
            db.query(Product).all()

    Yields:
        Database session

    Ensures:
    - Session created for each request
    - Session closed after request (even if error)
    - Rollback on error
    """
    db = SessionLocal()
    try:
        yield db
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


@event.listens_for(engine, "connect")
def receive_connect(dbapi_conn, connection_record):
    """Enable foreign key constraints for SQLite"""
    if "sqlite" in DATABASE_URL.lower():
        cursor = dbapi_conn.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()
