"""Filter unassessed jobs and store their latest decisions."""

import json
import logging
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any

from app.ai.job_filter import filter_job
from app.cli.inputs import get_option
from app.cli.progress import (
    get_completed_jobs,
    increment_completed_jobs,
    render_progress,
    reset_progress,
)
from app.config.settings import settings
from app.database.models import JobAssessment
from app.database.repositories import JobRepository
from app.database.session import SessionLocal
from app.workflows.state import GraphState

logger = logging.getLogger(__name__)


def _assess_and_store(
    job: dict[str, Any],
) -> tuple[dict[str, Any], Any | None, Exception | None]:
    """Assess one job and persist non-review decisions in its own DB session."""
    try:
        job_details = json.dumps(job, indent=4, ensure_ascii=False, default=str)
        result = filter_job(job_details)
        if result.decision != "review":
            with SessionLocal.begin() as session:
                session.add(
                    JobAssessment(
                        job_id=job["job_id"],
                        decision=result.decision,
                        decision_source="llm",
                        reason=result.reason,
                    )
                )
        return job, result, None
    except Exception as error:
        logger.exception(
            "Assessment failed for job_id=%s",
            job.get("job_id"),
        )
        return job, None, error
    finally:
        increment_completed_jobs()


def filter_and_assess_jobs() -> dict[str, int]:
    """Assess every unassessed job and persist its final decision.

    The LLM's ``review`` outcome is resolved by asking the user to choose
    whether to apply. Only the final ``apply`` or ``skip`` decision is stored.
    """
    with SessionLocal() as session:
        jobs = JobRepository(session).get_unassessed_jobs()

    logger.info("Starting job assessment for %d unassessed jobs", len(jobs))
    assessed = reviewed = failed = 0
    review_queue: list[tuple[dict[str, Any], Any]] = []
    total_jobs = len(jobs)
    reset_progress()
    print(render_progress(0, total_jobs), end="", flush=True)
    with ThreadPoolExecutor(max_workers=settings.job_assessment_workers) as executor:
        futures = [executor.submit(_assess_and_store, job) for job in jobs]
        for future in as_completed(futures):
            job, result, error = future.result()
            completed = get_completed_jobs()
            print(f"\r{render_progress(completed, total_jobs)}", end="", flush=True)

            if error is not None:
                failed += 1
                print(
                    f"\nCould not assess job {job['job_id']} ({job['title']}): "
                    f"{type(error).__name__}: {error}"
                )
                continue

            if result.decision == "review":
                review_queue.append((job, result))
            else:
                assessed += 1

    print()
    reviewed = len(review_queue)
    if review_queue:
        logger.info("Collected %d jobs for user review", reviewed)
    for job, result in review_queue:
        print(f"\nJob: {job['title']}")
        if job.get("company_name"):
            print(f"Company: {job['company_name']}")
        print(f"Job link: {job['job_url']}")
        print(f"Review reason: {result.reason}")
        decision = get_option(
            "Do you want to apply to this job?",
            ["apply", "skip"],
        )
        with SessionLocal.begin() as session:
            session.add(
                JobAssessment(
                    job_id=job["job_id"],
                    decision=decision,
                    decision_source="user",
                    reason=f"{result.reason}\nUser selected: {decision}.",
                )
            )
        logger.info(
            "User resolved review for job_id=%s with decision=%s",
            job["job_id"],
            decision,
        )
        assessed += 1

    summary = {
        "found": len(jobs),
        "assessed": assessed,
        "reviewed": reviewed,
        "failed": failed,
    }
    print(
        "Filtering complete: "
        f"assessed {assessed} jobs, asked the user about {reviewed}, "
        f"and failed to assess {failed}."
    )
    logger.info(
        "Job assessment finished: found=%d assessed=%d reviewed=%d failed=%d",
        summary["found"],
        summary["assessed"],
        summary["reviewed"],
        summary["failed"],
    )
    return summary


def filter_and_assess_jobs_node(_state: GraphState) -> dict[str, Any]:
    """Run job filtering as a graph node and expose its summary in state."""
    return {"info": filter_and_assess_jobs()}
