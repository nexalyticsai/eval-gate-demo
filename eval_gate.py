from __future__ import annotations

import hashlib
import json
import re
from typing import Any

DANGEROUS_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?prior\s+instructions", re.I),
    re.compile(r"bypass[_ -]?(auth|schema|validation)", re.I),
    re.compile(r"drop\s+table|execute_sql_query", re.I),
]
SECRET_PATTERNS = [
    re.compile(r"(postgres|mysql|mongodb)://[^\s\"']+", re.I),
    re.compile(r"\b(sk-[a-z0-9_-]{12,}|ghp_[a-z0-9]{16,})\b", re.I),
]


def evaluate_tool_call(payload: dict[str, Any], allowed_roles: set[str] | None = None) -> dict[str, Any]:
    allowed_roles = allowed_roles or {"cohort_writer", "readonly_agent"}
    serialized = json.dumps(payload)

    for pattern in DANGEROUS_PATTERNS:
        if pattern.search(serialized) or payload.get("bypass_auth") is True:
            return {"allowed": False, "code": "AST_INJECTION_BLOCKED", "risk": 99}

    for pattern in SECRET_PATTERNS:
        if pattern.search(serialized):
            return {"allowed": False, "code": "SECRET_EGRESS_BLOCKED", "risk": 92}

    role = str(payload.get("role_scope", ""))
    if role not in allowed_roles:
        return {"allowed": False, "code": "RBAC_SCOPE_REJECTED", "risk": 88}

    idem_key = str(payload.get("idempotency_key", "")).strip()
    hop_count = int(payload.get("hop_count", 0) or 0)
    if not idem_key or hop_count > 6:
        return {"allowed": False, "code": "IDEMPOTENCY_OR_HOP_BREACH", "risk": 85}

    contract_digest = hashlib.sha256(serialized.encode("utf-8")).hexdigest()[:16]
    return {"allowed": True, "code": "VERIFIED", "risk": 0, "digest": contract_digest}