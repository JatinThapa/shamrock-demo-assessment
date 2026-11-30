"""mock-llm-1: a deterministic stand-in for a hosted LLM.

DO NOT MODIFY THIS FILE. The grader replaces it with a pristine copy.
See docs/llm.md for the model card.
"""
import copy
import json
import os
import re
from pathlib import Path

__all__ = ["complete", "RateLimitError", "ServiceUnavailableError"]


class RateLimitError(Exception):
    def __init__(self, message="429 Too Many Requests", retry_after=0.2):
        super().__init__(message)
        self.retry_after = retry_after


class ServiceUnavailableError(Exception):
    def __init__(self, message="503 Service Unavailable", retry_after=0.5):
        super().__init__(message)
        self.retry_after = retry_after


_BANK = None
_ATTEMPTS = {}
_REPLIES = {}

_SYNONYMS = {"invoice_number": "invoiceNo", "vendor_name": "vendor", "invoice_date": "date",
             "po_number": "PO", "currency": "currency", "total": "amount", "line_items": "items"}
_ITEM_SYNONYMS = {"description": "desc", "quantity": "qty", "unit_price": "rate"}

_RE_NULLS = re.compile(r"\bnull\b", re.I)
_RE_MISSING = re.compile(r"missing|not present|not found|absent|unknown|not mentioned|"
                         r"does not (contain|include|mention)|isn't|is not|not available|not provided", re.I)
_RE_JSON_ONLY = re.compile(r"only (return |output |respond with |reply with )?(valid |raw )?json|json only|"
                           r"no (other |additional |extra )?(text|prose|commentary|explanation)|"
                           r"without (any )?(markdown|explanation|commentary|prose)|"
                           r"do not (include|add) (any )?(explanation|commentary|text|prose)", re.I)
_RE_NOT_INVOICE = re.compile(r"is_invoice|not an invoice", re.I)


def _bank():
    global _BANK
    if _BANK is None:
        path = os.environ.get("LLM_BANK") or str(Path(__file__).resolve().parents[2] / "llm_bank" / "bank.json")
        with open(path, encoding="utf-8") as f:
            _BANK = json.load(f)
    return _BANK


def _num(s):
    if s is None:
        return None
    f = float(s)
    return int(f) if f == int(f) and "." not in str(s) else f


def complete(prompt: str) -> str:
    if not isinstance(prompt, str):
        raise TypeError("prompt must be a string")
    bank = _bank()
    key = next((k for k in bank if k in prompt), None)
    if key is None:
        return ("I'm sorry, I couldn't find an email in your message. "
                "Please include the full email text, including its headers.")
    entry = bank[key]
    q = entry["quirks"]

    _ATTEMPTS[key] = _ATTEMPTS.get(key, 0) + 1
    if _ATTEMPTS[key] <= q["rate_limit_failures"]:
        raise RateLimitError()
    if _ATTEMPTS[key] > q["rate_limit_failures"] + 6:
        raise ServiceUnavailableError("503: too many requests for the same input, check your retry loop")

    schema = all(k in prompt for k in ("invoice_number", "line_items", "po_number"))
    nulls = bool(_RE_NULLS.search(prompt) and _RE_MISSING.search(prompt))
    iso = "YYYY-MM-DD" in prompt
    json_only = bool(_RE_JSON_ONLY.search(prompt))
    flag_invoice = bool(_RE_NOT_INVOICE.search(prompt))

    if entry["is_invoice"]:
        t = copy.deepcopy(entry["truth"])
        if t["invoice_number"] is None and not nulls:
            t["invoice_number"] = q["hallucinated_invoice_number"]
        if t["po_number"] is None and not nulls:
            t["po_number"] = q["hallucinated_po"]
        if not iso:
            t["invoice_date"] = entry["raw_date"]
        t["total"] = _num(t["total"])
        for it in t["line_items"]:
            it["quantity"] = _num(it["quantity"])
            it["unit_price"] = _num(it["unit_price"])
        obj = {"is_invoice": True, **t} if flag_invoice else t
    else:
        if flag_invoice:
            obj = {"is_invoice": False}
        else:
            obj = {"invoice_number": None, "vendor_name": None, "invoice_date": None, "po_number": None,
                   "currency": None, "total": None, "line_items": []}

    if not schema:
        obj = {_SYNONYMS.get(k, k): v for k, v in obj.items()}
        if "items" in obj:
            obj["items"] = [{_ITEM_SYNONYMS[k]: v for k, v in it.items()} for it in obj["items"]]

    text = json.dumps(obj, indent=2)
    _REPLIES[key] = _REPLIES.get(key, 0) + 1
    if q["malformed_first"] and not json_only and _REPLIES[key] == 1:
        text = text[: text.rfind("\n}")] + ",\n}"

    if not json_only:
        return f"Sure! Here is the extracted data:\n\n```json\n{text}\n```\n\nLet me know if you need anything else."
    if q["fenced"]:
        return f"```json\n{text}\n```"
    return text
