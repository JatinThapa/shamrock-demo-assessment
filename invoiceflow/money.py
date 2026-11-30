
"""Invoice totals. See docs/spec.md section 1."""
from decimal import Decimal, ROUND_HALF_UP


CENT = Decimal("0.01")


def line_subtotal(item):
    quantity = Decimal(str(item["quantity"]))
    unit_price = Decimal(str(item["unit_price"]))
    return quantity * unit_price


def line_tax(item):
    tax_rate = Decimal(str(item.get("tax_rate", "0")))
    return (line_subtotal(item) * tax_rate).quantize(
        CENT, rounding=ROUND_HALF_UP
    )


def compute_totals(invoice):
    items = invoice.get("line_items", [])

    subtotal = sum(
        (line_subtotal(item) for item in items),
        Decimal("0")
    ).quantize(CENT, rounding=ROUND_HALF_UP)

    tax = sum(
        (line_tax(item) for item in items),
        Decimal("0")
    )

    total = subtotal + tax

    return {
        "invoice_number": invoice.get("invoice_number"),
        "subtotal": f"{subtotal:.2f}",
        "tax": f"{tax:.2f}",
        "total": f"{total:.2f}",
    }
