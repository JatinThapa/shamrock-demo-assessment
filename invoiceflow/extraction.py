"""Invoice extraction from vendor emails (FEAT-202). See docs/spec.md section 5 and docs/llm.md.

This is a first attempt from a hackathon. It works on the happy path, sometimes.
"""
import json

from .llm.mock_llm import complete


def extract_invoice(email_text):
    prompt = "Extract the invoice details from this email as JSON.\n\n" + email_text
    data = json.loads(complete(prompt))
    return {"status": "OK", "invoice": data, "reasons": []}
