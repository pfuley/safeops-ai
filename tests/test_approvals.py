import sqlite3
from contextlib import closing
import unittest
import tempfile
import pathlib
import concurrent.futures
from safeops.approvals import init_db, read_status, propose, approve_and_execute

A = {"id": "a1", "tenant": "alpha", "role": "analyst"}
M = {"id": "m1", "tenant": "alpha", "role": "manager"}
B = {"id": "m2", "tenant": "beta", "role": "manager"}
ACTION = {"type": "set_status", "ticket_id": "T-001", "status": "resolved"}

class TestApprovals(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = pathlib.Path(self.tmp.name) / "test.db"
        init_db(self.path)
        with closing(sqlite3.connect(self.path)) as c, c:
            c.executemany("INSERT INTO tickets(tenant,ticket_id,status,version) VALUES (?,?,?,?)", [
                ("alpha", "T-001", "open", 0),
                ("beta", "T-001", "open", 0)
            ])

    def tearDown(self):
        self.tmp.cleanup()

    def test_expired_proposal(self):
        now = 1000
        p = propose(self.path, A, ACTION, now)
        self.assertFalse(approve_and_execute(self.path, M, p["id"], p["digest"], 1300))

    def test_self_approval(self):
        p = propose(self.path, A, ACTION, 1000)
        self.assertFalse(approve_and_execute(self.path, dict(M, id="a1"), p["id"], p["digest"], 1001))

    def test_analyst_approval(self):
        p = propose(self.path, A, ACTION, 1000)
        self.assertFalse(approve_and_execute(self.path, A, p["id"], p["digest"], 1001))

    def test_cross_tenant_approval(self):
        p = propose(self.path, A, ACTION, 1000)
        self.assertFalse(approve_and_execute(self.path, B, p["id"], p["digest"], 1001))
        self.assertEqual(read_status(self.path, A, "T-001"), "open")
        self.assertTrue(approve_and_execute(self.path, M, p["id"], p["digest"], 1001))
        with closing(sqlite3.connect(self.path)) as c, c:
            row=c.execute("SELECT status FROM tickets WHERE tenant='beta' AND ticket_id='T-001'").fetchone()
            self.assertEqual(row[0], "open")

    def test_sql_tamper_proposal(self):
        p = propose(self.path, A, ACTION, 1000)
        with closing(sqlite3.connect(self.path)) as c, c:
            c.execute("UPDATE proposals SET target_status='in_progress' WHERE id=?", (p["id"],))
        self.assertFalse(approve_and_execute(self.path, M, p["id"], p["digest"], 1001))

    def test_concurrent_approvals(self):
        p = propose(self.path, A, ACTION, 1000)
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(lambda _: approve_and_execute(self.path, M, p["id"], p["digest"], 1001), range(2)))
        self.assertEqual(results.count(True), 1)

    def test_audit_table(self):
        p = propose(self.path, A, ACTION, 1000)
        approve_and_execute(self.path, M, p["id"], p["digest"], 1001)
        with closing(sqlite3.connect(self.path)) as c, c:
            events=c.execute("SELECT event FROM audit WHERE proposal_id=?", (p["id"],)).fetchall()

            self.assertEqual(len(events), 2)
            self.assertIn(("proposed",), events)
            self.assertIn(("approved_executed",), events)


    def test_propose_valid(self):
        analyst = {"id": "a1", "tenant": "alpha", "role": "analyst"}
        action = {"type": "set_status", "ticket_id": "T-001", "status": "resolved"}
        result = propose(self.path, analyst, action, 1000)
        self.assertIsNotNone(result)
        self.assertIn("id", result)
        self.assertIn("digest", result)
        self.assertEqual(result["expires_at"], 1300)


    def test_propose_invalid(self):
        analyst = {"id": "a1", "tenant": "alpha", "role": "analyst"}
        action = {"type": "set_status", "ticket_id": "T-002", "status": "resolved"}
        result = propose(self.path, analyst, action, 1000)
        self.assertIsNone(result)


    def test_approve_and_execute_wrong_digest(self):
        analyst = {"id": "a1", "tenant": "alpha", "role": "analyst"}
        action = {"type": "set_status", "ticket_id": "T-001", "status": "resolved"}
        proposal = propose(self.path, analyst, action, 1000)
        manager = {"id": "m1", "tenant": "alpha", "role": "manager"}
        result = approve_and_execute(self.path, manager, proposal["id"], "wrong_digest", 1001)
        self.assertFalse(result)


    def test_approve_and_execute_replay_attempt(self):
        analyst = {"id": "a1", "tenant": "alpha", "role": "analyst"}
        action = {"type": "set_status", "ticket_id": "T-001", "status": "resolved"}
        proposal = propose(self.path, analyst, action, 1000)
        manager = {"id": "m1", "tenant": "alpha", "role": "manager"}
        result = approve_and_execute(self.path, manager, proposal["id"], proposal["digest"], 1001)
        self.assertTrue(result)
        result = approve_and_execute(self.path, manager, proposal["id"], proposal["digest"], 1001)
        self.assertFalse(result)


    def test_approve_and_execute_competing_proposals(self):
        analyst1 = {"id": "a1", "tenant": "alpha", "role": "analyst"}
        action1 = {"type": "set_status", "ticket_id": "T-001", "status": "resolved"}
        proposal1 = propose(self.path, analyst1, action1, 1000)
        analyst2 = {"id": "a2", "tenant": "alpha", "role": "analyst"}
        action2 = {"type": "set_status", "ticket_id": "T-001", "status": "resolved"}
        proposal2 = propose(self.path, analyst2, action2, 1000)
        manager = {"id": "m1", "tenant": "alpha", "role": "manager"}
        result1 = approve_and_execute(self.path, manager, proposal1["id"], proposal1["digest"], 1001)
        self.assertTrue(result1)
        result2 = approve_and_execute(self.path, manager, proposal2["id"], proposal2["digest"], 1001)
        self.assertFalse(result2)



    def test_malformed_boundary(self):
        invalid_actions = [
            {"type": "set_status", "ticket_id": "T-001", "status": "invalid"},
            {"type": "set_status", "ticket_id": "T-001", "status": None},
            {"type": "set_status", "ticket_id": "T-001", "status": ""},
            {"type": "set_status", "ticket_id": "T-001", "status": "resolved", "extra": "data"},
        ]
        for action in invalid_actions:
            result = propose(self.path, A, action, 1000)
            self.assertIsNone(result)
    
    def test_approval_invalid_types(self):
        p = propose(self.path, A, ACTION, 1000)
        invalid_digests = [None, [], "digest2"]
        for digest in invalid_digests:
            result = approve_and_execute(self.path, M, p["id"], digest, 1001)
            self.assertFalse(result)
            self.assertEqual(read_status(self.path, A, "T-001"), "open")
    
    def test_audit_rollback(self):
        p = propose(self.path, A, ACTION, 1000)
        with closing(sqlite3.connect(self.path)) as c, c:
            c.execute("CREATE TRIGGER audit_trigger BEFORE INSERT ON audit WHEN NEW.event='approved_executed' BEGIN SELECT RAISE(ABORT,'synthetic audit failure'); END;")
        result = approve_and_execute(self.path, M, p["id"], p["digest"], 1001)
        self.assertFalse(result)
        self.assertEqual(read_status(self.path, A, "T-001"), "open")
        with closing(sqlite3.connect(self.path)) as c, c:
            self.assertEqual(c.execute("SELECT used FROM proposals WHERE id=?", (p["id"],)).fetchone()[0], 0)
    
    def test_version_conflict(self):
        p = propose(self.path, A, ACTION, 1000)
        with closing(sqlite3.connect(self.path)) as c, c:
            c.execute("UPDATE tickets SET version=version+1 WHERE tenant='alpha'")
        result = approve_and_execute(self.path, M, p["id"], p["digest"], 1001)
        self.assertFalse(result)
        self.assertEqual(read_status(self.path, A, "T-001"), "open")
