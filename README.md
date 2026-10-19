# Job Search Automation

Job Search Automation is a planned personal AI agent for finding and applying to relevant jobs. The first release is intended to support Naukri.com through a terminal-based Python application, browser automation, local job storage, and cloud-hosted language models.

The project is currently in its documentation and planning stage. No application code, dependency manifest, or runnable entry point exists yet.

## Project status and scope

The initial product is planned to let a user start a job-search session manually, sign in to Naukri.com in an opened browser, collect and deduplicate jobs, and use AI to assess and rank them against a user profile and PDF resume. The user will review the results and confirm which jobs to apply to. If an application question cannot be answered from available information, the agent will ask the user in the terminal.

The app is intended for personal use and will not run on a schedule or in the background. Project data, including a SQLite database and resume, is planned to remain in the project folder. Additional job platforms and company career portals are future scope.

Automating a job platform may result in warnings or account restrictions. The project is intended to use conservative pacing and user confirmation, and must not bypass platform protections. A CAPTCHA, block, or anti-automation warning should stop the affected workflow.

## Repository structure

```text
job_search_automation/
├── doc/
│   ├── architecture.md       # Planned components, technologies, and execution flows
│   └── project-overview.md   # Project purpose, Phase 1 features, and future scope
├── README.md                 # Project introduction and repository guide
└── opencode.json              # OpenCode configuration
```

This tree reflects the files currently present. Application modules, tests, user profile, resume, database, and dependency files have not been created yet.

## Planned technology

The following technologies are planned, but are not currently installed or declared as project dependencies:

- **Python** for the application.
- **Playwright** for browser automation.
- **SQLite** for local persistence. SQLite is part of Python's standard library; no separate database server is planned.
- **LangChain** to connect the application to cloud-hosted LLMs.
- **Cloud LLM providers**, initially targeting free service tiers. The provider and model should be selectable through configuration; exact providers and SDKs are undecided.
- **PDF resume** as a user-provided file stored separately in the project folder.

The Python version, package versions, provider adapters, configuration format, and profile-template format will be selected during implementation.

## Setup and running

There is no application to install or run yet. This repository currently contains project documentation only; it does not have a `pyproject.toml`, `requirements.txt`, or application entry point. Therefore, dependency-installation and run commands are not available at this stage.

To understand the current plan, start with:

1. [`doc/project-overview.md`](doc/project-overview.md) for the project purpose and feature scope.
2. [`doc/architecture.md`](doc/architecture.md) for the planned technologies, components, and workflows.

Setup and run instructions will be added when the initial Python application and dependency definitions are created.

## Contributions and changes

As implementation progresses, update this README and the documents in `doc/` so that project structure, setup instructions, dependencies, and supported workflows remain accurate.
