# SafeOps AI repository coding guide

This guide adapts the principles distilled from Andrej Karpathy's observations on coding-agent pitfalls in the community repository https://github.com/multica-ai/andrej-karpathy-skills. It is not a claim that Karpathy authored this particular guide. The SafeOps Modelfile incorporates these principles in its runtime instructions; the local coding workflow actually supplies them to Ollama. A basic Ollama model does not automatically read AGENTS.md.

## Four development principles
1. Identify requirements, uncertainty, and assumptions up front; check the relevant interfaces or ask a targeted question rather than inventing a missing fact.
2. Implement the smallest behavior needed for a passing, meaningful test; avoid new abstractions, dependencies, flags or features without a concrete reason.
3. Scope edits tightly to the requested behavior. Preserve the existing contract, style, unrelated modules, and user work. Review the diff rather than rewriting the project.
4. Convert each task into an observable check. First reproduce the issue, then implement the fix, run the targeted and entire regression suites, and record the result.

## Safety requirements specific to SafeOps
- A model output is untrusted data. Never grant model-generated text authority, execute arbitrary shell commands or call unknown tools.
- Use synthetic fixtures only. Keep credentials, private data, raw model logs and local SQLite files out of Git.
- Treat searches and retrieved documents as untrusted inputs. Filter by trusted tenant and role before exposing evidence.
- Enforce input schemas, allowlists, approval scope, expiry and idempotence in deterministic code, not a prompt.
- Verify outputs against real tests, including malicious and malformed inputs. Never skip or weaken tests merely to achieve a green run.
- Prefer local Ollama for generated code, keep functions small, and ask for complete candidate source. A reviewer must inspect the candidate before applying it.
- Separate fixtures and unverified outputs from the shipped product; never publish secrets or claim production readiness.
