from post_call_hook import run_with_reconciliation


def execute(payload):
    return {"rows_written": payload["rows"]}


def test_bool_true_commits():
    out = run_with_reconciliation(execute, lambda result, context: True, {"rows": 3}, {})
    assert out["status"] == "COMMITTED"
    assert out["committed"] is True
    assert out["result"] == {"rows_written": 3}


def test_bool_false_escalates():
    out = run_with_reconciliation(execute, lambda result, context: False, {"rows": 3}, {})
    assert out["status"] == "ESCALATE"
    assert out["committed"] is False
    assert out["reason"] == "Post-call reconciliation mismatch"


def test_dict_verdict_carries_reason_and_evidence():
    def verify(result, context):
        return {
            "ok": False,
            "reason": "row count is short",
            "evidence": {"expected": context["expected_rows"], "observed": result["rows_written"]},
        }

    out = run_with_reconciliation(execute, verify, {"rows": 3}, {"expected_rows": 5})
    assert out["status"] == "ESCALATE"
    assert out["reason"] == "row count is short"
    assert out["evidence"] == {"expected": 5, "observed": 3}


def test_dict_verdict_ok_commits():
    out = run_with_reconciliation(
        execute, lambda result, context: {"ok": True, "evidence": {"rows": 3}}, {"rows": 3}, {}
    )
    assert out["committed"] is True


def test_no_verdict_is_not_a_pass():
    out = run_with_reconciliation(execute, lambda result, context: None, {"rows": 3}, {})
    assert out["status"] == "ESCALATE"
    assert out["committed"] is False


def test_truthy_value_is_not_a_pass():
    out = run_with_reconciliation(execute, lambda result, context: "looks fine", {"rows": 3}, {})
    assert out["committed"] is False


def test_error_in_verify_escalates():
    def verify(result, context):
        raise KeyError("expected")

    out = run_with_reconciliation(execute, verify, {"rows": 3}, {})
    assert out["status"] == "ESCALATE"
    assert out["committed"] is False
    assert "KeyError" in out["reason"]
