"""SQLAlchemy models for recorded Naukri application outcomes and answers."""

from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database.models.base import Base


class Application(Base):
    """Record a job the app confirmed as applied or found already applied."""

    __tablename__ = "applications"
    __table_args__ = (
        UniqueConstraint("job_id", name="uq_applications_job_id"),
        CheckConstraint(
            "status IN ('applied_by_app', 'already_applied')",
            name="ck_applications_status",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    job_id: Mapped[int] = mapped_column(
        ForeignKey("jobs.id"), nullable=False
    )
    status: Mapped[str] = mapped_column(Text, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.current_timestamp(),
    )


class ApplicationResponse(Base):
    """Record a question and the answer supplied during an application."""

    __tablename__ = "application_responses"
    __table_args__ = (
        CheckConstraint(
            "answer_source IN ('human', 'ai')",
            name="ck_application_responses_answer_source",
        ),
        CheckConstraint(
            "(answer_source = 'ai' AND ai_reason IS NOT NULL) OR "
            "(answer_source = 'human' AND ai_reason IS NULL)",
            name="ck_application_responses_ai_reason",
        ),
        UniqueConstraint(
            "application_id",
            "question_order",
            name="uq_application_responses_question_order",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    application_id: Mapped[int] = mapped_column(
        ForeignKey("applications.id", ondelete="CASCADE"),
        nullable=False,
    )
    question_order: Mapped[int] = mapped_column(Integer, nullable=False)
    question: Mapped[str] = mapped_column(Text, nullable=False)
    answer: Mapped[str] = mapped_column(Text, nullable=False)
    answer_source: Mapped[str] = mapped_column(Text, nullable=False)
    ai_reason: Mapped[str | None] = mapped_column(Text)
