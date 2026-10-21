"""Export one Naukri.com search-results page and its job details to CSV.

This POC uses the visible browser UI and observed page selectors. Naukri.com
may change its markup, so selectors are checked at runtime and missing fields
are left blank. It does not apply to jobs or attempt to bypass site protections.
"""

import csv
import json
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin

from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from playwright.sync_api import sync_playwright


SEARCH_URL = (
    "https://www.naukri.com/ai-engineer-ai-developer-genai-agentic-ai-jobs"
    "?k=ai%20engineer%2C%20ai%20developer%2C%20genai%2C%20agentic%20ai&experience=4"
)
HOME_URL = "https://www.naukri.com/"
CARD_SELECTOR = ".srp-jobtuple-wrapper"

# A fixed pause between detail pages to avoid sending rapid repeated requests.
# This is rate limiting, not an attempt to disguise automation.
PAUSE_BETWEEN_DETAIL_PAGES_MS = 2000
PAGE_TIMEOUT_MS = 60_000

OUTPUT_COLUMNS = [
    "result_number",
    "search_title",
    "job_url",
    "search_company",
    "company_url",
    "company_rating",
    "company_reviews",
    "search_experience",
    "search_location",
    "search_salary",
    "search_description_snippet",
    "search_skills",
    "search_posted",
    "detail_title",
    "detail_company",
    "detail_company_url",
    "detail_header",
    "full_description",
    "other_details",
    "education",
    "key_skills",
    "fetch_status",
]


class SiteProtectionDetected(Exception):
    """Raised when the site presents an anti-automation or access warning."""


def text_or_blank(parent, selector):
    """Return the first matching element's visible text, or an empty string."""
    locator = parent.locator(selector).first
    try:
        if locator.count() == 0:
            return ""
        return locator.inner_text(timeout=3_000).strip()
    except PlaywrightTimeoutError:
        return ""


def absolute_url(href):
    return urljoin("https://www.naukri.com/", href or "")


def protection_warning(page):
    """Detect common challenge/block pages and stop rather than bypass them."""
    try:
        body_start = page.locator("body").inner_text(timeout=3_000)[:2_500].lower()
    except PlaywrightTimeoutError:
        body_start = ""

    title = page.title().lower()
    markers = (
        "verify you are human",
        "unusual traffic",
        "access denied",
        "security check",
        "captcha",
    )
    return any(marker in title or marker in body_start for marker in markers)


def collect_search_cards(page):
    """Read the visible fields and job URLs from the current results page."""
    cards = page.locator(CARD_SELECTOR)
    card_count = cards.count()
    if card_count == 0:
        raise RuntimeError(
            f"No job cards found with {CARD_SELECTOR!r}. "
            "The page may have changed or not loaded."
        )

    jobs = []
    for index in range(card_count):
        card = cards.nth(index)
        title_link = card.locator("a.title").first
        try:
            href = title_link.get_attribute("href", timeout=3_000)
        except PlaywrightTimeoutError:
            href = None

        if not href:
            continue

        skills = card.locator("li.tag-li").all_inner_texts()
        try:
            company_href = card.locator("a.comp-name").first.get_attribute("href")
        except PlaywrightTimeoutError:
            company_href = None

        jobs.append(
            {
                "result_number": index + 1,
                "search_title": text_or_blank(card, "a.title"),
                "job_url": absolute_url(href),
                "search_company": text_or_blank(card, "a.comp-name"),
                "company_url": absolute_url(company_href) if company_href else "",
                "company_rating": text_or_blank(card, "a.rating"),
                "company_reviews": text_or_blank(card, "a.review"),
                "search_experience": text_or_blank(card, ".exp-wrap"),
                "search_location": text_or_blank(card, ".loc-wrap"),
                "search_salary": text_or_blank(card, ".sal-wrap"),
                "search_description_snippet": text_or_blank(card, ".job-desc"),
                "search_skills": [skill.strip() for skill in skills if skill.strip()],
                "search_posted": text_or_blank(card, ".job-post-day"),
                "detail_title": "",
                "detail_company": "",
                "detail_company_url": "",
                "detail_header": "",
                "full_description": "",
                "other_details": [],
                "education": [],
                "key_skills": [],
                "fetch_status": "queued",
            }
        )
    return jobs


def collect_job_detail(page, job):
    """Navigate to a job detail page and read its displayed job information."""
    page.goto(job["job_url"], wait_until="domcontentloaded", timeout=PAGE_TIMEOUT_MS)

    if protection_warning(page):
        raise SiteProtectionDetected(
            "Naukri.com displayed a CAPTCHA, access warning, or security check."
        )

    page.locator("h1").first.wait_for(state="visible", timeout=20_000)
    page.wait_for_timeout(500)

    job["detail_title"] = text_or_blank(page, "h1")
    company_link = page.locator('main a[href*="jobs-careers"]').first
    try:
        job["detail_company"] = company_link.inner_text(timeout=3_000).strip()
        href = company_link.get_attribute("href", timeout=3_000)
        job["detail_company_url"] = absolute_url(href) if href else ""
    except PlaywrightTimeoutError:
        pass

    main_text = text_or_blank(page, "main")
    job["detail_header"] = main_text.split("Job description", 1)[0].strip()
    description = page.locator('[class*="dang-inner-html"]').first
    job["full_description"] = text_or_blank(page, '[class*="dang-inner-html"]')

    # These are sibling sections beside the full-description element's parent.
    detail_parent = description.locator("xpath=..")
    job["other_details"] = detail_parent.locator(
        '[class*="other-details"] [class*="details"]'
    ).all_inner_texts()
    job["education"] = detail_parent.locator(
        '[class*="education"] [class*="details"]'
    ).all_inner_texts()
    job["key_skills"] = page.locator(
        '[class*="key-skill"] a[class*="chip"] span'
    ).all_inner_texts()
    job["fetch_status"] = (
        "complete" if job["full_description"] else "detail page loaded; description not found"
    )


def write_outputs(jobs):
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    output_dir = Path(__file__).resolve().parent
    csv_path = output_dir / f"naukri_jobs_{timestamp}.csv"
    json_path = output_dir / f"naukri_jobs_{timestamp}.json"

    with csv_path.open("w", newline="", encoding="utf-8-sig") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=OUTPUT_COLUMNS, extrasaction="ignore")
        writer.writeheader()
        csv_rows = []
        for job in jobs:
            row = job.copy()
            for field in ("search_skills", "other_details", "education", "key_skills"):
                row[field] = "; ".join(job.get(field, []))
            csv_rows.append(row)
        writer.writerows(csv_rows)

    with json_path.open("w", encoding="utf-8") as json_file:
        json.dump(jobs, json_file, ensure_ascii=False, indent=2)
        json_file.write("\n")

    return csv_path, json_path


def main():
    jobs = []
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=False)
            page = browser.new_page()
            page.set_default_timeout(10_000)

            page.goto(HOME_URL, wait_until="domcontentloaded", timeout=PAGE_TIMEOUT_MS)
            if protection_warning(page):
                raise SiteProtectionDetected(
                    "Naukri.com displayed a CAPTCHA, access warning, or security check."
                )

            input(
                "If you need to sign in, do so in the browser. "
                "Press Enter in this terminal when ready to continue..."
            )

            page.goto(SEARCH_URL, wait_until="domcontentloaded", timeout=PAGE_TIMEOUT_MS)
            if protection_warning(page):
                raise SiteProtectionDetected(
                    "Naukri.com displayed a CAPTCHA, access warning, or security check."
                )

            page.locator(CARD_SELECTOR).first.wait_for(state="visible", timeout=30_000)
            jobs = collect_search_cards(page)
            print(f"Collected {len(jobs)} job cards. Fetching each job's detail page...")

            for index, job in enumerate(jobs):
                print(f"[{index + 1}/{len(jobs)}] {job['search_title']}")
                try:
                    collect_job_detail(page, job)
                except SiteProtectionDetected:
                    job["fetch_status"] = "stopped: site protection or access warning"
                    for remaining in jobs[index + 1 :]:
                        remaining["fetch_status"] = "not processed after site warning"
                    print(
                        "Stopping because the site displayed a protection or access warning."
                    )
                    break
                except PlaywrightTimeoutError as error:
                    job["fetch_status"] = f"timeout: {error}"
                except Exception as error:  # Keep other jobs and save partial results.
                    job["fetch_status"] = f"error: {type(error).__name__}: {error}"

                if index < len(jobs) - 1:
                    page.wait_for_timeout(PAUSE_BETWEEN_DETAIL_PAGES_MS)

    except KeyboardInterrupt:
        print("Interrupted. Saving the results collected so far.")
    except SiteProtectionDetected as error:
        print(f"{error} Stopping without attempting to bypass it.")
    finally:
        if jobs:
            csv_path, json_path = write_outputs(jobs)
            print(f"CSV saved to: {csv_path}")
            print(f"JSON saved to: {json_path}")
        else:
            print("No job cards were collected; no CSV was created.")


if __name__ == "__main__":
    main()
