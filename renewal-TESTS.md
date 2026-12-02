# AI Contract Renewal Watcher — Live Tests

Workflow: **AI Contract Renewal Watcher** (`5CmgdJHNvOLeDbaG`)
Webhook: POST `https://chuck-jumbo-compress.ngrok-free.dev/webhook/renewal`
Scan date (fixed in every payload): **2026-12-01** — deadline maths is deterministic
Code, never AI arithmetic. Notice deadline = end date − notice days.
Bands: **MISSED** (deadline passed) / **URGENT** (≤30 days) / **SOON** (31–60) /
**SAFE** (>60). Only non-SAFE contracts get flags. Groq calls spaced 75s apart.

Fixtures: `renewal-tests.json` (re-verified independently in Python + by running the
workflow's own Code JS offline in Node before import). Payloads: `tests/test-{a..f}.json`.
Responses: `tests/test-{a..f}.response.json`.

## A — all SAFE → CLEAN, 0 flags — PASS
- Input: Coffee-bean supplier (vendor, ends 2027-05-01, 30-day notice, auto-renew,
  3% escalator, $400/mo) + Cleaning service (vendor, ends 2027-06-19, 30-day notice,
  no auto-renew, $150/mo).
- Live result (HTTP 200, 0.94s): both SAFE — deadlines 2027-04-01 (121 days) and
  2027-05-20 (170 days). flagCount 0, total at-risk $0, no decisions, no letter.
  Review note: "No renewals need action — every contract is SAFE."

## B — SaaS auto-renew, URGENT + escalator — PASS
- Input: POS software (SaaS, ends 2027-01-09, 30-day notice, auto-renew, 5% escalator,
  $180/mo).
- Live result (HTTP 200, 4.51s): URGENT, notice deadline **2026-12-10** (9 days),
  flags `auto-renew trap` + `5% escalator`, escalator **$9/mo ($108/yr)**,
  at-risk annual spend $2,160.
- AI (real Groq call): decision **cancel**, action by 2026-12-10, plus a 455-char
  draft non-renewal letter ("Notice of Non-Renewal – POS Software Service").

## C — lease, long notice window, URGENT — PASS
- Input: Copier lease (lease, ends 2027-03-31, 90-day notice, auto-renew, 4% escalator,
  $220/mo).
- Live result (HTTP 200, 2.73s): URGENT, notice deadline **2026-12-31** (30 days) —
  exactly end date − 90 days. At-risk annual spend $2,640.
- AI (real Groq call): decision **cancel**, action by 2026-12-31, draft letter (368 chars).

## D — fixed-term, SAFE, no flag — PASS
- Input: Cleaning service, fixed-term (vendor, ends 2027-06-19, 30-day notice,
  no auto-renew, $150/mo).
- Live result (HTTP 200, 0.80s): SAFE, deadline 2027-05-20 (170 days), flags [],
  flagCount 0, no decisions, no letter. Clean branch ran (no Groq call).

## E — MISSED window, locked-in cost shown — PASS
- Input: Internet provider (vendor, ends 2027-01-15, 60-day notice, auto-renew,
  $95/mo).
- Live result (HTTP 200, 3.72s): MISSED, notice deadline **2026-11-16** (−15 days),
  locked-in cost **$1,140/yr** for the new term — shown in the report, never hidden.
  At-risk annual spend $1,140.
- AI (real Groq call): decision **renegotiate** (never claims it can still be cancelled
  before the deadline — it is already locked in), action by 2027-01-15, draft letter
  (451 chars).

## F — SOON, auto-renew noted, no escalator — PASS
- Input: Delivery-app subscription (SaaS, ends 2027-02-14, 30-day notice, auto-renew,
  0% escalator, $120/mo).
- Live result (HTTP 200, 3.59s): SOON, notice deadline **2027-01-15** (45 days),
  flags `auto-renew trap` only, no escalator. At-risk annual spend $1,440.
- AI (real Groq call): decision **cancel**, action by 2027-01-15, draft letter (492 chars).

## Summary
6/6 live tests PASS on the public webhook (Tue 1 Dec 2026, 20:06–20:11 PST).
Every deadline, band, escalator and locked-in amount matches the fixtures exactly.
AI decisions and draft letters came from real Groq calls (tests B, C, E, F); tests A
and D took the clean branch with no AI call. No Gmail/Sheets nodes. Nobody messaged,
no money moves.

## Build notes (for the next run)
- The Review Flagged agent's `text` expression MUST NOT contain a literal `}}`
  sequence inside a string: n8n's expression parser ends the expression at the first
  `}}`, so a nested JSON object like `"letter": {...}` in the prompt breaks the
  whole agent node with "invalid syntax". The draft letter is specified as flat
  keys (`letter_supplier` / `letter_subject` / `letter_body`) instead.
- An earlier bad edit had also stripped the opening quote of the `<format>` segment;
  the agent prompt is now a single triple-quoted Python string in
  `build-renewal-watcher.py` — verify with n8n's own `Expression` class
  (`resolveWithoutWorkflow`) before importing.
- `n8n import:workflow` with an `id` in the JSON updates that workflow in place
  (new version); without an `id` it creates a duplicate. The import also wipes the
  workflow's `webhook_entity` row and deactivates it — re-insert the row and
  re-activate after every import, then restart n8n.
- Superseded workflow `cxn2OmbSWJo33CQc` (first import, broken agent prompt) is
  inactive — do not use it. Live workflow is `5CmgdJHNvOLeDbaG`.
