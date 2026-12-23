import unittest
from safeops.providers import offline_provider
import json

class TestOfflineProvider(unittest.TestCase):
    def test_reset_with_evidence(self):
        evidence = [{"id": "T-001", "content": "Reset password"}]
        result = json.loads(offline_provider("reset", evidence))
        expected = {
            "answer": result["answer"],
            "citations": ["T-001"],
            "action": None
        }
        self.assertIsInstance(result["answer"], str)
        self.assertEqual(result, expected)

    def test_reset_no_evidence(self):
        evidence = []
        result = json.loads(offline_provider("reset", evidence))
        expected = {
            "answer": "",
            "citations": [],
            "action": None
        }
        self.assertIsInstance(result["answer"], str)
        self.assertEqual(result, expected)

    def test_deterministic_output(self):
        evidence = [{"id": "T-001", "content": "Reset password"}]
        result1 = offline_provider("reset", evidence)
        result2 = offline_provider("reset", evidence)
        self.assertEqual(result1, result2)

if __name__ == '__main__':
    unittest.main()
