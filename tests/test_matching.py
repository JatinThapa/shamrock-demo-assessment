
import json
from pathlib import Path

from invoiceflow.matching import three_way_match


SAMPLES_DIR = Path(__file__).resolve().parents[1] / "data" / "samples"


def load_sample(filename):
    path = SAMPLES_DIR / filename
    return json.loads(path.read_text(encoding="utf-8"))


def test_match_ok_sample():
    result = three_way_match(load_sample("match_ok.json"))

    assert result == {
        "invoice_number": "INV-2026-0042",
        "status": "MATCHED",
        "lines": [
            {"sku": "PAPER-A4", "status": "MATCHED", "reasons": []},
            {"sku": "PEN-50", "status": "MATCHED", "reasons": []},
        ],
    }


def test_match_exception_sample():
    result = three_way_match(load_sample("match_exception.json"))

    assert result == {
        "invoice_number": "UE/2026/131",
        "status": "EXCEPTION",
        "lines": [
            {
                "sku": "LED-20W",
                "status": "QTY_VARIANCE",
                "reasons": ["QTY_EXCEEDS_RECEIVED"],
            },
            {
                "sku": "EXT-6",
                "status": "PRICE_VARIANCE",
                "reasons": ["PRICE_VARIANCE"],
            },
            {
                "sku": "CAT6-10",
                "status": "NOT_ON_PO",
                "reasons": ["NOT_ON_PO"],
            },
        ],
    }


def test_missing_po_sample():
    result = three_way_match(load_sample("match_no_po.json"))

    assert result == {
        "invoice_number": "BL-77",
        "status": "NO_PO",
        "lines": [],
    }


def test_repeated_sku_quantities_are_aggregated():
    bundle = {
        "invoice": {
            "invoice_number": "INV-REPEAT",
            "vendor_id": "V001",
            "po_number": "PO-1",
            "line_items": [
                {"sku": "PAPER-A4", "quantity": "6", "unit_price": "10.00"},
                {"sku": "PAPER-A4", "quantity": "6", "unit_price": "10.00"},
            ],
        },
        "purchase_order": {
            "po_number": "PO-1",
            "vendor_id": "V001",
            "lines": [
                {"sku": "PAPER-A4", "quantity": "10", "unit_price": "10.00"}
            ],
        },
        "receipts": [
            {
                "po_number": "PO-1",
                "lines": [
                    {"sku": "PAPER-A4", "quantity_received": "10"}
                ],
            }
        ],
    }

    result = three_way_match(bundle)

    assert result["status"] == "EXCEPTION"
    assert result["lines"] == [
        {
            "sku": "PAPER-A4",
            "status": "QTY_VARIANCE",
            "reasons": ["QTY_EXCEEDS_PO", "QTY_EXCEEDS_RECEIVED"],
        },
        {
            "sku": "PAPER-A4",
            "status": "QTY_VARIANCE",
            "reasons": ["QTY_EXCEEDS_PO", "QTY_EXCEEDS_RECEIVED"],
        },
    ]


def test_exactly_two_percent_price_difference_is_accepted():
    bundle = {
        "invoice": {
            "invoice_number": "INV-PRICE",
            "vendor_id": "V001",
            "po_number": "PO-2",
            "line_items": [
                {"sku": "ITEM-1", "quantity": "1", "unit_price": "102.00"}
            ],
        },
        "purchase_order": {
            "po_number": "PO-2",
            "vendor_id": "V001",
            "lines": [
                {"sku": "ITEM-1", "quantity": "1", "unit_price": "100.00"}
            ],
        },
        "receipts": [
            {
                "po_number": "PO-2",
                "lines": [
                    {"sku": "ITEM-1", "quantity_received": "1"}
                ],
            }
        ],
    }

    result = three_way_match(bundle)

    assert result["status"] == "MATCHED"
    assert result["lines"] == [
        {"sku": "ITEM-1", "status": "MATCHED", "reasons": []}
    ]
