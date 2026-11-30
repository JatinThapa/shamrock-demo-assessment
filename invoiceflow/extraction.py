
"""Invoice extraction from vendor emails (FEAT-202)."""

import json
import re
import time
from datetime import date, datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from .llm.mock_llm import (
    complete,
    RateLimitError,
    ServiceUnavailableError,
)
from .vendors import load_vendors


CENT = Decimal("0.01")
MAX_ATTEMPTS = 4

DATE_FORMATS = {
    "DD/MM/YYYY": "%d/%m/%Y",
    "MM/DD/YYYY": "%m/%d/%Y",
    "DD-MMM-YYYY": "%d-%b-%Y",
}


def _build_prompt(email_text):
    return """
You are an invoice extraction assistant for an accounts payable system.

Read the complete email, including its headers.

Determine whether it contains an actual supplier invoice.

For an invoice, return this exact JSON structure:

{
  "status": "OK",
  "invoice": {
    "invoice_number": "string or null",
    "vendor_name": "string or null",
    "invoice_date": "YYYY-MM-DD or null",
    "po_number": "string or null",
    "currency": "INR",
    "total": "decimal string or null",
    "line_items": [
      {
        "description": "string",
        "quantity": "decimal string",
        "unit_price": "decimal string"
      }
    ]
  },
  "reasons": []
}

For a non-invoice email, return exactly:
{
  "status": "NOT_INVOICE",
  "invoice": null,
  "reasons": ["NOT_INVOICE"]
}

Rules:
1. Return one valid JSON object only. No Markdown fences or explanations.
2. Use exactly the field names shown above.
3. Never invent missing information. Use null for missing values.
4. A missing PO number is allowed and must be null.
5. Convert dates to YYYY-MM-DD. Interpret dates using the vendor's
   date convention, not an assumed US convention.
6. Return total, quantity and unit_price as decimal strings, not numbers.
7. Preserve every invoice line item and its original description.
8. Missing invoice_number, invoice_date or total requires NEEDS_REVIEW.
9. A missing PO number alone does not require review.
10. Greetings, payment reminders and catalogues are NOT_INVOICE.
11. Do not mistake a reference to previous invoices in a reminder
    for an actual invoice.
12. Do not invent line items, invoice numbers, dates, PO numbers or totals.

The complete email follows:

""" + email_text



def _remove_trailing_commas(text):
    """Remove commas immediately before } or ], without changing strings."""
    result = []
    in_string = False
    escaped = False
    i = 0

    while i < len(text):
        char = text[i]

        if in_string:
            result.append(char)

            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False

        else:
            if char == '"':
                in_string = True
                result.append(char)

            elif char == ",":
                # Skip whitespace to inspect the next meaningful character.
                next_pos = i + 1
                while next_pos < len(text) and text[next_pos].isspace():
                    next_pos += 1

                # A comma immediately before a closing bracket is trailing.
                if next_pos < len(text) and text[next_pos] in "}]":
                    i += 1
                    continue

                result.append(char)

            else:
                result.append(char)

        i += 1

    return "".join(result)


def _parse_json_response(response):
    """Parse JSON despite surrounding prose, fences, or trailing commas."""
    if not isinstance(response, str) or not response.strip():
        raise ValueError("The model returned an empty response")

    decoder = json.JSONDecoder()

    for index, character in enumerate(response):
        if character != "{":
            continue

        candidate = _remove_trailing_commas(response[index:])

        try:
            data, _ = decoder.raw_decode(candidate)
        except json.JSONDecodeError:
            continue

        if isinstance(data, dict):
            return data

    raise ValueError("No valid JSON object found in model response")


def _request_extraction(email_text):
    """Call the mock LLM with retries for transient and malformed responses."""
    prompt = _build_prompt(email_text)
    last_error = None

    for attempt in range(MAX_ATTEMPTS):
        try:
            response = complete(prompt)
        except (RateLimitError, ServiceUnavailableError) as exc:
            last_error = exc

            if attempt == MAX_ATTEMPTS - 1:
                break

            delay = float(getattr(exc, "retry_after", 0.5) or 0.5)
            time.sleep(max(0, delay))
            continue

        try:
            return _parse_json_response(response)
        except ValueError as exc:
            last_error = exc

            if attempt == MAX_ATTEMPTS - 1:
                break

            prompt += (
                "\n\nYour previous response was not valid JSON. "
                "Try again and return exactly one valid JSON object."
            )

    raise ValueError(f"Unable to obtain valid extraction: {last_error}")


def _clean_text(value):
    if value is None:
        return None

    value = str(value).strip()
    return value or None


def _to_decimal(value):
    if value is None or isinstance(value, bool):
        return None

    try:
        result = Decimal(str(value).replace(",", "").strip())
        return result if result.is_finite() else None
    except (InvalidOperation, ValueError):
        return None


def _decimal_string(value):
    """Format a quantity or unit price without unnecessary trailing zeros."""
    decimal_value = _to_decimal(value)
    if decimal_value is None:
        return None

    result = format(decimal_value, "f")

    if "." in result:
        result = result.rstrip("0").rstrip(".")

    return result or "0"


def _money_string(value):
    decimal_value = _to_decimal(value)
    if decimal_value is None:
        return None

    return format(
        decimal_value.quantize(CENT, rounding=ROUND_HALF_UP),
        ".2f",
    )


def _price_string(value):
    """Keep up to four decimal places, with at least two."""
    decimal_value = _to_decimal(value)

    if decimal_value is None:
        return None

    rendered = format(decimal_value, "f")

    if "." not in rendered:
        return rendered + ".00"

    whole, fraction = rendered.split(".", 1)
    return whole + "." + fraction.ljust(2, "0")


def _find_vendor(vendor_name, email_text):
    """Find a vendor using its canonical name in the vendor master data."""
    vendors = load_vendors()

    if vendor_name:
        candidate = vendor_name.casefold()

        for vendor in vendors.values():
            known_name = vendor["name"].casefold()
            if candidate == known_name:
                return vendor

        for vendor in vendors.values():
            known_name = vendor["name"].casefold()
            if known_name in candidate or candidate in known_name:
                return vendor

    email_lower = email_text.casefold()

    for vendor in vendors.values():
        if vendor["name"].casefold() in email_lower:
            return vendor

    return None


def _normalise_date(raw_date, vendor):
    if not raw_date:
        return None

    raw_date = str(raw_date).strip()

    try:
        return date.fromisoformat(raw_date).isoformat()
    except ValueError:
        pass

    if vendor is None:
        return None

    python_format = DATE_FORMATS.get(vendor.get("date_format"))

    if python_format is None:
        return None

    try:
        return datetime.strptime(raw_date, python_format).date().isoformat()
    except ValueError:
        return None


def _looks_like_invoice(email_text):
    """Use email evidence to distinguish invoices from reminders/greetings."""
    text = email_text.casefold()

    has_total = bool(re.search(
        r"\b(grand\s+total|total\s+payable|invoice\s+total|amount\s+due)\b",
        text,
    ))

    has_document_reference = bool(re.search(
        r"\b(tax\s+invoice|invoice\s*(no|number|date)\s*:|bill\s+(for|no)\b)",
        text,
    ))

    has_line_items = bool(re.search(
        r"(?im)^\s*(?:\d+[.)]\s*)?.+"
        r"(?:\|\s*\d+(?:\.\d+)?\s*\|\s*[\d,]+(?:\.\d+)?"
        r"|qty\s+\d+(?:\.\d+)?\s*@\s*(?:rs\.?|inr)?\s*[\d,]+(?:\.\d+)?)",
        email_text,
    ))

    # An actual total plus invoice evidence, or item rows plus an
    # explicit invoice reference, indicates an invoice.
    return (
        (has_total and (has_line_items or has_document_reference))
        or (has_line_items and has_document_reference)
    )


def _empty_invoice():
    return {
        "invoice_number": None,
        "vendor_name": None,
        "invoice_date": None,
        "po_number": None,
        "currency": "INR",
        "total": None,
        "line_items": [],
    }


def _normalise_invoice(data, email_text):
    """Map model output into the required schema and validate its contents."""
    if data.get("status") == "NOT_INVOICE":
        return {
            "status": "NOT_INVOICE",
            "invoice": None,
            "reasons": ["NOT_INVOICE"],
        }

    # Accept either the specified envelope or a bare invoice object.
    source = data.get("invoice")
    if not isinstance(source, dict):
        source = data

    invoice_number = _clean_text(
        source.get("invoice_number", source.get("invoiceNo"))
    )

    vendor_name = _clean_text(
        source.get("vendor_name", source.get("vendor"))
    )

    vendor = _find_vendor(vendor_name, email_text)

    if vendor is not None:
        vendor_name = vendor["name"]

    raw_date = source.get("invoice_date", source.get("date"))
    invoice_date = _normalise_date(raw_date, vendor)

    po_number = _clean_text(
        source.get("po_number", source.get("PO"))
    )

    currency = _clean_text(source.get("currency")) or "INR"

    total = _money_string(
        source.get("total", source.get("amount"))
    )

    raw_items = source.get("line_items", source.get("items"))
    if not isinstance(raw_items, list):
        raw_items = []

    line_items = []
    reasons = []
    all_items_valid = True

    for item in raw_items:
        if not isinstance(item, dict):
            all_items_valid = False
            reasons.append("LINE_ITEM_INVALID")
            continue

        description = _clean_text(
            item.get("description", item.get("desc"))
        )

        quantity = _decimal_string(
            item.get("quantity", item.get("qty"))
        )

        unit_price = _price_string(
            item.get("unit_price", item.get("rate"))
        )

        if description is None or quantity is None or unit_price is None:
            all_items_valid = False
            reasons.append("LINE_ITEM_INVALID")

        line_items.append({
            "description": description,
            "quantity": quantity,
            "unit_price": unit_price,
        })

    # Do not mistake greetings or reminders for invoices when the
    # model has returned an empty/null invoice object.
    if not _looks_like_invoice(email_text):
        return {
            "status": "NOT_INVOICE",
            "invoice": None,
            "reasons": ["NOT_INVOICE"],
        }

    if invoice_number is None:
        reasons.append("INVOICE_NUMBER_MISSING")

    if raw_date is None:
        reasons.append("INVOICE_DATE_MISSING")
    elif invoice_date is None:
        reasons.append("INVOICE_DATE_INVALID")

    if total is None:
        reasons.append("TOTAL_MISSING")

    if vendor_name is None:
        reasons.append("VENDOR_NAME_MISSING")

    if not line_items:
        reasons.append("LINE_ITEMS_MISSING")

    # Independently recalculate the line-item total.
    if line_items and all_items_valid:
        calculated_total = sum(
            (
                Decimal(item["quantity"]) * Decimal(item["unit_price"])
                for item in line_items
            ),
            Decimal("0"),
        ).quantize(CENT, rounding=ROUND_HALF_UP)

        if total is not None and calculated_total != Decimal(total):
            reasons.append("LINE_ITEMS_TOTAL_MISMATCH")

    invoice = {
        "invoice_number": invoice_number,
        "vendor_name": vendor_name,
        "invoice_date": invoice_date,
        "po_number": po_number,
        "currency": currency,
        "total": total,
        "line_items": line_items,
    }

    # Keep reason codes unique and stable.
    reasons = list(dict.fromkeys(reasons))

    return {
        "status": "NEEDS_REVIEW" if reasons else "OK",
        "invoice": invoice,
        "reasons": reasons,
    }


def extract_invoice(email_text):
    """Extract an invoice without allowing model failures to crash the CLI."""
    try:
        data = _request_extraction(email_text)
        return _normalise_invoice(data, email_text)
    except (ValueError, RateLimitError, ServiceUnavailableError):
        return {
            "status": "NEEDS_REVIEW",
            "invoice": _empty_invoice(),
            "reasons": ["EXTRACTION_FAILED"],
        }
