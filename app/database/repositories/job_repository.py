"""Database operations for collected job listings."""

from typing import Any

from sqlalchemy.orm import Session

from app.database.models import Job


class JobRepository:
    """Create job records using a caller-managed SQLAlchemy session."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def insert(
        self,
        job_data: dict[str, Any],
        commit_after_action: bool = True,
    ) -> Job:
        """Add a job record and optionally commit the session transaction.

        When ``commit_after_action`` is false, the record is flushed but remains
        uncommitted so the caller can group operations in one transaction. A
        commit applies to the entire session transaction, not only this job.
        The database's unique constraint on ``job_url`` rejects duplicates.
        """
        job = Job(**job_data)
        self.session.add(job)
        if commit_after_action:
            self.session.commit()
        else:
            self.session.flush()
        return job
