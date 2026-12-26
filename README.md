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
- `post_call_hook.py`: Synchronous `verify(result, context)` hook that returns `ESCALATE` (`committed: False`) on mismatch instead of silent commit. `verify` may return a bool, or a dict with `ok`, `reason` and `evidence`, so the person who gets the escalation can see what was compared. A check that returns nothing usable, or raises, also escalates: a check that could not run is never treated as a pass.
- `dataranger_adapter.py`: Optional `verify` hook that checks the tool call's output against control totals recorded at the source, using [DataRanger](https://github.com/akshaysharma1088/dataranger) (MIT). Nothing in the core gate imports it. It needs `pip install dataranger` only if you use it, and you can swap in your own control-total source by writing a function with the same signature.
- `idempotency_ledger.py`: Crash-safe `PENDING -> COMMITTED` ledger keyed by `(workflow_run_id, step, payload_hash)`.

### Example: verify a tool call's output against source control totals

```python
from dataranger_adapter import dataranger_verify
from post_call_hook import run_with_reconciliation

context = {
    "expected": {
        "manifest_file": "control_totals.csv",   # recorded before the call
        "source": "payments source system",      # where the totals came from
        "ref_file": "customers.csv",
        "columns": {"key": "payment_id", "date": "booking_date",
                    "segment": "channel", "amount": "amount",
                    "reference": "customer_id"},
    }
}

outcome = run_with_reconciliation(execute_fn, dataranger_verify, payload, context)
# outcome["status"] is "COMMITTED", or "ESCALATE" with a reason and evidence
```

Record the control totals before the call, from a place the tool call cannot write to. If the agent can rebuild them from its own output, the comparison passes on damaged data. Missing expected values escalate.
