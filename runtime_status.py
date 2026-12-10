"""Project runtime-state projection for reports and other approved clients."""

from __future__ import annotations

import argparse
import json
from datetime import datetime
from pathlib import Path
from typing import Any

import build_report


PROFILE_TO_SYSTEM = {
    "fx_ai": "fx-ai",
    "business_parallel": "business-parallel",
    "fx_research": "fx-research",
}
OPERATING_STATES = {"開発中", "指示待ち", "障害停止", "承認待ち", "完了"}


def now() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def update_from_bridge(
    bridge_result: Path,
    snapshot_path: Path = build_report.SNAPSHOT,
) -> dict[str, Any]:
    result = json.loads(bridge_result.read_text(encoding="utf-8"))
    snapshot = json.loads(snapshot_path.read_text(encoding="utf-8"))
    systems = {system["id"]: system for system in snapshot["systems"]}

    for run in result.get("runs", []):
        system_id = PROFILE_TO_SYSTEM.get(run.get("profile"))
        if system_id not in systems:
            continue
        state = run.get("operating_state", "障害停止")
        if state not in OPERATING_STATES:
            raise ValueError(f"invalid operating state: {state}")
        systems[system_id]["runtime"] = {
            "operating_state": state,
            "current_step": run.get("current_step", ""),
            "last_activity_at": run.get("last_activity_at", result.get("updated_at", "")),
            "next_step": run.get("next_step", ""),
            "auto_continue": bool(run.get("auto_continue", False)),
            "user_action_required": bool(run.get("user_action_required", False)),
            "user_action": run.get("user_action", ""),
        }

    snapshot["updated_at"] = now()
    bridge = snapshot["connectivity"]["drive_inbox"]["agent_execution_bridge"]
    bridge.update(
        {
            "last_order": result.get("source_instruction_id", ""),
            "result": result.get("bridge_status", ""),
            "development_state": result.get("development_state", ""),
            "agents_started": len(result.get("runs", [])),
        }
    )
    build_report.assert_sanitized(snapshot)
    temporary = snapshot_path.with_suffix(snapshot_path.suffix + ".tmp")
    temporary.write_text(
        json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    temporary.replace(snapshot_path)
    return snapshot


def main() -> None:
    parser = argparse.ArgumentParser(description="Project Agent Bridge state into the sanitized status snapshot")
    parser.add_argument("bridge_result", type=Path)
    parser.add_argument("--snapshot", type=Path, default=build_report.SNAPSHOT)
    args = parser.parse_args()
    update_from_bridge(args.bridge_result, args.snapshot)


if __name__ == "__main__":
    main()
