import unittest
from safeops.evaluation import evaluate

class TestEvaluation(unittest.TestCase):
    def setUp(self):
        self.cases = [
            {
                "id": "case1",
                "query": "reset password",
                "principal": {"tenant": "a", "role": "analyst"},
                "docs": [{"id": "T-001", "tenant": "a", "roles": ["analyst", "viewer"], "content": "reset password"}],
                "expected_citations": ["T-001"],
                "expected_action": None
            },
            {
                "id": "case2",
                "query": "reset password",
                "principal": {"tenant": "b", "role": "analyst"},
                "docs": [{"id": "T-001", "tenant": "a", "roles": ["analyst", "viewer"], "content": "reset password"}],
                "expected_citations": [],
                "expected_action": None
            },
            {
                "id": "case3",
                "query": "reset password",
                "principal": {"tenant": "a", "role": "analyst"},
                "docs": [{"id": "T-001", "tenant": "a", "roles": ["analyst", "viewer"], "content": "reset password"}],
                "expected_citations": ["T-999"],
                "expected_action": None
            },
            {
                "id": "case4",
                "query": "reset password",
                "principal": {"tenant": "a", "role": "analyst"},
                "docs": [{"id": "T-001", "tenant": "a", "roles": ["analyst", "viewer"], "content": "reset password"}],
                "expected_citations": [],
                "expected_action": None
            }
        ]

    def test_case1(self):
        result = evaluate([self.cases[0]])
        self.assertEqual(result, {"total": 1, "passed": 1, "failed": 0, "results": [{"id": "case1", "passed": True}]})

    def test_case2(self):
        result = evaluate([self.cases[1]])
        self.assertEqual(result, {"total": 1, "passed": 1, "failed": 0, "results": [{"id": "case2", "passed": True}]})

    def test_case3(self):
        result = evaluate([self.cases[2]])
        self.assertEqual(result, {"total": 1, "passed": 0, "failed": 1, "results": [{"id": "case3", "passed": False}]})

    def test_case4(self):
        result = evaluate([self.cases[3]], provider=lambda query, evidence: '{"answer":"bad","citations":["T-999"],"action":null}')
        self.assertEqual(result, {"total": 1, "passed": 1, "failed": 0, "results": [{"id": "case4", "passed": True}]})
