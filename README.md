# Job Search Automation

Job Search Automation is a personal Python application for collecting Naukri.com job listings into a local SQLite database. The current executable workflow searches Naukri, visits job detail pages, parses listing data, and stores new jobs while refreshing selected normalized fields for previously stored URLs.

The broader AI-assisted job matching and application product remains the project plan. See [`doc/07-current-implementation.md`](doc/07-current-implementation.md) for what is implemented today and what remains, and see [`doc/01-project-overview.md`](doc/01-project-overview.md) and [`doc/02-architecture.md`](doc/02-architecture.md) for the intended complete product.

## Current workflow

Run the application from the repository root:

```bash
python -m pip install -r requirements.txt
python -m playwright install chromium
NAUKRI_JOB_SEARCH_STRING="Python Developer" python -m app
```

`NAUKRI_JOB_SEARCH_STRING` is required. The application opens a visible Chromium browser by default, searches Naukri, processes up to 20 jobs by default, and stores them in `data/database.db`. It creates missing database tables at startup. The browser is closed when collection finishes and a Playwright trace is written under `logs/trace/`.

Optional settings are read from environment variables:

| Variable | Default | Purpose |
|---|---:|---|
| `NAUKRI_EXPERIENCE_YEARS` | unset | Search experience filter; `0` selects fresher. |
| `NAUKRI_LOCATION` | unset | Search location. |
| `NAUKRI_MAX_JOB_FETCH` | `20` | Maximum unique jobs to fetch per run; must be positive. |
| `DATABASE_PATH` | `data/database.db` | SQLite database file path; relative paths use the project root. |
| `JOB_FILTER_CRITERIA_PATH` | `data/user_data/job_filter_criteria.md` | Path to the user's Markdown job-filtering criteria; relative paths use the project root. |
| `LLM_MODEL_KWARGS` | `{}` | JSON object of extra model-initialization options passed to both LLM calls. |
| `BROWSER_TYPE` | `chrome` | Browser choice (`chrome` or `firefox`). |
| `BROWSER_ARGS` | required | Comma-separated arguments passed to the browser launch; use an empty string when none are needed. |
| `BROWSER_USER_AGENT` | required | User-agent string applied to the browser context. |
| `BROWSER_ACTION_DELAY_MIN_MS` | `1500` | Minimum configured browser action delay in milliseconds. |
| `BROWSER_ACTION_DELAY_MAX_MS` | `5000` | Maximum configured browser action delay in milliseconds; must be at least the minimum. |
| `HEADLESS` | `false` | Run the browser headlessly when enabled. |
| `DEFAULT_TIMEOUT_MS` | `10000` | Default Playwright action timeout. |
| `NAVIGATION_TIMEOUT_MS` | `60000` | Playwright navigation timeout. |

The current browser workflow uses a fresh browser context and does not persist sign-in state or pause for a manual sign-in step.

## Data and implementation notes

- The database path defaults to `data/database.db` and can be overridden with `DATABASE_PATH`; database files are local runtime data and are not committed.
- On startup, `initialize_database()` creates missing tables from the SQLAlchemy models. It does not alter existing tables to add newly introduced columns.
- Search results are paginated as needed to meet the configured fetch limit. A two-second pause is used between detail-page fetches.
- Repeated job URLs are not inserted again. The current refresh logic updates selected normalized fields; see the limitations in [`doc/07-current-implementation.md`](doc/07-current-implementation.md).
- The current application does not perform AI matching/ranking, submit applications, read a profile or resume, or maintain a question bank or resumable workflow state.
- Each application run writes to a separate timestamped log file under `logs/`; warnings and errors are also shown in the terminal. Playwright traces remain under `logs/trace/`.

## Repository docs

1. [`doc/01-project-overview.md`](doc/01-project-overview.md) — complete product goals and scope.
2. [`doc/02-architecture.md`](doc/02-architecture.md) — planned target architecture.
3. [`doc/03-folder-structure.md`](doc/03-folder-structure.md) — current repository layout.
4. [`doc/04-database-schema.md`](doc/04-database-schema.md) — current `jobs` schema and planned data entities.
5. [`doc/05-locator-metadata.md`](doc/05-locator-metadata.md) — page-object locator metadata and repair guidance.
6. [`doc/06-filtering-and-ranking.md`](doc/06-filtering-and-ranking.md) — proposed filtering and ranking design.
7. [`doc/07-current-implementation.md`](doc/07-current-implementation.md) — implemented features and remaining work.

Project data, browser traces, and generated reports are local runtime artifacts. Follow [`AGENTS.md`](AGENTS.md) when making repository changes.
