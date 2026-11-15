# Naukri Job Application Workflow

## Purpose and scope

This document specifies the user-directed algorithm for processing a supplied
list of Naukri job-opening URLs. It covers distinguishing Naukri applications
from external company-site applications, handling application questions, and
verifying and reporting outcomes.

The algorithm below is the intended per-listing safety and verification
specification. An end-to-end Apply workflow is now implemented, but its input
set differs: it processes every database job whose latest assessment is
`apply`, rather than a user-supplied URL list. See
[`07-current-implementation.md`](07-current-implementation.md) for exact
runtime behavior and limitations.

## User control and safety rules

- In the current implementation, process only database jobs explicitly marked
  `apply` by the latest assessment. Do not apply to recommended jobs or other
  listings discovered along the way.
- Applying to a job is a consequential external action. In the current
  workflow, selecting Apply processes all database jobs marked `apply` without
  another per-job confirmation. The user should review and approve assessment
  decisions before choosing that menu action.
- Do not click **Apply on company site**. Do not submit an external application
  as part of this Naukri workflow.
- Do not invent answers. Use only accurate information supplied or approved by
  the user. If a question cannot be answered from that information, pause and
  ask the user. Do not select **Skip this question** unless the user authorizes
  skipping it.
- Do not fabricate personal/contact details, upload a resume, or consent to an
  external site's data handling on the user's behalf.

## Per-URL algorithm

Process the URLs sequentially, one listing at a time. Keep the input URL and
observed job title paired throughout the process so an action or result cannot
be attributed to the wrong listing.

### 1. Open and identify the listing

1. Navigate to the supplied URL.
2. Read the visible job heading and page state. Confirm the heading identifies
   the intended listing; do not use the browser title or URL alone as proof of
   the job identity.
3. Check the job-header application action/status before doing anything else.
   If the header says **Applied**, record **already applied** and do not click
   Apply.

If the page is unavailable, the job identity cannot be established, or the
listing is otherwise ambiguous, do not submit an application. Record the issue
and request user direction when needed.

### 2. Choose the application path without clicking first

Inspect the action in the current job's header, not an Apply control belonging
to a recommendation or another listing:

- **Apply** — continue with the Naukri application path.
- **Apply on company site** — do not click. Inspect read-only page/DOM/link
  information for an exposed external destination URL. Record the URL if
  available; otherwise record that it could not be retrieved safely. Move to
  the next supplied listing without opening the company site.
- **Applied** — record **already applied** and continue to the next listing.
- **No recognized action or status** — do not guess. Record the state as
  ambiguous or not verified and request user direction if necessary.

An external destination is not evidence that an application was submitted.

### 3. Start the Naukri application

1. Reconfirm the current heading and that the header action is the direct
   **Apply** action for this listing.
2. Click that header Apply action once.
3. Inspect the current page state using locators. Determine whether an
   application Q&A drawer is open, a confirmation page is displayed, or another
   step (such as a resume prompt) is required.
4. Do not treat clicking Apply, navigation, or an answer being saved as proof
   of successful completion. Continue only with steps the user has authorized.

### 4. Handle application questions

For each question in the open Q&A drawer:

1. Read the latest bot question, not an earlier question or a fixed question
   string. A saved response may cause another question to be appended.
2. Inspect the controls for that current question and use the visible control
   type:

   | Control type | Handling rule |
   |---|---|
   | Text response | Fill the visible answer editor in the Q&A drawer. |
   | Date of birth | Fill the visible `DD`, `MM`, and `YYYY` inputs separately. Do not fill a hidden generic editor. |
   | Radio choices | Inspect available choices, choose only the user-supported answer through its matching label, and verify the corresponding radio is checked. |
   | Checkbox choices | Inspect the current labels and values, choose only the user-supported option(s) through visible labels, and verify the corresponding checkbox state. Options may include a skip choice; do not use it without authorization. |
   | Unknown or unclear control | Do not guess. Pause and ask the user. |

3. Before saving, verify that the intended answer/value is present and that the
   save control is enabled. For choices, verify the intended input is selected;
   for dates, verify each of the three fields.
4. Save the response using the control scoped to the Q&A drawer.
5. Inspect the page again. If the drawer remains open, read the newest bot
   message and repeat this process. Do not assume the question count is fixed.
   The implementation recognizes “Thank you for your responses” as a terminal
   acknowledgment rather than an answerable question.
6. If a required answer is unknown, pause that listing and ask the user rather
   than supplying an invented answer. Do not continue submitting answers until
   the user provides or approves one.

### 5. Verify application completion

After the Q&A flow ends, inspect the resulting page. Mark a newly submitted
application **applied and confirmed** only when all of the following are true:

1. The main application confirmation panel is present.
2. A `success-icon` is present inside that panel.
3. The panel contains `Applied to "<job title>"` with a non-empty title that
   matches the intended listing.

The page title, URL, disappearance of the Q&A drawer, a click on Apply, or a
saved answer alone is insufficient. If any confirmation cue is missing or the
title does not match, report **completion not verified**; do not claim success.

## Per-list reporting

Produce one outcome for every supplied URL. Use these result categories:

| Result | Meaning |
|---|---|
| **Applied and confirmed** | The confirmation panel, success icon, and matching `Applied to` title were all verified. |
| **Already applied** | The listing showed an Applied status before the workflow attempted a new application. |
| **External company URL only** | The header showed Apply on company site; the URL was read without clicking, or its safe retrieval was unavailable. No external application was submitted. |
| **Blocked / stopped** | A CAPTCHA, security warning, access block, or human-verification prompt prevented safe continuation. State the observed blocker and do not claim completion. |
| **Completion not verified** | An application was attempted, but the required confirmation cues were absent, conflicting, or did not match the job. |
| **Not submitted / needs user input** | Identity was ambiguous, a required answer was missing, or another unresolved step prevented submission. Explain what is needed. |

For each row, include the supplied URL, observed job title (when available),
result, external URL if applicable, and any question or answer that required
user input. Transparently disclose any test or user-provided answers submitted
to a live listing.

## Related page objects and observations

- `JobDetailPage` identifies the current header action, recognizes an
  already-applied status, and attempts read-only retrieval of an exposed
  company-site URL. It returns no URL when one is not exposed; it does not click
  to discover a destination.
- `JobApplicationQnaPage` exposes the Q&A drawer, latest bot message, text/date/
  radio/checkbox locators, visible choice labels, and drawer-scoped Save control.
  `_answer_current_question()` gathers each answer from terminal input.
- `JobApplicationConfirmationPage` reads the applied job title and checks the
  confirmation panel and success icon.
- Following the terminal acknowledgment, Apply allows up to 45 seconds for each
  confirmation cue. Outcomes and answers are returned to the terminal/graph
  state only; they are not written to the database.
- Locator observations and page-specific details are recorded in
  `doc/08-naukri-application-locators.md`. Live page structure can change; verify
  current state and locator uniqueness during implementation.
