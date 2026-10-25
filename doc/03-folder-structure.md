# Project Folder Structure

This document describes the current repository layout. It distinguishes implemented application code from scaffolding and runtime data.

```text
job_search_automation/
├── .gitignore
├── AGENTS.md
├── README.md
├── requirements.txt
├── opencode.json
├── app/
│   ├── __main__.py                         # application entry point
│   ├── ai/                                 # reserved; AI workflows not implemented
│   │   └── prompts/
│   ├── browser/
│   │   └── manager.py                      # Playwright lifecycle and tracing
│   ├── cli/
│   │   └── inputs.py                       # reusable terminal input helpers
│   ├── config/
│   │   └── settings.py                     # Pydantic settings
│   ├── database/
│   │   ├── models/
│   │   │   ├── base.py
│   │   │   └── job.py                      # SQLAlchemy jobs table
│   │   ├── repositories/
│   │   │   └── job_repository.py
│   │   └── session.py                      # engine, sessions, table creation
│   ├── platforms/
│   │   └── naukri/
│   │       ├── job_data_parser.py           # normalized field parsing
│   │       └── pages/
│   │           ├── job_detail_page.py
│   │           ├── job_listing_page.py
│   │           ├── locator_spec.py
│   │           └── search_page.py
│   ├── schemas/                             # reserved; no shared schemas yet
│   └── workflows/
│       └── nodes/
│           └── search_and_fetch_jobs.py     # current standalone collector
├── data/                                   # local SQLite database/runtime data
├── doc/
│   ├── 01-project-overview.md               # planned product scope
│   ├── 02-architecture.md                   # planned target architecture
│   ├── 03-folder-structure.md               # current repository layout
│   ├── 04-database-schema.md
│   ├── 05-locator-metadata.md
│   ├── 06-filtering-and-ranking.md           # proposed ranking system
│   └── 07-current-implementation.md          # implemented behavior and remaining work
├── logs/                                   # runtime logs and Playwright traces
└── reports/                                # reserved for generated reports
```

Package `__init__.py` files are omitted above for readability.

## Implemented application areas

- **`app/__main__.py`** initializes the database before importing and executing the collector.
- **`app/config/`** loads validated settings from environment configuration.
- **`app/browser/`** launches Chromium by default (or Firefox when configured), creates a fresh browser context, applies timeouts, and saves a trace under `logs/trace/`.
- **`app/platforms/naukri/pages/`** contains page objects for the search form, result cards/pagination, and job detail pages. `LocatorSpec` metadata describes locator intent; it is not runtime self-repair.
- **`app/platforms/naukri/job_data_parser.py`** parses experience, salary, relative posting time, work mode, and walk-in indicators.
- **`app/workflows/nodes/search_and_fetch_jobs.py`** contains the current single workflow: search, paginate, fetch details, and persist jobs.
- **`app/database/`** defines the SQLite engine/session, `jobs` model, and insertion repository.
- **`app/cli/inputs.py`** provides reusable validated terminal input functions but is not currently used by the collector entry point.

## Planned or currently unused areas

`app/ai/`, `app/ai/prompts/`, and `app/schemas/` are reserved scaffolding. The current application does not use an AI service, shared Pydantic domain schemas, a menu-driven CLI, report generation, or a workflow graph. The `reports/` folder is also reserved. The project plan documents these broader intended features separately.

## Runtime data and exclusions

`data/database.db` is created at application startup when absent. Database files, browser traces, logs, and other local runtime data are excluded from version control. Empty runtime directories may not appear in a fresh checkout until the application creates them.
