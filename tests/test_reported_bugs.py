"""Reproductions added by the on-call engineer. These fail today."""
from invoiceflow.dates import compute_due_date
from invoiceflow.money import compute_totals


def test_bug101_vendor_printed_tax(sample):
    result = compute_totals(sample("bug101_invoice.json"))
    assert result["tax"] == "0.13"
    assert result["total"] == "2.63"


def test_bug103_december_invoice_does_not_crash(sample):
    result = compute_due_date(sample("bug103_jaintia_dec.json"))
    assert result["due_date"] == "2027-01-30"
