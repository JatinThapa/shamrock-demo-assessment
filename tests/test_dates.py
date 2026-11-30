from invoiceflow.dates import compute_due_date


def test_us_vendor_net30():
    invoice = {"invoice_number": "LH-9", "vendor_id": "V007", "invoice_date": "03/14/2026"}
    assert compute_due_date(invoice)["due_date"] == "2026-04-13"
