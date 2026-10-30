"""SQLAlchemy model for the latest filtering decision for a job."""

from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database.models.base import Base


class JobAssessment(Base):
    """Store one current apply/skip assessment for each job."""

    __tablename__ = "job_assessments"
    __table_args__ = (
        UniqueConstraint("job_id", name="uq_job_assessments_job_id"),
        CheckConstraint(
            "decision IN ('apply', 'skip')",
            name="ck_job_assessments_decision",
        ),
        CheckConstraint(
            "decision_source IN ('llm', 'user')",
            name="ck_job_assessments_decision_source",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    job_id: Mapped[int] = mapped_column(
        ForeignKey("jobs.id"), nullable=False
    )
    decision: Mapped[str] = mapped_column(String(20), nullable=False)
    decision_source: Mapped[str] = mapped_column(
        String(10), nullable=False, server_default=text("'llm'")
    )
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    assessed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.current_timestamp(),
    )
