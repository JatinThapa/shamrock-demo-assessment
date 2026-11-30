"""Invoice totals. See docs/spec.md section 1."""


def line_subtotal(item):
    return float(item["quantity"]) * float(item["unit_price"])


def line_tax(item):
    return round(line_subtotal(item) * float(item.get("tax_rate", 0)), 2)


def compute_totals(invoice):
    items = invoice.get("line_items", [])
    subtotal = round(sum(line_subtotal(i) for i in items), 2)
    tax = round(sum(line_tax(i) for i in items), 2)
    total = subtotal + tax
    return {
        "invoice_number": invoice.get("invoice_number"),
        "subtotal": f"{subtotal:.2f}",
        "tax": f"{tax:.2f}",
        "total": f"{total:.2f}",
    }
