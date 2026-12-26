# eval-gate-demo

![CI](https://github.com/nexalyticsai/eval-gate-demo/actions/workflows/ci.yml/badge.svg)
![Python](https://img.shields.io/badge/python-3.11%2B-blue)
![Latency](https://img.shields.io/badge/validation-%3C5ms-00ffaa)

Minimal deterministic pre-execution guardrail & schema validation demo for **Nexalytics AI** — intercepts malformed, unsafe, or out-of-scope AI agent tool calls in sub-5ms with zero external LLM judge calls.

- **Live AST Sandbox:** [https://nexalytics-ai-eta.vercel.app/#sandbox](https://nexalytics-ai-eta.vercel.app/#sandbox)
- **Architecture & 7-Day POC Hub:** [https://shine-rayon-459.notion.site/Nexalytics-AI-Architecture-7-Day-POC-Hub-3e6b247e791b80eaa94ef0f426086dac](https://shine-rayon-459.notion.site/Nexalytics-AI-Architecture-7-Day-POC-Hub-3e6b247e791b80eaa94ef0f426086dac)
- **Direct Async Desk / Invoices:** `nexalytics.ai@gmail.com`

---

## What It Checks

- **AST / Injection Guard:** Blocks prompt overrides and unauthorized tool execution (`bypass_auth`, SQL/destructive patterns).
- **Secret / PII Egress Firewall:** Intercepts database URIs (`postgres://`, `mysql://`, `mongodb://`) and live API tokens (`sk-...`, `ghp_...`) before tool dispatch.
- **RBAC Scope Enforcement:** Rejects tool calls outside explicitly allowed role scopes.
- **Idempotency & Hop Cap:** Prevents duplicate writes and runaway multi-agent retry loops (`hop_count > 6`).

---

## Project Structure

```text
eval-gate-demo/
├── eval_gate.py              # Deterministic pre-execution guardrail function
├── test_eval_gate.py         # Pytest suite (4 deterministic test cases)
├── .github/workflows/ci.yml  # Automated GitHub Actions test runner
└── README.md
```

## Post-Call & Crash-Safe Extensions
- `post_call_hook.py`: Synchronous `verify(result, context)` hook that returns `ESCALATE` (`committed: False`) on mismatch instead of silent commit.
- `idempotency_ledger.py`: Crash-safe `PENDING -> COMMITTED` ledger keyed by `(workflow_run_id, step, payload_hash)`.
