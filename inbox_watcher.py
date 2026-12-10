from __future__ import annotations

import argparse
import hashlib
import json
import os
import sqlite3
import subprocess
import sys
import time
from contextlib import closing, contextmanager
from datetime import datetime
from pathlib import Path
from typing import Any

import build_report


MAX_INSTRUCTION_BYTES = 256 * 1024
DEFAULT_DRIVE_ROOT = Path(r"G:\マイドライブ\AI Development Status")
DEFAULT_STATE_DIR = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "AIIntegrationBridge"
ALLOWED_ACTIONS = {"echo_ack", "parallel_resume", "status_sync"}
FORBIDDEN_KEYS = {
    "command",
    "shell",
    "powershell",
    "script",
    "executable",
    "eval",
    "code",
    "sql",
}


def now() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def instruction_id(message: dict[str, Any]) -> str:
    value = message.get("instruction_id") or message.get("order_id")
    if not isinstance(value, str) or not value or len(value) > 120:
        raise ValueError("instruction_id or order_id is required")
    if not all(character.isalnum() or character in "-_." for character in value):
        raise ValueError("instruction ID contains unsupported characters")
    return value


def reject_unsafe_shape(value: Any, path: str = "$") -> None:
    if isinstance(value, dict):
        for key, child in value.items():
            if not isinstance(key, str):
                raise ValueError(f"{path}: object key must be text")
            if key.casefold() in FORBIDDEN_KEYS:
                raise ValueError(f"{path}.{key}: arbitrary execution fields are forbidden")
            reject_unsafe_shape(child, f"{path}.{key}")
    elif isinstance(value, list):
        for index, child in enumerate(value):
            reject_unsafe_shape(child, f"{path}[{index}]")
    elif not isinstance(value, (str, int, float, bool, type(None))):
        raise ValueError(f"{path}: unsupported JSON value")


def classify(message: dict[str, Any]) -> str:
    if message.get("action") in ALLOWED_ACTIONS:
        return str(message["action"])
    if message.get("mode") == "parallel" and message.get("recipient") == "Cursor/Codex":
        return "parallel_resume"
    raise ValueError("instruction action is not allowlisted")


def validate_policy(message: dict[str, Any], action: str) -> None:
    if action == "echo_ack":
        expected = {
            "mode": "dry_run",
            "target": "integration-test",
            "payload": "PING",
            "expected_result": "PONG",
        }
        for key, value in expected.items():
            if message.get(key) != value:
                raise ValueError(f"echo_ack requires {key}={value!r}")
        for key in ("allow_project_changes", "allow_ai_calls", "allow_gate_changes"):
            if message.get(key) is not False:
                raise ValueError(f"echo_ack requires {key}=false")
    elif action == "parallel_resume":
        text = message.get("instructions")
        if isinstance(text, str):
            required = ("Grok禁止", "HOLD解除", "本番DB変更", "未承認操作は禁止")
            if not all(item in text for item in required):
                raise ValueError("legacy parallel order does not preserve all required safety boundaries")
        else:
            if (
                message.get("mode") != "execute"
                or message.get("target") != "all"
                or not isinstance(message.get("payload"), dict)
                or message.get("preserve_gates") is not True
                or message.get("preserve_holds") is not True
                or message.get("allow_arbitrary_code") is not False
            ):
                raise ValueError("structured parallel order is missing mandatory safety fields")
    elif action == "status_sync":
        if message.get("allow_project_changes") is not False or message.get("allow_ai_calls") is not False:
            raise ValueError("status_sync must prohibit project changes and AI calls")


def snapshot_summary() -> list[dict[str, Any]]:
    snapshot = json.loads(build_report.SNAPSHOT.read_text(encoding="utf-8"))
    build_report.assert_sanitized(snapshot)
    return [
        {
            "id": system["id"],
            "phase": system["phase"],
            "savepoint": system["savepoint"],
            "gate": system["gate"],
            "hold": system["hold"],
            "status": system["status"],
            "restart": system["restart"],
        }
        for system in snapshot["systems"]
    ]


def execute(message: dict[str, Any], action: str) -> tuple[str, dict[str, Any]]:
    if action == "echo_ack":
        return "completed", {
            "response": "PONG",
            "connection_verified": True,
            "project_changes": False,
            "ai_calls": False,
        }
    if action == "parallel_resume":
        return "accepted_with_existing_gates", {
            "execution": "Parallel continuation registered; safe independent work continues.",
            "systems": snapshot_summary(),
            "boundaries": {
                "canonical_sources_preserved": True,
                "savepoints_preserved": True,
                "gates_preserved": True,
                "holds_preserved": True,
                "production_database_changed": False,
                "external_publication_performed": False,
            },
            "integration_work": {
                "drive_inbox": "active",
                "duplicate_prevention": "instruction ID plus SHA-256",
                "arbitrary_code_execution": False,
                "ai_for_file_processing": False,
                "grok_used": False,
            },
        }
    return "completed", {"systems": snapshot_summary(), "project_changes": False, "ai_calls": False}


def launch_agent_bridge(source: Path, drive_root: Path, state_dir: Path) -> tuple[str, dict[str, Any]]:
    script = Path(__file__).with_name("agent_bridge.py")
    python = Path(sys.executable)
    pythonw = python.with_name("pythonw.exe")
    if os.name == "nt" and pythonw.is_file():
        python = pythonw
    log_dir = state_dir / "bridge_logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    log_path = log_dir / f"{source.stem}.log"
    command = [
        str(python),
        str(script),
        "--order-file", str(source),
        "--drive-root", str(drive_root),
        "--state-dir", str(state_dir),
    ]
    creationflags = 0
    if os.name == "nt":
        creationflags = subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.DETACHED_PROCESS
    with log_path.open("ab") as log:
        process = subprocess.Popen(
            command,
            cwd=Path(__file__).resolve().parent,
            stdin=subprocess.DEVNULL,
            stdout=log,
            stderr=subprocess.STDOUT,
            creationflags=creationflags,
        )
    return "agent_bridge_started", {
        "execution": "External Codex coordinator started; acceptance is not development completion.",
        "coordinator_pid": process.pid,
        "engine": "codex-cli",
        "profiles": list(("fx_ai", "business_parallel", "fx_research")),
        "state_updates": f"AGENT-{source.stem}-STATUS.json",
        "final_result": f"AGENT-{source.stem}-FINAL.json",
        "arbitrary_code_from_inbox": False,
        "grok_used": False,
    }


def connect_state(path: Path) -> sqlite3.Connection:
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS instruction (
            instruction_id TEXT PRIMARY KEY,
            source_sha256 TEXT NOT NULL,
            source_name TEXT NOT NULL,
            action TEXT NOT NULL,
            status TEXT NOT NULL,
            received_at TEXT NOT NULL,
            completed_at TEXT,
            result_name TEXT
        )
        """
    )
    connection.commit()
    return connection


def atomic_json(path: Path, value: dict[str, Any]) -> None:
    text = json.dumps(value, ensure_ascii=False, indent=2) + "\n"
    for name, pattern in build_report.SECRET_PATTERNS.items():
        if pattern.search(text):
            raise ValueError(f"result blocked by secret scanner: {name}")
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(text, encoding="utf-8", newline="\n")
    temporary.replace(path)


def process_file(source: Path, outbox: Path, state_db: Path) -> str:
    raw = source.read_bytes()
    if len(raw) > MAX_INSTRUCTION_BYTES:
        raise ValueError(f"instruction exceeds {MAX_INSTRUCTION_BYTES} bytes")
    try:
        message = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ValueError("instruction must be UTF-8 JSON") from error
    if not isinstance(message, dict):
        raise ValueError("instruction root must be an object")
    identifier = instruction_id(message)
    source_hash = digest(raw)
    with closing(connect_state(state_db)) as state, state:
        previous = state.execute(
            "SELECT source_sha256,status,result_name FROM instruction WHERE instruction_id=?",
            (identifier,),
        ).fetchone()
        if previous:
            if previous["source_sha256"] != source_hash:
                conflict = {
                    "schema_version": "1.0",
                    "source_instruction_id": identifier,
                    "status": "rejected_conflict",
                    "reason": "instruction ID already exists with different content",
                    "received_at": now(),
                    "source_sha256": source_hash,
                }
                atomic_json(outbox / f"RESULT-{identifier}-CONFLICT-{source_hash[:8]}.json", conflict)
                return "conflict"
            return "duplicate"
    reject_unsafe_shape(message)
    action = classify(message)
    validate_policy(message, action)
    received_at = now()

    with closing(connect_state(state_db)) as state, state:
        state.execute(
            """INSERT INTO instruction
            (instruction_id,source_sha256,source_name,action,status,received_at)
            VALUES (?,?,?,?,?,?)""",
            (identifier, source_hash, source.name, action, "processing", received_at),
        )

    if action == "parallel_resume":
        status, result = launch_agent_bridge(source, outbox.parent, state_db.parent)
    else:
        status, result = execute(message, action)
    completed_at = now()
    result_name = f"RESULT-{identifier}.json"
    envelope = {
        "schema_version": "1.0",
        "source_instruction_id": identifier,
        "source_file": source.name,
        "source_sha256": source_hash,
        "action": action,
        "status": status,
        "received_at": received_at,
        "completed_at": completed_at,
        "result": result,
    }
    atomic_json(outbox / result_name, envelope)
    with closing(connect_state(state_db)) as state, state:
        state.execute(
            """UPDATE instruction SET status=?,completed_at=?,result_name=?
            WHERE instruction_id=?""",
            (status, completed_at, result_name, identifier),
        )
    return status


def rejection(source: Path, outbox: Path, state_db: Path, error: Exception) -> None:
    safe_name = "".join(character for character in source.stem if character.isalnum() or character in "-_.")[:120]
    try:
        raw = source.read_bytes()
        message = json.loads(raw.decode("utf-8"))
        identifier = instruction_id(message)
        action = str(message.get("action") or "unknown")
        with closing(connect_state(state_db)) as state, state:
            state.execute(
                """INSERT OR IGNORE INTO instruction
                (instruction_id,source_sha256,source_name,action,status,received_at,completed_at,result_name)
                VALUES (?,?,?,?,?,?,?,?)""",
                (
                    identifier,
                    digest(raw),
                    source.name,
                    action,
                    "rejected",
                    now(),
                    now(),
                    f"REJECTED-{safe_name or 'UNKNOWN'}.json",
                ),
            )
    except (OSError, UnicodeError, ValueError, TypeError, json.JSONDecodeError):
        pass
    atomic_json(
        outbox / f"REJECTED-{safe_name or 'UNKNOWN'}.json",
        {
            "schema_version": "1.0",
            "source_file": source.name,
            "status": "rejected",
            "reason": str(error),
            "completed_at": now(),
        },
    )


def scan_once(drive_root: Path, state_db: Path) -> dict[str, int]:
    inbox = drive_root / "inbox"
    outbox = drive_root / "outbox"
    inbox.mkdir(parents=True, exist_ok=True)
    outbox.mkdir(parents=True, exist_ok=True)
    counts = {"processed": 0, "duplicate": 0, "conflict": 0, "rejected": 0}
    for source in sorted(inbox.glob("*.json")):
        try:
            outcome = process_file(source, outbox, state_db)
            key = "processed" if outcome not in ("duplicate", "conflict") else outcome
            counts[key] += 1
        except Exception as error:
            rejection(source, outbox, state_db, error)
            counts["rejected"] += 1
    return counts


@contextmanager
def single_instance(lock_path: Path):
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    lock = lock_path.open("a+b")
    lock.seek(0)
    if lock.tell() == 0:
        lock.write(b"0")
        lock.flush()
    try:
        if os.name == "nt":
            import msvcrt

            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError as error:
        lock.close()
        raise RuntimeError("another inbox watcher is already running") from error
    try:
        yield
    finally:
        if os.name == "nt":
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_UNLCK, 1)
        lock.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Safe non-AI Google Drive instruction watcher")
    parser.add_argument("--drive-root", type=Path, default=DEFAULT_DRIVE_ROOT)
    parser.add_argument("--state-dir", type=Path, default=DEFAULT_STATE_DIR)
    parser.add_argument("--interval", type=float, default=15.0)
    parser.add_argument("--once", action="store_true")
    args = parser.parse_args()
    state_db = args.state_dir / "inbox_state.sqlite3"

    if args.once:
        print(json.dumps(scan_once(args.drive_root, state_db), ensure_ascii=False))
        return
    with single_instance(args.state_dir / "inbox_watcher.lock"):
        while True:
            if args.drive_root.is_dir():
                scan_once(args.drive_root, state_db)
            time.sleep(max(args.interval, 5.0))


if __name__ == "__main__":
    main()
