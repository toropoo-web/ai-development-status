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

## Governance

The bridge is not a canonical source for project logic. Each system retains its existing canonical documents, Savepoints, Gates, and HOLD conditions. Missing policy documents and external approvals are reported as unresolved instead of being inferred.
