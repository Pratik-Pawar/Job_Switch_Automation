"""Database operations for collected job listings."""

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.models import Job, JobAssessment


class JobRepository:
    """Query and create job records using a caller-managed session."""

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

    def get_unassessed_jobs(self) -> list[dict[str, Any]]:
        """Return filtering-relevant fields for jobs without an assessment."""
        statement = (
            select(
                Job.id.label("job_id"),
                Job.job_url,
                Job.title,
                Job.company_name,
                Job.locations,
                Job.description,
                Job.experience_text,
                Job.work_mode,
                Job.posted_text,
                Job.education,
                Job.key_skills,
                Job.role,
                Job.role_category,
                Job.employment_type,
                Job.salary_text,
            )
            .outerjoin(JobAssessment, JobAssessment.job_id == Job.id)
            .where(JobAssessment.job_id.is_(None))
            .order_by(Job.posted_at.desc().nulls_last(), Job.id.desc())
        )
        return [
            dict(row)
            for row in self.session.execute(statement).mappings().all()
        ]
