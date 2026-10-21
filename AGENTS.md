# Project Instructions

## Commit messages

- Write commit messages in a short, simple, professional, and industry-standard style.
- Make each message self-explanatory to someone who has not seen the conversation.
- Use a concise subject that states the main change, preferably with a conventional prefix such as `docs:` or `feat:` when appropriate.
- Add a brief body when needed to explain the purpose and summarize the important changes by file or area.
- Include relevant details, but keep the message focused only on changes included in that commit. Do not include conversation history or unrelated context.
- Keep the message concise without making it so short that the purpose or scope is unclear.

## Database-changing operations

- Never execute a database-changing operation without warning the user and obtaining their explicit confirmation in chat immediately beforehand. This applies to SQLite and any other database.
- This includes all writes and schema changes, even when they are not destructive: `INSERT`, `UPDATE`, `DELETE`, upserts/replacements, table creation or alteration, migrations, imports, sequence changes, and equivalent ORM or application-level operations.
- Before asking for confirmation, state what database and data will be affected and what the operation will do. Proceed only after the user explicitly confirms.
- Read-only queries, such as `SELECT`, may be run without this confirmation.
