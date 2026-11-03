"""Database engine, session factory, and schema initialization."""

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.config.settings import settings
from app.database.models import (  # noqa: F401 - register model metadata
    Base,
    Job,
    JobAssessment,
)


DATABASE_PATH = settings.database_path
DATABASE_URL = f"sqlite:///{DATABASE_PATH.as_posix()}"

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine, class_=Session, expire_on_commit=False)


def initialize_database() -> None:
    """Create the local SQLite database and any missing tables."""
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    Base.metadata.create_all(bind=engine)
