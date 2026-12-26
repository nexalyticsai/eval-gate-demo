import hashlib
import json
from typing import Any, Dict

LEDGER: Dict[str, Dict[str, Any]] = {}


def make_idempotency_key(workflow_run_id: str, step: str, payload: Dict[str, Any]) -> str:
    raw = f"{workflow_run_id}:{step}:{json.dumps(payload, sort_keys=True)}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def begin_step(key: str) -> str:
    if key in LEDGER:
        return LEDGER[key]["status"]
    LEDGER[key] = {"status": "PENDING"}
    return "NEW"


def commit_step(key: str, result: Dict[str, Any]) -> None:
    LEDGER[key] = {"status": "COMMITTED", "result": result}
