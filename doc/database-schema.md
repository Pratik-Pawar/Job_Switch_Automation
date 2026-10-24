# Database Schema — Initial Design

This document describes the proposed local SQLite database for Job Search Automation. It defines the `jobs` table in detail and summarizes the other records the application is expected to need. This is a design document; the schema has not yet been implemented.

## Design principles

- Use SQLite in the project’s local data area, accessed through SQLAlchemy.
- Keep collected job facts separate from AI assessments and application activity.
- Give each job listing one record. For the initial Naukri.com integration, `job_url` is unique and is the duplicate-detection key.
- Store lists and grouped values as JSON-compatible columns. This allows fields such as locations and skills to remain separate values instead of concatenated text.
- Keep the editable question bank in a human-readable file, not in a database table.

## Entity relationships

```mermaid
erDiagram
    JOBS ||--o{ JOB_ASSESSMENTS : receives
    ASSESSMENT_RUNS ||--o{ JOB_ASSESSMENTS : contains
    JOBS ||--o{ APPLICATIONS : has
    APPLICATIONS ||--o{ APPLICATION_RESPONSES : records
```

The question bank is a separate user-editable file. LangGraph checkpoint data is managed by its checkpoint mechanism; an additional workflow table is only needed if the app requires separate user-facing run history.

## `jobs` table

One row represents one job listing collected from a platform. The table stores source information and the latest successfully collected details. AI scores and application status do **not** belong in this table because they can change independently of the listing.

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
| `fetch_status` | String / TEXT | Yes | Status of the latest detail fetch, such as complete or partial. Exact values will be set during implementation. |
| `fetch_error` | Text | No | Error information if the latest detail fetch failed or was incomplete. |
| `first_seen_at` | DateTime | Yes | When this listing was first collected. |
| `last_seen_at` | DateTime | Yes | When this listing was most recently seen. |
| `created_at` | DateTime | Yes | When this database row was created. |
| `updated_at` | DateTime | Yes | When this database row was last updated. |

### Duplicate handling and refresh behavior

`job_url` should have a database-level unique constraint. Before storing a listing, the application can check for that URL; the unique constraint also protects against duplicates if an application-level check misses one.

If a previously stored URL is found again, update its latest collected details and `last_seen_at` rather than inserting another job. Preserve its `id` and `first_seen_at`, so related assessments and application records remain associated with the same job.

Salary amounts are normalized to base currency units (for example, `8-18 Lacs PA` becomes `800000-1800000` INR) and paired with `salary_period`; keep `salary_text` even when a value cannot be parsed. Relative posting labels produce an approximate `posted_at`, with `posted_text` retained as the source value. Experience ranges similarly keep both parsed values and the original text because listing metadata and description text can disagree.

## Other tables — purpose only

### `assessment_runs`

Represents one job-ranking/filtering run. Stores run-level context such as when it ran, which profile version or fingerprint it used, and the scoring/model configuration. This allows later assessments to be compared without overwriting earlier results.

### `job_assessments`

Stores one job’s result within an assessment run. Expected data includes location, salary, experience, skill, and overall profile-match scores; rank; recommendation; and a short explanation. Match results are separate from `jobs` because they depend on the user’s profile and can change between runs.

### `applications`

Tracks an application attempt and its status for a job, including user confirmation and relevant timestamps. Application status belongs here rather than in a permanent `is_applied` column on `jobs`.

### `application_responses`

Stores the application questions and answers used for a specific application. It should distinguish the proposed answer from the final answer submitted, record where the answer came from, and keep a concise rationale/evidence reference and model metadata when the LLM provided it. This is the audit/debug history, not the reusable question bank.

## Question bank file

The question bank remains a separate human-readable file that the user can edit directly. The application can read it to find reusable answers and write a new entry when the user chooses to save an answer. Its file format and exact structure are still to be decided.

## Still to decide during implementation

- Exact SQLAlchemy model definitions, nullability, and JSON field shapes.
- The normalized salary unit and parsing rules.
- The set of accepted `fetch_status` values.
- How profile versions or fingerprints are identified for assessment runs.
- Whether explicit database migrations are needed as the schema evolves.
