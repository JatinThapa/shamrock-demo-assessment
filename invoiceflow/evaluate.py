
"""Extraction evaluation against the labelled email dataset."""

import json
from pathlib import Path

from .extraction import extract_invoice


FIELDS = (
    "invoice_number",
    "vendor_name",
    "invoice_date",
    "po_number",
    "currency",
    "total",
    "line_items",
)


def _metric(correct, total):
    return {
        "correct": correct,
        "total": total,
        "accuracy_percent": (
            round(correct * 100 / total, 2) if total else 0.0
        ),
    }


def run_eval(emails_dir):
    """Evaluate extraction results against labels.json."""

    emails_path = Path(emails_dir)
    labels_path = emails_path / "labels.json"

    if not labels_path.is_file():
        raise FileNotFoundError(
            f"Could not find evaluation labels: {labels_path}"
        )

    labels = json.loads(labels_path.read_text(encoding="utf-8"))

    if not isinstance(labels, dict) or not labels:
        raise ValueError("Evaluation labels must be a non-empty JSON object")

    counts = {
        "status": {"correct": 0, "total": 0},
        **{
            field: {"correct": 0, "total": 0}
            for field in FIELDS
        },
    }

    mismatches = []

    for email_id, expected in labels.items():
        email_path = emails_path / f"{email_id}.eml"

        if not email_path.is_file():
            mismatches.append({
                "email": email_id,
                "field": "email",
                "expected": "Email file exists",
                "actual": "Missing file",
            })
            continue

        email_text = email_path.read_text(encoding="utf-8")

        try:
            actual = extract_invoice(email_text)
        except Exception as exc:
            # Keep the evaluation running if one email fails.
            actual = {
                "status": "ERROR",
                "invoice": None,
                "reasons": [type(exc).__name__],
            }

        # Compare extraction status.
        expected_status = expected.get("status")
        actual_status = actual.get("status")

        counts["status"]["total"] += 1

        if actual_status == expected_status:
            counts["status"]["correct"] += 1
        else:
            mismatches.append({
                "email": email_id,
                "field": "status",
                "expected": expected_status,
                "actual": actual_status,
            })

        expected_invoice = expected.get("invoice")

        # NOT_INVOICE examples have no invoice fields to compare.
        if expected_invoice is None:
            continue

        actual_invoice = actual.get("invoice")
        if not isinstance(actual_invoice, dict):
            actual_invoice = {}

        for field in FIELDS:
            expected_value = expected_invoice.get(field)
            actual_value = actual_invoice.get(field)

            counts[field]["total"] += 1

            if actual_value == expected_value:
                counts[field]["correct"] += 1
            else:
                mismatches.append({
                    "email": email_id,
                    "field": field,
                    "expected": expected_value,
                    "actual": actual_value,
                })

    per_field_accuracy = {
        field: _metric(values["correct"], values["total"])
        for field, values in counts.items()
    }

    total_correct = sum(
        values["correct"] for values in counts.values()
    )
    total_comparisons = sum(
        values["total"] for values in counts.values()
    )

    return {
        "emails_evaluated": len(labels),
        "status_accuracy": per_field_accuracy.pop("status"),
        "overall_field_accuracy": _metric(
            total_correct, total_comparisons
        ),
        "per_field_accuracy": per_field_accuracy,
        "mismatches": mismatches,
    }
