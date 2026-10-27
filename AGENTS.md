# Project Instructions

## Commit messages

- Write commit messages in a professional, industry-standard style with a concise subject and a sufficiently descriptive body for the change.
- Make each message self-explanatory to someone who has not seen the conversation.
- Use a concise subject that states the main change, preferably with a conventional prefix such as `docs:` or `feat:` when appropriate.
- For changes spanning multiple features or areas, use a body that briefly explains the purpose and summarizes the key changes in focused bullet points.
- Include relevant details, but keep the message focused only on changes included in that commit. Do not include conversation history or unrelated context.
- Keep the body concise but informative; do not omit important scope just to make the whole message shorter.
- Whenever the user asks for a commit message, first inspect the current Git status and the staged, unstaged, and untracked changes. Generate the message from the actual changes present at that time; do not rely on previous conversation context or an earlier change set.
- Do not include `.env` files in shell commands; commands referencing them are denied in this environment. Inspect other files separately and be transparent if environment-file changes cannot be verified.

## Database-changing operations

- Never execute a database-changing operation without warning the user and obtaining their explicit confirmation in chat immediately beforehand. This applies to SQLite and any other database.
- This includes all writes and schema changes, even when they are not destructive: `INSERT`, `UPDATE`, `DELETE`, upserts/replacements, table creation or alteration, migrations, imports, sequence changes, and equivalent ORM or application-level operations.
- Before asking for confirmation, state what database and data will be affected and what the operation will do. Proceed only after the user explicitly confirms.
- Read-only queries, such as `SELECT`, may be run without this confirmation.

## AI learning and learner-led implementation

- The user is learning generative AI and agentic AI, and this project is part of that learning process.
- Do not directly implement GenAI/agentic-AI features, including LangGraph graphs, LLM calls/integrations, or other code directly involving AI behavior. Do not provide code, pseudocode, or implementation hints for these areas unless the user explicitly asks for them.
- For GenAI/agentic-AI topics, discuss high-level system behavior, architecture, and how components interact. Leave the AI-specific implementation for the user to write by hand.
- Provide an LLM system prompt when the user requests one.
- Non-AI code, such as Playwright automation, deterministic parsing, and supporting scripts, may be implemented normally. For mixed tasks, implement only the non-AI portions unless the user specifically requests AI implementation help.


## Project orientation for new agents

If you are coding agent and first time reading this file and just started to work then now immediately, first read `README.md` to understand the application, how it is currently run, and the distinction between implemented behavior and the broader plan. Then read the project documentation in this order:

1. `doc/07-current-implementation.md` — current implementation and known gaps.
2. `doc/01-project-overview.md` — product goals, scope, and operating principles.
3. `doc/02-architecture.md` — planned components, execution flows, and safeguards.
4. `doc/03-folder-structure.md` — repository layout and code map.
5. `doc/04-database-schema.md` — implemented jobs table and planned data entities.
6. `doc/05-locator-metadata.md` — `LocatorSpec` conventions and locator-repair guidance.
7. `doc/06-filtering-and-ranking.md` — proposed filtering and ranking design; this is not a description of implemented behavior.
8. `doc/08-naukri-application-locators.md` — observed Naukri application UI locators and behaviors.
9. `doc/09-naukri-job-application-workflow.md` — agreed user-directed application algorithm and safety rules.

Also read `doc/resume-parser-prompt-draft.md` when working on resume parsing or its schema; it is a draft, not a final specification. After reading the docs, inspect the code relevant to the task. In particular, check `app/__main__.py`, the applicable workflow, and related page objects rather than assuming documentation is current. Some documents describe plans or earlier implementation snapshots; if the docs and code disagree, report the discrepancy and use current code as evidence of runtime behavior.
