import pytest
import json
import sqlite3
from contextlib import closing
from fastapi.testclient import TestClient
from safeops.api import create_app
from safeops.approvals import init_db

@pytest.fixture
def client(tmp_path):
    path = tmp_path / "db.sqlite"
    init_db(path)
    
    with closing(sqlite3.connect(path)) as db, db:
        db.executemany(
            "INSERT INTO tickets(tenant,ticket_id,status,version) VALUES (?,?,?,?)",
            [("alpha", "T-001", "open", 0), ("beta", "T-002", "open", 0)]
        )
    
    tokens = {
        "demoA": {"id": "a1", "tenant": "alpha", "role": "analyst"},
        "demoM": {"id": "m1", "tenant": "alpha", "role": "manager"},
        "demoB": {"id": "m2", "tenant": "beta", "role": "manager"},
        "demoV": {"id": "v1", "tenant": "alpha", "role": "viewer"}
    }
    
    docs = [
        {
            "id": "T-001",
            "tenant": "alpha",
            "roles": ["analyst", "viewer"],
            "content": "ticket issue"
        }
    ]
    
    def provider(query, evidence):
        return json.dumps({
            "answer": "Example",
            "citations": ["T-001"],
            "action": {
                "type": "set_status",
                "ticket_id": "T-001",
                "status": "resolved"
            }
        })
    
    return TestClient(create_app(path, tokens, docs, provider))

def test_get_ticket_open(client):
    response = client.get("/tickets/T-001", headers={"Authorization": "Bearer demoA"})
    assert response.status_code == 200
    assert response.json() == {"status": "open"}

def test_get_ticket_missing_auth(client):
    response = client.get("/tickets/T-001")
    assert response.status_code == 401

def test_get_ticket_unknown_auth(client):
    response = client.get("/tickets/T-001", headers={"Authorization": "Bearer unknown_token"})
    assert response.status_code == 401

def test_get_ticket_cross_tenant(client):
    response = client.get("/tickets/T-002", headers={"Authorization": "Bearer demoA"})
    assert response.status_code == 404

def test_post_investigate_analyst(client):
    response = client.post("/investigate", json={"query": "ticket"}, headers={"Authorization": "Bearer demoA"})
    assert response.status_code == 200
    assert response.json()["action"]["type"] == "set_status"
    assert response.json()["action"]["ticket_id"] == "T-001"
    assert response.json()["action"]["status"] == "resolved"

def test_post_investigate_extra_fields(client):
    response = client.post("/investigate", json={"query": "ticket", "extra": "field"}, headers={"Authorization": "Bearer demoA"})
    assert response.status_code == 422

def test_manager_approval_workflow(client):
    # Step 1: Create a new investigation
    response = client.post("/investigate", json={"query": "ticket"}, headers={"Authorization": "Bearer demoA"})
    assert response.status_code == 200
    proposal = response.json()["proposal"]
    assert proposal["id"]
    assert proposal["digest"]
    assert client.get("/tickets/T-001", headers={"Authorization": "Bearer demoA"}).json() == {"status": "open"}

    # Step 2: Attempt to approve the proposal with different users
    # demoA should be denied
    response = client.post(f"/approvals/{proposal['id']}", json={"digest": proposal["digest"]}, headers={"Authorization": "Bearer demoA"})
    assert response.status_code == 403

    # demoB should be denied
    response = client.post(f"/approvals/{proposal['id']}", json={"digest": proposal["digest"]}, headers={"Authorization": "Bearer demoB"})
    assert response.status_code == 404

    # demoM should be approved
    response = client.post(f"/approvals/{proposal['id']}", json={"digest": proposal["digest"]}, headers={"Authorization": "Bearer demoM"})
    assert response.status_code == 200

    # Step 3: Verify the ticket status is resolved
    response = client.get("/tickets/T-001", headers={"Authorization": "Bearer demoA"})
    assert response.status_code == 200
    ticket = response.json()
    assert ticket["status"] == "resolved"

    # Step 4: Attempt to replay the approval
    response = client.post(f"/approvals/{proposal['id']}", json={"digest": proposal["digest"]}, headers={"Authorization": "Bearer demoM"})
    assert response.status_code == 409

    # Step 5: Verify that demoB cannot access the proposal
    response = client.get(f"/proposals/{proposal['id']}", headers={"Authorization": "Bearer demoB"})
    assert response.status_code == 404

    # Step 6: Verify audit logs
    response = client.get("/audit", headers={"Authorization": "Bearer demoB"})
    assert response.status_code == 200
    audit_logs = response.json()
    assert audit_logs == []

    response = client.get("/audit", headers={"Authorization": "Bearer demoA"})
    assert response.status_code == 200
    audit_logs = response.json()
    assert len(audit_logs) == 2

def test_get_ticket_cookie_only(client: TestClient):
    response = client.get("/tickets/T-001", cookies={"Authorization": "demoA"})
    assert response.status_code == 401

def test_post_investigate_body_query_now_demoA(client: TestClient):
    response = client.post("/investigate", json={"query": "ticket", "now": 100}, headers={"Authorization": "Bearer demoA"})
    assert response.status_code == 422

def test_post_investigate_body_query_demoV(client: TestClient):
    response = client.post("/investigate", json={"query": "ticket"}, headers={"Authorization": "Bearer demoV"})
    assert response.status_code == 200
    assert response.json()["proposal"] is None

def test_root_unauthenticated(client: TestClient):
    response = client.get("/")
    assert response.status_code == 200
    assert "Content-Security-Policy" in response.headers
    assert "unsafe-inline" not in response.headers["Content-Security-Policy"]



def test_homepage_has_required_elements(client):
    response = client.get('/')
    assert response.status_code == 200
    assert 'id="token"' in response.text
    assert 'id="query"' in response.text
    assert 'id="investigate"' in response.text
    assert 'id="proposal"' in response.text
    assert 'id="approve"' in response.text
    assert 'id="audit"' in response.text
    assert 'src="/demo.js"' in response.text
    assert '<script>' not in response.text
    assert 'demoA' not in response.text and 'demoM' not in response.text
    assert 'onclick=' not in response.text

def test_demo_js_contains_required_text(client):
    response = client.get('/demo.js')
    assert response.status_code == 200
    assert 'javascript' in response.headers['Content-Type']
    assert 'textContent' in response.text
    assert 'innerHTML' not in response.text
    assert 'insertAdjacentHTML' not in response.text
    assert 'localStorage' not in response.text
    assert 'sessionStorage' not in response.text
    assert 'Authorization' in response.text
    assert 'Bearer' in response.text
    assert 'https://' not in response.text and 'http://' not in response.text
    assert 'credentials' in response.text and 'omit' in response.text

def test_demo_js_has_security_headers(client):
    response = client.get('/demo.js')
    assert response.status_code == 200
    assert 'unsafe-inline' not in response.headers['Content-Security-Policy']
    assert response.headers['Cache-Control'] == 'no-store'

