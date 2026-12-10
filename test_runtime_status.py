import json
import tempfile
import unittest
from pathlib import Path

import runtime_status


class RuntimeStatusTests(unittest.TestCase):
    def test_bridge_result_updates_only_matching_system(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            snapshot = root / "snapshot.json"
            result = root / "result.json"
            snapshot.write_text(json.dumps({
                "updated_at": "old",
                "systems": [{"id": "fx-ai"}, {"id": "business-parallel"}],
                "connectivity": {
                    "drive_inbox": {"agent_execution_bridge": {}},
                },
            }), encoding="utf-8")
            result.write_text(json.dumps({
                "source_instruction_id": "ORDER-TEST",
                "bridge_status": "completed",
                "development_state": "完了",
                "updated_at": "result-time",
                "runs": [{
                    "profile": "fx_ai",
                    "operating_state": "完了",
                    "last_activity_at": "activity-time",
                    "current_step": "step",
                    "next_step": "next",
                    "auto_continue": True,
                    "user_action_required": False,
                    "user_action": "",
                }],
            }), encoding="utf-8")
            updated = runtime_status.update_from_bridge(result, snapshot)
            self.assertEqual(updated["systems"][0]["runtime"]["operating_state"], "完了")
            self.assertNotIn("runtime", updated["systems"][1])
            self.assertEqual(
                updated["connectivity"]["drive_inbox"]["agent_execution_bridge"]["last_order"],
                "ORDER-TEST",
            )


if __name__ == "__main__":
    unittest.main()
