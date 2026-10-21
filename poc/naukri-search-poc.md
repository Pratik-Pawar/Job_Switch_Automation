# Naukri Search POC Notes

## Search page

- Search URL: `https://www.naukri.com/ai-engineer-ai-developer-genai-agentic-ai-jobs?k=ai%20engineer%2C%20ai%20developer%2C%20genai%2C%20agentic%20ai&experience=4`
- Query: `AI Engineer, AI Developer, GenAI, Agentic AI`
- Experience: 4 years
- Results page currently reports 1–20 of 5,059 jobs.

## Observed listing locators

The following selectors were observed in the rendered search-results DOM. Naukri may change its markup, so the POC should verify selectors and handle missing fields rather than assume they are permanent.

| Data | Observed CSS locator |
|---|---|
| Result card | `.srp-jobtuple-wrapper` |
| Job title/link | `a.title` |
| Company link/name | `a.comp-name` |
| Company rating | `a.rating` |
| Company reviews | `a.review` |
| Experience | `.exp-wrap` |
| Location | `.loc-wrap` |
| Salary, when listed | `.sal-wrap` |
| Description shown on result card | `.job-desc` |
| Skill tags | `li.tag-li` |
| Posted time | `.job-post-day` |

The observed parent hierarchy for a job title was `a.title` → `h2` → `.row1` → `.cust-job-tuple` → `.srp-jobtuple-wrapper`. The result card locator matched 20 cards on this page.

## Retrieval approach

Use Playwright to navigate to the search URL, capture a page snapshot, and query each `.srp-jobtuple-wrapper` card for the fields above. Extract the title and job URL from `a.title`; read visible text from the other field locators; collect skill labels from `li.tag-li`. Result-card descriptions are abbreviated snippets, not necessarily the full job description. Full descriptions and additional details require opening each job's detail page and inspecting that page separately.

Snapshot element refs such as `e44` or `f1e418` are generated for a particular snapshot and should not be treated as stable script locators. Prefer the observed CSS selectors or accessible roles/names, and verify them against the live page.

## Job detail page locators

The first result was opened as a read-only inspection. The detail page exposed the full description and additional job metadata with these observed selectors:

| Data | Observed CSS locator |
|---|---|
| Job title | `h1` |
| Company link/name | `main a[href*="jobs-careers"]` (select the first non-empty link) |
| Full description | `[class*="dang-inner-html"]` |
| Other details (role, industry, department, employment type, role category) | `[class*="other-details"] [class*="details"]` within the description element's parent |
| Education | `[class*="education"] [class*="details"]` within the description element's parent |
| Individual key-skill chips | `[class*="key-skill"] a[class*="chip"] span` |
| Location | `[class*="jhc__location"]` |
| Header summary | Text in `main` before the “Job description” heading |

On the inspected detail page, the description element's parent contained the full description plus sibling sections for other details and education. Individual key skills were separate chip elements elsewhere in the job-details section. The exporter stores these as separate fields instead of one concatenated job-details string. Header summary text includes experience, salary, location, posted time, openings, and applicant count where displayed. These class-name fragments are more resilient than complete hashed class names, but still need runtime checks because the site can change its markup.

## POC exporter

`naukri_export_jobs.py` uses the locators above to read each result card, visit its job detail URL, and export the listing fields and full description to a CSV file. The browser is visible so the user can sign in manually if needed. The script does not apply to jobs and stops if it detects an access or anti-automation warning.

Install Playwright and its Chromium browser if they are not already installed:

```bash
python -m pip install playwright
python -m playwright install chromium
```

Run the POC from the repository root:

```bash
python poc/naukri_export_jobs.py
```

CSV and JSON files are written beside the script with matching names, such as `naukri_jobs_2026-10-20_14-30-00.csv` and `naukri_jobs_2026-10-20_14-30-00.json`. Generated exports are excluded from Git.
