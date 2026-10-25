# Job Search Automation — Project Overview

## What the project is

Job Search Automation is a personal, terminal-based AI agent that helps a user find relevant jobs and apply for them. Its first target is Naukri.com. The app uses a browser that the user signs in to manually, and combines browser automation, local storage, and cloud-based language models to assist with the job-search workflow.

The goal is to reduce repetitive work while keeping the user in control of which applications are submitted.

## Phase 1: Naukri.com

The first phase targets job discovery and applications on Naukri.com.

### Target features

1. **User-started terminal application**
   - The app runs only when the user starts it; it does not run on a schedule or in the background.
   - The terminal offers actions such as finding new jobs, ranking jobs already collected, and applying to ranked jobs.

2. **Browser sign-in and job collection**
   - The app opens a browser using Playwright.
   - The user signs in to Naukri.com manually.
   - The app collects jobs from search results and recommendations, targeting a batch of approximately 15–25 relevant jobs.

3. **Local job storage and duplicate avoidance**
   - Job information is stored in a SQLite database inside the project folder.
   - Jobs already in the database are not added again. Jobs that have already been applied to are not added as new application opportunities.

4. **Profile-based matching and ranking**
   - The user fills in a provided profile template with information used for job search and matching.
   - The user's resume is stored separately as a PDF in the project folder.
   - AI reviews stored job details—such as role, experience requirements, location, and description—against the profile and resume.
   - Jobs are ranked by their match to the user's profile and assessed for whether applying is appropriate.

5. **Summary and user choice**
   - The app presents a terminal report listing the jobs and their match results.
   - The user can choose to apply to all the jobs in the list or select specific jobs.
   - Applications proceed only after the user confirms the choice.

6. **Application questions**
   - The agent answers application questions using the user's profile, resume information where available, and a question bank of saved answers.
   - If it cannot answer a question from available information, it asks the user in the terminal.
   - The user can choose to save a newly provided answer to the question bank.

7. **Recoverable work**
   - The app should preserve progress so that after an interruption or restart, the user can choose to resume the prior work or start a new session.

## Future scope

- Support additional job platforms, including Indeed and other job boards.
- Support applying through individual company career portals, which may have different websites and application forms.
- Consider paid LLM services if needed; the initial goal is to use free service tiers and avoid project spend.

## Project principles

- Keep the project simple and suitable for personal use.
- Keep project data and files local in the project folder, including the SQLite database and PDF resume.
- Use cloud-hosted LLM services rather than running models locally.
- Keep model/provider selection configurable so a different provider or model can be selected through configuration.
- Keep the user in control of which jobs are applied to and ask the user rather than inventing an answer when application information is missing.

## Platform-use and account risk

Automating activity on a job platform may be restricted by that platform and may cause account warnings or restrictions. The automation must be used conservatively: avoid rapid or bulk actions, keep job applications user-confirmed, and use reasonable pacing to limit load and prevent accidental repeated actions. These safeguards cannot guarantee that the platform will not flag or restrict an account.

The project will not attempt to disguise automation or bypass CAPTCHAs, bot checks, or other platform protections. If the site displays an anti-automation warning or blocks an action, the workflow should stop and ask the user how to proceed.
