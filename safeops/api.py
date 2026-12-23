from fastapi import FastAPI, HTTPException, Depends, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.responses import HTMLResponse, Response
from pathlib import Path
from pydantic import BaseModel, ConfigDict, Field
from typing import Dict, Any
from contextlib import closing
import sqlite3
import time

from .agent import investigate
from .approvals import read_status, propose, approve_and_execute, valid_principal

security = HTTPBearer(auto_error=False)

class QueryModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    query: str = Field(min_length=1, max_length=2000)

class ProposalModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    digest: str = Field(pattern=r"^[0-9a-f]{64}$")

def verified_token_map(tokens):
    if not isinstance(tokens, dict):
        raise ValueError("Input must be a dictionary")
    
    result = {}
    for token, principal in tokens.items():
        if not isinstance(token, str) or not token or not valid_principal(principal, {"analyst", "viewer", "manager"}):
            raise ValueError("Invalid demo identity")
        result[token] = dict(principal)
    
    return result

def principal_for_token(credentials, verified_tokens):
    if credentials is None or credentials.scheme.lower() != "bearer" or credentials.credentials not in verified_tokens:
        raise HTTPException(status_code=401, detail="Invalid or missing bearer token")
    
    return dict(verified_tokens[credentials.credentials])

def create_app(path: str, tokens: Dict[str, Any], docs: list, provider: callable):
    verified_tokens = verified_token_map(tokens)
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)

    @app.middleware("http")
    async def headers(request: Request, call_next):
        response = await call_next(request)
        response.headers["Content-Security-Policy"] = "default-src 'none'; connect-src 'self'; script-src 'self'; style-src 'self'; frame-ancestors 'none'"
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response

    def get_principal(credentials: HTTPAuthorizationCredentials | None = Depends(security)):
        return principal_for_token(credentials, verified_tokens)

    @app.get("/tickets/{ticket_id}")
    def get_ticket_status(ticket_id: str, principal: Dict[str, str] = Depends(get_principal)):
        status = read_status(path, principal, ticket_id)
        if status is None:
            raise HTTPException(status_code=404, detail="Ticket not found")
        return {"status": status}


    @app.get("/proposals/{proposal_id}")
    def get_proposal(proposal_id: str, principal: Dict[str, str] = Depends(get_principal)):
        if not valid_principal(principal, ["manager", "analyst"]):
            raise HTTPException(status_code=403, detail="Forbidden")
        with closing(sqlite3.connect(path)) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id, digest, ticket_id, target_status, expires_at, used FROM proposals WHERE id=? AND tenant=?", (proposal_id, principal["tenant"]))
            row = cursor.fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Proposal not found")
        return {
            "id": row[0],
            "digest": row[1],
            "ticket_id": row[2],
            "target_status": row[3],
            "expires_at": row[4],
            "used": row[5]
        }

    @app.post("/approvals/{proposal_id}")
    def post_approval(proposal_id: str, body: ProposalModel, principal: Dict[str, str] = Depends(get_principal)):
        if not valid_principal(principal, ["manager"]):
            raise HTTPException(status_code=403, detail="Forbidden")
        with closing(sqlite3.connect(path)) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM proposals WHERE id=? AND tenant=?", (proposal_id, principal["tenant"]))
            row = cursor.fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Proposal not found")
        if not approve_and_execute(path, principal, proposal_id, body.digest, int(time.time())):
            raise HTTPException(status_code=409, detail="Approval failed")
        return {"approved": True}


    @app.post("/investigate")
    def post_investigate(query: QueryModel, principal=Depends(get_principal)):
        if not valid_principal(principal, {"analyst", "viewer"}):
            raise HTTPException(status_code=403, detail="Forbidden")
        result = investigate(query.query, principal, docs, provider)
        proposal = propose(path, principal, result["action"], int(time.time())) if result["action"] is not None else None
        return {**result, "proposal": proposal}

    @app.get("/audit")
    def get_audit(principal=Depends(get_principal)):
        if not valid_principal(principal, {"manager", "analyst"}):
            raise HTTPException(status_code=403, detail="Forbidden")
        with closing(sqlite3.connect(path)) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute("SELECT event, actor, proposal_id, at FROM audit WHERE tenant=? ORDER BY rowid", (principal["tenant"],)).fetchall()
            return [dict(row) for row in rows]

    @app.get("/")
    def root():
        return Response((Path(__file__).parent/"static"/"index.html").read_bytes(), media_type="text/html")

    @app.get("/demo.js")
    def demo_js():
        return Response((Path(__file__).parent/"static"/"demo.js").read_bytes(), media_type="application/javascript")

    @app.get("/demo.css")
    def demo_css():
        return Response((Path(__file__).parent/"static"/"demo.css").read_bytes(), media_type="text/css")

    return app
