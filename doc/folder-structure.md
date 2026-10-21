# Project Folder Structure

This guide describes the folders and files that currently exist in the repository and the responsibility of each area. It does not list speculative implementation filenames. Most of the application is still scaffolding; the detailed modules will be added as they are selected and implemented.

## Current repository layout

```text
job_search_automation/                 # Repository root
├── .gitignore
├── AGENTS.md
├── README.md
├── requirements.txt
├── opencode.json
│
├── app/                             # Python application package
│   ├── __init__.py
│   ├── ai/                          # LLM-related features
│   │   ├── __init__.py
│   │   └── prompts/                 # Prompt templates
│   │       └── __init__.py
│   ├── browser/                     # Shared Playwright setup
│   │   └── __init__.py
│   ├── cli/                         # Terminal interaction
│   │   └── __init__.py
│   ├── config/                      # Application settings
│   │   └── __init__.py
│   ├── database/                    # SQLAlchemy persistence
│   │   ├── __init__.py
│   │   ├── models/                  # Database model package
│   │   │   └── __init__.py
│   │   └── repositories/            # Database operations
│   │       └── __init__.py
│   ├── platforms/                   # Job-site integrations
│   │   ├── __init__.py
│   │   └── naukri/                  # Naukri integration
│   │       ├── __init__.py
│   │       └── pages/               # Naukri page objects and locators
│   │           └── __init__.py
│   ├── schemas/                     # Shared Pydantic schemas
│   │   └── __init__.py
│   └── workflows/                  # LangGraph workflow orchestration
│       ├── __init__.py
│       └── nodes/                   # Workflow task nodes
│           └── __init__.py
│
├── data/                            # Private runtime data; currently empty
├── reports/                         # Generated reports; currently empty
├── logs/                            # Runtime logs; currently empty
├── doc/                             # Project documentation
│   ├── architecture.md
│   ├── folder-structure.md
│   └── project-overview.md
│
└── poc/                             # Naukri proof of concept
    ├── naukri_export_jobs.py
    └── naukri-search-poc.md
```

The POC also creates timestamped CSV and JSON exports in `poc/` when run. Those generated exports are ignored by Git. The `data/`, `reports/`, and `logs/` folders are empty local runtime folders; empty folders are not represented in Git unless they contain a tracked file.

## Root-level files

- **`.gitignore`** excludes Python artifacts, local databases and user data, environment secrets, browser authentication state, POC exports, reports, and logs.
- **`AGENTS.md`** contains project-specific instructions for OpenCode, including the preferred commit-message style.
- **`README.md`** gives a short introduction, current setup details, and links to the project documents.
- **`requirements.txt`** lists unpinned Python dependencies used or planned by the project.
- **`opencode.json`** contains OpenCode configuration for this repository.

## Application package: `app/`

`app/` is the Python package namespace. Application imports will use the `app.` prefix. Its subfolders group related responsibilities:

- **`cli/`** — terminal menus, user input, confirmations, and result presentation.
- **`config/`** — application settings, defaults, and environment-based overrides.
- **`database/`** — SQLAlchemy setup, database models, and CRUD/query methods. `models/` holds table definitions; `repositories/` groups database operations.
- **`browser/`** — shared Playwright setup and browser lifecycle behavior.
- **`platforms/`** — site-specific integrations. `naukri/` is the first integration, and its `pages/` package is for Naukri page objects and locators. Additional platforms can be added alongside it.
- **`workflows/`** — LangGraph workflow state, task nodes, and routing between user-selected actions.
- **`ai/`** — configurable LLM provider access and AI-assisted matching and question answering. `prompts/` is reserved for prompt material.
- **`schemas/`** — Pydantic data structures shared between application components. These are separate from SQLAlchemy database models.

The `__init__.py` files currently provide brief package descriptions. They should remain lightweight and should not launch a browser, connect to the database, or perform other startup work when imported.

The package is scaffolding only at this point; it does not yet contain the application implementation or an executable entry point.

## Runtime folders

- **`data/`** is for private local inputs and persistent application data, such as the user profile, PDF resume, SQLite database, and possibly saved answers. Profile format and question-bank storage are not finalized. This folder is excluded from Git.
- **`reports/`** is reserved for generated summaries or exports if the application writes reports to disk. It is excluded from Git.
- **`logs/`** is reserved for runtime log output. Python's built-in logging package is sufficient initially. This folder is excluded from Git.

These folders are not Python packages. Read files in them through resolved filesystem paths; do not import them as Python modules. Runtime paths should be based on a known project location rather than the terminal's current working directory.

## Documentation and proof of concept

- **`doc/project-overview.md`** describes the project's purpose, Phase 1 features, and future scope.
- **`doc/architecture.md`** describes the planned technologies, components, safeguards, and execution flows.
- **`doc/folder-structure.md`** (this document) explains the repository layout.
- **`poc/naukri_export_jobs.py`** is the working Naukri.com Playwright POC. It exports the current search page's job cards and details to timestamped CSV and JSON files.
- **`poc/naukri-search-poc.md`** records the observed search URL, page locators, and POC usage notes.

Automated tests are not part of the current project structure or immediate work scope.
