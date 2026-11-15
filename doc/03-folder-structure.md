# Project Folder Structure

This document describes the current repository layout. It distinguishes
implemented application code from planned areas and runtime data.

```text
job_search_automation/
├── AGENTS.md
├── README.md
├── requirements.txt
├── app/
│   ├── __main__.py
│   ├── ai/                                 # filtering and resume parsing
│   ├── browser/                            # Playwright lifecycle and delays
│   ├── cli/                                # validated input and progress
│   ├── config/                             # Pydantic settings
│   ├── database/
│   │   ├── models/                         # jobs and job assessments
│   │   ├── repositories/
│   │   └── session.py
│   ├── platforms/naukri/
│   │   ├── job_data_parser.py
│   │   └── pages/                          # search, listings, detail, Q&A, confirmation
│   ├── schemas/                             # reserved
│   └── workflows/
│       ├── graph.py                         # menu-driven LangGraph workflow
│       ├── state.py
│       └── nodes/
│           ├── apply_jobs.py
│           ├── filter_and_assess_jobs.py
│           ├── login_to_naukri.py
│           ├── search_and_fetch_jobs.py
│           └── user_action_choice.py
├── data/                                   # local database and user data
├── doc/
│   ├── 01-project-overview.md               # planned product scope
│   ├── 02-architecture.md                   # planned target architecture
│   ├── 03-folder-structure.md
│   ├── 04-database-schema.md
│   ├── 05-locator-metadata.md
│   ├── 06-filtering-and-ranking.md          # proposed ranking design
│   ├── 07-current-implementation.md          # implemented behavior and gaps
│   ├── 08-naukri-application-locators.md
│   ├── 09-naukri-job-application-workflow.md
│   └── 10-user-directed-workflow.md
├── logs/                                   # runtime logs and Playwright traces
└── reports/                                # reserved
```

Package `__init__.py` files are omitted above for readability.

## Implemented application areas

- **`app/__main__.py`** initializes the database and invokes the menu-driven
  graph.
- **`app/config/`** loads validated settings from environment configuration.
- **`app/browser/`** manages browser contexts, optional saved authentication
  state, timeouts, action delays, and Playwright tracing.
- **`app/platforms/naukri/pages/`** contains page objects for search, listings,
  job details, application Q&A, and confirmation. `LocatorSpec` metadata
  describes locator intent; it is not runtime self-repair.
- **`app/platforms/naukri/job_data_parser.py`** parses experience, salary,
  relative posting time, work mode, and walk-in indicators.
- **`app/workflows/`** routes menu actions to login, search, filtering, and
  Apply nodes.
- **`app/ai/`** implements LLM-based job filtering and standalone PDF resume
  parsing. Parsed resume data is not used by the menu workflow.
- **`app/database/`** defines the SQLite engine/session, `jobs` and
  `job_assessments` models, and repositories.
- **`app/cli/`** provides validated terminal input and progress display
  helpers.

## Planned or currently unused areas

`app/schemas/` and `reports/` remain reserved. Profile-based matching,
deterministic ranking, a question bank, application-history persistence, and
durable graph checkpointing are not implemented. The project plan documents
these broader intended features separately.

## Runtime data and exclusions

The database defaults to `data/database.db` and is initialized at application
startup. The saved Naukri Playwright state is stored outside the project root
in the parent directory. Database files, browser state, traces, logs, and other
local runtime data are excluded from version control. Empty runtime directories
may not appear in a fresh checkout until the application creates them.
