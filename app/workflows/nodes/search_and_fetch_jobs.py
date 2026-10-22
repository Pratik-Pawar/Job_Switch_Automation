"""Search Naukri, collect job details, and persist new listings.

This is a standalone workflow node for now; it does not consume or update graph
state. Search criteria come from application settings instead of CLI prompts.
"""

import re
from pprint import pprint
from typing import Any

from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from sqlalchemy import select

from app.browser.manager import open_browser_page
from app.config.settings import settings
from app.database.models import Job
from app.database.repositories import JobRepository
from app.database.session import SessionLocal, initialize_database
from app.platforms.naukri.pages.job_detail_page import JobDetailPage
from app.platforms.naukri.pages.job_listing_page import JobListingPage
from app.platforms.naukri.pages.search_page import SearchPage


DETAIL_PAGE_PAUSE_MS = 2_000


class SiteProtectionDetected(RuntimeError):
    """Raised when Naukri shows a CAPTCHA, access block, or security warning."""


def _stop_if_site_protection_is_shown(page) -> None:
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
        raise SiteProtectionDetected(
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

    return {
        "source_platform": "naukri",
        "job_url": str(listing["job_url"]),
        "title": str(listing.get("title", "")),
        "company_name": str(listing.get("company", "")) or None,
        "company_url": str(listing.get("company_url", "")) or None,
        "company_rating": rating,
        "company_review_count": int(reviews) if reviews is not None else None,
        "experience_text": str(listing.get("experience", "")) or None,
        "locations": locations,
        "salary_text": str(listing.get("salary", "")) or None,
        "posted_text": str(listing.get("posted", "")) or None,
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
    record["company_name"] = str(
        details.get("company") or record.get("company_name") or ""
    ) or None
    record["company_url"] = str(
        details.get("company_url") or record.get("company_url") or ""
    ) or None
    record["description"] = str(details.get("description") or "") or None

    other_details = list(details.get("other_details", []))
    record["other_details"] = other_details
    detail_columns = {
        "role": "role",
        "industry type": "industry_type",
        "department": "department",
        "employment type": "employment_type",
        "role category": "role_category",
    }
    for detail in other_details:
        lines = [line.strip() for line in str(detail).splitlines() if line.strip()]
        if not lines:
            continue
        label, separator, inline_value = lines[0].partition(":")
        column = detail_columns.get(label.strip().casefold())
        if column:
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
    """Insert previously unseen job URLs in one database transaction."""
    initialize_database()
    urls = [str(record["job_url"]) for record in records]

    with SessionLocal.begin() as session:
        existing_urls = set(
            session.scalars(select(Job.job_url).where(Job.job_url.in_(urls))).all()
        )
        repository = JobRepository(session)
        inserted = skipped = 0
        for record in records:
            job_url = str(record["job_url"])
            if job_url in existing_urls:
                skipped += 1
                continue
            repository.insert(record, commit_after_action=False)
            existing_urls.add(job_url)
            inserted += 1

    return inserted, skipped


def search_and_fetch_jobs() -> dict[str, int]:
    """Search using settings, fetch first-page job details, and store new jobs.

    ``naukri_job_search_string`` is required. Experience and location are only
    filled when their optional settings are configured. This standalone node
    currently has no graph state; it returns only a small execution summary.
    """
    records: list[dict[str, Any]] = []

    with open_browser_page() as page:
        search_page = SearchPage(page)
        page.goto(search_page.HOME_URL)
        _stop_if_site_protection_is_shown(page)

        search_page.fill_keywords(settings.naukri_job_search_string)
        if settings.naukri_experience_years is not None:
            search_page.select_experience(settings.naukri_experience_years)
        if settings.naukri_location:
            search_page.fill_location(settings.naukri_location)

        # Use the observed form submit element; generic "Search" text is ambiguous.
        page.locator(".qsbSubmit").click()
        _stop_if_site_protection_is_shown(page)

        listing_page = JobListingPage(page)
        listing_page.job_cards.locator.first.wait_for(state="visible")
        listings = listing_page.get_jobs()
        if not listings:
            print("No jobs were found on the first results page.")
            return {"found": 0, "inserted": 0, "skipped": 0}

        print(f"Found {len(listings)} jobs on the first results page.")
        for index, listing in enumerate(listings, start=1):
            record = _make_job_record(listing)
            print(f"\nFetching job {index}/{len(listings)}: {record['title']}")
            try:
                page.goto(str(record["job_url"]), wait_until="domcontentloaded")
                _stop_if_site_protection_is_shown(page)
                page.locator("h1").first.wait_for(state="visible")
                _add_detail_fields(page, record)
            except SiteProtectionDetected:
                raise
            except PlaywrightTimeoutError as error:
                record["fetch_status"] = "partial"
                record["fetch_error"] = f"Timeout: {error}"
            except Exception as error:
                record["fetch_status"] = "partial"
                record["fetch_error"] = f"{type(error).__name__}: {error}"

            records.append(record)
            # pprint(record, sort_dicts=False)
            if index < len(listings):
                page.wait_for_timeout(DETAIL_PAGE_PAUSE_MS)

    # Do not persist collected results if the site stopped the protected workflow.
    inserted, skipped = _store_new_jobs(records)
    print(
        f"\nDatabase save complete: inserted {inserted} new jobs; "
        f"skipped {skipped} URLs already stored."
    )
    return {"found": len(records), "inserted": inserted, "skipped": skipped}
