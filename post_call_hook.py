from typing import Any, Callable, Dict, Optional, Tuple

Verdict = Any  # bool, or {"ok": bool, "reason": str, "evidence": Any}


def _read_verdict(verdict: Verdict) -> Tuple[bool, str, Optional[Any]]:
    """Turn what verify_fn returned into (ok, reason, evidence).

    A bare True or False keeps the original behaviour. A dict lets the check
    say why it failed and show what it compared. Anything else, including
    None, is treated as "could not verify" and is never a pass.
    """
    if verdict is True:
        return True, "", None
    if verdict is False:
        return False, "Post-call reconciliation mismatch", None
    if isinstance(verdict, dict) and isinstance(verdict.get("ok"), bool):
        if verdict["ok"]:
            return True, "", verdict.get("evidence")
        reason = str(verdict.get("reason") or "Post-call reconciliation mismatch")
        return False, reason, verdict.get("evidence")
    return False, "Post-call verification returned no usable verdict", None


def run_with_reconciliation(
    execute_fn: Callable[[Dict[str, Any]], Dict[str, Any]],
    verify_fn: Callable[[Dict[str, Any], Dict[str, Any]], Verdict],
    payload: Dict[str, Any],
    context: Dict[str, Any],
) -> Dict[str, Any]:
    """Run a tool call and verify post-call invariants before committing.

    verify_fn(result, context) may return a bool, or a dict with the keys
    "ok", "reason" and "evidence". The call is committed only on a clear pass.
    A mismatch, an unusable verdict, or an error inside verify_fn all return
    ESCALATE with committed False, so a check that could not run is never
    mistaken for a check that passed.
    """
    result = execute_fn(payload)

    try:
        verdict = verify_fn(result, context)
    except Exception as exc:  # fail closed: an error is not a pass
        verdict = {
            "ok": False,
            "reason": f"Post-call verification failed to run: {type(exc).__name__}",
            "evidence": None,
        }

    ok, reason, evidence = _read_verdict(verdict)

    if not ok:
        return {
            "status": "ESCALATE",
            "committed": False,
            "reason": reason,
            "evidence": evidence,
            "result_preview": result,
        }

    return {
        "status": "COMMITTED",
        "committed": True,
        "result": result,
    }
