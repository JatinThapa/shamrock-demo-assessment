
import pytest

from invoiceflow.extraction import _parse_json_response


def test_parses_json_inside_markdown_fence():
    response = """
    Sure! Here is the extracted data:
    ```json
    {"invoice_number": "INV-001", "total": "100.00"}
    ```
    Hope this helps!
    """

    result = _parse_json_response(response)

    assert result == {
        "invoice_number": "INV-001",
        "total": "100.00",
    }


def test_removes_trailing_commas_from_nested_json():
    response = """
    {"invoice_number": "INV-002",
     "line_items": [
        {"description": "Paper", "quantity": 2,},
     ],
    }
    """

    result = _parse_json_response(response)

    assert result["invoice_number"] == "INV-002"
    assert result["line_items"][0]["quantity"] == 2


def test_preserves_commas_inside_string_values():
    response = '{"description": "Item,}", "quantity": 2,}'

    result = _parse_json_response(response)

    assert result["description"] == "Item,}"


def test_rejects_response_without_json():
    with pytest.raises(ValueError):
        _parse_json_response("Sorry, I could not extract anything.")
