import sqlite3
import json
import hashlib
import hmac
import uuid
import re
from contextlib import closing
from .security import validate_action

def init_db(path):
    with closing(sqlite3.connect(path)) as db:
        db.executescript("""
            CREATE TABLE IF NOT EXISTS tickets (
                tenant TEXT NOT NULL,
                ticket_id TEXT NOT NULL,
                status TEXT NOT NULL CHECK(status IN ('open', 'in_progress', 'resolved')),
                version INTEGER NOT NULL CHECK(version >= 0),
                PRIMARY KEY (tenant, ticket_id)
            );
            CREATE TABLE IF NOT EXISTS proposals (
                id TEXT PRIMARY KEY,
                tenant TEXT NOT NULL,
                requester TEXT NOT NULL,
                ticket_id TEXT NOT NULL,
                target_status TEXT NOT NULL,
                version INTEGER NOT NULL,
                created_at INTEGER NOT NULL,
                expires_at INTEGER NOT NULL,
                digest TEXT NOT NULL,
                used INTEGER NOT NULL DEFAULT 0 CHECK(used IN (0, 1)),
                approved_by TEXT
            );
            CREATE TABLE IF NOT EXISTS audit (
                event TEXT NOT NULL,
                tenant TEXT NOT NULL,
                actor TEXT NOT NULL,
                proposal_id TEXT NOT NULL,
                at INTEGER NOT NULL
            );
        """)

def proposal_digest(id, tenant, requester, ticket_id, target_status, version, created_at, expires_at):
    data = [id, tenant, requester, ticket_id, target_status, version, created_at, expires_at]
    json_data = json.dumps(data, separators=(',', ':'), ensure_ascii=True).encode()
    return hashlib.sha256(json_data).hexdigest()

def valid_principal(principal, roles):
    if not isinstance(principal, dict):
        return False
    if set(principal.keys()) != {"id", "tenant", "role"}:
        return False
    if not all(isinstance(principal[key], str) for key in principal):
        return False
    return (re.fullmatch(r"[A-Za-z0-9_-]{1,64}", principal["id"])
            and re.fullmatch(r"[A-Za-z0-9_-]{1,64}", principal["tenant"])
            and principal["role"] in roles)

def valid_time(now):
    return type(now) is int and 0 <= now < 2**53 - 300

def read_status(path, principal, ticket_id):
    if not valid_principal(principal, {"analyst", "viewer", "manager"}) or not isinstance(ticket_id, str) or not re.fullmatch(r"T-[0-9]{3}", ticket_id):
        return None
    try:
        with closing(sqlite3.connect(path)) as db:
            row = db.execute("SELECT status FROM tickets WHERE tenant=? AND ticket_id=?", (principal["tenant"], ticket_id)).fetchone()
            return row[0] if row else None
    except sqlite3.Error:
        return None

def propose(path, principal, action, now):
    if not valid_principal(principal, {"analyst"}) or not valid_time(now) or not validate_action(action):
        return None

    try:
        with closing(sqlite3.connect(path, timeout=5)) as db:
            db.execute("BEGIN IMMEDIATE")
            cursor = db.cursor()
            
            # Select ticket version
            cursor.execute("SELECT version FROM tickets WHERE tenant=? AND ticket_id=?", (principal["tenant"], action["ticket_id"]))
            row = cursor.fetchone()
            if row is None:
                return None
            
            version = row[0]
            
            # Generate proposal ID and other fields
            proposal_id = uuid.uuid4().hex
            expires_at = now + 300
            digest = proposal_digest(proposal_id, principal["tenant"], principal["id"], action["ticket_id"], action["status"], version, now, expires_at)
            
            # Insert proposal
            cursor.execute("""
                INSERT INTO proposals (id, tenant, requester, ticket_id, target_status, version, created_at, expires_at, digest)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (proposal_id, principal["tenant"], principal["id"], action["ticket_id"], action["status"], version, now, expires_at, digest))
            
            # Insert audit event
            cursor.execute("""
                INSERT INTO audit (tenant, actor, proposal_id, at, event)
                VALUES (?, ?, ?, ?, ?)
            """, (principal["tenant"], principal["id"], proposal_id, now, "proposed"))
            
            db.commit()
            
            return {
                "id": proposal_id,
                "digest": digest,
                "expires_at": expires_at
            }
    
    except (sqlite3.Error, ValueError, TypeError):
        return None

def verify_proposal(row, principal, digest, now):
    if row is None:
        return False
    if row["used"] != 0:
        return False
    if row["requester"] == principal["id"]:
        return False
    if row["tenant"] != principal["tenant"]:
        return False
    if not row["created_at"] <= now < row["expires_at"]:
        return False
    
    expected = proposal_digest(row["id"], row["tenant"], row["requester"], row["ticket_id"], row["target_status"], row["version"], row["created_at"], row["expires_at"])
    
    return hmac.compare_digest(digest, expected) and hmac.compare_digest(row["digest"], expected) and validate_action({"type": "set_status", "ticket_id": row["ticket_id"], "status": row["target_status"]})

def approve_and_execute(path, principal, proposal_id, digest, now):
    if not valid_principal(principal, {"manager"}) or not valid_time(now):
        return False
    if not (isinstance(proposal_id, str) and re.fullmatch(r"[0-9a-f]{32}", proposal_id)):
        return False
    if not (isinstance(digest, str) and re.fullmatch(r"[0-9a-f]{64}", digest)):
        return False

    try:
        with closing(sqlite3.connect(path, timeout=5)) as db:
            db.row_factory = sqlite3.Row
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT * FROM proposals WHERE id=? AND tenant=?", (proposal_id, principal["tenant"])).fetchone()
            if not verify_proposal(row, principal, digest, now):
                return False
            changed = db.execute("UPDATE tickets SET status=?,version=version+1 WHERE tenant=? AND ticket_id=? AND version=?", (row["target_status"], row["tenant"], row["ticket_id"], row["version"])).rowcount
            if changed != 1:
                return False
            consumed = db.execute("UPDATE proposals SET used=1,approved_by=? WHERE id=? AND tenant=? AND used=0", (principal["id"], proposal_id, principal["tenant"])).rowcount
            if consumed != 1:
                raise ValueError("stale proposal")
            db.execute("INSERT INTO audit(event,tenant,actor,proposal_id,at) VALUES(?,?,?,?,?)", ("approved_executed", principal["tenant"], principal["id"], proposal_id, now))
            db.commit()
            return True
    except (sqlite3.Error, ValueError, TypeError):
        return False
