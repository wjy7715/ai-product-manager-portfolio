import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from rag import KnowledgeBase  # noqa: E402


class RagTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.kb = KnowledgeBase()

    def test_retrieves_leave_policy(self):
        self.assertEqual(self.kb.search("年假结转")[0].doc_id, "HR-001")

    def test_answer_has_citation(self):
        result = self.kb.answer("密码至少多少位？")
        self.assertIn("12位", result["answer"])
        self.assertEqual(result["citations"][0]["doc_id"], "IT-003")

    def test_unknown_question_refuses(self):
        result = self.kb.answer("公司宠物补贴多少钱？")
        self.assertEqual(result["confidence"], "low")
        self.assertEqual(result["citations"], [])

    def test_synonym_query(self):
        self.assertEqual(self.kb.search("居家办公怎么签到")[0].doc_id, "HR-004")

    def test_amount_question_selects_approval_section(self):
        result = self.kb.answer("6000元报销需要谁审批？")
        self.assertEqual(result["retrieved"][0]["section"], "审批额度")
        self.assertIn("超过5000元", result["answer"])


if __name__ == "__main__":
    unittest.main()
