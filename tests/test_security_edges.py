import unittest
from safeops.security import redact, validate_action, retrieve

class TestRedact(unittest.TestCase):
    def test_redact_phone1(self):
        self.assertEqual(redact("0491570006"), "[PHONE]")

    def test_redact_phone2(self):
        self.assertEqual(redact("0491 570 006"), "[PHONE]")

    def test_validate_action_set_status_invalid_ticket(self):
        self.assertFalse(validate_action({"type": "set_status", "ticket_id": "T-001extra", "status": "resolved"}))

    def test_validate_action_none(self):
        self.assertFalse(validate_action(None))

    def test_validate_action_invalid_ticket_id(self):
        self.assertFalse(validate_action({"type": "set_status", "ticket_id": 123, "status": "open"}))

    def test_retrieve_unknown(self):
        self.assertEqual(retrieve("unknown", {"tenant": "t1", "role": "analyst"}, [{"id": "d1", "tenant": "t1", "roles": ["analyst"], "content": "password reset"}]), [])

    def test_retrieve_empty_query(self):
        self.assertEqual(retrieve('', {"tenant": "t1", "role": "analyst"}, [{"id": "d1", "tenant": "t1", "roles": ["analyst"], "content": "password reset"}]), [])

    def test_retrieve_password(self):
        self.assertEqual(retrieve("password", {"tenant": "t1", "role": "analyst"}, [None, {"id": "d1", "tenant": "t1", "roles": "analyst", "content": "password"}]), [])

if __name__ == '__main__':
    unittest.main()

