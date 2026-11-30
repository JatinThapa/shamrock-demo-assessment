# Sprint board: InvoiceFlow

Work through these in any order, but we suggest the order below. Suggested times are a guide.
**Aim for about 2.5 hours in total. Stop at 3 hours.** A partial, well-explained submission beats a rushed
complete one. Note anything you didn't finish in `NOTES.md`.

---

### TICKET-0: Get set up (about 10 min)
Follow the README to run the test suite. Two tests already fail. A colleague added them as reproductions for
bugs below. Read `docs/spec.md` before changing behaviour: the spec is the source of truth, not the existing code.

---

### BUG-101: "Totals are off by a paisa" (about 15 min)
> From: Finance ops
> Some invoice totals we compute differ from the vendor's printed invoice by ₹0.01. The vendors' numbers match
> the spec. Example in `data/samples/bug101_invoice.json`. Vendor printed tax 0.13, we computed 0.12.

---

### BUG-102: "We paid the same invoice twice" (about 10 min)
> From: Accounts payable
> Khasi Hills sent `INV-0042` by email and the same invoice as `inv 0042` through the portal. The duplicate
> check didn't catch it and both got approved. See `data/samples/bug102_invoices.json`.

---

### BUG-103: "Shillong vendors' due dates are wrong, and the nightly job crashed" (about 20 min)
> From: Treasury
> 1. Umiam Electricals invoice dated 04/03/2026 (4 March, they're an Indian vendor) shows a due date in April
>    that's weeks off. Several other Indian vendors look wrong too.
> 2. The nightly run crashed on Jaintia Print House's December invoice. Stack trace in the test output.
>
> Samples: `data/samples/bug103_*.json`.

---

### FEAT-201: Three-way match (about 45 min)
Before paying, AP checks every invoice against its **purchase order** (what we agreed to buy, at what price)
and **goods receipts** (what actually arrived). Implement the `match` command per `docs/spec.md` §4.

The spec doesn't say what to do when the **same SKU appears on more than one invoice line**. Decide, implement,
test, and explain your reasoning in NOTES.md.

Sample bundles are in `data/samples/match_*.json`.

---

### FEAT-202: Extract invoices from vendor emails (about 50 min)
Vendors email invoices as free text. Use the LLM (read `docs/llm.md` first) to turn an `.eml` into the structure
in `docs/spec.md` §5. The current `extract` is a naive first attempt that crashes on most emails.

We expect:
* a prompt you iterated on,
* robust handling of the model's output and its failures,
* validation, so we never pay an invoice based on a hallucinated or inconsistent extraction,
* an `eval` command that runs your extractor over `data/emails/` and reports accuracy per field against
  `data/emails/labels.json`. Include your final numbers and a short error analysis in NOTES.md.

We grade `extract` on a hidden set of emails like the 20 you have. Don't hard-code anything to the samples.

---

### Finally: NOTES.md (about 15 min)
Fill in every section of `NOTES.md`. We read it closely.
