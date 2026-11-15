"""Search Naukri, collect job details, and persist new listings.

Search criteria come from application settings instead of CLI prompts. The
module also exposes a LangGraph node wrapper for the collection operation.
"""

import re
import logging
from pprint import pprint
from typing import Any
from urllib.parse import urljoin, urlparse

from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from sqlalchemy import select

from app.browser.action_delay import wait_before_browser_action
from app.browser.manager import open_browser_page
from app.config.settings import settings
from app.database.models import Job
from app.database.repositories import JobRepository
from app.database.session import SessionLocal
from app.platforms.naukri.pages.job_detail_page import JobDetailPage
from app.platforms.naukri.pages.job_listing_page import JobListingPage
from app.platforms.naukri.pages.search_page import SearchPage
from app.platforms.naukri.job_data_parser import (
    is_walk_in_drive,
    parse_experience_range,
    parse_posted_at,
    parse_salary,
    parse_work_mode,
)
from app.workflows.state import GraphState


DETAIL_PAGE_PAUSE_MS = 2_000
logger = logging.getLogger(__name__)


class UnexpectedBehaviourOccurred(RuntimeError):
    """Raised when Naukri shows a CAPTCHA, access block, or security warning."""


def _notify_user_if_blocker_comes(page) -> None:
    markers = (
        "verify you are human",
        "unusual traffic",
        "access denied",
        "security check",
        "captcha",
    )
    body_text = page.locator("body").inner_text(timeout=5_000)[:2_500].lower()
    title = page.title().lower()
    if any(marker in body_text or marker in title for marker in markers):
        logger.error("Naukri displayed a CAPTCHA, access block, or security warning")
        raise UnexpectedBehaviourOccurred(
            "Naukri displayed a CAPTCHA, access block, or security warning. "
            "Stopping without attempting to bypass it."
        )


def _number_or_none(value: str) -> float | None:
    match = re.search(r"\d+(?:\.\d+)?", value.replace(",", ""))
    return float(match.group()) if match else None


def _make_job_record(listing: dict[str, object]) -> dict[str, Any]:
    """Map result-card fields to the initial database record shape."""
    location_text = str(listing.get("location", ""))
    locations = [part.strip() for part in location_text.split(",") if part.strip()]
    rating = _number_or_none(str(listing.get("rating", "")))
    reviews = _number_or_none(str(listing.get("reviews", "")))
    title = str(listing.get("title", ""))
    walk_in_drive = is_walk_in_drive(title)
    experience_text = str(listing.get("experience", ""))
    experience_min, experience_max = (
        (None, None)
        if walk_in_drive
        else parse_experience_range(experience_text)
    )
    salary_fields = parse_salary(str(listing.get("salary", "")))
    posted_text = str(listing.get("posted", ""))

    return {
        "source_platform": "naukri",
        "job_url": str(listing["job_url"]),
        "title": title,
        "company_name": str(listing.get("company", "")) or None,
        "company_url": str(listing.get("company_url", "")) or None,
        "company_rating": rating,
        "company_review_count": int(reviews) if reviews is not None else None,
        "experience_min_years": experience_min,
        "experience_max_years": experience_max,
        "experience_text": None if walk_in_drive else experience_text or None,
        "is_walk_in_drive": walk_in_drive,
        "locations": locations,
        "work_mode": None,
        **salary_fields,
        "salary_text": str(listing.get("salary", "")) or None,
        "posted_text": posted_text or None,
        "posted_at": parse_posted_at(posted_text),
        "description_snippet": str(listing.get("description_snippet", "")) or None,
        "description": None,
        "other_details": [],
        "education": [],
        "key_skills": list(listing.get("skills", [])),
        "fetch_status": "pending",
    }


def _add_detail_fields(page, record: dict[str, Any]) -> None:
    """Read the detail page into a record, preserving partial-fetch status."""
    details = JobDetailPage(page).get_job_details()
    record["title"] = str(details.get("title") or record["title"])
    record["is_walk_in_drive"] = bool(record.get("is_walk_in_drive")) or (
        is_walk_in_drive(
            str(record["title"]), str(details.get("header_summary") or "")
        )
    )
    record["company_name"] = str(
        details.get("company") or record.get("company_name") or ""
    ) or None
    record["company_url"] = str(
        details.get("company_url") or record.get("company_url") or ""
    ) or None
    record["description"] = str(details.get("description") or "") or None
    record["work_mode"] = parse_work_mode(
        str(details.get("header_summary") or "")
    )

    if record["is_walk_in_drive"]:
        detail_experience = str(details.get("experience") or "")
        record["experience_text"] = detail_experience or None
        min_years, max_years = parse_experience_range(detail_experience)
        record["experience_min_years"] = min_years
        record["experience_max_years"] = max_years

    other_details = list(details.get("other_details", []))
    record["other_details"] = other_details
    detail_columns = {
        "role": "role",
        "industry type": "industry_type",
        "department": "department",
        "employment type": "employment_type",
        "role category": "role_category",
        "work mode": "work_mode",
        "work arrangement": "work_mode",
    }
    for detail in other_details:
        lines = [line.strip() for line in str(detail).splitlines() if line.strip()]
        if not lines:
            continue
        label, separator, inline_value = lines[0].partition(":")
        column = detail_columns.get(label.strip().casefold())
        if column:
            if column == "work_mode":
                record[column] = parse_work_mode(str(detail))
                continue
            values = ([inline_value.strip()] if separator else []) + lines[1:]
            record[column] = " ".join(value for value in values if value) or None

    record["education"] = list(details.get("education", []))
    record["key_skills"] = list(details.get("key_skills", [])) or record[
        "key_skills"
    ]
    detail_location = str(details.get("location") or "")
    if detail_location:
        record["locations"] = [
            part.strip() for part in detail_location.split(",") if part.strip()
        ]

    record["fetch_status"] = "complete" if record["description"] else "partial"
    if not record["description"]:
        record["fetch_error"] = "Job description was not found on the detail page."


def _store_new_jobs(records: list[dict[str, Any]]) -> tuple[int, int]:
    """Insert new URLs and refresh parsed fields on existing jobs atomically."""
    urls = [str(record["job_url"]) for record in records]

    with SessionLocal.begin() as session:
        existing_jobs = {
            job.job_url: job
            for job in session.scalars(select(Job).where(Job.job_url.in_(urls))).all()
        }
        repository = JobRepository(session)
        inserted = updated = 0
        normalized_fields = (
            "experience_text",
            "experience_min_years",
            "experience_max_years",
            "is_walk_in_drive",
            "work_mode",
            "salary_min_amount",
            "salary_max_amount",
            "salary_currency",
            "salary_period",
            "posted_at",
        )
        for record in records:
            job_url = str(record["job_url"])
            existing_job = existing_jobs.get(job_url)
            if existing_job is not None:
                changed = False
                for field in normalized_fields:
                    new_value = record.get(field)
                    old_value = getattr(existing_job, field)
                    clear_invalid_walk_in_experience = (
                        record.get("is_walk_in_drive")
                        and field
                        in {
                            "experience_text",
                            "experience_min_years",
                            "experience_max_years",
                        }
                    )
                    if new_value is not None or clear_invalid_walk_in_experience:
                        if field == "posted_at" and old_value is not None:
                            # SQLite returns timezone-aware DateTime columns as naive.
                            if (
                                old_value.tzinfo is None
                                and new_value.tzinfo is not None
                            ):
                                old_value = old_value.replace(tzinfo=new_value.tzinfo)
                        if old_value != new_value:
                            setattr(existing_job, field, new_value)
                            changed = True
                if changed:
                    updated += 1
                continue
            repository.insert(record, commit_after_action=False)
            inserted += 1

    return inserted, updated


def search_and_fetch_jobs() -> dict[str, int]:
    """Search using settings, fetch paginated job details, and persist results.

    ``naukri_job_search_string`` is required. Experience and location are only
    filled when their optional settings are configured. This standalone node
    currently has no graph state; it returns a collection/persistence summary.
    """
    max_jobs = settings.naukri_max_job_fetch
    logger.info("Starting Naukri collection; maximum unique jobs=%d", max_jobs)
    records: list[dict[str, Any]] = []
    seen_job_urls: set[str] = set()
    visited_results_pages: set[str] = set()
    results_exhausted = False
    pagination_failed = False

    with open_browser_page() as page:
        search_page = SearchPage(page)
        wait_before_browser_action()
        page.goto(search_page.HOME_URL)
        _notify_user_if_blocker_comes(page)

        search_page.fill_keywords(settings.naukri_job_search_string)
        if settings.naukri_experience_years is not None:
            search_page.select_experience(settings.naukri_experience_years)
        if settings.naukri_location:
            search_page.fill_location(settings.naukri_location)

        search_page.submit_search()
        _notify_user_if_blocker_comes(page)

        while len(records) < max_jobs:
            results_url = page.url
            if results_url in visited_results_pages:
                results_exhausted = True
                break
            visited_results_pages.add(results_url)

            listing_page = JobListingPage(page)
            try:
                listing_page.job_cards.locator.first.wait_for(
                    state="visible", timeout=10_000
                )
            except PlaywrightTimeoutError:
                results_exhausted = True
                break
            listings = listing_page.get_jobs()
            if not listings:
                results_exhausted = True
                break

            print(
                f"Found {len(listings)} jobs on results page "
                f"{len(visited_results_pages)}."
            )
            logger.info(
                "Read %d listing cards from results page %d",
                len(listings),
                len(visited_results_pages),
            )
            for listing in listings:
                job_url = str(listing.get("job_url", ""))
                if not job_url or job_url in seen_job_urls:
                    continue
                seen_job_urls.add(job_url)

                record = _make_job_record(listing)
                print(
                    f"\nFetching job {len(records) + 1}/{max_jobs}: "
                    f"{record['title']}"
                )
                try:
                    wait_before_browser_action()
                    page.goto(job_url, wait_until="domcontentloaded")
                    _notify_user_if_blocker_comes(page)
                    page.locator("h1").first.wait_for(state="visible")
                    _add_detail_fields(page, record)
                except UnexpectedBehaviourOccurred:
                    raise
                except PlaywrightTimeoutError as error:
                    record["fetch_status"] = "partial"
                    record["fetch_error"] = f"Timeout: {error}"
                    logger.warning(
                        "Timed out fetching job detail; title=%r",
                        record["title"],
                    )
                except Exception as error:
                    record["fetch_status"] = "partial"
                    record["fetch_error"] = f"{type(error).__name__}: {error}"
                    logger.warning(
                        "Could not fetch job detail; title=%r error_type=%s",
                        record["title"],
                        type(error).__name__,
                    )

                records.append(record)
                if len(records) >= max_jobs:
                    break
                page.wait_for_timeout(DETAIL_PAGE_PAUSE_MS)

            if len(records) >= max_jobs:
                break

            # Detail navigation leaves the browser on a job page; return to the
            # current results page before following its pagination link.
            wait_before_browser_action()
            page.goto(results_url, wait_until="domcontentloaded")
            _notify_user_if_blocker_comes(page)
            listing_page = JobListingPage(page)
            listing_page.job_cards.locator.first.wait_for(state="visible")

            next_locator = listing_page.next_page.locator
            next_href = (
                next_locator.get_attribute("href") if next_locator.count() else None
            )
            if not next_href:
                results_exhausted = True
                break

            next_url = urljoin(page.url, next_href)
            next_path = urlparse(next_url).path.rstrip("/")
            current_path = urlparse(page.url).path.rstrip("/")
            visited_paths = {
                urlparse(visited_url).path.rstrip("/")
                for visited_url in visited_results_pages
            }
            if next_path == current_path or next_path in visited_paths:
                results_exhausted = True
                break

            listing_page.go_to_next_page()
            try:
                page.wait_for_url(
                    lambda current_url: urlparse(current_url).path.rstrip("/")
                    == next_path,
                    wait_until="domcontentloaded",
                    timeout=settings.navigation_timeout_ms,
                )
                _notify_user_if_blocker_comes(page)
                JobListingPage(page).job_cards.locator.first.wait_for(state="visible")
            except PlaywrightTimeoutError:
                pagination_failed = True
                break

    if len(records) < max_jobs:
        if results_exhausted:
            print(
                f"WARNING: Requested {max_jobs} jobs, but only "
                f"{len(records)} unique jobs were available."
            )
        elif pagination_failed:
            print(
                f"WARNING: Requested {max_jobs} jobs, but pagination did not load; "
                f"fetched {len(records)} unique jobs."
            )

    if not records:
        logger.info("Naukri collection finished with no job records")
        return {"found": 0, "inserted": 0, "updated": 0}

    # Do not persist collected results if the site stopped the protected workflow.
    inserted, updated = _store_new_jobs(records)
    print(
        f"\nDatabase save complete: inserted {inserted} new jobs and "
        f"refreshed parsed fields for {updated} existing jobs."
    )
    logger.info(
        "Naukri collection finished: found=%d inserted=%d updated=%d",
        len(records),
        inserted,
        updated,
    )
    return {"found": len(records), "inserted": inserted, "updated": updated}


def search_and_fetch_jobs_node(_state: GraphState) -> dict[str, Any]:
    """Run job collection as a graph node and place its summary in graph state."""
    summary = search_and_fetch_jobs()
    return {"info": {"action": "search", **summary}}
