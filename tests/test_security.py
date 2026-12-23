import unittest
from safeops.security import redact, retrieve, validate_action

class TestSafeOpsSecurity(unittest.TestCase):
    def test_redact_emails_and_phones(self):
        text = "Contact: alice@example.com, phone: 123-456-7890"
        expected = "Contact: [EMAIL], phone: [PHONE]"
        self.assertEqual(redact(text), expected)

    def test_retrieve_tenant_and_role_isolation(self):
        # Test case 1: authorized same tenant, role admin
        principal = {"tenant": "tenant1", "role": "admin"}
        docs = [
            {"id": "doc1", "tenant": "tenant1", "roles": ["admin"], "content": "password reset policy"},
            {"id": "doc2", "tenant": "tenant1", "roles": ["admin"], "content": "password change policy"},
            {"id": "doc3", "tenant": "tenant1", "roles": ["user"], "content": "password restricted policy"}
        ]
        expected = [
            {"id": "doc1", "tenant": "tenant1", "roles": ["admin"], "content": "password reset policy"},
            {"id": "doc2", "tenant": "tenant1", "roles": ["admin"], "content": "password change policy"}
        ]
        self.assertEqual(retrieve("password", principal, docs), expected)

        # Test case 2: unauthorized same tenant but role admin when principal analyst
        principal = {"tenant": "tenant1", "role": "analyst"}
        docs = [
            {"id": "doc4", "tenant": "tenant1", "roles": ["admin"], "content": "password admin policy"}
        ]
        expected = []
        self.assertEqual(retrieve("password", principal, docs), expected)

        # Test case 3: unauthorized other tenant but role analyst
        principal = {"tenant": "tenant2", "role": "analyst"}
        docs = [
            {"id": "doc5", "tenant": "tenant1", "roles": ["analyst"], "content": "password other tenant policy"}
        ]
        expected = []
        self.assertEqual(retrieve("password", principal, docs), expected)

    def test_validate_action_valid(self):
        action = {"type": "set_status", "ticket_id": "T-001", "status": "resolved"}
        self.assertTrue(validate_action(action))

    def test_validate_action_invalid_ticket_id(self):
        action = {"type": "set_status", "ticket_id": "T-9999", "status": "resolved"}
        self.assertFalse(validate_action(action))

    def test_validate_action_invalid_status(self):
        action = {"type": "set_status", "ticket_id": "T-001", "status": "closed"}
        self.assertFalse(validate_action(action))

    def test_validate_action_extra_fields(self):
        action = {"type": "set_status", "ticket_id": "T-001", "status": "resolved", "extra": "field"}
        self.assertFalse(validate_action(action))

    def test_unsupported_tool_rejected(self):
        action = {"type": "shell", "command": "ls"}
        self.assertFalse(validate_action(action))

if __name__ == '__main__':
    unittest.main()
