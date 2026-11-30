from invoiceflow.money import compute_totals


def test_simple_invoice_totals():
    invoice = {"invoice_number": "X-1", "line_items": [
        {"quantity": "10", "unit_price": "180.00", "tax_rate": "0.18"}]}
    assert compute_totals(invoice) == {
        "invoice_number": "X-1", "subtotal": "1800.00", "tax": "324.00", "total": "2124.00"}
