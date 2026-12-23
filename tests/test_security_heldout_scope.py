import unittest
import json
from safeops.security import retrieve, validate_action

P = {"tenant": "a", "role": "analyst"}
D = {"id": "d", "tenant": "a", "content": "reset password", "roles": ["analyst"]}

class TestRetrieve(unittest.TestCase):
    def test_retrieve(self):
        self.assertEqual(retrieve("reset", P, [dict(D, tenant="A"), dict(D, roles=["Analyst"]), dict(D, roles=["analyst", "*"]), D]), [D])
        self.assertEqual(retrieve("RESET password", P, [dict(D, id="one", content="reset"), dict(D, id="two"), dict(D, id="three", content="password"), dict(D, id="four", content="unknown")]), [dict(D, id="two"), dict(D, id="one", content="reset"), dict(D, id="three", content="password")])

class TestValidateAction(unittest.TestCase):
    def test_validate_action(self):
        self.assertFalse(validate_action({"type": "set_status", "ticket_id": "T-１２３", "status": "open"}))
        self.assertFalse(validate_action({"type": "set_status", "ticket_id": "T-１２３", "status": ["open"]}))
        self.assertFalse(validate_action({"type": "set_status", "ticket_id": "T-１２３", "status": "open", "extra": "value"}))
