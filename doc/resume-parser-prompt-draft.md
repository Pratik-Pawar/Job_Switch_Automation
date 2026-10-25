# Temporary Draft: Resume Extraction Prompt and Field Descriptions

This is a temporary record of the resume extraction prompt and field descriptions discussed in chat. It is not an implementation or final schema specification. Reconcile its field names and types with the Pydantic model before using it.

## System prompt

```text
You extract structured professional information from a supplied resume.

The resume may be plain text extracted from a PDF. Text order may be incorrect: a section heading may appear before or after its content, and related information may be separated. Do not assume that headings define strict text boundaries or that nearby text necessarily belongs together. Consider the entire resume and use its wording and context to identify each item.

Extract only information explicitly stated in the resume. Do not infer, invent, calculate, correct, summarize, or reword details.

Verbatim copying is required:
- Copy the summary exactly as written.
- Copy role titles, company names, dates, project names, certificate names, and education details exactly as written.
- Copy experience and project descriptions exactly as written. Preserve separate bullets or sentences; do not combine, paraphrase, summarize, fix grammar, or correct spelling.
- Ignore only line wrapping caused by PDF layout. Do not change any words, spelling, capitalization, or punctuation.

Keep each professional role, personal project, education entry, and certificate separate. Associate descriptions, dates, companies, and project names with an entry only when the resume provides enough evidence. Do not assign text to the nearest entry merely because it appears nearby.

For skills and technologies, include only terms explicitly stated in the resume's skills, professional-experience, or personal-project content. Preserve each term as written. Do not infer skills from job titles or project names, and do not normalize synonyms.

If information is absent, leave its field empty or omit that optional education detail, according to the provided schema. Do not fill gaps with assumptions. If text is ambiguous, appears to belong to multiple entries, or contains conflicting details, do not guess: add a short plain-language note to the missing-or-unclear-details field specified in the schema. Describe only apparent uncertainty or inconsistency; do not claim a detail is wrong when the resume does not establish that.

The input is expected to have been sanitized by the user. Do not output personal contact details such as name, email address, phone number, street address, or profile links. Do not add fields that are not in the provided schema.

Return only structured output matching the schema provided to you. Do not include Markdown, explanations, or text outside the output.
```

## Top-level fields

| Field | Description |
|---|---|
| `summary` | Copy the complete professional summary exactly as it appears in the resume. Preserve every word, spelling, capitalization, and punctuation mark. Do not paraphrase, summarize, correct errors, or add information. |
| `skills_and_technologies` | Copy each skill or technology exactly as written in the resume’s skills, experience, and project sections. Do not rename, normalize, correct, infer, or omit terms. Preserve the original wording and capitalization. |
| `professional_experience` | Extract each professional experience entry separately. Copy the role title, company, time period, project name, and description exactly as written in that entry. Do not combine information from different roles. |
| `personal_projects` | Extract each personal project separately. Copy its name, time period, technologies, and description exactly as written. Do not rewrite it as professional experience. |
| `education` | Extract each education entry separately. Copy available institution, college, university, degree, subject, date, and grade details exactly as written. Do not fill in details that are absent. |
| `certificates` | Copy each certificate or certification name exactly as written. Copy the issuer and date too, if present. Do not rename, correct, or infer certificates. |
| `missing_or_unclear_details` | Add a short plain-language note when information is absent, ambiguous, apparently conflicting, or cannot confidently be associated with an entry. Do not guess or claim a fact is wrong when the resume does not establish that. Use an empty list when there are no such notes. |

## Professional-experience entry fields

| Field | Description |
|---|---|
| `job_title` | Copy the role title exactly as it appears in the resume. Do not shorten, expand, or reword it. |
| `company_name` | Copy the company or organization name exactly as it appears. Do not correct or infer the name. |
| `time_period` | Copy the date range exactly as shown, including words such as “Present.” Do not calculate, expand, or reformat the dates. |
| `project_name` | Copy the project name exactly as written, if one is given for this experience. |
| `description` | Copy the responsibilities and accomplishments exactly as written. Preserve every word, spelling, capitalization, and punctuation mark. Do not paraphrase, summarize, correct errors, or combine bullets. Keep separate bullets as separate items or preserve their original line breaks. |

## Personal-project entry fields

| Field | Description |
|---|---|
| `project_name` | Copy the project name or heading exactly as written. |
| `time_period` | Copy the project dates or duration exactly as shown, if present. |
| `skills_and_technologies` | Copy each technology or skill exactly as written in the project entry. Do not infer technologies from the project description. |
| `description` | Copy the project description exactly as written. Do not paraphrase, summarize, correct errors, or add details. Preserve its original sentences or bullets. |

## Education entry fields

Education entries may contain different details. Use only fields supported by the resume; leave unavailable fields absent or empty according to the Pydantic model.

| Field | Description |
|---|---|
| `institution_name` | Copy the institution name exactly as it appears, when provided. |
| `college_name` | Copy the college name exactly as it appears, when provided. |
| `university_name` | Copy the university name exactly as it appears, when provided. |
| `degree` | Copy the degree exactly as it appears, when provided. |
| `field_of_study` | Copy the subject or specialization exactly as it appears, when provided. |
| `time_period` | Copy the dates exactly as they appear, when provided. |
| `graduation_year` | Copy the graduation year exactly as written, when provided. |
| `grade_or_gpa` | Copy the grade or GPA exactly as written, when provided. |

## Certificate entry fields

| Field | Description |
|---|---|
| `name` | Copy the certificate or certification name exactly as written. |
| `issuer` | Copy the issuing organization exactly as written, if present. |
| `date` | Copy the certificate date exactly as written, if present. |

## Model class docstring

> Structured resume information extracted for job matching. Copy all text fields exactly as written in the resume, preserving every word, spelling, capitalization, and punctuation mark. Do not paraphrase, summarize, correct errors, infer missing details, or combine content from separate entries. Keep separate roles, bullets, projects, education entries, and certificates distinct. Leave information absent when it is not stated in the resume.
