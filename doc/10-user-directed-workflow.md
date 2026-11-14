# User-Directed Workflow and Execution Flow

## Purpose and status

This document describes the proposed menu-driven execution flow for the
application. It reflects the agreed user experience for login, job collection,
filtering, and applying. The diagram is a target design; it is not a claim that
the complete graph or application workflow is implemented.

The user starts the program, selects one action, and returns to the menu when
that action finishes. The program exits only when the user selects Exit.

## Flow diagram

```mermaid
flowchart TD
    START([Start]) --> MENU{Prompt user for action}

    MENU -->|Log in to Naukri| LOGIN[Open sign-in browser]
    LOGIN --> SAVE_STATE[Save Playwright state outside project root]
    SAVE_STATE --> MENU

    MENU -->|Search and gather jobs| SEARCH[Open unauthenticated browser]
    SEARCH --> GATHER[Search and fetch job details]
    GATHER --> SAVE_JOBS[Save jobs to database]
    SAVE_JOBS --> MENU

    MENU -->|Filter jobs| LOAD_JOBS[Load unassessed jobs]
    LOAD_JOBS --> ASSESS[Assess jobs]
    ASSESS --> REVIEW{Any review cases?}
    REVIEW -->|Yes| ASK_REVIEW[Ask user about each review case]
    REVIEW -->|No| SAVE_DECISIONS[Save final decisions]
    ASK_REVIEW --> SAVE_DECISIONS
    SAVE_DECISIONS --> MENU

    MENU -->|Apply to jobs| LOAD_STATE[Load saved Playwright state]
    LOAD_STATE --> LOAD_APPLY[Load jobs marked apply from database]
    LOAD_APPLY --> OPEN_JOB[Open each job link]
    OPEN_JOB --> HANDLE_QUESTION{Question or input requested?}
    HANDLE_QUESTION -->|Yes| TERMINAL[Prompt user in terminal]
    TERMINAL --> SUBMIT[Enter user's answer in portal]
    SUBMIT --> HANDLE_QUESTION
    HANDLE_QUESTION -->|No| VERIFY[Check application outcome]
    VERIFY --> NEXT{More apply jobs?}
    NEXT -->|Yes| OPEN_JOB
    NEXT -->|No| MENU

    MENU -->|Exit| END([Finish])
```

## Shared execution model

1. The user starts the application from the terminal.
2. The application displays a menu with **Log in to Naukri**, **Search and
   gather jobs**, **Filter jobs**, **Apply to jobs**, and **Exit**.
3. The selected menu action determines which workflow runs. The program does
   not automatically run all four actions in sequence.
4. When the selected action completes, the workflow returns control to the
   menu. The user can choose another action or exit.
5. Long-running actions should report their outcome and any jobs that could
   not be processed before returning to the menu.

The workflows have different browser requirements. Login and application use
an authenticated browser context; search and gathering use a separate,
unauthenticated context. Filtering reads locally stored job data and does not
need a browser.

## Action 1: Log in to Naukri

1. The user selects **Log in to Naukri**.
2. The application opens a browser for the user to sign in manually. The
   browser is not used to collect jobs in this action.
3. After sign-in, the application saves the Playwright browser state to a
   configured location in the parent directory of the project root.
4. The application reports whether the state was saved and returns to the
   menu.

The saved state is intended for later application runs. It contains
authentication data and must be treated as sensitive: it should not be
committed to version control, and access to the file and its parent directory
should be restricted. If login or state saving fails, report the failure and
return to the menu without claiming that a reusable session is available.

## Action 2: Search and gather jobs

1. The user selects **Search and gather jobs**.
2. The application opens a fresh browser context without loading the saved
   sign-in state. No login is required for this workflow.
3. The collector submits the configured Naukri search terms and optional
   search filters.
4. It reads job result cards, follows result pagination as needed, visits job
   detail pages, and extracts the available job information.
5. It avoids processing duplicate URLs within the run and stores new records in
   the local database. Existing URLs are not inserted again; the collector
   refreshes only its supported normalized fields.
6. Individual detail-fetch problems are reported and may be saved as partial
   records. A CAPTCHA, security check, or access block stops the protected
   browser workflow rather than being bypassed.
7. The collector reports the number of records found, inserted, and updated,
   then returns to the menu.

This action does not log in, use the saved authenticated state, filter jobs, or
apply to jobs.

## Action 3: Filter jobs

1. The user selects **Filter jobs**.
2. The workflow queries the database for jobs that do not yet have an
   assessment.
3. It assesses jobs concurrently. Each assessment compares the job details
   with the user's filtering criteria.
4. Direct `apply` and `skip` decisions are saved with their reasons and an
   `llm` decision source.
5. The workflow collects `review` results while workers continue processing.
   It does not interrupt the worker pool to ask the user about an individual
   job.
6. After all worker assessments have finished, the workflow presents each
   review case to the user sequentially. The user chooses `apply` or `skip`;
   the final choice and reason are saved with a `user` decision source.
7. The workflow reports the totals for jobs found, assessed, reviewed, and
   failed, then returns to the menu.

The current assessment model stores only final `apply`/`skip` decisions, not a
separate `review` decision. Jobs that fail assessment are reported; they do not
receive a final decision from that failed attempt.

## Action 4: Apply to jobs

1. The user selects **Apply to jobs**.
2. The application loads the saved Playwright state from the configured
   parent-of-project location and opens an authenticated browser context.
3. It loads job records whose latest stored decision is `apply`. These
   decisions represent jobs already approved for this workflow; the
   application does not ask for another confirmation.
4. The application processes those database job URLs one at a time. Before
   acting, it verifies that the displayed listing corresponds to the intended
   job and checks whether it is already applied.
5. For a direct Naukri application, it follows the supported application
   flow. If the portal presents a question or other required input, the
   application pauses and asks the user in the terminal.
6. The user manually supplies the answer. The application enters that answer
   into the corresponding visible portal control and verifies the value before
   submitting it. No AI is used to compose application answers.
7. If the question or control is unclear, or the user cannot provide an
   answer, the workflow pauses that job rather than guessing.
8. The workflow continues through subsequent questions until the application
   finishes or cannot safely continue. It verifies success from the portal's
   confirmation state; clicking Apply or saving an answer alone is not
   sufficient proof of completion.
9. It records and reports the outcome for each job, then returns to the menu
   after processing the available jobs.

The application action uses the authenticated state, unlike search and
gathering. If the state is missing, invalid, or expired, the workflow must not
pretend to be logged in or continue as though the application succeeded. It
should report the issue and return the user to the menu so they can log in
again. External company-site application buttons are not part of this Naukri
application flow; they must not be clicked or submitted.

## State and persistence

The workflows share persistent records but not necessarily one continuous
browser session:

- **Authentication state:** Saved after manual login outside the project root
  and loaded only by the apply workflow.
- **Job records:** Stored in the local SQLite database by the collection
  workflow and used as input to filtering and applying.
- **Assessment records:** Store the latest final decision and reason for each
  assessed job. Applying selects jobs with an `apply` decision.
- **Application outcomes:** The workflow should report per-job outcomes.
  Durable application-attempt and response-history storage requires an
  application schema and persistence workflow; these are not currently part
  of the implemented database model.
- **In-progress graph state:** The menu loop and durable checkpoints across
  process restarts are not currently implemented. Until checkpointing is
  designed, an interrupted action may need to be started again, with existing
  job records and assessments used to avoid repeating completed work where
  possible.

## Current implementation gaps

The design above is not yet the runtime flow:

- `app/__main__.py` currently invokes the filtering workflow directly; it does
  not display this menu or loop after an action.
- The Naukri collector exists separately, but is not currently invoked by the
  entry point.
- The browser manager currently creates a fresh context. Login-state saving
  and loading from the parent directory have not been implemented.
- The application Q&A and confirmation page objects provide locator/read
  helpers, but there is no end-to-end apply orchestration that opens assessed
  jobs, prompts for answers, submits them, and records application outcomes.
- `job_assessments` stores filtering decisions. Application attempts,
  submitted answers, and durable application outcomes do not yet have
  implemented tables.
- Startup currently does not call `initialize_database()`. The assessment
  workflow therefore expects the database and required tables to already
  exist.
