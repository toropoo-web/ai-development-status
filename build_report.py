from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parent
SNAPSHOT = ROOT / "status_snapshot.json"
DOCS = ROOT / "docs"

SECRET_PATTERNS = {
    "GitHub token": re.compile(r"\b(?:gh[opusr]_[A-Za-z0-9_]{20,}|github_pat_[A-Za-z0-9_]{20,})\b"),
    "private key": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    "generic secret assignment": re.compile(
        r"(?i)\b(?:password|passwd|secret|api[_-]?key|access[_-]?token)\s*[:=]\s*[\"']?[^,\s\"']{8,}"
    ),
}


def flatten_strings(value: Any) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        return [item for child in value.values() for item in flatten_strings(child)]
    if isinstance(value, list):
        return [item for child in value for item in flatten_strings(child)]
    return []


def assert_sanitized(data: dict[str, Any]) -> None:
    text = "\n".join(flatten_strings(data))
    findings = [name for name, pattern in SECRET_PATTERNS.items() if pattern.search(text)]
    if findings:
        raise ValueError(f"Potential secrets detected: {', '.join(findings)}")


def bullets(items: list[str]) -> str:
    return "\n".join(f"- {item}" for item in items)


def render_system(system: dict[str, Any]) -> str:
    runtime = system.get("runtime", {})
    lines = [
        f"## {system['name']}",
        f"- Status: `{system['status']}`",
        f"- Operating state: `{runtime.get('operating_state', '指示待ち')}`",
        f"- Current step: {runtime.get('current_step', system['restart'])}",
        f"- Last activity: {runtime.get('last_activity_at', 'Not recorded')}",
        f"- Next step: {runtime.get('next_step', system['restart'])}",
        f"- Automatic continuation: `{str(runtime.get('auto_continue', False)).lower()}`",
        f"- User operation required: `{str(runtime.get('user_action_required', False)).lower()}`",
        f"- User operation: {runtime.get('user_action') or 'None'}",
        f"- Canonical source: `{system['canonical']}`",
        f"- Latest phase: {system['phase']}",
        f"- Savepoint: {system['savepoint']}",
        f"- Gate: {system['gate']}",
        f"- Restart point: {system['restart']}",
        f"- Verification: {system.get('verification', 'No new replay was run')}",
        "- HOLD:",
        *[f"  - {item}" for item in system["hold"]],
    ]
    if "workstreams" in system:
        lines.extend(["- A-G status:", *[f"  - {key}: {value}" for key, value in system["workstreams"].items()]])
    return "\n".join(lines)


def build(data: dict[str, Any]) -> str:
    digest = hashlib.sha256(
        json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    systems = "\n\n".join(render_system(system) for system in data["systems"])
    causes = bullets(data["connectivity"]["chatgpt_failure_causes"])
    unresolved = bullets(data["unresolved"])
    controls = bullets(data["policy"]["applied_controls"])
    optimization = bullets(data["providers"]["usage_optimization"])
    inbox = data["connectivity"].get("drive_inbox", {})
    inbox_status = "\n".join(f"- {key}: {value}" for key, value in inbox.items())
    return f"""# AI Development Status Bridge

Updated: {data['updated_at']}

This is a sanitized status report for unauthenticated retrieval by ChatGPT and other approved clients.
It contains no credentials, private artifact URLs, source logic, customer data, or production data.

Snapshot SHA-256: `{digest}`

## Operating controls
{controls}

Requested policy: {data['policy']['requested']}
Canonical local copy available: `{str(data['policy']['canonical_copy_available']).lower()}`

{systems}

## ChatGPT connectivity
GitHub authentication on the development machine: verified.
Existing repository reachability: verified.

Previous retrieval failed because:
{causes}

The replacement channel is this public, sanitized repository. `docs/latest.json` is the machine-readable view.

## Drive inbox
{inbox_status}

## AI usage policy
Approved providers: {", ".join(data['providers']['allowed'])}
Excluded provider: {", ".join(data['providers']['excluded'])}

Consumption controls:
{optimization}

## Unresolved
{unresolved}
"""


def main() -> None:
    data = json.loads(SNAPSHOT.read_text(encoding="utf-8"))
    assert_sanitized(data)
    DOCS.mkdir(exist_ok=True)
    (DOCS / "latest.md").write_text(build(data), encoding="utf-8", newline="\n")
    (DOCS / "latest.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    print("Generated docs/latest.md and docs/latest.json")


if __name__ == "__main__":
    main()
