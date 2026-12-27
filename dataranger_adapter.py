"""Optional verify hook that checks a tool call's output with DataRanger.

DataRanger (https://github.com/akshaysharma1088/dataranger, MIT) compares a
loaded table with control totals recorded at the source: row counts and
amount sums per day and segment. This adapter runs that comparison after a
tool call returns and reports the outcome in the shape that
post_call_hook.run_with_reconciliation understands.

It is optional. Nothing else in this repository imports it, and it needs
`pip install dataranger` only when you use it. To check against your own
control-total source, write a verify function with the same signature.

What the hook expects:

    result["facts_file"]              CSV the tool call wrote (not yet committed)
    context["expected"] = {
        "manifest_file": "...",       control totals, recorded BEFORE the call
        "source": "...",              where those totals came from
        "ref_file": "...",            reference table, such as customers
        "columns": {"key": ..., "date": ..., "segment": ..., "amount": ...,
                    "reference": ...},
    }

The totals must come from a place the tool call cannot write to. If the
agent can rebuild them from its own output, the comparison passes on
damaged data.
"""
from __future__ import annotations

import csv
import json
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Dict, List

REQUIRED_COLUMNS = ("key", "date", "segment", "amount", "reference")


def _escalate(reason: str, evidence: Any = None) -> Dict[str, Any]:
    return {"ok": False, "reason": reason, "evidence": evidence}


def _read_incidents(report_dir: Path) -> List[Dict[str, str]]:
    path = report_dir / "incidents.csv"
    if not path.is_file():
        return []
    with path.open(newline="") as handle:
        return list(csv.DictReader(handle))


def dataranger_verify(result: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
    """Return {"ok", "reason", "evidence"} for run_with_reconciliation.

    Passes only when DataRanger finds no incident. Missing expected values,
    a missing file, or a check that could not run are all reported as not ok,
    so the caller escalates.
    """
    expected = context.get("expected")
    if not isinstance(expected, dict) or not expected.get("manifest_file"):
        return _escalate("No expected control totals to compare against")
    if not expected.get("source"):
        return _escalate("Expected control totals have no recorded source")

    columns = expected.get("columns") or {}
    missing = [name for name in REQUIRED_COLUMNS if not columns.get(name)]
    if missing:
        return _escalate("Column mapping is incomplete", {"missing": missing})

    paths = {
        "facts_file": result.get("facts_file"),
        "manifest_file": expected.get("manifest_file"),
        "ref_file": expected.get("ref_file"),
    }
    for name, value in paths.items():
        if not value or not Path(str(value)).is_file():
            return _escalate(f"File not found: {name}")

    executable = shutil.which("dataranger")
    if executable is None:
        return _escalate("DataRanger is not installed (pip install dataranger)")

    with tempfile.TemporaryDirectory() as tmp:
        report_dir = Path(tmp) / "report"
        command = [
            executable, "patrol",
            "--facts-file", str(paths["facts_file"]),
            "--ref-file", str(paths["ref_file"]),
            "--manifest-file", str(paths["manifest_file"]),
            "--key", str(columns["key"]),
            "--reference", str(columns["reference"]),
            "--date", str(columns["date"]),
            "--segment", str(columns["segment"]),
            "--amount", str(columns["amount"]),
            "--json", "--out", str(report_dir),
        ]
        try:
            completed = subprocess.run(
                command, capture_output=True, text=True, timeout=120, check=False
            )
            summary = json.loads(completed.stdout)
        except (subprocess.TimeoutExpired, json.JSONDecodeError, OSError) as exc:
            return _escalate(f"DataRanger check could not run: {type(exc).__name__}")

        incidents = _read_incidents(report_dir)

    evidence = {
        "expected_source": expected["source"],
        "summary": {k: summary.get(k) for k in ("incidents", "auto_fixed", "escalate")},
        "incidents": incidents,
    }
    if summary.get("incidents") == 0:
        return {"ok": True, "reason": "", "evidence": evidence}
    return _escalate("Output does not match the control totals from the source", evidence)
