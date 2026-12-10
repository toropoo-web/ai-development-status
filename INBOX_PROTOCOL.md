# Google Drive Inbox Protocol V1.00

## Directories

- Input: `AI Development Status/inbox/*.json`
- Output: `AI Development Status/outbox/*.json`
- Local execution ledger: `%LOCALAPPDATA%\AIIntegrationBridge\inbox_state.sqlite3`

Input files are retained. The watcher never executes source text, commands, scripts, SQL, or arbitrary code.

## Safety model

1. Accept UTF-8 JSON objects up to 256 KiB.
2. Require an instruction ID containing only letters, numbers, `-`, `_`, and `.`.
3. Accept only allowlisted actions.
4. Reject execution-oriented fields such as `command`, `shell`, `script`, `code`, and `sql`.
5. Preserve canonical sources, Savepoints, Gates, and HOLD.
6. Prevent duplicate execution with instruction ID plus source SHA-256.
7. Reject changed content that reuses an existing instruction ID.
8. Scan all result JSON for credential patterns before writing.
9. Use no LLM API and no Grok for monitoring, parsing, deduplication, or result generation.

## Allowlisted actions

### `echo_ack`

Dry-run connection test. It requires `PING`, returns `PONG`, and prohibits project changes, AI calls, and Gate changes.

### `status_sync`

Returns the current sanitized Phase, Savepoint, Gate, HOLD, and restart summary. Project changes and AI calls must be false.

### `parallel_resume`

Registers continuation of the three existing systems while preserving all recorded boundaries. The legacy `ORDER-PARALLEL` envelope is accepted only when it explicitly prohibits Grok, HOLD release, production database changes, and unapproved operations.

New actions require a reviewed handler implementation and tests. A natural-language instruction cannot add an action dynamically.

## Startup

`install_watcher.ps1` registers a limited, current-user Scheduled Task at logon. The watcher waits if Google Drive is not yet mounted, scans every 15 seconds, and uses a single-instance lock.

```powershell
powershell -ExecutionPolicy Bypass -File .\install_watcher.ps1
```
