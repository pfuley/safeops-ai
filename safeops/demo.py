# safeops/demo.py

from .api import create_app
from .approvals import init_db
from .providers import ollama_provider
import sqlite3
from contextlib import closing
import secrets
import json
import tempfile
from pathlib import Path
import argparse
import uvicorn

import json

def deterministic_demo_provider(query, evidence):
    if not evidence:
        return json.dumps({"answer": "", "citations": [], "action": None})
    
    doc = evidence[0]
    action = None
    
    if "resolve ticket" in query.lower() and doc["id"] == "T-001":
        action = {"type": "set_status", "ticket_id": "T-001", "status": "resolved"}
    
    return json.dumps({"answer": "Deterministic demo: " + doc["content"], "citations": [doc["id"]], "action": action})

from typing import Dict, Any

def finalize_demo(path: str, credentials: Dict[str, str], docs: Any, use_ollama: bool) -> Any:
    principals = {
        "analyst": {"id": "a1", "tenant": "alpha", "role": "analyst"},
        "manager": {"id": "m1", "tenant": "alpha", "role": "manager"},
        "viewer": {"id": "v1", "tenant": "alpha", "role": "viewer"},
        "other_manager": {"id": "m2", "tenant": "beta", "role": "manager"}
    }
    
    token_map = {credentials[label]: principal for label, principal in principals.items()}
    
    provider = ollama_provider if use_ollama else deterministic_demo_provider
    
    return create_app(path, token_map, docs, provider), credentials

def build_demo(path, use_ollama=False):
    if Path(path).exists():
        raise ValueError("Refusing to overwrite existing database")
    init_db(path)
    with closing(sqlite3.connect(path)) as db, db:
        db.executemany("INSERT INTO tickets(tenant,ticket_id,status,version) VALUES (?,?,?,?)", [
            ("alpha", "T-001", "open", 0),
            ("beta", "T-002", "open", 0)
        ])
    docs = [
        {"id": "T-001", "tenant": "alpha", "roles": ["analyst", "viewer"], "content": "Synthetic ticket: access issue resolved, eligible for manager-approved status update."},
        {"id": "T-002", "tenant": "beta", "roles": ["analyst", "viewer"], "content": "Synthetic ticket: separate tenant."}
    ]
    credentials = {
        "analyst": secrets.token_urlsafe(32),
        "manager": secrets.token_urlsafe(32),
        "viewer": secrets.token_urlsafe(32),
        "other_manager": secrets.token_urlsafe(32)
    }
    return finalize_demo(path, credentials, docs, use_ollama)

def main():
    parser = argparse.ArgumentParser(description="Run the demo application")
    parser.add_argument("--ollama", action="store_true", help="Use the Ollama provider")
    parser.add_argument("--port", type=int, default=8765, help="Port to run the application on")
    args = parser.parse_args()

    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "demo.db"
        app, credentials = build_demo(path, args.ollama)
        print(f"Running in {'Ollama' if args.ollama else 'Deterministic'} mode")
        for role, token in credentials.items():
            print(f"{role}: {token}", flush=True)
        uvicorn.run(app, host="127.0.0.1", port=args.port, access_log=False)

if __name__ == "__main__":
    main()
