# Agent Execution Bridge V1.00

## Purpose

Convert an accepted, allowlisted Drive order into bounded development agents. Acceptance is never reported as development completion.

## Execution path

1. `inbox_watcher.py` validates the JSON envelope and safety fields.
2. It starts `agent_bridge.py` and returns `agent_bridge_started` with a coordinator PID.
3. The coordinator maps the order to three fixed profiles. Inbox text is not executed and cannot define shell commands.
4. Codex CLI starts one process per profile with separate working directories.
5. Outbox receives `STARTED`, `STATUS`, and `FINAL` JSON records.
6. Final success requires a zero exit code, valid structured result, preserved Gates, and recorded tests.

## Fixed profiles

- `fx_ai`: FXIntegration workstream D
- `business_parallel`: Business Parallel Development
- `fx_research`: FXIntegration workstream G

Profiles cannot add writable directories dynamically.

## State and evidence

The local SQLite execution ledger records order/run IDs, engine, workspace, PID, status, start/activity/completion times, exit code, changed files, tests, blockers, and local log paths. Source snapshots independently calculate changed files before and after each run.

States:

- `agent_bridge_started`
- `starting`
- `running`
- `completed`
- `completed_with_gates`
- `gated`
- `failed`
- `timed_out`

## Safety and cost controls

- Maximum three agents per order.
- Maximum 600 seconds and 10 MiB log per agent.
- Codex CLI uses its ChatGPT authentication; `OPENAI_API_KEY` and Grok credentials are removed from child environments.
- Workspace-write sandbox and automatic review are enabled.
- No dangerous bypass, unrestricted shell, live connection, production database, publication, HOLD release, or destructive Git action.
- Failed or gated retries require an explicit bridge retry flag and can select only fixed profiles.
- Duplicate order IDs are not executed again; changed content with a reused ID is rejected.

## ORDER-002 rejection

ORDER-002 used the structured schema, but the prior validator incorrectly required the legacy Japanese `instructions` field. It was rejected before Agent launch and made no project changes. The validator now accepts either:

- legacy `instructions` containing every mandatory boundary; or
- structured `parallel_resume` with `mode=execute`, `target=all`, object `payload`, `preserve_gates=true`, `preserve_holds=true`, and `allow_arbitrary_code=false`.
