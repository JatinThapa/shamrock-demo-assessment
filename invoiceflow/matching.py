
"""Three-way match (FEAT-201). See docs/spec.md section 4."""

from collections import defaultdict
from decimal import Decimal


def three_way_match(bundle):
    invoice = bundle["invoice"]
    purchase_order = bundle.get("purchase_order")
    receipts = bundle.get("receipts") or []

    invoice_number = invoice.get("invoice_number")
    invoice_po = invoice.get("po_number")

    # Rule 1: A matching purchase order must exist.
    if (
        purchase_order is None
        or not invoice_po
        or purchase_order.get("po_number") != invoice_po
    ):
        return {
            "invoice_number": invoice_number,
            "status": "NO_PO",
            "lines": [],
        }

    # Rule 2: The PO must belong to the invoice vendor.
    if purchase_order.get("vendor_id") != invoice.get("vendor_id"):
        return {
            "invoice_number": invoice_number,
            "status": "VENDOR_MISMATCH",
            "lines": [],
        }

    # Index PO lines by SKU.
    po_by_sku = {
        line["sku"]: line
        for line in purchase_order.get("lines", [])
    }

    # Aggregate quantities invoiced for each SKU.
    # This handles the case where an invoice splits one SKU
    # across multiple lines.
    invoiced_qty_by_sku = defaultdict(Decimal)

    for item in invoice.get("line_items", []):
        invoiced_qty_by_sku[item["sku"]] += Decimal(
            str(item["quantity"])
        )

    # Aggregate received quantities for this PO only.
    received_qty_by_sku = defaultdict(Decimal)

    for receipt in receipts:
        if receipt.get("po_number") != invoice_po:
            continue

        for item in receipt.get("lines", []):
            received_qty_by_sku[item["sku"]] += Decimal(
                str(item["quantity_received"])
            )

    results = []

    # Evaluate every invoice line, preserving invoice order.
    for item in invoice.get("line_items", []):
        sku = item["sku"]
        po_line = po_by_sku.get(sku)

        # SKU does not exist on the PO.
        if po_line is None:
            results.append({
                "sku": sku,
                "status": "NOT_ON_PO",
                "reasons": ["NOT_ON_PO"],
            })
            continue

        reasons = []

        invoice_qty = invoiced_qty_by_sku[sku]
        po_qty = Decimal(str(po_line["quantity"]))
        received_qty = received_qty_by_sku[sku]

        # Quantity checks, in the specified order.
        if invoice_qty > po_qty:
            reasons.append("QTY_EXCEEDS_PO")

        if invoice_qty > received_qty:
            reasons.append("QTY_EXCEEDS_RECEIVED")

        # Price difference must be greater than 2%.
        invoice_price = Decimal(str(item["unit_price"]))
        po_price = Decimal(str(po_line["unit_price"]))

        price_difference = abs(invoice_price - po_price)
        allowed_difference = abs(po_price) * Decimal("0.02")

        if price_difference > allowed_difference:
            reasons.append("PRICE_VARIANCE")

        # Determine the individual line status.
        if "QTY_EXCEEDS_PO" in reasons or "QTY_EXCEEDS_RECEIVED" in reasons:
            line_status = "QTY_VARIANCE"
        elif "PRICE_VARIANCE" in reasons:
            line_status = "PRICE_VARIANCE"
        else:
            line_status = "MATCHED"

        results.append({
            "sku": sku,
            "status": line_status,
            "reasons": reasons,
        })

    # Overall status is based on every invoice line.
    overall_status = (
        "MATCHED"
        if all(line["status"] == "MATCHED" for line in results)
        else "EXCEPTION"
    )

    return {
        "invoice_number": invoice_number,
        "status": overall_status,
        "lines": results,
    }
