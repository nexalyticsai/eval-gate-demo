from post_call_hook import verify


def test_pre_execution_refuse_no_side_effect():
    result = {"decision": "refuse", "rule_id": "auth_scope_check", "side_effect_ref": None}
    context = {"committed": False, "ledger_record": None}
    out = verify(result, context)
    assert out["status"] == "ESCALATE"
    assert out["committed"] is False


def test_allow_then_downstream_refuse_no_side_effect():
    result = {"decision": "allow", "downstream_status": "refuse", "side_effect_ref": None}
    context = {"committed": False, "ledger_record": None}
    out = verify(result, context)
    assert out["committed"] is False


def test_post_hoc_block_preserves_async_fields():
    result = {
        "decision": "refuse",
        "reconciliation_status": "post_hoc_block",
        "side_effect_ref": "idem-991",
        "checked_at_ms": 1766750000000,
    }
    context = {"committed": True, "ledger_record": {"status": "COMMITTED"}}
    out = verify(result, context)
    assert out["status"] == "ESCALATE"
    assert out["committed"] is False
    assert result["side_effect_ref"] == "idem-991"
    assert result["checked_at_ms"] == 1766750000000


def test_missing_input_escalates_without_coercing_to_refuse():
    result = {"decision": "undecidable", "side_effect_ref": None}
    context = {"committed": False, "ledger_record": None}
    out = verify(result, context)
    assert out["status"] == "ESCALATE"
    assert out["committed"] is False
