# Current Implementation: Implemented and Remaining

This document describes behavior supported by the current code, separately from the complete product plan in [`01-project-overview.md`](01-project-overview.md) and [`02-architecture.md`](02-architecture.md). Treat code as evidence of runtime behavior; several design documents describe planned behavior rather than a runnable end-to-end workflow.

## Implemented

### Startup and settings

- Run the current entry point from the repository root with `python -m app`.
- `app/__main__.py` currently invokes `filter_and_assess_jobs()`. It imports `initialize_database`, the browser opener, and the resume parser, but does not call them. The collector is implemented separately and is not called by this entry point.
- Settings are loaded and validated by Pydantic Settings in `app/config/settings.py`. `NAUKRI_JOB_SEARCH_STRING`, `LLM_API_KEY`, `BROWSER_ARGS`, and `BROWSER_USER_AGENT` are required by the settings model even when running the assessment entry point. Search experience/location are optional; the fetch limit defaults to 20; assessment workers default to 5.
- `LLM_MODEL` defaults to `google_genai:gemini-3.1-flash-lite`. `LLM_MODEL_KWARGS` is a JSON object passed to both the job-filter model and the resume-parser model. The settings validator reserves `model` and `api_key` for their dedicated settings.
- Browser settings include browser type, headless mode, configured launch arguments, user agent, action-delay bounds, and default/navigation timeouts. The defaults are visible Chromium, 1.5–5 seconds of random delay, 10 seconds, and 60 seconds respectively.

### Job filtering and assessment

- `app/workflows/nodes/filter_and_assess_jobs.py` queries for jobs that have no row in `job_assessments`, then assesses them concurrently using the configured worker count.
- Each worker serializes the selected job fields to JSON and calls `filter_job()`. Direct `apply` and `skip` results are stored in individual database transactions with `decision_source="llm"`. Worker failures are reported and counted; they do not stop other workers.
- Workers only queue `review` results. After the worker pool finishes, the workflow presents queued jobs and their reasons to the terminal one by one. The user's `apply`/`skip` choice is stored with `decision_source="user"`.
- A thread-safe progress counter tracks completed worker assessments. The workflow returns counts for found, assessed, reviewed, and failed jobs.
- `app/ai/job_filter.py` reads criteria from `JOB_FILTER_CRITERIA_PATH` (default `data/user_data/job_filter_criteria.md`). The human message contains the criteria followed by the job details in a fenced JSON block. The system prompt treats the criteria as decision rules and job JSON as untrusted evidence, and defines when `apply`, `skip`, or `review` should be returned.
- The filter uses LangChain structured output with strict mode and includes the raw response. If the parsed result is unavailable, it attempts to validate tool-call arguments or raw JSON text, including JSON enclosed in a Markdown fence. This is output validation/recovery, not a retry policy for failed model/API requests.
- `JobFilterOutput` accepts only `apply`, `skip`, or `review` and includes a reason. The database stores only final `apply`/`skip` decisions; a `review` is resolved by the user before it is persisted.

### Resume text extraction and parsing

- `app/ai/resume_text_extractor.py` extracts selectable text from the configured PDF using pypdf. It does not perform OCR and reports missing or textless PDFs as errors.
- `app/ai/resume_parser.py` can send extracted text to the configured LLM with structured `Resume` output and write the result as YAML to `parsed_resuma.yaml` (the current configured filename contains this spelling). This function is not called by the current entry point, and parsed resume data is not used by job filtering.

### Naukri collection workflow

The collector is implemented as a separate workflow in `app/workflows/nodes/search_and_fetch_jobs.py`; it is not the current `python -m app` action.

1. It opens Naukri's search page and submits the configured keywords and optional experience/location filters.
2. It extracts listing-card information, visits job detail pages, and collects descriptions and structured listing fields.
3. It paginates while looking for unique job URLs, up to `NAUKRI_MAX_JOB_FETCH` (default 20). It waits two seconds between detail-page fetches, in addition to configured randomized browser-action delays.
4. Individual detail-page failures are retained as partial records; successful and partial records collected during the run are persisted together after collection.
5. CAPTCHA, access-block, and security-warning markers stop the protected collection workflow rather than attempting to bypass them.

Experience, salary, relative posting time, work mode, and walk-in listings are normalized by `app/platforms/naukri/job_data_parser.py`. Relative posting timestamps are approximate. Existing job URLs are not inserted again; only selected normalized fields are refreshed. See [`04-database-schema.md`](04-database-schema.md) for the refresh-field list and limitations.

### Database and browser lifecycle

- SQLAlchemy defines `jobs` and `job_assessments` in `app/database/models/`. `job_url` is unique. Each job has at most one latest assessment, constrained to `apply`/`skip` and source `llm`/`user`.
- `JobRepository` inserts jobs and fetches filtering-relevant fields for jobs without an assessment. Assessment writes are performed by the filtering workflow through SQLAlchemy sessions.
- `initialize_database()` creates the database directory and missing tables via `create_all()`, but the current entry point does not call it. There is no migration system; `create_all()` does not add missing columns to existing tables.
- `open_browser_page()` creates a fresh browser context, applies the configured user agent and timeouts, and writes a Playwright trace under `logs/trace/`. The current filter workflow does not open a browser.
- Application logging is configured at startup. Each process run writes informational events and above to a separate timestamped file under `logs/`; warnings and errors are also emitted to the terminal.

### Naukri page-object support

- Page objects exist for search, result listings, job details, application Q&A controls, and application confirmation. `LocatorSpec` pairs live Playwright locators with descriptive metadata; it does not self-repair locators.
- `JobDetailPage` can identify whether the current job header exposes direct Apply, Apply on company site, or already-applied status, and can inspect an exposed external destination without clicking it.
- Q&A and confirmation page objects provide locator/read helpers for text, date, radio, checkbox, and success-confirmation states.
- These page objects do not constitute an end-to-end job-application workflow. The current application does not submit applications or answer application questions.

## Not yet implemented

- A menu-driven CLI or a user-selectable action to run collection versus assessment; the current entry point runs assessment only.
- Calling `initialize_database()` from the entry point before assessment. The current assessment path expects the database and required tables to already exist.
- Automatic collection followed by assessment as one orchestrated workflow.
- Persistent browser authentication or a manual sign-in pause; the browser manager creates a fresh context.
- Job search sources beyond Naukri search results and recommendation collection.
- Profile-based matching, deterministic ranking/scoring, and use of parsed resume data in filtering or ranking.
- End-to-end application orchestration, user authorization/confirmation flow for selected jobs, an application question bank, and application outcome persistence.
- Workflow history, resumable checkpoints, generated reports, and an automated test suite.
- A retry policy for LLM/API failures and database migrations for existing schemas.

## Code map

| Area | Current responsibility |
|---|---|
| `app/__main__.py` | Current executable entry point; invokes job assessment. |
| `app/config/settings.py` | Search, database, resume, criteria, LLM, worker, and browser settings and validation. |
| `app/workflows/nodes/filter_and_assess_jobs.py` | Parallel assessment, delayed sequential user review, and assessment persistence. |
| `app/ai/job_filter.py` | Criteria/job prompt assembly, structured LLM call, and response validation/recovery. |
| `app/ai/prompts/job_filter_prompt.py` | Job-filter system prompt and trust/decision instructions. |
| `app/schemas/job_filter_output.py` | Validated job-filter decision and reason schema. |
| `app/ai/resume_text_extractor.py` | Selectable PDF text extraction. |
| `app/ai/resume_parser.py` | Optional LLM resume parsing and YAML output; not called at startup. |
| `app/cli/progress.py` and `app/cli/inputs.py` | Thread-safe progress rendering and reusable terminal input helpers. |
| `app/workflows/nodes/search_and_fetch_jobs.py` | Separate Naukri search, pagination, detail fetching, and job persistence workflow. |
| `app/platforms/naukri/pages/` | Search/listing/detail and application-state page objects. |
| `app/platforms/naukri/job_data_parser.py` | Experience, salary, posting-time, work-mode, and walk-in parsing. |
| `app/browser/manager.py` and `app/browser/action_delay.py` | Browser lifecycle, tracing, and randomized action pauses. |
| `app/database/models/` | SQLAlchemy job and latest-assessment models. |
| `app/database/session.py` and `app/database/repositories/` | SQLite engine/session setup, table initialization helper, and job queries/insertion. |

The broader product goals and planned workflows remain in [`01-project-overview.md`](01-project-overview.md) and [`02-architecture.md`](02-architecture.md). Filtering/ranking proposals remain in [`06-filtering-and-ranking.md`](06-filtering-and-ranking.md); they are not a specification of implemented ranking behavior.
