# AI Contract Renewal Watcher

A small business keeps its contracts in a drawer and a spreadsheet — and a renewal
happens silently. This n8n workflow watches the register so a renewal never happens
unnoticed.

## What it does

A business POSTs its contract register (supplier, type, end date, notice window in
days, auto-renew Y/N, current price, annual escalator %). The workflow:

1. **Computes every notice deadline deterministically** — notice deadline = end date
   minus notice days (Code node, never AI arithmetic).
2. **Bands each contract** — MISSED (deadline already passed, locked in for a new
   term) / URGENT (deadline within 30 days) / SOON (31–60 days) / SAFE (over 60 days).
3. **Flags the risks** — auto-renew trap, price escalator, MISSED locked-in cost.
   Only non-SAFE contracts get flags.
4. **AI reviews only the flagged contracts** (Groq) and writes a renewal decision
   brief — cancel / renegotiate / let renew — plus a **draft notice letter** for the
   most urgent contract.
5. **Outputs a dated renewal action report** (HTML document + JSON) with the total
   at-risk annual spend. Nobody is messaged, no money moves.

## Workflow

14 nodes (13 + sticky note): Webhook → Compute Notice Deadlines → Band Urgency →
Flag Auto-Renew + Escalator → Route Flags → Review Flagged (AI/Groq) → Parse Review
→ Draft Notice Letter → Merge → Build Renewal Report → Respond, plus a Clean Review
branch for the no-flags case and a Groq Chat Model node (`openai/gpt-oss-120b`).

No Gmail/Sheets nodes (the VM's egress proxy blocks Google APIs).

## Live tests — 6/6 PASS

Demo cafe (Spice House Cafe), scan date 2026-12-01, public webhook. Full results in
`renewal-TESTS.md`.

| Test | Contract | Result |
| --- | --- | --- |
| A | Coffee-bean supplier + Cleaning service | CLEAN — both SAFE (121 / 170 days), 0 flags |
| B | POS software | URGENT — deadline 2026-12-10 (9 days), auto-renew trap + 5% escalator ($9/mo, $108/yr). AI: cancel, draft letter included |
| C | Copier lease | URGENT — deadline 2026-12-31 (30 days = end − 90 days exactly). AI: cancel |
| D | Cleaning service (fixed-term) | SAFE — no flag, no auto-renew |
| E | Internet provider | MISSED — deadline passed 15 days ago, locked in at $1,140/yr (shown, never hidden). AI: renegotiate |
| F | Delivery-app subscription | SOON — deadline 2027-01-15 (45 days), auto-renew noted, no escalator. AI: cancel |

## Why it matters

- WorldCC + Ironclad (2025): organisations lose an average of **11% of contract
  value after signing** (post-signature leakage generally).
- Zylo 2024 SaaS Management Index: companies use only **49%** of provisioned
  licences (enterprise-scale).
- Common Paper 2026 benchmark (16,140 cloud agreements): auto-renewal in **87%**
  of cloud service agreements, **~70%** with a 30-day notice window.

## Files

- `renewal.json` — the n8n workflow (import with `n8n import:workflow`)
- `build-renewal-watcher.py` — builds `renewal.json`
- `gen-tests.py` — generates the 6 test payloads from `renewal-tests.json` and
  re-verifies every expected value independently in Python
- `test-logic.js` — runs the workflow's own deterministic Code JS offline in Node
  against all 6 fixtures
- `run-renewal-tests.sh` — live tests B–F against the public webhook (75s apart)
- `renewal-TESTS.md` — full live-test results
- `post-text-renewal.txt` — the LinkedIn post text
- `tests/` — 6 test payloads + 6 live responses

## LinkedIn

Posted Tue 1 Dec 2026, 21:00 PST. DM **"RENEW"** for a walkthrough.
