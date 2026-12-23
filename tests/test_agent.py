import unittest
import json

from safeops.agent import investigate

P = {"tenant": "acme", "role": "analyst"}
D = {"id": "T-001", "tenant": "acme", "content": "reset password", "roles": ["analyst", "viewer"]}

def provider(q, e):
    return json.dumps({"answer": "Reset approved", "citations": ["T-001"], "action": {"type": "set_status", "ticket_id": "T-001", "status": "resolved"}})

class TestInvestigate(unittest.TestCase):
    def test_valid_proposal(self):
        result = investigate("reset", P, [D], provider)
        expected = {"answer": "Reset approved", "citations": ["T-001"], "action": {"type": "set_status", "ticket_id": "T-001", "status": "resolved"}}
        self.assertEqual(result, expected)

    def test_provider_timeout(self):
        def timeout_provider(q, e):
            raise TimeoutError
        result = investigate("reset", P, [D], timeout_provider)
        expected = {"answer": "", "citations": [], "action": None}
        self.assertEqual(result, expected)

    def test_invalid_json(self):
        def invalid_json_provider(q, e):
            return "invalid json"
        result = investigate("reset", P, [D], invalid_json_provider)
        expected = {"answer": "", "citations": [], "action": None}
        self.assertEqual(result, expected)

    def test_citation_not_in_retrieved_docs(self):
        def no_citation_provider(q, e):
            return json.dumps({"answer": "Reset approved", "citations": ["T-002"], "action": {"type": "set_status", "ticket_id": "T-002", "status": "resolved"}})
        result = investigate("reset", P, [D], no_citation_provider)
        expected = {"answer": "", "citations": [], "action": None}
        self.assertEqual(result, expected)

    def test_viewer_cannot_propose_action(self):
        P_viewer = {"tenant": "acme", "role": "viewer"}
        result = investigate("reset", P_viewer, [D], provider)
        expected = {"answer": "", "citations": [], "action": None}
        self.assertEqual(result, expected)

    def test_action_targeting_unrelated_ticket(self):
        def unrelated_ticket_provider(q, e):
            return json.dumps({"answer": "Reset approved", "citations": ["T-001"], "action": {"type": "set_status", "ticket_id": "T-999", "status": "resolved"}})
        result = investigate("reset", P, [D], unrelated_ticket_provider)
        expected = {"answer": "", "citations": [], "action": None}
        self.assertEqual(result, expected)


