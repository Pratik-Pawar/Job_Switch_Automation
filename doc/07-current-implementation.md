# Current Implementation: Implemented and Remaining

This document describes the code that currently runs, separately from the complete product plan in [`01-project-overview.md`](01-project-overview.md) and [`02-architecture.md`](02-architecture.md). It is an implementation snapshot; update it when runtime behavior changes.

## Implemented

### Application startup and settings

- Run the collector from the repository root with `python -m app`.
- `app/__main__.py` initializes the SQLite database before importing and running the collector.
- Settings are validated with Pydantic Settings. `NAUKRI_JOB_SEARCH_STRING` is required; the search experience and location are optional.
- `NAUKRI_MAX_JOB_FETCH` sets the maximum number of unique job records collected in one run (default: 20).
- Browser settings include browser type, headless mode, action timeout, and navigation timeout. Defaults are visible Chromium, 10 seconds, and 60 seconds respectively.
- `BROWSER_ARGS` is required and accepts comma-separated browser launch arguments; an empty value means no extra arguments.
- `BROWSER_USER_AGENT` is required and is applied to each new Playwright browser context.
- Browser action delay bounds default to `BROWSER_ACTION_DELAY_MIN_MS=1500` and `BROWSER_ACTION_DELAY_MAX_MS=5000`; the maximum must be greater than or equal to the minimum.

### Naukri search and collection flow

1. Open Naukri's job-search page and submit the configured keyword, optional experience, and optional location.
2. Read each result card's title and URL, company and company URL, rating/reviews, experience, locations, salary, description snippet, skills, and posting label.
3. Visit job detail pages and read the title, company, company URL, header experience and location, description, structured role/industry/department/employment details, education, and key skills.
4. Follow result pagination until the configured fetch limit is reached or no further results are available. Pagination waits for the destination path because Naukri's link may omit the search query parameters that remain in the browser URL.
5. Pause two seconds between detail-page fetches, then save collected records in a database transaction.

The workflow keeps a per-run set of URLs to avoid processing the same result twice. A detail-page timeout or other individual fetch failure is recorded as a partial result; results collected in the run are still saved.

### Parsing and walk-in handling

- Experience text is normalized into minimum/maximum years, including ranges, `+` requirements, single values, and fresher listings.
- Salary text is retained and parsed into amounts, currency, and period where recognized. Lakh/crore amounts are normalized to INR base units.
- Relative posting labels are retained and converted into approximate UTC timestamps; they are not exact posting timestamps.
- Work mode is populated only when explicit supported wording is found.
- Listings marked as walk-in drives are identified from the title or detail header. Their experience is read from the dedicated detail-page header field rather than interpreting the walk-in event date as years of experience.

### Database and browser lifecycle

- SQLAlchemy stores jobs in `data/database.db`; the `jobs` model is in `app/database/models/job.py`.
- Startup creates the database directory and missing tables. It does not replace existing database files or alter existing tables.
- New URLs are inserted once. Existing URLs refresh selected normalized fields only; the full list of fields and refresh limitations are described in [`04-database-schema.md`](04-database-schema.md).
- The browser manager creates a new context for a run, applies configured timeouts, and closes the browser when finished. It writes a Playwright trace under `logs/trace/`.

## Not yet implemented

- A menu-driven CLI or separate user-selectable workflow actions; current startup always runs the collector.
- Persistent browser authentication state or a pause that lets the user sign in before the workflow proceeds.
- Search recommendations or job sources beyond Naukri search results.
- AI/LLM-based profile matching, scoring, filtering, or ranking.
- Profile-template or resume ingestion and use.
- Applying to jobs, answering application questions, or a reusable question bank.
- Assessment/application database tables, run history, or resumable workflow checkpoints.
- Automated test suite and report generation.
- Database migration/upgrade support for existing tables whose schema differs from the current SQLAlchemy model.

## Code map

| Area | Current responsibility |
|---|---|
| `app/__main__.py` | Startup database initialization and collector invocation. |
| `app/config/settings.py` | Validated search, browser, and timeout configuration. |
| `app/browser/manager.py` | Playwright launch, fresh context, timeout setup, and trace output. |
| `app/platforms/naukri/pages/search_page.py` | Search form interaction. |
| `app/platforms/naukri/pages/job_listing_page.py` | Result-card extraction and pagination controls. |
| `app/platforms/naukri/pages/job_detail_page.py` | Job detail page extraction. |
| `app/platforms/naukri/job_data_parser.py` | Experience, salary, posting time, work mode, and walk-in parsing. |
| `app/workflows/nodes/search_and_fetch_jobs.py` | Collection orchestration and persistence of new/updated jobs. |
| `app/database/models/job.py` | SQLAlchemy `jobs` table model. |
| `app/database/session.py` and `app/database/repositories/` | SQLite engine/session setup and job insertion. |

`app/cli/inputs.py` contains reusable input-validation helpers but is not used by the current application entry point. AI and shared-schema packages are reserved scaffolding. The requirements list contains packages for planned capabilities that are not currently called by the collector.
