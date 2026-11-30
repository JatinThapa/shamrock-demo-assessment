# NOTES

## 1. Time spent

I didn't keep track of the time spent on each ticket while working through the assessment, so I can't provide an accurate breakdown. I was more focused on getting the fixes right than on tracking the clock!

## 2. Bug root causes

### BUG-101: Invoice totals off by paisa
- **Root cause:** The original implementation used Python floating-point arithmetic and the built-in `round()` function. This introduced floating-point precision issues and used Python's half-to-even rounding behaviour instead of the required half-up rounding.
- **Fix:** Replaced floating-point calculations with `Decimal`. Line tax is now rounded individually to two decimal places using `ROUND_HALF_UP`. Subtotal is calculated from exact line subtotals before rounding.
- **Regression coverage:** The existing `test_bug101_vendor_printed_tax` test verifies the reported tax-rounding issue. It now passes.

### BUG-102: Duplicate invoices not detected
- **Root cause:** Invoice number normalisation originally only removed leading and trailing whitespace and converted characters to uppercase. It did not remove internal spaces or punctuation.
- **Fix:** Normalisation now converts invoice numbers to uppercase and removes every character that is not alphanumeric. Grouping still considers both vendor ID and normalised invoice number.
- **Regression tests added:**
  - Identical invoice numbers are detected.
  - Different formats such as `INV-0042`, `inv 0042` and `INV/0042` are recognised as duplicates.
  - Identical normalised numbers belonging to different vendors are not considered duplicates.
  - Original invoice numbers and duplicate-group ordering are preserved.

### BUG-103: Incorrect due dates and December crash
- **Root cause:** The original end-of-month calculation attempted to construct the next month directly. For December, this produced month 13, causing a `ValueError`. The original date parser also did not correctly interpret the vendor-specific date format values from `vendors.csv`.
- **Fix:** Used `calendar.monthrange()` to calculate the actual last day of a month, including December and leap years. Added explicit mappings from vendor date formats (`DD/MM/YYYY`, `MM/DD/YYYY` and `DD-MMM-YYYY`) to Python date-format directives. ISO dates remain supported.
- **Regression coverage:** The existing US-vendor NET30 and December invoice tests now pass.

## 3. FEAT-201: Decisions

- **Same SKU on several invoice lines:** Aggregate invoiced quantities by SKU before comparing them against PO and received quantities. Each original invoice line retains its position in the output.
- The aggregate SKU quantity is used when determining the quantity-variance status of each corresponding invoice line.
- Receipts belonging to other POs are ignored. Received quantities are aggregated across receipts belonging to the invoice's PO.
- Price variance is triggered only when the absolute difference between invoice and PO unit prices exceeds 2% of the PO unit price. Exactly 2% is accepted.
- Decimal arithmetic is used for quantity and price comparisons to avoid floating-point precision issues.
- The implementation assumes one purchase-order price and quantity entry per SKU. Multiple PO lines with the same SKU are not separately aggregated.

## 4. FEAT-202: LLM extraction

### Final prompt strategy and iteration

- Started with a basic extraction prompt that asked the model to return invoice details as JSON.
- The initial prompt resulted in inconsistent field names, conversational responses, Markdown code fences and invented values for missing fields.
- Improved the prompt with an explicit JSON schema, fixed field names and instructions for missing values, ISO date formatting, decimal-string values and `NOT_INVOICE` classification.
- Preserved the entire raw email, including headers and Message-ID, because the mock LLM relies on this information.
- The stronger prompt improved field consistency but did not completely solve malformed JSON responses.
- Evaluation identified three emails whose model responses contained trailing commas, making otherwise correct JSON invalid.
- Added tolerant JSON parsing that handles surrounding conversational text, Markdown fences and trailing commas. The parser preserves commas and escaped quotation marks inside string values.

### Model failures, malformed output and hallucinations

- Handle `RateLimitError` and `ServiceUnavailableError` using the supplied `retry_after` value, with a maximum of four attempts.
- Retry malformed JSON responses with an additional instruction requesting valid JSON.
- Return a structured `NEEDS_REVIEW` response with `EXTRACTION_FAILED` if extraction remains unsuccessful.
- Map alternative model field names to the required schema.
- Convert extracted numeric values into decimal strings and normalise dates using the vendor's configured date format.
- Explicitly instruct the model not to invent missing information and to return `null` where appropriate.
- Resolve vendor names against the vendor master data and independently validate the line-item arithmetic.
- The prompt and validation reduce hallucination risk, but model-extracted values should still be checked before payment, particularly for unseen email formats.

### Review triggers and reason codes

The following conditions result in `NEEDS_REVIEW`:

- `INVOICE_NUMBER_MISSING` — Invoice number is absent.
- `INVOICE_DATE_MISSING` — Invoice date is absent.
- `INVOICE_DATE_INVALID` — Invoice date cannot be parsed.
- `TOTAL_MISSING` — Stated invoice total is absent.
- `VENDOR_NAME_MISSING` — Vendor cannot be identified.
- `LINE_ITEMS_MISSING` — No line items were extracted.
- `LINE_ITEM_INVALID` — A line item is missing a required value or contains an invalid numeric value.
- `LINE_ITEMS_TOTAL_MISMATCH` — Recalculated line-item amounts do not match the stated total.
- `EXTRACTION_FAILED` — Extraction could not be completed after retries.

Non-invoice communications such as greetings and payment reminders are classified as `NOT_INVOICE` and return a null invoice.

### Evaluation results

Evaluation was performed using the 20 labelled emails in `data/emails/`.

**Initial evaluation:**
- Status accuracy: 85% (17/20).
- Overall field accuracy: 88.49% (123/139 comparisons).
- The primary issue was malformed JSON containing trailing commas.

**Final evaluation after the parser improvement:**
- Emails evaluated: 20.
- Status accuracy: 100% (20/20).
- Overall field accuracy: 100% (139/139 comparisons).
- Invoice number: 100% (17/17).
- Vendor name: 100% (17/17).
- Invoice date: 100% (17/17).
- PO number: 100% (17/17).
- Currency: 100% (17/17).
- Total: 100% (17/17).
- Line items: 100% (17/17).
- Final evaluation mismatches: 0.

The three initially failing invoice extractions contained trailing commas in the model's JSON responses. Making the parser tolerant of this formatting issue resolved the mismatches without hardcoding email-specific answers.

These results represent the supplied labelled dataset; performance on unseen emails has not yet been established.

## 5. Explain it to finance

A `PRICE_VARIANCE` exception means the price charged on an invoice differs from the price agreed in the purchase order by more than 2%. The finance team should compare the invoice price with the approved purchase order and verify the difference with the procurement team or vendor. Payment should only proceed once the discrepancy has been resolved or an authorised exception has been documented.

## 6. If I had 2 more hours

1. **Improve hidden-case reliability:** Test additional email layouts, missing fields, malformed model responses and non-invoice communications. This would help ensure the extractor works beyond the supplied 20 emails.
2. **Expand regression coverage:** Add tests for repeated SKUs, fractional quantities, exact 2% and just-over-2% price differences, multiple receipts, vendor mismatches and missing purchase orders.
3. **Improve extraction validation:** Strengthen checks for dates, quantities, unit prices and line-item arithmetic. Review the non-invoice classification heuristic to reduce the possibility of misclassifying unusual emails.
4. **Perform a clean-environment CLI check:** Verify every command from a fresh clone, ensuring that stdout contains exactly one JSON document and failures do not produce unhandled tracebacks.

## 7. AI tool usage

I used ChatGPT (GPT-6) as an AI coding assistant throughout the assessment.

It assisted with:
- Understanding the functional specification and breaking down the tickets.
- Analysing test failures and identifying root causes.
- Developing implementation approaches for monetary calculations, date parsing and duplicate detection.
- Implementing the three-way matching logic and designing regression tests.
- Improving the LLM extraction prompt, response parsing, error handling and evaluation module.
- Analysing evaluation results and identifying opportunities for improvement.

I executed the code and test commands locally and reviewed the resulting outputs.

I also had to verify and correct AI-generated suggestions. For example, an initial date-parsing implementation attempted to pass the vendor's human-readable date format directly to Python's `strptime()`. The tests exposed this issue, and the implementation was corrected using explicit format mappings. Similarly, the extraction parser was refined after inspecting actual mock LLM responses and identifying trailing commas.

The mock LLM implementation and `llm_bank/bank.json` were not modified.