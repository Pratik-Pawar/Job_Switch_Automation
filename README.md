# Job Search Automation

Job Search Automation is a planned personal AI agent for finding and applying to relevant jobs. The first release is intended to support Naukri.com through a terminal-based Python application, browser automation, local job storage, and cloud-hosted language models.

The main application is still in the planning stage. A small Naukri.com browser-automation POC is available in `poc/`; it exports the visible search results and job details to a timestamped CSV. It is not yet the full AI job-search application.

## Project status and scope

The initial product is planned to let a user start a job-search session manually, sign in to Naukri.com in an opened browser, collect and deduplicate jobs, and use AI to assess and rank them against a user profile and PDF resume. The user will review the results and confirm which jobs to apply to. If an application question cannot be answered from available information, the agent will ask the user in the terminal.

The app is intended for personal use and will not run on a schedule or in the background. Project data, including a SQLite database and resume, is planned to remain in the project folder. Additional job platforms and company career portals are future scope.

Automating a job platform may result in warnings or account restrictions. The project is intended to use conservative pacing and user confirmation, and must not bypass platform protections. A CAPTCHA, block, or anti-automation warning should stop the affected workflow.

## Repository structure

The Python application package is `app/`; project documentation is in `doc/`, and the Naukri.com proof of concept is in `poc/`. Local inputs and generated runtime files belong in `data/`, `reports/`, and `logs/` and should not be committed. See [`doc/folder-structure.md`](doc/folder-structure.md) for the detailed layout, folder responsibilities, and current versus planned files.

## Planned technology

The following technologies are included in the current dependency list or planned for the application:

- **Python** for the application.
- **Playwright** for browser automation; used by the current POC.
- **SQLite** for local persistence. SQLite is part of Python's standard library; no separate database server is planned.
- **LangChain** to connect the application to cloud-hosted LLMs.
- **Cloud LLM providers**, initially targeting free service tiers. The provider and model should be selectable through configuration; exact providers and SDKs are undecided.
- **PDF resume** as a user-provided file stored separately in the project folder.

Dependencies are unpinned in `requirements.txt`. The Python version, provider adapters, configuration format, and profile-template format remain to be selected during implementation.

## Setup and running

The main application is not available yet. The Naukri.com POC can be run with Python and Playwright:

```bash
python -m pip install playwright
python -m playwright install chromium
python poc/naukri_export_jobs.py
```

The script opens a visible browser and pauses so the user can sign in if needed. It visits the configured search URL, reads the result cards, opens each job detail page, and writes timestamped CSV and JSON files beside the script using the same timestamp. It does not submit applications. If Naukri.com shows a CAPTCHA or access warning, the script stops rather than attempting to bypass it. See [`poc/naukri-search-poc.md`](poc/naukri-search-poc.md) for observed selectors and details.

### Initialize the local database

From the repository root, install the Python dependencies and initialize the SQLite database:

```bash
python -m pip install -r requirements.txt
python -c "from app.database.session import initialize_database; initialize_database()"
```

This creates `data/database.db` and the tables defined by the SQLAlchemy models. The database is local and is excluded from Git.

To understand the current plan, start with:

1. [`doc/project-overview.md`](doc/project-overview.md) for the project purpose and feature scope.
2. [`doc/architecture.md`](doc/architecture.md) for the planned technologies, components, and workflows.
3. [`doc/folder-structure.md`](doc/folder-structure.md) for the detailed repository layout.

Full application setup and run instructions will be added as the main application is implemented.

## Contributions and changes

As implementation progresses, update this README and the documents in `doc/` so that project structure, setup instructions, dependencies, and supported workflows remain accurate.
