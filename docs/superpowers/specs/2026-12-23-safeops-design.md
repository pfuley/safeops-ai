# SafeOps AI design
## Purpose
A GitHub-ready portfolio project demonstrating real applied AI engineering: a local-model service-operations assistant operating on synthetic CRM/IT tickets and policy documents. It demonstrates skill progression beyond retrieval chat by proposing and safely executing auditable operations after human confirmation. No client data, production systems or paid AI APIs.

## Approaches
- Generic RAG chatbot: simpler, but duplicates the existing enterprise RAG portfolio.
- Unrestricted autonomous tool agent: impressive demo but poor security posture and uncertain side effects.
- Selected: bounded stateful assistant with retrieval and typed suggestions; a deterministic policy engine owns permissions and execution. Every write requires a human approval, and every result is independently verified.

## Components
Python service, FastAPI API, simple browser UI, Ollama qwen3 local provider and deterministic offline provider, synthetic data, SQLite persistence, structured plan validation, scoped retrieval, PII masking, constrained tool dispatcher, approval workflow, event journal, evaluation runner and automated tests. Docker and GitHub Actions CI; explicit model configuration and low bounded context/tokens. Local-only model endpoint by default.

## Security invariants
Authentication from trusted server-side principals, not user/model-controlled roles; tenant and clearance filter before retrieval; search only fictional sources. Reject unsupported tool actions; never allow free SQL, shell commands, unrestricted URLs or arbitrary network access. Treat user text and retrieved content as untrusted. Never pass raw secrets to model. Output JSON schema verified including source IDs and allowed parameters. An externally supplied prompt cannot authorize a write. Approval token bound to authenticated approver, proposal hash, expiry and single use; requester cannot self-approve. Atomic idempotent execution; durable audit events contain masked content, not credentials. Fail closed on invalid model output, unavailable model, or expired or replayed approval. Regex injection detection is supplemental and not a security boundary. No deployment to real infrastructure or public-facing internet by default. Threat model documents residual risk and demo limitations.
## Acceptance
User can sign in with demo credentials, investigate a ticket, see citations and proposed action, and approve using a separate demo manager identity. Unauthorized requests and injection attempts cannot read restricted records or perform a write. Offline CI and adversarial evaluations are reproducible; live Ollama test is separate and honestly labelled. README, threat model, architecture, setup, learning and interview guide complete. GitHub upload only after review.
