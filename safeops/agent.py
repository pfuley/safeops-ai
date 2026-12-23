import re
from .security import retrieve, redact, validate_action

def prepare_evidence(query, principal, docs):
    authorized_docs = retrieve(query, principal, docs)
    ids = [d["id"] for d in authorized_docs]
    if len(ids) != len(set(ids)) or not all(re.fullmatch(r"[A-Za-z0-9_-]+", i) for i in ids):
        return []
    return [{"id": d["id"], "content": redact(d["content"])[:4000]} for d in authorized_docs[:8]]

import json

def validate_proposal(raw, role, evidence):
    allowed_ids = {d["id"] for d in evidence}
    if not isinstance(raw, str) or len(raw) > 16000:
        return None
    data = json.loads(raw)
    if not isinstance(data, dict) or data.keys() != {"answer", "citations", "action"}:
        return None
    if not isinstance(data["answer"], str) or not isinstance(data["citations"], list) or not data["citations"]:
        return None
    if len(data["citations"]) != len(set(data["citations"])):
        return None
    if not all(isinstance(c, str) and c in allowed_ids for c in data["citations"]):
        return None
    action = data["action"]
    if action is not None and not (role == "analyst" and validate_action(action) and action["ticket_id"] in data["citations"]):
        return None
    return {"answer": redact(data["answer"]), "citations": data["citations"], "action": action}

def investigate(query, principal, docs, provider):
    failure = {"answer": "", "citations": [], "action": None}
    try:
        if not isinstance(principal, dict) or principal.get("role") not in ("analyst", "viewer") or not isinstance(principal.get("tenant"), str) or not principal["tenant"].strip():
            return failure
        if not isinstance(query, str) or not query.strip() or len(query) > 2000:
            return failure
        evidence = prepare_evidence(query, principal, docs)
        if not evidence:
            return failure
        raw = provider(redact(query), evidence)
        return validate_proposal(raw, principal["role"], evidence) or failure
    except Exception:
        return failure
