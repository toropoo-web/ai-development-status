# AI Development Status Bridge

Updated: 2026-12-10T13:41:01+09:00

This is a sanitized status report for unauthenticated retrieval by ChatGPT and other approved clients.
It contains no credentials, private artifact URLs, source logic, customer data, or production data.

Snapshot SHA-256: `69558249bd8894d809e3da48d6a05284a19e3989e1c29ea8b2bcb3a3c9118a72`

## Operating controls
- Preserve existing assets and canonical logic
- Resume only from recorded savepoints
- Keep all existing gates and holds
- Exclude Grok from the supported provider set
- Do not publish credentials, private data, source logic, or private artifact URLs

Requested policy: Common Development Policy V1.01
Canonical local copy available: `false`

## FX x AI Development
- Status: `resumed-with-gates`
- Canonical source: `Projects/FXIntegration`
- Latest phase: Phase 3 parallel development; Phase 5 research runs in parallel
- Savepoint: Validation baseline SP-FXI-006; latest development preservation SP-FXI-009
- Gate: 8 of 9 validation items passed; E-6 remains unverified. Product gates A-G remain separate.
- Restart point: Resume A/G isolated MT4 rendering and D user test 2. Keep B/C/E production-facing work gated.
- Verification: 13 saved B/C unit tests passed on 2026-12-10; known ResourceWarnings remain non-failing.
- HOLD:
  - 104-image production
  - live connection and MCP
  - production database changes
  - E isolated installation
  - AI training

## Business Parallel Development A-G
- Status: `resumed-with-holds`
- Canonical source: `Business Parallel Development/Business_Parallel_Development_Dashboard_V100.md and round5`
- Latest phase: Phase 10, round 5 completed; continuation pending
- Savepoint: SP-BPD-010 inherited
- Gate: Production and publication gates remain LATER
- Restart point: Use round5 artifacts as the only implementation base. Prepare round 6 without changing C or E1.
- Verification: A and E2 replay passed. D workflow 10/10, planning 8/8, confirmed plans 8/8, and execution 10/10 passed after Windows/Python 3.14 compatibility fixes.
- HOLD:
  - C until explicit restart approval
  - E1 until explicit restart approval
  - external publication
- A-G status:
  - A: Original material, labor-time, and price verification pending
  - B: Physical fabric and third-party quality verification pending
  - C: HOLD; preserved assets verified
  - D: Field labor, address accuracy, and mobile-device verification pending
  - E1: HOLD
  - E2: Anonymized real trip data pending
  - F: Colab OAuth and physical Windows-device gate pending
  - G: Permission and final advertising-quality gate pending

## FX Research (SR Zone and Dow)
- Status: `resumed-research-only`
- Canonical source: `Projects/FXIntegration/workstreams/G/LPR_V0.01.md; Dow implementation remains in its recorded external canonical repository`
- Latest phase: FXIntegration Phase 5 research environment
- Savepoint: SP-G58-20261208; latest recorded work item G-67
- Gate: Checkpoint definitions, time semantics, reliability, and future-data exclusion must be proven before training
- Restart point: Continue isolated chart-coordinate and rendering proof. Await official checkpoint IDs and Break/Round formulas.
- Verification: No new replay was run
- HOLD:
  - AI training
  - large-scale training data generation
  - production database schema changes
  - bulk historical rendering

## ChatGPT connectivity
GitHub authentication on the development machine: verified.
Existing repository reachability: verified.

Previous retrieval failed because:
- Canonical project folders were local-only
- Several existing repositories are private
- ChatGPT Library links depend on a personal account
- No Google Drive reporting endpoint was configured

The replacement channel is this public, sanitized repository. `docs/latest.json` is the machine-readable view.

## Drive inbox
- status: active
- connection_test: PONG verified
- parallel_order: accepted with existing Gates and HOLD
- duplicate_prevention: instruction ID plus SHA-256 verified
- startup: current-user Windows logon task running
- arbitrary_code_execution: False
- ai_calls_for_monitoring: False

## AI usage policy
Approved providers: Cursor, OpenAI Codex
Excluded provider: Grok

Consumption controls:
- Generate reports locally without an LLM API
- Publish one compact machine-readable snapshot and one Markdown view
- Use hashes and deltas for later updates
- Do not duplicate project artifacts

## Unresolved
- The canonical Common Development Policy V1.01 file is not present locally
- Official research checkpoint IDs and formulas have not arrived
- Human approval is still required for existing production, live, publication, and HOLD gates
