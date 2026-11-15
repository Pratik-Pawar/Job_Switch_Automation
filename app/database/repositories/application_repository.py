"""Database operations for application outcomes and question responses."""

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.models import (
    Application,
    ApplicationResponse,
    Job,
    JobAssessment,
)


class ApplicationRepository:
    """Query and persist application records using a caller-managed session."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def get_approved_jobs(self) -> list[dict[str, Any]]:
        """Return jobs whose latest assessment explicitly says apply."""
        statement = (
            select(Job.id, Job.job_url, Job.title, Job.company_name)
            .join(JobAssessment, JobAssessment.job_id == Job.id)
            .outerjoin(Application, Application.job_id == Job.id)
            .where(JobAssessment.decision == "apply")
            .where(Application.id.is_(None))
            .order_by(Job.id)
        )
        return [dict(row) for row in self.session.execute(statement).mappings().all()]

    def record_application(
        self,
        job_id: int,
        status: str,
        responses: list[dict[str, Any]] | None = None,
    ) -> Application:
        """Record an application once and attach its ordered Q&A responses.

        Existing records are left unchanged so repeated Apply runs do not
        duplicate application or response history.
        """
        existing = self.session.scalar(
            select(Application).where(Application.job_id == job_id)
        )
        if existing is not None:
            return existing

        application = Application(job_id=job_id, status=status)
        self.session.add(application)
        self.session.flush()

        for question_order, response in enumerate(responses or [], start=1):
            self.session.add(
                ApplicationResponse(
                    application_id=application.id,
                    question_order=question_order,
                    question=response["question"],
                    answer=response["answer"],
                    answer_source=response["answer_source"],
                    ai_reason=response.get("ai_reason"),
                )
            )

        self.session.flush()
        return application
