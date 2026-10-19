# Job Search Automation — Architecture and Execution Flows

## 1. Architecture summary

The application is a manually operated Python command-line program. It coordinates browser automation, local persistence, AI-assisted analysis, and user decisions. The first platform integration is Naukri.com.

```mermaid
flowchart TB
    User[User]
    CLI[Python CLI and workflow coordinator]
    Browser[Playwright browser integration]
    Naukri[Naukri.com]
    Store[(SQLite database<br/>in project folder)]
    Inputs[Profile template and PDF resume]
    QuestionBank[Question bank]
    LangChain[LangChain AI service layer]
    Model[Configured cloud LLM provider]

    User <-->|Choices, confirmations,<br/>and missing answers| CLI
    CLI <--> Browser
    Browser <--> Naukri
    CLI <--> Store
    CLI --> Inputs
    CLI <--> QuestionBank
    CLI <--> LangChain
    LangChain <--> Model
```

The LLM service is not intended to control every operation. The Python workflow and Playwright perform the repeatable application steps; the LLM supports job matching, ranking, and answering application questions from supplied user information.

## 2. Technology and dependencies

| Area | Planned technology or behavior |
|---|---|
| Language | Python |
| Command-line interface | Terminal-based; exact CLI library or menu implementation is undecided |
| Browser automation | Playwright |
| Job and workflow storage | SQLite database stored in the project folder |
| LLM orchestration | LangChain |
| Models | Cloud-hosted models, initially targeting free tiers (for example, Google Gemini or cloud-hosted Llama models); exact services and models are undecided |
| User authentication | User signs in to Naukri.com manually in the opened browser |
| Resume | PDF file stored separately in the project folder |
| User profile | A filled-in profile template; whether it is Markdown or YAML is undecided |
| Question bank | Reusable answers supplied or confirmed by the user; exact storage representation is undecided |

Model/provider selection should be configurable, so changing the selected cloud provider or model does not require redesigning the application. The project should not depend on a local LLM runtime.

Specific Python package versions, LLM-provider adapters, secrets/configuration format, database schema, and profile fields have not yet been selected. They should be decided during implementation rather than assumed by this document.

## 3. Main components

### 3.1 Terminal interface

Starts the app, presents available actions, collects user choices, shows the job report, requests confirmation before applications, and asks for missing application answers. It also offers recovery choices after a prior interrupted run.

### 3.2 Workflow coordinator

Runs the selected workflow and tracks its progress. It coordinates browser actions, data storage, AI analysis, and user interaction. The app is started manually and has no scheduled/background execution.

### 3.3 Naukri.com browser integration

Uses Playwright to open the browser and interact with Naukri.com. The user performs sign-in manually. The integration collects jobs and carries out application steps, including entering answers when the user has authorized applying to the selected jobs.

### 3.4 Local data store

SQLite, located in the project folder, stores collected job records and application/workflow state needed for duplicate avoidance, reporting, and recovery. The exact schema and retention rules are implementation decisions.

### 3.5 Profile and resume inputs

The profile template contains information relevant to job search and matching. The resume is a separate PDF in the project folder. The matching and application-answering flows use these user-provided sources; information not present in them should not be fabricated.

### 3.6 AI service layer

LangChain connects the application to a selected cloud LLM. The selected provider/model is configurable. AI-assisted responsibilities include comparing jobs with the profile, producing match assessments and rankings, and drafting answers based on user information and saved question-bank entries.

### 3.7 Question bank

The question bank provides reusable answers to application questions. When the agent cannot answer based on available information, it asks the user in the terminal and offers to save the response for future use. The exact storage format is undecided.

### 3.8 Platform safeguards

Automated activity may be restricted by Naukri.com and could result in warnings or account restrictions. The browser workflow should use conservative pacing, avoid rapid or bulk applications, and require the user's confirmation before applying. These measures reduce accidental or excessive activity but cannot guarantee that the platform will not flag the account. The app must not attempt to disguise automation or bypass CAPTCHAs, bot checks, or other platform protections. If an anti-automation warning or block appears, stop the affected workflow and ask the user how to proceed.

## 4. Execution flows

The diagram below shows the main user-directed flow. Search, ranking, and applying can also be selected as separate operations from the terminal.

```mermaid
flowchart TD
    Start([User starts app]) --> Recovery{Saved work to resume?}
    Recovery -->|Yes| ResumeChoice{Resume or start new?}
    Recovery -->|No| Action
    ResumeChoice -->|Resume| Restore[Restore saved workflow state]
    ResumeChoice -->|Start new| Action[Choose terminal action]
    Restore --> Action

    Action -->|Search for jobs| OpenBrowser[Open Playwright browser]
    OpenBrowser --> SignIn[User signs in to Naukri.com]
    SignIn --> Collect[Collect search and recommended jobs]
    Collect --> Deduplicate[Check SQLite for duplicates and applied jobs]
    Deduplicate --> SaveJobs[Save new jobs to SQLite]
    SaveJobs --> Rank

    Action -->|Rank existing jobs| Rank[Load jobs, profile, and PDF resume]
    Rank --> Assess[LangChain and configured cloud model assess and rank jobs]
    Assess --> Report[Show ranked job summary in terminal]
    Report --> ApplyChoice{Choose all or selected jobs?}
    ApplyChoice -->|Do not apply| End([Finish])
    ApplyChoice -->|Choose jobs| Confirm{User confirms applications?}
    Confirm -->|No| End
    Confirm -->|Yes| Apply[Apply to confirmed jobs with Playwright]
    Apply --> Answer[Use profile, resume information, and question bank]
    Answer --> Known{Can answer the question?}
    Known -->|Yes| SubmitAnswer[Enter answer]
    Known -->|No| AskUser[Ask user in terminal]
    AskUser --> SaveAnswer{Save answer to question bank?}
    SaveAnswer -->|Yes| StoreAnswer[Save answer]
    SaveAnswer -->|No| SubmitAnswer
    StoreAnswer --> SubmitAnswer
    SubmitAnswer --> More{More application steps?}
    More -->|Yes| Answer
    More -->|No| Record[Record progress and outcome in SQLite]
    Record --> End

    Action -->|Apply to ranked jobs| Report

    OpenBrowser -.->|CAPTCHA, warning, or block| StopAutomation[Stop affected workflow and ask user]
    StopAutomation --> End
```

### 4.1 Start and choose an action

1. The user starts the application in a terminal.
2. The app checks for saved work that can be resumed.
3. If interrupted work exists, the app offers **resume** or **start a new session**.
4. The user chooses an operation, such as searching for new jobs, ranking jobs already in the database, or applying to ranked jobs.

### 4.2 Search and collect jobs

1. The app opens a Playwright-controlled browser.
2. The user signs in to Naukri.com manually.
3. The app collects relevant jobs from search results and recommendations, aiming for approximately 15–25 jobs in a batch.
4. Before adding a job, the app checks stored records to avoid duplicates, including jobs already applied to.
5. New job records are saved to the local SQLite database.

### 4.3 Rank and filter jobs

1. The user selects the ranking operation (or the app continues to ranking as part of a search workflow).
2. The app loads eligible job records and the user's profile and resume information.
3. The AI assesses job details, including experience, location, and job description, against the user's information.
4. The app records or presents match results, a ranking, and whether each job appears suitable to apply for.
5. The app presents a terminal summary listing the jobs and their results.

The specific scoring scale, threshold, and rules for inclusion in the report are not yet defined.

### 4.4 Select and apply

1. The user chooses to apply to all listed jobs or selects specific jobs from the report.
2. The app asks for confirmation before proceeding with applications.
3. For each confirmed job, Playwright performs the Naukri.com application steps.
4. For each application question, the agent checks available user information and saved question-bank answers.
5. If it cannot provide an answer, it pauses and asks the user in the terminal. The user may also choose to save the answer for future use.
6. The app records application progress and outcome in local storage.

### 4.5 Resume after interruption

1. Workflow progress is persisted as work proceeds.
2. If the process or application restarts, the user is offered the option to resume the saved work or start a new session.
3. On resume, the app continues from the saved state where possible and avoids treating already applied jobs as new opportunities.

The exact checkpoint granularity and behavior when a browser or provider state cannot be restored remain implementation decisions.

## 5. Data and operational boundaries

- The project is intended for personal use, not a multi-user service.
- Project files, SQLite data, and the PDF resume are kept in the project folder.
- The app is interactive and user-started; scheduled and background execution are out of scope.
- The user signs in manually; this design does not describe storing Naukri.com credentials.
- The user chooses which jobs to apply to and confirms before the application workflow proceeds.
- Missing answers are requested from the user instead of being guessed.
- Conservative pacing and user confirmation are used to avoid excessive activity; automation does not bypass platform protections, and a CAPTCHA, warning, or block stops the affected workflow.
- Initial external AI usage should target free service tiers. Future paid use is possible but is not part of the initial cost goal.

## 6. Scope boundaries and open implementation decisions

### Phase 1

- Naukri.com job collection, duplicate avoidance, profile-based ranking/filtering, user-directed applications, terminal question handling, and recovery after interruption.

### Later scope

- Other job boards, such as Indeed.
- Company career portals with varying websites and application forms.

### To decide during implementation

- Exact terminal command/menu design and workflow boundaries.
- Profile-template format and fields.
- Database schema and status lifecycle.
- Matching score/threshold and detailed filtering rules.
- Question-bank and workflow-state representation.
- Exact cloud providers, models, LangChain integrations, and configuration/secrets handling.
- Retry, timeout, and checkpoint details for browser and AI-service failures.
- Supported Naukri.com application paths and how site changes will be handled.
