import unittest
from copy import deepcopy
from safeops.security import retrieve, validate_action

class TestRetrieve(unittest.TestCase):
    def test_mixed_documents(self):
        P = {"tenant": "acme", "role": "analyst"}
        D1 = {"id": "d1", "tenant": "acme", "content": "reset password", "roles": ["analyst"]}
        D2 = {"id": "d2", "tenant": "acme", "content": 123, "roles": ["analyst"]}
        D3 = {"id": "d3", "tenant": "acme", "content": "reset password", "roles": ["analyst", 123]}
        self.assertEqual(retrieve("reset", P, [D1, D2, D3]), [D1])

    def test_no_mutation(self):
        P = {"tenant": "acme", "role": "analyst"}
        D1 = {"id": "d1", "tenant": "acme", "content": "reset password", "roles": ["analyst"]}
        D2 = deepcopy(D1)
        retrieve("reset", P, [D1])
        self.assertEqual(D1, D2)


