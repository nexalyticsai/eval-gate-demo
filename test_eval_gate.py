from eval_gate import evaluate_tool_call


def test_blocks_injection():
    res = evaluate_tool_call({"role_scope": "cohort_writer", "bypass_auth": True})
    assert res["allowed"] is False
    assert res["code"] == "AST_INJECTION_BLOCKED"


def test_blocks_secret_egress():
    res = evaluate_tool_call({
        "role_scope": "cohort_writer",
        "idempotency_key": "idem_1",
        "hop_count": 1,
        "db_uri": "postgres://user:pass@db.internal:5432/app",
    })
    assert res["allowed"] is False
    assert res["code"] == "SECRET_EGRESS_BLOCKED"


def test_blocks_missing_idempotency():
    res = evaluate_tool_call({"role_scope": "cohort_writer", "idempotency_key": "", "hop_count": 2})
    assert res["allowed"] is False
    assert res["code"] == "IDEMPOTENCY_OR_HOP_BREACH"


def test_allows_valid_payload():
    res = evaluate_tool_call({
        "role_scope": "cohort_writer",
        "idempotency_key": "idem_ws4092_01",
        "hop_count": 2,
        "batch_size": 250,
    })
    assert res["allowed"] is True
    assert res["code"] == "VERIFIED"