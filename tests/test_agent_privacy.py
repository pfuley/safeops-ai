import unittest
import json
from safeops.agent import investigate

P = {"tenant": "acme", "role": "analyst"}
D = {"id": "T-001", "tenant": "acme", "content": "reset password test@example.invalid", "roles": ["analyst"]}
empty = {"answer": "", "citations": [], "action": None}

class TestInvestigateMore(unittest.TestCase):
    def test_provider_captures_query_and_email(self):
        captured_queries = []
        captured_emails = []

        def provider(q, e):
            captured_queries.append(q)
            captured_emails.append(e)
            return json.dumps({"answer": "test@example.invalid", "citations": ["T-001"], "action": None})
        
        result = investigate("reset test@example.invalid", P, [D, dict(D, id="T-002", tenant="other")], provider)
        self.assertNotIn("test@example.invalid", captured_queries[0])
        self.assertNotIn("test@example.invalid", json.dumps(captured_emails[0]))
        self.assertNotIn("T-002", json.dumps(captured_emails[0]))
        self.assertEqual(result["citations"], ["T-001"])
        self.assertNotIn("test@example.invalid", result["answer"])


