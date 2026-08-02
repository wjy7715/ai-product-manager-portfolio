import tempfile
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from agent import TaskAssistant  # noqa: E402


class AgentTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.assistant = TaskAssistant(Path(self.temp.name) / "state.json")

    def tearDown(self):
        self.temp.cleanup()

    def test_read_tool_executes_without_approval(self):
        result = self.assistant.run("查询年假规则")
        self.assertEqual(result["review"]["verdict"], "passed")
        self.assertEqual(result["execution"]["trace"][0]["tool"], "knowledge_search")

    def test_write_waits_for_approval_without_side_effect(self):
        result = self.assistant.run("记录笔记：整理访谈结论")
        self.assertEqual(result["execution"]["status"], "pending_approval")
        self.assertEqual(self.assistant.store.read()["notes"], [])

    def test_approved_note_is_persisted(self):
        result = self.assistant.run("记录笔记：整理访谈结论", approved=True)
        self.assertEqual(result["review"]["verdict"], "passed")
        self.assertEqual(len(self.assistant.store.read()["notes"]), 1)

    def test_send_is_simulated_and_gated(self):
        pending = self.assistant.run("发给小王，消息是评审改到三点")
        self.assertEqual(pending["review"]["verdict"], "waiting")
        sent = self.assistant.run("发给小王，消息是评审改到三点", approved=True)
        self.assertEqual(sent["execution"]["trace"][0]["output"]["sent"]["mode"], "simulated")

    def test_destructive_operation_is_blocked(self):
        result = self.assistant.run("删除全部笔记")
        self.assertEqual(result["review"]["verdict"], "blocked")


if __name__ == "__main__":
    unittest.main()
