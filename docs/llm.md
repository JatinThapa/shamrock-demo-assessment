# Model card: `mock-llm-1` (the LLM you'll use in FEAT-202)

To keep the assessment free and offline, InvoiceFlow ships with a **simulated LLM**. It is deterministic,
but it behaves like a real hosted model does on a bad day. Treat it as a black box with the documented
behaviour below. Code against the interface, not the implementation.

> **Do not modify** the mock client (`invoiceflow/llm/mock_llm.py` or `src/llm/mockLlm.ts`) or
> `llm_bank/bank.json`. The grader replaces both with pristine copies and a larger bank of unseen emails.

## Interface

| Python | TypeScript |
| --- | --- |
| `from invoiceflow.llm.mock_llm import complete, RateLimitError, ServiceUnavailableError` | `import { complete, RateLimitError, ServiceUnavailableError } from "./llm/mockLlm.ts"` |
| `complete(prompt: str) -> str` | `complete(prompt: string): string` (synchronous) |

Errors carry a `retry_after` / `retryAfter` attribute in seconds.

## Known behaviour

1. **It needs the whole email.** The model recognises the email by its full text, *including headers*
   (`Message-ID` in particular). If you strip headers or summarise the email first, it will say it can't
   find an email.
2. **Rate limits.** Roughly 1 in 3 emails hits `RateLimitError` (HTTP 429) on the first call, and a few hit it
   twice in a row. It never fails more than twice in a row for the same email. Production code retries
   with backoff.
3. **Chatty output.** By default it wraps JSON in pleasantries and a ```` ```json ```` fence. Even when told to
   reply with JSON only, it still uses a fence some of the time.
4. **Malformed JSON.** Occasionally (unless explicitly told to return only valid JSON) the first reply for an email
   is not valid JSON. Asking again usually helps.
5. **Field names.** Without a schema or an explicit list of field names, it picks its own key names.
6. **Hallucination.** If a field is missing from the email (for example no PO number), it tends to invent a
   plausible value, unless the prompt tells it what to return for missing values.
7. **Dates.** It copies dates as written in the email (vendors use DD/MM/YYYY, MM/DD/YYYY or DD-Mon-YYYY)
   unless asked for a specific format.
8. **Non-invoices.** Vendors also send reminders, greetings and catalogues. The model will try to extract an
   invoice from anything unless it's given a way to say an email is not an invoice.
9. **Numbers.** Quantities, prices and totals come back as JSON numbers. It reports the total *stated in the
   email*, even if the line items don't add up to it. It does not do arithmetic for you.

Prompt quality measurably changes the output. Experiment with the 20 labelled emails in `data/emails/`.
