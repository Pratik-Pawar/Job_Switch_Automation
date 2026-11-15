# Current Implementation: Implemented and Remaining

This document describes behavior supported by the current code, separately from
the broader product plan in [`01-project-overview.md`](01-project-overview.md)
and [`02-architecture.md`](02-architecture.md). The current executable workflow
is menu-driven; the broader ranking, profile, question-bank, and recovery plans
are not all implemented.

## Implemented

### Startup, settings, and menu

- Run the application from the repository root with `python -m app`.
- `app/__main__.py` initializes the database, then invokes the LangGraph workflow
  with `{"info": None}`.
- The terminal menu offers **Log into Naukri.com**, **Search and gather jobs
  from Naukri.com**, **Filter jobs**, **Apply to jobs on Naukri.com**, and
  **Finish**. Completed actions return to the menu; Finish ends the graph.
- The graph state is a `TypedDict` containing one flexible `info: Any` field.
  The menu writes the chosen action there; workflow nodes return their summaries
  there.
- Settings are loaded and validated by Pydantic Settings. `NAUKRI_JOB_SEARCH_STRING`,
  `LLM_API_KEY`, `BROWSER_ARGS`, and `BROWSER_USER_AGENT` are required settings,
  including when selecting a workflow action that does not use all of them.
  `LLM_MODEL` defaults to `google_genai:gemini-3.1-flash-lite`;
  `LLM_MODEL_KWARGS` supplies extra model initialization options. Search
  experience/location are optional, the fetch limit defaults to 20, and
  assessment workers default to 5.
- Browser settings include browser type, launch arguments, user agent, headless
  mode, action-delay bounds, and Playwright default/navigation timeouts.

### Database and persistence

- SQLAlchemy defines `jobs` and `job_assessments`. Job URLs are unique. Each job
  has at most one latest assessment, with a decision of `apply` or `skip` and a
  source of `llm` or `user`.
- `initialize_database()` creates the database directory and any missing tables
  before the menu starts. It does not migrate or alter existing tables.
- Search persists new jobs and refreshes selected normalized fields on existing
  URLs. Filtering persists final decisions. Applying reads approved jobs but
  does **not** persist application attempts, responses, or outcomes.

### Browser lifecycle and sign-in

- `open_browser_page(load_auth_state=False)` creates a fresh browser context by
  default. When `load_auth_state=True`, it loads
  `naukri_playwright_state.json` from the parent of the project root and fails
  clearly if the file is missing.
- The **Log into Naukri.com** action opens a visible browser without loading
  prior state, waits for the user to sign in manually, then saves Playwright
  storage state to that file. Login tracing is disabled.
- Search uses the browser manager's default unauthenticated context. Apply
  loads the saved authenticated state.
- Browser tracing is enabled by default and is enabled for Search and Apply.
  Login disables tracing. Apply traces can contain authenticated page content,
  application questions, and user-entered answers; protect trace files
  accordingly. Traces are written under `logs/trace/` when the browser context
  closes.

### Naukri job collection

`app/workflows/nodes/search_and_fetch_jobs.py` contains the collector and its
LangGraph wrapper, `search_and_fetch_jobs_node`.

1. It opens Naukri's search page without loading saved authentication state and
   submits configured keywords plus optional experience/location filters.
2. It extracts listing-card data, visits job detail pages, and collects
   descriptions and structured listing fields.
3. It paginates to find unique job URLs up to `NAUKRI_MAX_JOB_FETCH` (default
   20), with a two-second pause between detail-page fetches in addition to the
   configured randomized browser-action delays.
4. Individual detail-page failures are retained as partial records; collected
   records are persisted together after collection.
5. CAPTCHA, access-block, and security-warning markers stop collection rather
   than attempting to bypass them.
6. The node returns `found`, `inserted`, and `updated` counts through graph
   state.

Experience, salary, relative posting time, work mode, and walk-in listings are
normalized by `app/platforms/naukri/job_data_parser.py`. Relative posting
timestamps are approximate. Existing job URLs are not inserted again; only
selected normalized fields are refreshed. See
[`04-database-schema.md`](04-database-schema.md) for details.

### Job filtering and assessment

`app/workflows/nodes/filter_and_assess_jobs.py` implements the filter workflow
and the `filter_and_assess_jobs_node` graph wrapper.

- It queries jobs with no `job_assessments` row and assesses them concurrently
  using the configured worker count.
- Each worker serializes selected job fields to JSON and calls `filter_job()`.
  Direct `apply` and `skip` decisions are stored in individual transactions
  with `decision_source="llm"`. Worker failures are counted and do not stop
  other workers.
- `review` results are queued for sequential terminal review. The user chooses
  `apply` or `skip`; that choice is stored with
  `decision_source="user"`.
- The workflow reports found, assessed, reviewed, and failed counts through the
  terminal and graph state.
- `app/ai/job_filter.py` reads criteria from `JOB_FILTER_CRITERIA_PATH` (default
  `data/user_data/job_filter_criteria.md`) and uses LangChain structured output.
  The system prompt treats job data as untrusted evidence. Output validation
  handles parsed output, tool-call arguments, and raw JSON recovery; this is not
  a retry policy for failed model/API requests.
- The database stores only final `apply`/`skip` decisions; it does not retain
  review results or assessment history.

### Applying to approved jobs

`app/workflows/nodes/apply_jobs.py` implements `apply_jobs_node`.

- It reads jobs whose current `job_assessments.decision` is `apply`, then
  processes them sequentially using the authenticated Playwright state. It does
  not ask for a second per-job confirmation.
- Before acting, it waits for the job detail heading and a recognized header
  action. Already-applied jobs are skipped. **Apply on company site** is never
  clicked; an exposed external URL is reported when available. Unrecognized
  states are not treated as an instruction to apply.
- For a direct Naukri Apply flow, it handles visible text, date-of-birth,
  radio, and checkbox controls using terminal-supplied answers only. It does
  not use AI to answer application questions. Unclear controls or unavailable
  answers stop that listing rather than guessing.
- After each saved answer it waits for the next message or drawer state. The
  known “Thank you for your responses” acknowledgment is treated as the end of
  the question sequence, not another question. The workflow then allows up to
  45 seconds for each confirmation cue to appear.
- A new application is reported as **applied and confirmed** only when the
  confirmation panel, success icon, and matching `Applied to` title are
  verified. Otherwise the outcome is reported as not verified. CAPTCHA,
  access-block, and security-warning markers stop the batch.
- The node returns per-job outcomes through graph state and the terminal. No
  application outcome/history or question/answer record is saved to the
  database.

### Naukri page objects

- Page objects exist for search, listings, job details, application Q&A, and
  application confirmation. `LocatorSpec` pairs live Playwright locators with
  descriptive metadata; it does not self-repair locators.
- `JobDetailPage` scopes the job heading to `main header h1[title]` and waits
  for a visible header Apply, Apply on company site, or Applied state before
  identifying the action.
- `JobApplicationQnaPage` waits for the drawer, latest bot message text, and
  response controls. It distinguishes the known terminal acknowledgment from
  answerable questions.
- `JobApplicationConfirmationPage` waits for the confirmation panel, success
  icon, and dynamic applied-job message before validating the outcome.
- Naukri's page structure and selectors may change; the live locators were
  checked against observed pages but are not guaranteed to remain valid.

### Resume parsing and logs

- `app/ai/resume_text_extractor.py` extracts selectable text from the configured
  PDF with pypdf. It does not perform OCR.
- `app/ai/resume_parser.py` can send extracted text to the configured LLM and
  write structured resume data as YAML to the configured
  `parsed_resuma.yaml` path. Resume parsing is not currently called by the
  menu-driven workflow, and parsed resume data is not used by filtering or
  applying.
- Application logs are written under `logs/`; warnings and errors are also
  emitted to the terminal.

## Not yet implemented

- Application-attempt, response, and outcome tables or any durable application
  history. Current Apply results exist only in the graph's returned state and
  terminal output.
- A reusable question bank, answer reuse, or persistence of user-provided
  answers.
- Workflow checkpointing, interruption recovery, and resumable application
  progress.
- Profile-based matching, deterministic ranking/scoring, and use of parsed
  resume data in filtering or ranking.
- An explicit workflow for selecting a subset of `apply` jobs at Apply time;
  the current node processes every job currently marked `apply`.
- Automated tests for the end-to-end browser workflows, a retry policy for
  LLM/API failures, and database migrations for existing schemas.
- Application workflows for external company career sites; those actions are
  deliberately skipped by the current Naukri Apply workflow.

## Code map

| Area | Current responsibility |
|---|---|
| `app/__main__.py` | Initialize database and invoke the menu graph. |
| `app/workflows/graph.py` | Menu graph routing for Login, Search, Filter, Apply, and Finish. |
| `app/workflows/state.py` | Single-field graph state (`info: Any`). |
| `app/workflows/nodes/user_action_choice.py` | Interactive menu. |
| `app/workflows/nodes/login_to_naukri.py` | Manual sign-in and Playwright state save. |
| `app/workflows/nodes/search_and_fetch_jobs.py` | Naukri collection, pagination, persistence, and Search graph wrapper. |
| `app/workflows/nodes/filter_and_assess_jobs.py` | Concurrent filtering, terminal review, decision persistence, and Filter wrapper. |
| `app/workflows/nodes/apply_jobs.py` | Sequential processing of approved jobs and transient outcome reporting. |
| `app/platforms/naukri/pages/` | Search/listing/detail, application Q&A, and confirmation page objects. |
| `app/platforms/naukri/job_data_parser.py` | Experience, salary, posting-time, work-mode, and walk-in parsing. |
| `app/browser/manager.py` and `app/browser/action_delay.py` | Browser lifecycle, optional saved auth state, tracing, and action delays. |
| `app/database/models/` | Job and latest-assessment schemas. |
| `app/database/session.py` and `app/database/repositories/` | SQLAlchemy engine/session, schema creation, and job queries/insertion. |

The broader product plan remains in
[`01-project-overview.md`](01-project-overview.md) and
[`02-architecture.md`](02-architecture.md). The proposed filtering/ranking
design in [`06-filtering-and-ranking.md`](06-filtering-and-ranking.md) is not a
description of the implemented ranking behavior.
