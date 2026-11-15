# Database Schema — Current `jobs` Table and Planned Entities

The `jobs` and `job_assessments` tables are implemented as SQLAlchemy models and stored in the local SQLite database. The application and response entities remain planned and do not currently have corresponding models or tables.

## Design principles

- Use SQLite in the project’s local data area, accessed through SQLAlchemy.
- Keep collected job facts separate from filtering assessments and application activity.
- Give each job listing one record. For the initial Naukri.com integration, `job_url` is unique and is the duplicate-detection key.
- Store lists and grouped values as JSON-compatible columns. This allows fields such as locations and skills to remain separate values instead of concatenated text.
- Keep the editable question bank in a human-readable file, not in a database table.

## Entity relationships

```mermaid
erDiagram
    JOBS ||--o| JOB_ASSESSMENTS : has_latest_assessment
    JOBS ||--o{ APPLICATIONS : has
    APPLICATIONS ||--o{ APPLICATION_RESPONSES : records
```

The diagram includes both implemented tables and planned application tables. Each job has at most one current assessment; reassessment replaces that row. The question bank file and workflow checkpointing are planned, not implemented. Apply currently reads approved jobs but does not persist application attempts or responses.

## `jobs` table

One row represents one job listing collected from a platform. The current collector inserts job details and refreshes a limited set of normalized fields when it sees an existing URL. AI scores and application status do **not** belong in this table because they can change independently of the listing.

| Column | SQLAlchemy / SQLite type | Required | Description |
|---|---|---:|---|
| `id` | Integer, primary key | Yes | Internal record identifier. |
| `source_platform` | String / TEXT | Yes | Platform where the listing was found, initially `naukri`. |
| `job_url` | String / TEXT, unique | Yes | Canonical URL for the job listing; the duplicate-detection key. |
| `title` | String / TEXT | Yes | Job title shown on the listing. |
| `company_name` | String / TEXT | No | Company name shown on the listing. |
| `company_url` | String / TEXT | No | Link to the company page, if available. |
| `company_rating` | Float / REAL | No | Rating displayed by the platform. |
| `company_review_count` | Integer | No | Number of company reviews displayed. |
| `experience_min_years` | Float / REAL | No | Parsed lower bound from `experience_text`; for an open-ended requirement such as `5+ Yrs`, this is set while the maximum remains null. |
| `experience_max_years` | Float / REAL | No | Parsed upper bound from `experience_text`; a single exact value is used for both bounds. |
| `experience_text` | String / TEXT | No | Original experience text, such as `4-8 Yrs`. Kept to preserve the source value. |
| `is_walk_in_drive` | Boolean | Yes | Whether the listing is explicitly identified as a walk-in/interview drive. Defaults to false. |
| `locations` | JSON | Yes | List of locations shown for the job; may be empty if unavailable. |
| `work_mode` | String / TEXT | No | Explicitly identified work arrangement (`office`, `hybrid`, or `remote`); left null when page text does not clearly state it. |
| `salary_min_amount` | Numeric | No | Parsed lower salary amount in currency base units; e.g. `8 Lacs` becomes `800000` INR. |
| `salary_max_amount` | Numeric | No | Parsed upper salary amount in currency base units; open-ended ranges may leave this null. |
| `salary_currency` | String / TEXT | No | Parsed currency code, such as `INR`; null when it cannot be determined. |
| `salary_period` | String / TEXT | No | Parsed period (`year`, `month`, or `hour`); null when the source text does not identify it. |
| `salary_text` | String / TEXT | No | Original salary text, such as `15-30 Lacs P.A.`. |
| `posted_text` | String / TEXT | No | Original relative posting label, such as `6 days ago`. |
| `posted_at` | DateTime | No | Approximate UTC posting timestamp derived from relative `posted_text` (for example, `2 weeks ago`); not an exact platform timestamp. |
| `description_snippet` | Text | No | Short description shown on the search-results card. |
| `description` | Text | No | Full job description from the detail page. |
| `role` | String / TEXT | No | Parsed role detail when available. |
| `industry_type` | String / TEXT | No | Parsed industry detail when available. |
| `department` | String / TEXT | No | Parsed department when available. |
| `employment_type` | String / TEXT | No | Parsed employment type when available. |
| `role_category` | String / TEXT | No | Parsed role category when available. |
| `other_details` | JSON | Yes | Additional structured details not represented by dedicated columns; may be empty. |
| `education` | JSON | Yes | Education requirements as separate values; may be empty. |
| `key_skills` | JSON | Yes | Individual key skills as a list; may be empty. |
| `fetch_status` | String / TEXT | Yes | Detail-fetch status. The model default is `pending`; the collector records `complete` when a description is present and `partial` when detail retrieval is incomplete or the description is absent. |
| `fetch_error` | Text | No | Error information if the latest detail fetch failed or was incomplete. |
| `first_seen_at` | DateTime | Yes | When this listing was first collected. |
| `last_seen_at` | DateTime | Yes | When this listing was most recently seen. |
| `created_at` | DateTime | Yes | When this database row was created. |
| `updated_at` | DateTime | Yes | When this database row was last updated. |

### Duplicate handling and refresh behavior

`job_url` should have a database-level unique constraint. Before storing a listing, the application can check for that URL; the unique constraint also protects against duplicates if an application-level check misses one.

The collector uses the unique `job_url` to avoid inserting a duplicate. For a previously stored URL, it currently refreshes only `experience_text`, the experience bounds, `is_walk_in_drive`, `work_mode`, normalized salary fields, and `posted_at` when the new parsed value is non-null. For walk-in listings, it may clear invalid prior experience values. It does not currently refresh the other stored listing/detail fields or update `last_seen_at`. A changed normalized field can cause SQLAlchemy to update `updated_at`; an unchanged row is left as-is. New records receive the model/database timestamp defaults.

Salary amounts are normalized to base currency units (for example, `8-18 Lacs PA` becomes `800000-1800000` INR) and paired with `salary_period`; keep `salary_text` even when a value cannot be parsed. Relative posting labels produce an approximate `posted_at`, with `posted_text` retained as the source value. Experience ranges similarly keep both parsed values and the original text because listing metadata and description text can disagree.

## `job_assessments` table

One row stores the latest filtering decision for a job. Reassessing a job updates its existing row; assessment history and criteria snapshots are not stored.

| Column | SQLAlchemy / SQLite type | Required | Description |
|---|---|---:|---|
| `id` | Integer, primary key | Yes | Internal assessment identifier. |
| `job_id` | Integer, foreign key to `jobs.id`, unique | Yes | The assessed job; uniqueness enforces one latest assessment per job. |
| `decision` | String / VARCHAR(20) | Yes | `apply` or `skip`. |
| `decision_source` | String / VARCHAR(10) | Yes | `llm` or `user`; defaults to `llm`. |
| `reason` | Text | Yes | Explanation for the decision, including supporting evidence. |
| `assessed_at` | DateTime | Yes | When the latest assessment was made; defaults to the database current timestamp. |

## Other tables — planned purpose only

### `applications`

Tracks an application attempt and its status for a job, including user confirmation and relevant timestamps. Application status belongs here rather than in a permanent `is_applied` column on `jobs`.

### `application_responses`

Stores the application questions and answers used for a specific application. It should distinguish the proposed answer from the final answer submitted, record where the answer came from, and keep a concise rationale/evidence reference and model metadata when the LLM provided it. This is the audit/debug history, not the reusable question bank.

## Question bank file

The question bank remains a separate human-readable file that the user can edit directly. The application can read it to find reusable answers and write a new entry when the user chooses to save an answer. Its file format and exact structure are still to be decided.

## Current database initialization and limitations

- `app/__main__.py` calls `initialize_database()` before invoking the menu-driven workflow.
- `initialize_database()` creates the database directory and missing tables with SQLAlchemy `create_all()`. It does not drop, replace, or alter existing tables.
- There is no migration system. A fresh database receives the current model columns, but an existing table missing a newly added column is not upgraded automatically.
- The implemented `jobs` and `job_assessments` tables are defined in `app/database/models/`. The application and response entities below remain planned and are not created at startup.

## Still to decide for the planned entities

- Exact schemas and lifecycle rules for applications and responses.
- Question-bank file format and workflow-state/checkpoint representation.
