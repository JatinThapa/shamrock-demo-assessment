# NOTES

_Fill in every section. Bullet points are fine. Be specific. We value honesty over polish._

## 1. Time spent
Total time, and roughly per ticket:

## 2. Bug root causes
For each bug: the **root cause** (not the symptom), how you found it, and the regression test you added.

- BUG-101:
- BUG-102:
- BUG-103:

## 3. FEAT-201: decisions
- Same SKU on several invoice lines: what you chose and why.
- Any other assumptions:

## 4. FEAT-202: LLM extraction
- Your final prompt strategy and what you changed while iterating (what didn't work?):
- How you handle model failures (errors, malformed output, hallucinations):
- Your review triggers and reason codes:
- Eval results (per-field accuracy on `data/emails/`) and a short error analysis:

## 5. Explain it to finance
In 3–4 plain-language sentences for a finance manager who has never seen the code: what does a
`PRICE_VARIANCE` exception mean, and what should their team do about it?

## 6. If I had 2 more hours
What would you do next, in priority order, and why?

## 7. AI tool usage
Which AI assistants did you use (if any), for which parts, and where did you have to correct or override them?
Using AI is allowed. Not disclosing it is not.
