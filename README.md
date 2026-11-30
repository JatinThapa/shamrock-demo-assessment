# InvoiceFlow (Python starter)

Welcome to Shamrock's take-home assessment. You're joining a small team that keeps **InvoiceFlow**
running. It's a service that checks vendor invoices before they're paid. Your tickets are in
[`TICKETS.md`](TICKETS.md).

**Time:** aim for about 2.5 hours. Stop at 3. Partial work with clear notes is fine.
**AI assistants:** allowed. Tell us how you used them in `NOTES.md`.

## Setup (Python 3.10+)

```bash
python3 -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install pytest
pytest                                                  # expect 2 failures, see TICKET-0
./run totals data/samples/bug101_invoice.json           # try the CLI (Windows: python -m invoiceflow.cli ...)
```

Only the standard library is used. Please don't add runtime dependencies. If you really need one, justify it in NOTES.md.

Prefer TypeScript? There's an identical TypeScript starter. Prefer another language? See `docs/cli.md`.

## Layout

```
TICKETS.md            your tasks
NOTES.md              your write-up (graded)
docs/spec.md          functional spec, the source of truth
docs/llm.md           model card for the mock LLM
docs/cli.md           the CLI contract our automated checks use
invoiceflow/          the code
  llm/mock_llm.py     the simulated LLM (do not modify)
data/vendors.csv      vendor master data
data/samples/         sample inputs mentioned in tickets
data/emails/          20 labelled vendor emails for FEAT-202
llm_bank/             data behind the mock LLM (do not modify)
tests/                pytest suite
```

## Submitting

Commit early and often. We read your commit history. Make sure `pytest` and `./run` work from a fresh clone,
and that `NOTES.md` is filled in.
