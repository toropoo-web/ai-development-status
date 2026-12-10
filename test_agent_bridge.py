import tempfile
import unittest
from pathlib import Path

import agent_bridge


class AgentBridgeTests(unittest.TestCase):
    ORDER = {
        "instructions": (
            "本来の3系統を実行する。"
            "FX×AIはSituation表示を実装する。"
            "Businessは商用想定成果物を作成する。"
            "FX研究はチェックポイント対応を整理する。"
            "本番DB変更は禁止。Grok禁止。"
        )
    }

    def test_prompt_has_mandatory_boundaries(self) -> None:
        task = agent_bridge.task_for(self.ORDER, "fx_ai")
        prompt = agent_bridge.prompt_for("fx_ai", "ORDER-TEST", task)
        self.assertIn("Grok is prohibited", prompt)
        self.assertIn("Savepoint", prompt)
        self.assertIn("production DB", prompt)
        self.assertIn("Situation表示を実装", prompt)

    def test_latest_order_replaces_fixed_completed_work(self) -> None:
        task = agent_bridge.task_for(self.ORDER, "business_parallel")
        self.assertIn("商用想定成果物", task)
        self.assertNotIn("Situation表示", task)
        self.assertNotIn("チェックポイント対応", task)
        self.assertNotIn("handoff checker", agent_bridge.prompt_for("business_parallel", "ORDER-TEST", task))

    def test_changed_files_are_calculated_independently(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "safe.py"
            source.write_text("value = 1\n", encoding="utf-8")
            before = agent_bridge.source_snapshot(root)
            source.write_text("value = 2\n", encoding="utf-8")
            (root / "node_modules").mkdir()
            (root / "node_modules" / "ignored.py").write_text("ignored", encoding="utf-8")
            after = agent_bridge.source_snapshot(root)
            self.assertEqual(agent_bridge.changed_files(before, after), ["safe.py"])

    def test_profile_count_is_bounded(self) -> None:
        self.assertEqual(len(agent_bridge.PROFILES), agent_bridge.MAX_AGENTS_PER_ORDER)
        self.assertEqual(set(agent_bridge.PROFILES), {"fx_ai", "business_parallel", "fx_research"})

    def test_workspace_write_probe_leaves_no_artifact(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            agent_bridge.verify_workspace_write(root)
            self.assertEqual(list(root.iterdir()), [])

    def test_operating_state_does_not_confuse_monitoring_with_development(self) -> None:
        self.assertEqual(agent_bridge.operating_state("running"), "開発中")
        self.assertEqual(agent_bridge.operating_state("completed"), "完了")
        self.assertEqual(agent_bridge.operating_state("gated", True), "承認待ち")
        self.assertEqual(agent_bridge.operating_state("gated", False), "障害停止")


if __name__ == "__main__":
    unittest.main()
