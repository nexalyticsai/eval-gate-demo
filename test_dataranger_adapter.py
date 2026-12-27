import csv
import shutil
import subprocess

import pytest

from dataranger_adapter import dataranger_verify
from post_call_hook import run_with_reconciliation

HEADER = ["payment_id", "customer_id", "booking_date", "channel", "amount"]
COLUMNS = {
    "key": "payment_id",
    "date": "booking_date",
    "segment": "channel",
    "amount": "amount",
    "reference": "customer_id",
}

needs_dataranger = pytest.mark.skipif(
    shutil.which("dataranger") is None, reason="dataranger is not installed"
)


def write_csv(path, header, rows):
    with path.open("w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(header)
        writer.writerows(rows)


@pytest.fixture
def files(tmp_path):
    """Synthetic payments: a source file, its control totals, and a short load."""
    rows = []
    number = 1
    for day in ["2026-12-01", "2026-12-02", "2026-12-03"]:
        for i in range(12):
            rows.append([
                f"P{number:04d}", f"C{(number % 5) + 1:03d}", day,
                ["web", "branch"][i % 2], f"{10 + i:.2f}",
            ])
            number += 1

    source = tmp_path / "source.csv"
    write_csv(source, HEADER, rows)

    customers = tmp_path / "customers.csv"
    write_csv(customers, ["customer_id"], [[f"C{i:03d}"] for i in range(1, 6)])

    # The tool call "deduplicates" and drops two valid branch rows on Dec 2.
    dropped = [r for r in rows if r[2] == "2026-12-02" and r[3] == "branch"][:2]
    short_load = tmp_path / "short_load.csv"
    write_csv(short_load, HEADER, [r for r in rows if r not in dropped])

    totals = tmp_path / "control_totals.csv"
    subprocess.run(
        ["dataranger", "totals", "--facts-file", str(source), "--out", str(totals),
         "--date", "booking_date", "--segment", "channel", "--amount", "amount",
         "--key", "payment_id"],
        check=True, capture_output=True,
    )
    return {"source": source, "customers": customers, "short_load": short_load, "totals": totals}


def context_for(files):
    return {
        "expected": {
            "manifest_file": str(files["totals"]),
            "source": "source.csv, recorded before the call",
            "ref_file": str(files["customers"]),
            "columns": COLUMNS,
        }
    }


@needs_dataranger
def test_matching_output_commits(files):
    out = run_with_reconciliation(
        lambda payload: {"facts_file": str(files["source"])},
        dataranger_verify, {}, context_for(files),
    )
    assert out["status"] == "COMMITTED"
    assert out["committed"] is True


@needs_dataranger
def test_short_load_escalates_with_evidence(files):
    out = run_with_reconciliation(
        lambda payload: {"facts_file": str(files["short_load"])},
        dataranger_verify, {}, context_for(files),
    )
    assert out["status"] == "ESCALATE"
    assert out["committed"] is False
    assert out["evidence"]["expected_source"] == "source.csv, recorded before the call"
    assert out["evidence"]["summary"]["incidents"] == 1
    assert out["evidence"]["incidents"][0]["partition"] == "2026-12-02"


def test_missing_expected_values_escalate(tmp_path):
    out = run_with_reconciliation(
        lambda payload: {"facts_file": str(tmp_path / "anything.csv")},
        dataranger_verify, {}, {},
    )
    assert out["status"] == "ESCALATE"
    assert out["reason"] == "No expected control totals to compare against"


def test_totals_without_a_source_escalate(tmp_path):
    context = {"expected": {"manifest_file": str(tmp_path / "t.csv"), "columns": COLUMNS}}
    verdict = dataranger_verify({"facts_file": "x.csv"}, context)
    assert verdict["ok"] is False
    assert verdict["reason"] == "Expected control totals have no recorded source"


def test_missing_file_escalates(tmp_path):
    context = {
        "expected": {
            "manifest_file": str(tmp_path / "missing.csv"),
            "source": "source system",
            "ref_file": str(tmp_path / "missing_ref.csv"),
            "columns": COLUMNS,
        }
    }
    verdict = dataranger_verify({"facts_file": str(tmp_path / "missing_facts.csv")}, context)
    assert verdict["ok"] is False
    assert verdict["reason"].startswith("File not found")
