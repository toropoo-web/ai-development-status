# AI Development Status Bridge

This repository is the shared, sanitized reporting channel for:

- FX x AI Development
- Business Parallel Development A-G
- FX Research (SR Zone and Dow)

Current status:

- [Human-readable report](docs/latest.md)
- [Machine-readable report](docs/latest.json)
- [Bridge requirements](REQUIREMENTS.md)

## Update

```powershell
python build_report.py
python -m unittest -v
```

The generator uses only local Python and does not call an AI API. Before publishing, it rejects common credential patterns. Project code, private artifacts, production data, and private ChatGPT Library links are intentionally excluded.

## Google Drive synchronization

The Drive adapter generates both formats from `status_snapshot.json`, checks that Phase, Savepoint, Gate, HOLD, and report time match, scans generated text for secrets, uploads, and verifies SHA-256 by downloading the files again.

Backend selection and owner OAuth setup: [Google Drive Backend Policy](GOOGLE_DRIVE_BACKENDS.md).

```powershell
python drive_sync.py --detect-drive
python drive_sync.py --rclone-remote "gdrive_custom:AI_Development_Status" --create-links
```

For Google Drive for Desktop or another mounted sync folder, use:

```powershell
python drive_sync.py --target-dir "G:\My Drive\AI_Development_Status"
```

No AI API is used by either route.

## Drive inbox and outbox

The [inbox protocol](INBOX_PROTOCOL.md) provides non-AI polling, schema validation, allowlisted handlers, duplicate prevention, an execution ledger, and sanitized JSON results. Install the current-user logon watcher with:

```powershell
powershell -ExecutionPolicy Bypass -File .\install_watcher.ps1
```

Accepted parallel orders use the [Agent Execution Bridge](AGENT_EXECUTION_BRIDGE.md). Agent start, running, and final development results are reported separately.

## Governance

The bridge is not a canonical source for project logic. Each system retains its existing canonical documents, Savepoints, Gates, and HOLD conditions. Missing policy documents and external approvals are reported as unresolved instead of being inferred.
