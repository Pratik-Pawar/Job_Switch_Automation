# Naukri Job Application Locators

This document records observed application-related locators and the metadata used by `LocatorSpec` in `app/platforms/naukri/pages/locator_spec.py`. Page objects for job details, application Q&A, and confirmation now use these locator patterns in the Apply workflow. Snapshot reference IDs are temporary and are intentionally not recorded. Locator observations are not guaranteed stable as Naukri changes its UI.

## Job detail page: Apply action

Observed on a Naukri job detail page for an AI Engineer listing at Luxoft India LLP. Before applying, the top job-header action area showed an **Apply** button beside **Save**. Clicking it opened a resume prompt. The page later showed **Applied** in that same action area.

### Apply button (`LocatorSpec` fields)

| Field | Value |
|---|---|
| `name` | `job_detail_apply_button` |
| `description` | Apply to the job displayed on the detail page |
| `element_type` | `button` |
| `identity` | The Apply action is in the top job-header action area, beside Save. It applies to the job currently displayed, not to a recommended job or another listing. Before use, confirm the current page is the intended job detail page. |
| `locator` | `page.get_by_role("button", name="Apply", exact=True)` |

## Choose the Naukri apply path before clicking

On each job detail page, inspect the top job-header action and distinguish its button text before acting:

- If it says **Apply**, use the Naukri application flow documented below.
- If it says **Apply on company site**, do **not** click it or submit the external application. Retrieve and record the external destination URL using read-only page/DOM/link information when it is available, then continue to the next job listing. Do not open the destination just to discover it. If the URL is not exposed without clicking, record that it could not be retrieved safely and continue.

The external-source Aadvik Tech listing was an observed example: its header had an `Apply on company site` button. Clicking it during the initial exploration opened `https://aadviktech.com/jobs/backend-software-engineer-azure-migration-python/` in another tab and showed an external form requesting name, email, phone, resume upload, and consent to data handling. Future runs should avoid that click and should not submit fabricated contact details, upload a resume, or accept an external privacy consent as part of this workflow.

### Company-site apply button (`LocatorSpec` fields)

| Field | Value |
|---|---|
| `name` | `job_detail_company_site_apply` |
| `description` | Indicates that application continues on the employer's external website |
| `element_type` | button |
| `identity` | The job-header action beside Save. Its visible text is `Apply on company site`, distinguishing it from Naukri's direct `Apply` action. Do not click it in this workflow; inspect only for an exposed destination URL. |
| `locator` | `page.get_by_role("button", name="Apply on company site", exact=True)` |

### Applied status (`LocatorSpec` fields)

After applying, the Apply button is replaced by status text. The top-header status was observed as a `SPAN` with the class fragment `already-applied`; a separate matching text also appeared elsewhere in the page, so scope the locator to the top job-header apply-action container.

| Field | Value |
|---|---|
| `name` | `job_detail_application_status` |
| `description` | Application status in the top job-header action area |
| `element_type` | `status text` |
| `identity` | In the current job detail page's top-header action area beside Save, the status occupies the Apply action's position and reads Applied after the job has been applied to. Do not use an Applied-looking element from the right sidebar or a recommended-job area. |
| `locator` | `page.locator('main [class*="apply-button-container"] [class*="already-applied"]')` |

The status locator matched exactly one element in the top `main` content when checked, and its text was `Applied`. Naukri's class names include generated fragments, so re-check uniqueness and surrounding context against a fresh page snapshot if the locator stops working.

## Verifying successful application completion

On the completed Infosys application, the page changed to the **Apply Confirmation** page. Its primary confirmation panel contained a `success-icon` image and the text pattern `Applied to "<job title>"`. The title is dynamic, so do not hard-code the job name. The page title (`Apply Confirmation`) and path (`/myapply/saveApply`) were also present, but should be treated only as supporting clues because navigation alone is not proof of success.

### Generic verification strategy

For a Naukri application, report success only when the main confirmation panel is present and its content indicates `Applied to` followed by a non-empty job title; corroborate this with the success icon inside the same panel. Compare the displayed title with the job being applied to when available. Do not rely solely on the URL, page title, the Apply button having been clicked, or a Q&A answer having been saved. If the expected confirmation cues are missing or conflict, report that completion could not be verified. This pattern has now been observed on multiple completed listings; check additional successful applications before treating it as universal across all Naukri flows.

### Confirmation panel (`LocatorSpec` fields)

| Field | Value |
|---|---|
| `name` | `job_application_confirmation_panel` |
| `description` | Main confirmation panel shown after a successful job application |
| `element_type` | confirmation container |
| `identity` | The primary confirmation panel near the top of the main content on Naukri's Apply Confirmation page. It contains a success icon and a message beginning `Applied to`, followed by the applied job's title. The title varies by job. |
| `locator` | `page.locator("main .acp-header-container")` |

### Success icon (`LocatorSpec` fields)

| Field | Value |
|---|---|
| `name` | `job_application_success_icon` |
| `description` | Success indicator within the application confirmation panel |
| `element_type` | image |
| `identity` | The image at the start of the main application confirmation panel, with accessible alt text `success-icon`. Confirm it belongs to the panel containing the `Applied to` message. |
| `locator` | `page.locator("main .acp-header-container img[alt='success-icon']")` |

Both selectors matched one element on the observed confirmation page. Confirm their uniqueness and content on a fresh page before relying on them. The exact title and company shown in the panel should agree with the job under consideration.

## Application Q&A drawer detection

On the Infosys Generative AI Engineer listing, clicking **Apply** opened a right-side chatbot drawer asking, “How many years of experience do you have in Generative Ai?” This is a follow-up application question, not confirmation that the application is complete: the job header still showed **Apply**. Do not consider the application submitted until the page later shows **Applied**.

Avoid detecting this flow by matching the wording of a specific question, since questions vary by job. Use the combination of these signals instead:

- The job detail page has one open right-side chatbot drawer.
- That drawer contains one or more bot message list items.
- It contains an editable response area marked with `data-placeholder="Type message here..."` and a scoped `Save` control.

All four selectors below were checked on the live page. Each matched one element at the time of inspection. Keep the chatbot controls scoped to the drawer so its `Save` control is not confused with the job's **Save** button.

### Q&A drawer (`LocatorSpec` fields)

| Field | Value |
|---|---|
| `name` | `job_application_qna_drawer` |
| `description` | Open application follow-up Q&A drawer |
| `element_type` | chatbot drawer |
| `identity` | A right-side drawer opened over a job detail page during the Apply flow. It contains bot question messages, an editable response area, and a Save control. Require those contents to distinguish this application Q&A state from other chatbot panels. |
| `locator` | `page.locator("._chatBotContainer .chatbot_Drawer.chatbot_right")` |

### Current bot question (`LocatorSpec` fields)

| Field | Value |
|---|---|
| `name` | `job_application_current_question` |
| `description` | Latest question asked by the application chatbot |
| `element_type` | bot message text |
| `identity` | A bot message list item inside the open application Q&A drawer. Questions are variable; read the latest message rather than matching a particular question's wording. |
| `locator` | `page.locator("._chatBotContainer .chatbot_Drawer .chatbot_MessageContainer .botItem.chatbot_ListItem").last` |

### Follow-up question behavior observed

After the answer `3 years` was entered and the Q&A drawer's **Save** control was clicked, the drawer kept the original question, added `3 years` as an answer message, and appended a new bot question: “How many years of experience do you have in Gen ai engineer?” The latest-question locator above uses `.last` so it selects this newest bot message instead of the earlier question. Re-evaluate it after each answer is saved; do not assume the number of questions or their wording is fixed.

The live-session note above describes the original observation only; it does not describe a currently running application. The implementation recognizes the known “Thank you for your responses” terminal acknowledgment as the end of the Q&A sequence, then waits for portal confirmation cues. The acknowledgment alone is not proof of application success.

### Answer area and Save control (`LocatorSpec` fields)

| Field | Value |
|---|---|
| `name` | `job_application_answer_input` |
| `description` | Editable response area for the current application question |
| `element_type` | contenteditable textbox |
| `identity` | The editable response area inside the open application Q&A drawer, marked by the placeholder “Type message here...”. It is paired with the question and the drawer's Save control. |
| `locator` | `page.locator("._chatBotContainer .chatbot_Drawer .textArea[contenteditable='true'][data-placeholder='Type message here...']")` |

| Field | Value |
|---|---|
| `name` | `job_application_answer_save` |
| `description` | Save or submit the response to the current application question |
| `element_type` | keyboard-focusable submit control (`div`) |
| `identity` | The Save control inside the open application Q&A drawer, next to the response area. It is not the separate Save job button in the job header. |
| `locator` | `page.locator("._chatBotContainer .chatbot_Drawer .sendMsgbtn_container .sendMsg")` |

### Date-of-birth question fields (`LocatorSpec` fields)

One application asked for date of birth and showed three visible numeric fields rather than the general contenteditable answer area. The visible controls were day (`DD`), month (`MM`), and year (`YYYY`). A hidden generic contenteditable field was also present, but it had a zero-size rectangle and could not be filled; target the visible date fields instead. Do not save until all three values have been checked.

| Field | Value |
|---|---|
| `name` | `job_application_dob_day` |
| `description` | Day portion of date of birth in the application Q&A drawer |
| `element_type` | numeric textbox |
| `identity` | Visible day input inside the open Q&A drawer, with placeholder `DD`. |
| `locator` | `page.locator("._chatBotContainer .chatbot_Drawer input.dob__input[placeholder='DD']")` |

| Field | Value |
|---|---|
| `name` | `job_application_dob_month` |
| `description` | Month portion of date of birth in the application Q&A drawer |
| `element_type` | numeric textbox |
| `identity` | Visible month input inside the open Q&A drawer, with placeholder `MM`. |
| `locator` | `page.locator("._chatBotContainer .chatbot_Drawer input.dob__input[placeholder='MM']")` |

| Field | Value |
|---|---|
| `name` | `job_application_dob_year` |
| `description` | Year portion of date of birth in the application Q&A drawer |
| `element_type` | numeric textbox |
| `identity` | Visible year input inside the open Q&A drawer, with placeholder `YYYY`. |
| `locator` | `page.locator("._chatBotContainer .chatbot_Drawer input.dob__input[placeholder='YYYY']")` |

### Radio-choice question (`LocatorSpec` fields)

Some application questions present radio choices rather than a text field. For example, the Hyderabad residency question showed **Yes** and **No**. Inspect the choice values in the current drawer, select only the intended answer, verify that the corresponding input is checked, then use the drawer's Save control.

| Field | Value |
|---|---|
| `name` | `job_application_radio_choices` |
| `description` | Radio choices for the current application question |
| `element_type` | repeated radio inputs |
| `identity` | The radio input options grouped under the latest question inside the open application Q&A drawer. Read each option's value and confirm the selected input is checked before saving. |
| `locator` | `page.locator("._chatBotContainer .chatbot_Drawer input[type='radio'][name='radio-button']")` |

### Multi-select checkbox question (`LocatorSpec` fields)

Some yes/no-style questions use hidden checkbox inputs with visible labels, and may include a **Skip this question** choice. The options can be selected through their labels; inspect each question's current labels and input values because their capitalization and wording can vary. A generic contenteditable field may remain in the DOM but be hidden for this question type, so do not try to fill it.

| Field | Value |
|---|---|
| `name` | `job_application_checkbox_choices` |
| `description` | Checkbox choices for the current application question |
| `element_type` | repeated checkbox inputs with visible labels |
| `identity` | Choice inputs inside the open application Q&A drawer. The inputs may be visually hidden while their associated labels are visible. Inspect the latest question and available labels, click the label for the intended choice, then verify the corresponding input is checked before saving. |
| `locator` | `page.locator("._chatBotContainer .chatbot_Drawer input.mcc__checkbox")` |

## Observed interaction

1. Confirm the intended job detail page and locate its top-header Apply button.
2. Click Apply. In the observed flow, Naukri displayed a prompt asking for a resume, with **Upload Resume** and **I'll do it later** options.
3. The job page subsequently displayed **Applied** in the top-header action area. Treat that status as confirmation; do not assume a click alone completed an application if the page still shows another required step.
4. Some listings instead open the Q&A drawer described above. The implemented workflow reads the latest bot message, requests an answer in the terminal, and supports text, date-of-birth, radio, and checkbox controls. It stops that listing when a control or answer is unclear.
5. After a response is saved, inspect the drawer again. A new bot question may be appended after the answer; repeat only with the user's supplied answer. Treat “Thank you for your responses” as a terminal acknowledgment, not a question.
6. For a date-of-birth prompt, inspect for the three visible `DD`, `MM`, and `YYYY` inputs and fill each field separately. Verify the current question and all three field values before using the drawer's Save control. Do not use a hidden, zero-size generic answer editor.
7. After the Q&A sequence ends, verify the main confirmation panel contains the success icon and `Applied to` followed by the intended job title. If the terminal acknowledgment appeared, the implementation allows up to 45 seconds for each confirmation cue to appear. Without all confirmation cues, report completion as unverified.
