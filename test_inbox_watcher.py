import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import inbox_watcher


class InboxWatcherTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.inbox = self.root / "inbox"
        self.inbox.mkdir()
        self.state = self.root / "local" / "state.sqlite3"

    def tearDown(self) -> None:
        self.temporary.cleanup()

    def write(self, name: str, message: dict) -> Path:
        path = self.inbox / name
        path.write_text(json.dumps(message, ensure_ascii=False), encoding="utf-8")
        return path

    def test_connection_ack_and_duplicate_prevention(self) -> None:
        self.write(
            "connect.json",
            {
                "schema_version": "0.1",
                "instruction_id": "CONNECT-1",
                "mode": "dry_run",
                "target": "integration-test",
                "action": "echo_ack",
                "payload": "PING",
                "allow_project_changes": False,
                "allow_ai_calls": False,
                "allow_gate_changes": False,
                "expected_result": "PONG",
            },
        )
        first = inbox_watcher.scan_once(self.root, self.state)
        second = inbox_watcher.scan_once(self.root, self.state)
        self.assertEqual(first["processed"], 1)
        self.assertEqual(second["duplicate"], 1)
        result = json.loads((self.root / "outbox" / "RESULT-CONNECT-1.json").read_text(encoding="utf-8"))
        self.assertEqual(result["result"]["response"], "PONG")
        self.assertFalse(result["result"]["ai_calls"])

    def test_arbitrary_command_field_is_rejected(self) -> None:
        self.write(
            "unsafe.json",
            {
                "instruction_id": "UNSAFE-1",
                "action": "status_sync",
                "command": "whoami",
                "allow_project_changes": False,
                "allow_ai_calls": False,
            },
        )
        counts = inbox_watcher.scan_once(self.root, self.state)
        self.assertEqual(counts["rejected"], 1)
        result = json.loads((self.root / "outbox" / "REJECTED-unsafe.json").read_text(encoding="utf-8"))
        self.assertIn("forbidden", result["reason"])
        repeated = inbox_watcher.scan_once(self.root, self.state)
        self.assertEqual(repeated["duplicate"], 1)

    def test_changed_content_with_same_id_conflicts(self) -> None:
        path = self.write(
            "status.json",
            {
                "instruction_id": "STATUS-1",
                "action": "status_sync",
                "allow_project_changes": False,
                "allow_ai_calls": False,
            },
        )
        inbox_watcher.scan_once(self.root, self.state)
        path.write_text(
            json.dumps(
                {
                    "instruction_id": "STATUS-1",
                    "action": "status_sync",
                    "allow_project_changes": False,
                    "allow_ai_calls": False,
                    "note": "changed",
                }
            ),
            encoding="utf-8",
        )
        counts = inbox_watcher.scan_once(self.root, self.state)
        self.assertEqual(counts["conflict"], 1)

    def test_parallel_resume_preserves_boundaries(self) -> None:
        self.write(
            "parallel.json",
            {
                "order_id": "ORDER-1",
                "mode": "parallel",
                "recipient": "Cursor/Codex",
                "instructions": "Grok禁止。HOLD解除、本番DB変更、未承認操作は禁止。",
            },
        )
        with patch.object(
            inbox_watcher,
            "launch_agent_bridge",
            return_value=("agent_bridge_started", {"coordinator_pid": 123, "grok_used": False}),
        ):
            counts = inbox_watcher.scan_once(self.root, self.state)
        self.assertEqual(counts["processed"], 1)
        result = json.loads((self.root / "outbox" / "RESULT-ORDER-1.json").read_text(encoding="utf-8"))
        self.assertEqual(result["status"], "agent_bridge_started")
        self.assertEqual(result["result"]["coordinator_pid"], 123)

    def test_structured_parallel_schema_is_accepted(self) -> None:
        message = {
            "instruction_id": "ORDER-STRUCTURED-1",
            "action": "parallel_resume",
            "mode": "execute",
            "target": "all",
            "payload": {"fx_ai": "bounded outcome"},
            "preserve_gates": True,
            "preserve_holds": True,
            "allow_arbitrary_code": False,
        }
        inbox_watcher.validate_policy(message, "parallel_resume")


if __name__ == "__main__":
    unittest.main()
