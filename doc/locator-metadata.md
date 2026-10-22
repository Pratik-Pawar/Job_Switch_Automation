# Locator Metadata and MCP-Assisted Repair

`LocatorSpec` pairs the live Playwright locator used by a Naukri page object with concise metadata about the element's purpose and identity. The metadata is intended to help an **OpenCode coding agent with Playwright MCP access** diagnose and repair a locator if the site changes.

This is not a runtime self-healing feature. `LocatorSpec` does not search for alternatives, call an AI model, or update source code. A future repair is performed by the coding agent after inspecting the live page and the relevant page object.

## Fields

| Field | Meaning and guidance |
|---|---|
| `locator` | The actual Playwright `Locator` expression used by the POM. It is bound to its page or parent locator and browser session; it is not durable metadata. If it fails, find where this spec is constructed in its POM and repair that locator expression. |
| `name` | Stable code identifier, such as `search_keywords` or `job_detail_title`. Use it to locate and discuss the spec. Keep it independent of selector syntax and preserve it when the intended UI element remains the same. |
| `description` | Short explanation of the element's purpose, such as “Location field for the job search.” It says what the element does, not how it is selected. |
| `element_type` | Plain-language UI category, such as `textbox`, `dropdown`, `button`, `link`, `heading`, or `repeated container`. Describe expected semantics/behavior rather than only the DOM tag. |
| `identity` | Natural-language clues to recognize the intended element. Prefer stable clues: page or section, accessible role/name, label or placeholder, distinctive text, meaningful attributes (`name`, `id`, link destination pattern), and parent/sibling relationships. For repeated elements, explain the correct scope, such as a title link inside one job card. |

Keep `identity` useful and specific without copying the current selector, generated class names, snapshot reference IDs, exact screen coordinates, or job-specific sample text as if they were stable clues. The live selector belongs in `locator`.

## How to read `identity`

Read `identity` as a natural-language description of **where the element belongs and what makes it the intended element**, not as another spelling of the current locator. It should add context the selector alone may not provide:

- **Page and section:** Which page or named section contains it?
- **Relative position:** What meaningful controls, headings, or content come before, after, or around it?
- **Purpose and behavior:** What happens when it is used? Is it filled, opened, selected, clicked, or read?
- **Parent and scope:** Is it inside a specific form, one result card, a header, or a subsection?
- **Distinguishing clues:** What visible content or relationships distinguish it from similar elements?

For example, “the middle control in the home-page job-search form, between keyword entry and location entry; opens a list of experience choices and displays the selected value” is useful even if the current id, CSS class, or accessible name changes. “The element matched by `#expereinceDD`” is not useful identity text because it only repeats the locator.

Do not interpret every clue as a mandatory exact match. Use them together to identify the intended element. Visible text, nearby content, and layout can change; prioritize page/section, role/behavior, and relationships, then corroborate them with current DOM evidence.

## Finding a locator from its identity in a new OpenCode session

When starting without conversation history, use this guide and the source metadata as the working context:

1. Read this document and `app/platforms/naukri/pages/locator_spec.py` to understand the metadata contract. `LocatorSpec` stores a live locator and descriptive fields; it does not repair locators itself.
2. Find the relevant page object in `app/platforms/naukri/pages/`: `search_page.py` for the Naukri home search form, `job_listing_page.py` for search results/pagination, or `job_detail_page.py` for a job's detail page. Search for `LocatorSpec(` and identify the spec by its stable `name`.
3. Read that spec's `identity`, `description`, and `element_type`, along with POM methods that use its `.locator`. The method shows the expected operation and how repeated elements or parent scopes are handled. Do not assume the old selector remains valid just because it is in source.
4. Use Playwright MCP to reach the corresponding page in the actual workflow. Inspect a fresh accessibility snapshot first. Use read-only DOM inspection to check candidate roles, text, attributes, ancestors, siblings, and section context as needed. Do not rely on old snapshot refs or cached DOM from a prior session.
5. Translate identity clues into a candidate search strategy. For example, locate the job-search form region, distinguish keyword, experience, and location controls by their order and behavior, then inspect current accessible names and attributes. For a job field, first identify the correct card or detail subsection, then search within that scope.
6. Confirm the candidate against multiple clues and verify it is unique in the intended scope. Check that its type and behavior support the POM operation (for example, a dropdown should open options and accept a selection, not behave like free text). If ambiguous, inspect more DOM context instead of guessing or selecting the first page-wide match.
7. Choose a current Playwright locator, preferably an accessible role/name or another meaningful stable locator. Update only the locator expression in the page object; preserve its stable `name`. Update `identity` only when new observations provide better durable context. Validate the locator and explain the evidence for the change.

## Future repair workflow for the coding agent

1. Find the failed `LocatorSpec` by `name`. Read its POM methods and nearby specs to understand the intended page, element, and operation.
2. Inspect the current live page with Playwright MCP. Start with an accessibility snapshot and inspect DOM attributes/styles only as needed. Snapshot references are temporary and must not be stored as selectors.
3. Compare candidate elements with `description`, `element_type`, and especially `identity`. Check role/name, visible text, attributes, page section, and parent scope. Prefer a unique accessible locator over brittle generated CSS or XPath when possible.
4. Verify the candidate identifies the intended element uniquely and still supports the POM's expected operation (fill, click, read, or enumerate). Scope repeated card fields and section rows correctly; do not select a page-wide first match without evidence.
5. Make a targeted change to the locator expression in the relevant POM. Preserve `name`; update `identity` only if observations reveal better or changed recognition clues. Explain the evidence and validate the locator against the live page when possible.

If Naukri displays a CAPTCHA, access block, or anti-automation warning, stop the affected inspection/workflow. Do not attempt to bypass site protections.
