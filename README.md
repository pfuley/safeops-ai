# SafeOps AI — human-approved operations agent

A local, synthetic CRM support agent demonstrating how an LLM can investigate a ticket without receiving direct authority to modify it. Designed as an AI engineering portfolio project, not a production CRM or security-certified system.

**Measured results (23 Dec 2026):** 67 automated regression tests passed (two dependency deprecation warnings); 12/12 synthetic evaluation cases passed with the deterministic provider and separately 12/12 with Qwen3 4B through Ollama. The evaluation checks scoped citation IDs, action equality and presence/absence of answers, **not factual semantic accuracy**. The browser demonstration used the deterministic provider and a disposable SQLite database.

## Architecture
```text
Analyst/viewer -> FastAPI (server-authenticated principal)
                 -> tenant/role-filtered lexical retrieval -> redaction
                 -> local model or deterministic provider
                 -> strict JSON/citation/allowed-action validation
                 -> scoped proposal, digest, expiry and version
Manager -> inspect -> explicit confirmation -> atomic SQLite update + audit
```

- `safeops/security.py`: scope, exact identifiers, redaction, operation allowlist.
- `safeops/agent.py`: evidence preparation, schema-checked proposals, fail-closed handling.
- `safeops/providers.py`: deterministic and local Ollama providers.
- `safeops/approvals.py`: human separation, digest/expiry/version, transactional update/audit.
- `safeops/api.py`, `safeops/static/`, `safeops/demo.py`: authenticated API and browser demo.
- `safeops/evaluation.py`, `evaluation/cases.jsonl`: reproducible synthetic evaluation.
- `docs/LEARNING_GUIDE.md`: build journal, concepts, trade-offs and interview explanations.

## Run locally
Python 3.14, from the repo root. Create a fresh virtual environment; install the pinned requirements (installation needs a permitted package source).
```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python -m pytest -q
.\.venv\Scripts\python -m safeops.evaluation evaluation/cases.jsonl
.\.venv\Scripts\python -m safeops.demo
```
Open http://127.0.0.1:8765. Use the newly printed synthetic analyst token, query "resolve ticket", then click Read ticket (open). Switch to the manager token, click Inspect proposal, review the exact operation, then approve and confirm. Read ticket (resolved) and Read audit (proposed, approved_executed). Each run uses a temporary database. Ctrl+C stops the service. Tokens are ephemeral; don't publish them.

Optional actual local model: Ollama running locally with qwen3:4b already installed. Run `python -m safeops.evaluation evaluation/cases.jsonl --ollama` or `python -m safeops.demo --ollama`. A model can refuse or fail validation, so the browser demonstration defaults to a deterministic local fixture. Ollama inference is not needed for regression tests or offline evaluation.

## Threat model and limitations
Untrusted query, document content and model responses cannot supply identity or programmatic authorisation; tenant filtering precedes model context. Strict fields, citations, allowed action and independent approval checks constrain tool use. The single-use version-bound write and audit are atomic. The local demonstration uses random bearer identities, not enterprise SSO; do not expose it to the Internet. Pattern redaction is incomplete, lexical retrieval is intentionally basic, cited IDs do not prove answer grounding, the database is not tamper-proof, and a production deployment needs full authentication, RBAC, encrypted transport, durable storage, monitoring, adversarial evaluation, dependency review and operational security. No real customer data or external side effects.

## What the evaluation actually measures
The fixed fictional 12-case corpus includes five permitted queries, wrong-tenant requests, viewer role denial, wildcard/manager denial and unrelated/blank questions. It checks exact citation list, action and answer presence; output excludes raw query, evidence, and answer. Passing this dataset does not guarantee safety or correct answers for unfamiliar cases. The test suite separately exercises malformed responses, injection-like outputs, unauthorized approvals, expiry, replay, concurrency and rollback.

## Container and CI
```powershell
docker build -t safeops-ai:local .
docker run --rm --network none safeops-ai:local
```
The image runs the regression suite and offline evaluation as a non-root user without a published port. The laptop's direct build encountered a PyPI certificate verification failure. We preserved TLS checks and obtained the pinned Linux wheels through normal verified HTTPS on the host, substituting a local read-only wheel mount for the pip installation step. That isolated build and network-disabled container run passed 67/67 tests and 12/12 offline cases. GitHub Actions CI also passed on the initial private repository commit: 67/67 regression tests and 12/12 offline evaluation cases. See the [verified CI run](https://github.com/pfuley/safeops-ai/actions/runs/51235001205). Both Windows and Linux runs emitted two dependency deprecation warnings.
