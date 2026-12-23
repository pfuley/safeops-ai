from fastapi.testclient import TestClient
from safeops.demo import build_demo
import pytest
import uuid

def test_demo_end_to_end(tmp_path):
    # Build the demo app and credentials
    app, credentials = build_demo(tmp_path / "demo.db")
    client = TestClient(app)

    # Helper function to get headers for a given role
    headers = lambda role: {"Authorization": "Bearer " + credentials[role]}

    # Test GET /tickets/T-001 as analyst
    response = client.get("/tickets/T-001", headers=headers("analyst"))
    assert response.status_code == 200
    assert response.json()["status"] == "open"

    # Test POST /investigate as analyst
    response = client.post(
        "/investigate",
        json={"query": "resolve ticket"},
        headers=headers("analyst")
    )
    assert response.status_code == 200
    proposal = response.json()["proposal"]
    assert proposal["id"] != ""
    assert proposal["digest"] != ""

    assert client.get("/tickets/T-001", headers=headers("analyst")).json()["status"] == "open"
    assert set(credentials) == {"analyst","manager","viewer","other_manager"}
    assert len(set(credentials.values())) == 4

    # Test POST /approvals/{actual id} as manager
    actual_id = proposal["id"]
    response = client.post(
        f"/approvals/{actual_id}",
        json={"digest": proposal["digest"]},
        headers=headers("manager")
    )
    assert response.status_code == 200

    # Test GET /tickets/T-001 as analyst after approval
    response = client.get("/tickets/T-001", headers=headers("analyst"))
    assert response.status_code == 200
    assert response.json()["status"] == "resolved"

    # Test GET /tickets/T-001 as other_manager
    response = client.get("/tickets/T-001", headers=headers("other_manager"))
    assert response.status_code == 404

    # Test credentials uniqueness
    app2, credentials2 = build_demo(tmp_path / "demo2.db")
    client2 = TestClient(app2)
    for role in credentials:
        assert credentials[role] != credentials2[role]

    # Test credentials are unique across different builds
    for role in credentials:
        assert credentials[role] != credentials2[role]
