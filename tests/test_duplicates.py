from invoiceflow.duplicates import find_duplicates


def test_identical_numbers_are_duplicates():
    invoices = [
        {"invoice_number": "INV-1", "vendor_id": "V001"},
        {"invoice_number": "INV-2", "vendor_id": "V001"},
        {"invoice_number": "INV-1", "vendor_id": "V001"},
    ]
    assert find_duplicates(invoices) == {"duplicate_groups": [["INV-1", "INV-1"]]}


def test_different_formats_are_duplicates():
    invoices = [
        {"invoice_number": "INV-0042", "vendor_id": "V001"},
        {"invoice_number": "inv 0042", "vendor_id": "V001"},
        {"invoice_number": "INV/0042", "vendor_id": "V001"},
    ]

    assert find_duplicates(invoices) == {
        "duplicate_groups": [["INV-0042", "inv 0042", "INV/0042"]]
    }


def test_different_vendors_are_not_duplicates():
    invoices = [
        {"invoice_number": "INV-0042", "vendor_id": "V001"},
        {"invoice_number": "inv 0042", "vendor_id": "V002"},
    ]

    assert find_duplicates(invoices) == {"duplicate_groups": []}


def test_duplicate_group_order_is_preserved():
    invoices = [
        {"invoice_number": "A-1", "vendor_id": "V001"},
        {"invoice_number": "B-1", "vendor_id": "V001"},
        {"invoice_number": "B 1", "vendor_id": "V001"},
        {"invoice_number": "A 1", "vendor_id": "V001"},
    ]

    assert find_duplicates(invoices) == {
        "duplicate_groups": [
            ["A-1", "A 1"],
            ["B-1", "B 1"],
        ]
    }

