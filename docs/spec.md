# InvoiceFlow functional spec

Money is in INR unless stated. All amounts in inputs and outputs are **decimal strings**
(for example `"1234.50"`). Never use binary floating point for money.

## 1. Invoice totals (`totals`)

Input: one invoice.

```json
{
  "invoice_number": "INV-2026-0042",
  "vendor_id": "V001",
  "invoice_date": "04/03/2026",
  "payment_terms": "NET30",
  "po_number": "PO-1001",
  "line_items": [
    {"sku": "PAPER-A4", "description": "A4 paper", "quantity": "10", "unit_price": "180.00", "tax_rate": "0.18"}
  ]
}
```

* `quantity` may be fractional (`"2.5"` kg). `unit_price` may have up to 4 decimal places. `tax_rate` is a fraction.
* `line_subtotal = quantity × unit_price`, computed exactly.
* `line_tax = line_subtotal × tax_rate`, **rounded to 2 decimals per line, half-up** (0.125 → 0.13). This is how
  our vendors print GST on their invoices.
* `subtotal` = the exact sum of line subtotals, rounded to 2 decimals half-up.
* `tax` = the sum of the rounded line taxes.
* `total = subtotal + tax`.

Output: `{"invoice_number": "...", "subtotal": "1800.00", "tax": "324.00", "total": "2124.00"}`. Always 2 decimals.

## 2. Duplicate detection (`dupes`)

Input: `{"invoices": [ <invoice>, ... ]}`.

Two invoices are duplicates if they have the same `vendor_id` **and** the same *normalised* invoice number.
To normalise, uppercase the number and remove every character that is not a letter or digit
(`inv 0042`, `INV-0042` and `INV/0042` are all `INV0042`).

Output: `{"duplicate_groups": [["INV-0042", "inv 0042"], ...]}`. This lists only groups of 2 or more. Within a group,
original invoice numbers appear in input order. Groups are ordered by the position of their first member.

## 3. Due dates (`due-date`)

Input: one invoice (as above). `invoice_date` arrives **as the vendor wrote it**. Each vendor's format is in
`data/vendors.csv` (`DD/MM/YYYY`, `MM/DD/YYYY` or `DD-MMM-YYYY` like `04-Mar-2026`). ISO dates
(`2026-03-04`) are always accepted as-is.

`payment_terms` is optional. If missing, use the vendor's `default_terms`.

| Terms | Due date |
| --- | --- |
| `NETn` | invoice date + n days |
| `EOMn` | last day of the invoice's month + n days |

Output: `{"invoice_number": "...", "invoice_date": "2026-03-04", "due_date": "2026-04-03"}` (ISO dates).

## 4. Three-way match (`match`), FEAT-201

Input:

```json
{
  "invoice": { "...": "invoice as above" },
  "purchase_order": {"po_number": "PO-1001", "vendor_id": "V001",
                     "lines": [{"sku": "PAPER-A4", "quantity": "20", "unit_price": "180.00"}]},
  "receipts": [{"receipt_id": "GR-1", "po_number": "PO-1001",
                "lines": [{"sku": "PAPER-A4", "quantity_received": "10"}]}]
}
```

`purchase_order` may be `null`. `receipts` may be empty, and may include receipts for *other* POs (ignore them).

Overall rules, checked in this order:

1. No purchase order, invoice has no `po_number`, or the PO number differs → status `NO_PO`, `lines: []`.
2. PO `vendor_id` differs from the invoice's → status `VENDOR_MISMATCH`, `lines: []`.
3. Otherwise evaluate every invoice line (output in invoice order):
   * SKU not on the PO → line status `NOT_ON_PO`, reasons `["NOT_ON_PO"]`.
   * Otherwise collect reasons, in this order:
     * `QTY_EXCEEDS_PO`: invoiced quantity > PO line quantity.
     * `QTY_EXCEEDS_RECEIVED`: invoiced quantity > total received for that SKU across this PO's receipts.
     * `PRICE_VARIANCE`: invoice unit price differs from the PO unit price by **more than 2%** of the PO price
       (in either direction; exactly 2% is acceptable).
   * Line status: `QTY_VARIANCE` if any QTY reason, else `PRICE_VARIANCE` if that reason, else `MATCHED`.
4. Overall status: `MATCHED` if every line is `MATCHED`, otherwise `EXCEPTION`.

Output:

```json
{"invoice_number": "INV-2026-0042", "status": "EXCEPTION",
 "lines": [{"sku": "PAPER-A4", "status": "QTY_VARIANCE", "reasons": ["QTY_EXCEEDS_RECEIVED"]}]}
```

## 5. Email extraction (`extract`), FEAT-202

Input: path to a raw `.eml` file. Output:

```json
{
  "status": "OK | NEEDS_REVIEW | NOT_INVOICE",
  "invoice": {
    "invoice_number": "INV-2026-0042", "vendor_name": "Khasi Hills Office Supplies",
    "invoice_date": "2026-03-04", "po_number": "PO-1001 or null", "currency": "INR", "total": "2124.00",
    "line_items": [{"description": "A4 paper", "quantity": "10", "unit_price": "180.00"}]
  },
  "reasons": ["..."]
}
```

* `invoice` is `null` when the status is `NOT_INVOICE`.
* Dates are ISO. Amounts and quantities are decimal strings. Missing values are `null`, never invented.
* Use `NEEDS_REVIEW` when a human must check before payment, for example a required field
  (`invoice_number`, `invoice_date`, `total`) is missing, or the line items don't add up to the stated total.
  You choose any other review triggers and the reason codes. Explain them in NOTES.md.
* `extract` must never crash on a valid `.eml`. Transient LLM errors must be handled.
