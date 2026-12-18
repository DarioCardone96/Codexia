"""Database connection (PostgreSQL through SQLAlchemy)."""

from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import sessionmaker

from app.config import get_settings
from app.integrations.persistence.models import Base

# The engine is lazy: it opens a connection only when first used.
engine = create_engine(get_settings().database_url, pool_pre_ping=True)
session_factory = sessionmaker(bind=engine, expire_on_commit=False)


def create_tables() -> None:
    """Create the tables that do not exist yet."""
    Base.metadata.create_all(engine)


def is_database_reachable() -> bool:
    """Return True if a trivial query succeeds."""
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return True
    except SQLAlchemyError:
        return False
