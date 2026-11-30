# CLI contract

Our automated checks drive your submission **only** through `./run` at the repo root:

```
./run totals    <invoice.json>      # spec section 1
./run dupes     <invoices.json>     # spec section 2
./run due-date  <invoice.json>      # spec section 3
./run match     <bundle.json>       # spec section 4
./run extract   <email.eml>         # spec section 5
./run eval      <emails_dir>        # your eval report (read by humans, not auto-graded)
```

* Each command prints exactly **one JSON document to stdout**. Logs and debug output go to stderr.
* It exits 0 on success. Each call has a time limit of 20 seconds.
* Paths may be absolute or relative to the current directory.
* Field order and whitespace in the JSON don't matter. Values do: amounts as 2-decimal strings, dates as ISO strings.

**Porting to another language** (Java, Go, C#, ...): you may rewrite the starter in a language you're more comfortable
with, as long as `./run` keeps this contract and your README explains how to build it. You must keep the mock LLM's
behaviour identical. Port `mock_llm.py` line by line (including reading the bank path from the `LLM_BANK` environment variable), and say so in NOTES.md. The grader replaces the bank file
but can't replace a ported mock, so we diff your port against the original by hand.
