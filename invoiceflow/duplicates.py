"""Duplicate invoice detection. See docs/spec.md section 2."""


def normalise_invoice_number(number):
    return "".join(
        char for char in number.upper() if char.isalnum()
    )


def find_duplicates(invoices):
    groups = {}
    order = []
    for inv in invoices:
        key = (inv["vendor_id"], normalise_invoice_number(inv["invoice_number"]))
        if key not in groups:
            groups[key] = []
            order.append(key)
        groups[key].append(inv["invoice_number"])
    return {"duplicate_groups": [groups[k] for k in order if len(groups[k]) > 1]}
