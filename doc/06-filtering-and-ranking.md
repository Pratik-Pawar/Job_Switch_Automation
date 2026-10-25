# Job Filtering and Ranking Design

This document describes the proposed job filtering and ranking system. It is a design document, not a description of implemented behavior. The current application collects Naukri listings; filtering, resume parsing, and ranking still need to be implemented. The weights and file formats below are starting proposals and may change after testing.

## Goals and terminology

The system should help answer two different questions:

1. **Filter:** Should this job be considered at all, or does it violate a user exclusion?
2. **Rank:** For jobs that remain, how well does each job suit the user's preferences and demonstrated qualifications?

Filtering is a gate; ranking orders the jobs that pass. A high score is not an application decision. The user reviews the ranked list and decides whether to apply.

The ranking has two top-level dimensions:

- **Preference fit:** How well the job matches what the user wants next—for example, role, location, technology focus, salary, and work arrangement.
- **Resume fit:** How well the user's evidenced experience, skills, projects, and education match the job's substantive requirements.

These dimensions are separate so the results can show both *“this is a job I want”* and *“this is a job I am qualified for.”*

## User information and profile files

### Resume-derived profile

The resume parser should produce a draft professional profile for the user to review and correct. It should extract only information useful for job matching, such as:

- Work history: role/title, dates, seniority, and relevant responsibilities.
- Total and relevant experience, with dates and gaps treated carefully rather than assumed.
- Skills and technologies, with proficiency and evidence from work or projects.
- Projects, accomplishments, and measurable outcomes.
- Industry/domain experience.
- Education and relevant certifications.

Each skill should retain evidence or a source reference (for example, a role, project, or resume section). “Not found in the resume” means there is no evidence to score; it does not prove the person cannot do that work. The user should be able to confirm whether a skill is absent, omitted from the resume, or present at a level the parser missed.

Contact details such as name, email, phone number, photo, and street address are not needed for ranking. They should not be included in the ranking profile or sent to an AI service for this purpose.

### User-maintained preferences

Preferences should be entered separately from resume facts. A proposed lightweight format is two local YAML files:

- `data/resume_profile.yaml`: parser-generated professional facts, reviewed by the user.
- `data/job_preferences.yaml`: user-maintained search preferences; the parser must not overwrite it.

Keeping these separate prevents a resume re-parse from changing the user's preferences. The exact schema, allowed values, YAML dependency, and validation rules are not finalized.

### Preference categories

For roles, locations, technologies/skills, and any other preference that uses this model, the user can list:

- **Preferred:** a strong positive match; receives full preference credit for that section.
- **Acceptable:** a viable but less-preferred match; receives half of the preferred preference credit for that section.
- **Excluded:** a hard exclusion when the job actually matches the excluded item under the matching rules below.

An item not listed in any category is **unspecified**. It earns no preference points, but is not automatically excluded. Empty lists mean no values were supplied for that category.

Example:

```yaml
roles:
  preferred: [genai_agentic_ai]
  acceptable: [backend, full_stack]
  excluded: [qa, support]

locations:
  preferred: [Pune]
  acceptable: [Bengaluru, remote]
  excluded: [Chennai]

skills_and_technologies:
  preferred: [Python, LangGraph, RAG]
  acceptable: [FastAPI, Django, SQL]
  excluded: []
```

The role category is about the job's primary purpose. The skills/technologies category is about the work or tools the user wants to use. Do not create duplicate preference lists named both “key technology” and “skill”; keep one combined preference list. Resume-profile skills remain a separate record of what the user has demonstrated.

Other preferences, such as salary and work arrangement, may use similar categories or may need numeric rules. Their final representation remains to be designed.

## End-to-end execution flow

```mermaid
flowchart TD
    A[User supplies resume PDF] --> B[Extract resume text]
    B --> C[Parse professional facts into draft profile]
    C --> D[User reviews and corrects resume profile]
    E[User fills job-preferences YAML] --> F[Validate profile and preferences]
    D --> F
    F --> G[Load collected job records]
    G --> H[Normalize job fields and identify missing data]
    H --> I[Classify job role and substantive requirements]
    I --> J{Any explicit hard exclusion matches?}
    J -->|Yes| K[Mark excluded with reason]
    J -->|No| L[Score preference fit]
    L --> M[Score resume fit using evidence]
    M --> N[Combine weighted scores and confidence]
    N --> O[Rank eligible jobs and show explanations]
    K --> P[Show excluded jobs/reasons separately]
    O --> Q[User reviews and chooses next action]
```

Resume parsing should happen when the resume/profile is first added or intentionally refreshed, not every time jobs are ranked. The user reviews the resulting profile before it is treated as their evidence. Preferences are user-owned and changed independently.

## Filtering rules

Filtering happens before score calculation. It should be deterministic where possible and should reject a job only for a clear, explicit reason.

### Hard exclusions

- A match against an item in the user's `excluded` list rejects the job from ranking.
- A role exclusion applies to the job's **primary role**, not every role or keyword mentioned in its text.
- A technology/skill exclusion applies when that technology or skill is central or required, not when it is mentioned incidentally.
- Locations on a listing can be alternatives. If at least one offered location is preferred or acceptable, another excluded location in the same list should not automatically reject the job. Reject when there is no viable offered location.
- Any additional hard constraints (for example, a required work arrangement or a legal eligibility condition) must be explicitly configured by the user. They are not inferred from an incomplete resume.

Only explicit exclusions and other explicitly configured hard constraints cause rejection. A missing field, unlisted preference, or absent resume evidence does not by itself trigger a hard filter. If a job cannot be classified confidently enough to evaluate an exclusion, mark it for review rather than silently treating it as a match or rejecting it.

### Filter outcomes

Each job should receive a filter outcome such as:

- `eligible`: passed configured hard filters and can be ranked.
- `excluded`: failed a hard filter, with the matching preference and evidence recorded.
- `review`: key information is ambiguous or insufficient to safely decide a hard filter.

The exact status names are proposals. Jobs marked `review` should not be silently treated as eligible or excluded.

## Ranking model

### Two top-level scores

Each eligible job receives:

- `preference_fit`: a 0–100 score for alignment with user preferences.
- `resume_fit`: a 0–100 score for match to the user's demonstrated qualifications.
- `overall_score`: the weighted combination used to sort jobs.

The two component scores and their breakdowns should be shown alongside the overall score. This makes it clear whether a job ranks well because it is desirable, because the user has strong matching evidence, or both.

### Provisional weight example

The following is an example to make the model concrete, **not a finalized weight decision**:

| Top-level dimension | Provisional overall weight |
|---|---:|
| Preference fit | 45% |
| Resume fit | 55% |
| **Total** | **100%** |

Within each top-level dimension, its subcategory weights sum to 100%:

**Preference fit subcategories (provisional):**

| Subcategory | Weight within preference fit |
|---|---:|
| Role | 30% |
| Location | 25% |
| Skills and technologies the user wants | 20% |
| Salary | 15% |
| Work arrangement / employment type | 10% |
| **Total** | **100%** |

**Resume fit subcategories (provisional):**

| Subcategory | Weight within resume fit |
|---|---:|
| Evidence for relevant skills | 35% |
| Relevant experience | 30% |
| Role and seniority experience | 20% |
| Projects and accomplishments | 10% |
| Education and certifications | 5% |
| **Total** | **100%** |

Using this example:

```text
overall_score = 0.45 * preference_fit + 0.55 * resume_fit
```

Changing either set of weights should not require changing the filter rules. Weights should be stored as configuration or versioned assessment settings once implementation begins.

### Preference subcategory scoring

For categorical preferences, a starting scale is:

| Match | Preference credit for that match |
|---|---:|
| Preferred | 100% |
| Acceptable | 50% |
| Unspecified | 0% |
| Excluded | Filter out when the hard-exclusion matching rule is met |

For example, if location is worth 25% of preference fit, a preferred location receives full location credit and an acceptable location receives half. If a job provides multiple viable locations, use the user's best viable match rather than penalizing the job for other optional locations.

Salary is numeric and likely needs a gradual score based on target and minimum acceptable salary, rather than only a categorical comparison. A known salary below a user-defined hard minimum may be excluded if the user explicitly chooses that behavior. An undisclosed salary should be marked unknown and should not automatically be treated as zero or rejected.

### Resume-fit scoring

Resume fit measures evidence against the job's actual requirements, rather than how much the user wants those requirements:

- A strong, recent work example is stronger evidence than a brief mention or a basic exposure.
- Relevant years of experience should be compared with the job's range, while avoiding false precision from incomplete dates or inconsistent listing text.
- Projects and accomplishments can provide evidence when a skill is not present in employment history.
- Education/certifications contribute only when relevant to the job or explicitly required.
- A skill not found in the resume receives no evidence points; it is not proof of inability and does not itself filter the job.

The system should score relevant job requirements, not every term that appears on the page. Repeated or incidental keyword mentions should not inflate the score.

### Example for one job skill

Preference credit and resume evidence are separate. If the skills/technologies portion were worth 25 points overall, one illustrative split is 40% preference and 60% evidence:

| Job skill preference | Resume evidence | Illustrative contribution to a 25-point section |
|---|---|---:|
| Preferred | Strong evidence | 25/25 |
| Preferred | No evidence found | 10/25 |
| Acceptable | Strong evidence | 20/25 |
| Acceptable | No evidence found | 5/25 |

These values are illustrative. For a job with multiple important skills, calculate coverage across relevant requirements rather than awarding the section's full score for one matching item. Proficiency and evidence quality can scale the evidence portion. A preferred but unproven technology can still earn preference credit, while an acceptable technology with strong resume evidence can score higher overall.

### Missing and uncertain information

Unknown values must be distinct from a genuine zero or mismatch. Examples include undisclosed salary, absent location detail, or incomplete resume evidence. The assessment should record score coverage/confidence as well as the numeric score. Whether to omit unknown subcategory weights and renormalize, or use another consistent policy, remains to be finalized; missing data should never be silently converted into a hard exclusion.

## Rule-based code and AI responsibilities

### Rule-based responsibilities

- Validate the user profile and preference configuration.
- Normalize known structured values such as salary, experience, location, and work arrangement.
- Enforce explicit exclusions and configured hard constraints.
- Apply the category credit rules and calculate weighted scores.
- Sort eligible jobs and produce stable score breakdowns.
- Preserve the distinction between unknown, no match, and excluded.

### AI-assisted responsibilities

- Classify the primary role from the job title and responsibilities (for example, distinguishing a dedicated GenAI role from a backend role that merely mentions GenAI).
- Identify substantive required and preferred skills from job text.
- Recognize reasonable skill/technology synonyms and related concepts.
- Compare job responsibilities with resume evidence and draft a concise explanation.

AI output should be structured, validated, and grounded in quoted or referenced job/resume evidence. It should not invent user experience, decide exclusions from weak evidence, or replace deterministic weight arithmetic. Low-confidence classifications should be marked for review.

## Results and user control

The ranked report should show, at minimum:

- Job title, company, and URL.
- Filter outcome; excluded jobs should show the exact exclusion reason.
- Overall score and separate preference-fit/resume-fit scores.
- Subcategory scores and matched preferred/acceptable items.
- Relevant resume evidence and important requirements with no evidence found.
- Unknown fields and an indication of confidence/coverage.
- A short, evidence-based explanation for the rank.

The report helps the user decide which jobs to pursue. It does not apply to jobs automatically. User feedback (for example, marking a result useful or irrelevant) may later inform weight tuning, but it must not silently rewrite the user's stated preferences.

## Open decisions before implementation

- Final preference and resume-fit weights, including whether users can customize them.
- Exact role taxonomy and how low-confidence role classification is handled.
- Exact YAML field names, allowed category values, and validation/error behavior.
- Skill proficiency scale and how project, employment, recency, and duration evidence combine.
- Salary scoring curve and policy for undisclosed salary.
- Handling of missing subcategory data and score coverage.
- Which additional eligibility/work-condition preferences are hard filters.
- AI provider/model, structured output schema, privacy settings, and assessment persistence/versioning.
- How user feedback will be gathered and whether/how it may tune ranking.
