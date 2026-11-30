
"""Invoice date parsing and due-date calculation. See docs/spec.md section 3."""
from calendar import monthrange
from datetime import date, datetime, timedelta

from .vendors import get_vendor


DATE_FORMATS = {
    "DD/MM/YYYY": "%d/%m/%Y",
    "MM/DD/YYYY": "%m/%d/%Y",
    "DD-MMM-YYYY": "%d-%b-%Y",
}


def parse_invoice_date(raw, vendor):
    raw = raw.strip()

    # ISO dates are always accepted.
    try:
        return date.fromisoformat(raw)
    except ValueError:
        pass

    # Convert the vendor's configured format into Python format codes.
    vendor_format = vendor["date_format"]
    python_format = DATE_FORMATS.get(vendor_format)

    if python_format is None:
        raise ValueError(f"Unsupported date format {vendor_format!r}")

    try:
        return datetime.strptime(raw, python_format).date()
    except ValueError:
        raise ValueError(
            f"Unrecognised date {raw!r} for vendor {vendor['vendor_id']}"
        ) from None


def end_of_month(d):
    last_day = monthrange(d.year, d.month)[1]
    return date(d.year, d.month, last_day)


def compute_due_date(invoice):
    vendor = get_vendor(invoice["vendor_id"])
    invoice_date = parse_invoice_date(invoice["invoice_date"], vendor)
    terms = invoice.get("payment_terms") or vendor["default_terms"]

    if terms.startswith("NET"):
        due = invoice_date + timedelta(days=int(terms[3:]))
    elif terms.startswith("EOM"):
        due = end_of_month(invoice_date) + timedelta(days=int(terms[3:]))
    else:
        raise ValueError(f"Unknown payment terms {terms!r}")

    return {
        "invoice_number": invoice.get("invoice_number"),
        "invoice_date": invoice_date.isoformat(),
        "due_date": due.isoformat(),
    }
