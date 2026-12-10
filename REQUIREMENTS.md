# AI Integration Bridge Requirements V1.00

## Purpose

Provide one low-cost, provider-neutral reporting path through which ChatGPT, Cursor, and OpenAI Codex can retrieve the current state of the three development systems without access to local files or private repositories.

## Functional requirements

1. Publish one human-readable Markdown status and one machine-readable JSON status.
2. Cover FX x AI Development, Business Parallel Development A-G, and FX Research (SR Zone and Dow).
3. Report the latest Phase, Savepoint, Gate, HOLD, restart point, connectivity result, unresolved items, and next action.
4. Preserve project canonical sources. This bridge is an index and must never become the source of product logic.
5. Generate reports locally without an LLM API.
6. Permit Cursor and OpenAI Codex as implementation clients. Grok is excluded.
7. Support future hash/delta updates so unchanged project artifacts are not recopied or reprocessed.
8. Reuse the same sanitized snapshot for GitHub and Google Drive outputs.
9. Support both an rclone Google Drive remote and a locally mounted Drive synchronization folder.
10. Verify the uploaded Markdown and JSON by SHA-256 after transfer.
11. Prefer an existing Drive for desktop directory and isolate Drive authentication failures from report generation and project development.
12. Do not retry the shared rclone OAuth client after a provider-side rate limit; use an owner-controlled OAuth Desktop client instead.
13. Receive allowlisted JSON instructions through Drive inbox and return sanitized JSON results through outbox.
14. Prevent duplicate execution with instruction ID and SHA-256, reject reused IDs with changed content, and retain a local execution ledger.
15. Start the non-AI watcher automatically after Windows logon and wait safely when Drive is not mounted.
16. Never interpret natural-language input as executable code or dynamically extend the action allowlist.
17. Start three independent bounded development agents for an accepted parallel order and keep project workspaces separate.
18. Distinguish acceptance, Agent start, running, completed, gated, failed, and timed-out states.
19. Record coordinator/Agent PIDs, timestamps, activity, changed files, tests, exit codes, and blockers.
20. Enforce per-order Agent count, runtime, log-size, duplicate, sandbox, retry, and provider restrictions.

## Security and publication requirements

1. Never publish credentials, tokens, cookies, private keys, personal data, customer data, production data, private Library identifiers, or proprietary source logic.
2. Fail generation when common secret patterns are detected.
3. Publish only the sanitized snapshot in this repository.
4. Keep production, live-connection, publication, and project-specific HOLD gates unchanged.
5. Treat the requested Common Development Policy V1.01 as pending until its canonical file is supplied; do not invent missing policy clauses.

## Retrieval contract

- Human entry point: `README.md`
- Current report: `docs/latest.md`
- Machine-readable report: `docs/latest.json`
- Character encoding: UTF-8
- Authentication required for current public report: none
- Update authority: the local development environment after canonical-source comparison

## Acceptance criteria

1. `python build_report.py` completes successfully.
2. Automated tests confirm report creation and secret-pattern rejection.
3. The public GitHub URLs for `README.md`, `docs/latest.md`, and `docs/latest.json` return HTTP 200 without authentication.
4. The generated report states that it is sanitized and does not claim that a Savepoint equals a completed product Gate.
5. Drive synchronization proves semantic agreement for report time, Phase, Savepoint, Gate, and HOLD.
6. Drive synchronization produces a manifest and a result record without credentials.
