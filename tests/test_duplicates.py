from invoiceflow.duplicates import find_duplicates


def test_identical_numbers_are_duplicates():
    invoices = [
        {"invoice_number": "INV-1", "vendor_id": "V001"},
        {"invoice_number": "INV-2", "vendor_id": "V001"},
        {"invoice_number": "INV-1", "vendor_id": "V001"},
    ]
    assert find_duplicates(invoices) == {"duplicate_groups": [["INV-1", "INV-1"]]}
