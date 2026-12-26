from typing import Any, Callable, Dict


def run_with_reconciliation(
    execute_fn: Callable[[Dict[str, Any]], Dict[str, Any]],
    verify_fn: Callable[[Dict[str, Any], Dict[str, Any]], bool],
    payload: Dict[str, Any],
    context: Dict[str, Any],
) -> Dict[str, Any]:
    """Run a tool call and verify post-call invariants before committing."""
    result = execute_fn(payload)

    if not verify_fn(result, context):
        return {
            "status": "ESCALATE",
            "committed": False,
            "reason": "Post-call reconciliation mismatch",
            "result_preview": result,
        }

    return {
        "status": "COMMITTED",
        "committed": True,
        "result": result,
    }
