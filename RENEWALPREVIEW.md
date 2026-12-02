# PREVIEW — AI Contract Renewal Watcher (Tue 1 Dec 2026, 21:00 PST = Wed 2 Dec 10:00 PKT)

Prepared 2026-11-30 ~16:00 PST (proactivity research run). Preview DELIVERED to Fahad
2026-11-30 ~17:04 PST (AI Contract Renewal Watcher, CTA DM "RENEW", tiers MISSED /
URGENT / SOON / SAFE) — recorded in memory/2026-11-30.md and memory/2026-12-01.md.
Objection window closes at the Tue 1 Dec morning build; silence = build, test, post
on time at 21:00 PST.

## The pick

**AI Contract Renewal Watcher — CTA DM "RENEW" (verified fresh: 0 hits for "renew" in
posts-log; the DM list contains no RENEW).**

A small business keeps its contracts in a drawer and a spreadsheet. The workflow watches
them so a renewal never happens silently.

## Concept (trigger / input / output)

- **Trigger:** scheduled daily scan (first contract-register scan; Price Watcher was the
  first scheduled trigger, but its input was live web pages and its maths was price
  comparison — this is different input and different maths).
- **Input:** a contract register (JSON): supplier, contract type (SaaS / vendor / lease),
  end date, notice window in days, auto-renew Y/N, current price, annual escalator %.
- **Mechanism:** Code nodes compute the notice deadline deterministically
  (notice deadline = end date − notice days) and band each contract:
  MISSED (deadline already passed — locked in for another term), URGENT (deadline
  within 30 days), SOON (31–60 days), SAFE (over 60 days). This is the tier scheme
  Fahad was shown in the delivered preview (2026-11-30 ~17:04 PST) — use it
  consistently in the workflow, tests and post text; do NOT use the earlier
  ACT NOW / REVIEW draft scheme.
  Flags: auto-renew trap, price escalator, and MISSED (deadline already passed).
  AI reviews only the flagged contracts and writes a
  renewal decision brief (renegotiate / cancel in writing before the deadline / let it
  renew) plus a draft notice letter.
- **Output:** a dated renewal action report. Nobody is messaged, no money moves.
- **Firsts:** first date/deadline-driven contract review; first auto-renew trap
  detection; first draft-notice-letter output.

## Distinctness check (vs all used projects)

Used, never repeat: Router, Chaser, Booker, Triage, Order-Taker, Hiring-Screener,
Quote-Estimator, Warranty-Checker, Review-Reply, Stock-Reorder (dropped), Invoice-Auditor,
Rota-Builder, Waste-Saver, Price-Watcher, Route-Optimizer, Payroll-Checker.
Closest neighbour is the Invoice Auditor (document in → audit out), but this differs on
all three axes: trigger (scheduled scan vs form upload), input (contract register vs
invoice PDF), maths (notice-deadline dates vs line-price maths), output (renewal decision
+ draft notice letter vs dispute report). Rota plans the week forward; this settles
signed terms backward. Distinct.

## Hook + stats (verified 2026-11-30)

Hook: "Your software renewed itself last Tuesday. You found out when the invoice arrived."

- **USE (primary report named):** World Commerce & Contracting + Ironclad, "Closing the
  Procurement Value Gap" (2025): organisations lose an average of **11% of contract
  value after signing**; poorly planned renewals (auto-renewals at unfavourable terms,
  missed notice periods) are one of the named buckets. Report:
  https://info.worldcc.com/closing-the-procurement-value-gap — corroborated by two
  independent write-ups (dmminfinity, RadiusPoint). Frame as a large-organisation
  benchmark, not a per-small-shop promise. Build run must still glance at the primary
  report page before publishing, per the verified-claims rule.
- **USE as supporting stat (primary source):** Zylo 2024 SaaS Management Index
  (30M licences, $34B+ spend): companies use only **49% of provisioned licences**;
  average $18M/yr licence waste. https://zylo.com/news/2024-saas-management-index
  Frame as enterprise-scale — the SMB angle is the missed deadline, not the $18M.
- **Mechanism (widely corroborated):** most auto-renewing B2B contracts need 30–90 days'
  written notice to cancel; miss it by a day and the contract rolls for a full new term.
- **DO NOT USE until re-verified from the primary source:** "63% of procurement teams
  missed a notice window in the last 12 months" (attributed to Ironclad's 2023 State of
  Digital Contracting Report, but found only second-hand via the UCP article — no
  Ironclad primary page states it); Aberdeen Group "$127,000 median cost of one
  unintended auto-renewal" (same second-hand problem); Sirion "$393,000/yr average loss
  from missed renewals" (via a Flowmono blog). Keep all three OUT of the post text
  unless the build run verifies them from the primary report.

## Workflow sketch (~13 nodes + sticky)

Schedule Trigger (daily) → Load Contract Register (Webhook POST JSON — NOT Google Sheets;
VM egress proxy blocks Sheets) → Compute Notice Deadlines (Code, date maths) →
Band Urgency (Code) → Flag Auto-Renew + Escalator (Code) → Route Flags (IF) →
Review Flagged (AI/Groq) → Draft Notice Letter (Code template + AI) →
Build Renewal Report (HTML document) → Respond — Renewal Report + Groq Chat Model.
Plain Webhook + Respond to Webhook. No Gmail/Sheets nodes. Groq calls spaced 70s+
(free-tier 8K TPM). Per-item Code nodes return ONE object {json: ...}, not an array.

## Test plan (6, demo: small cafe — POS software, internet, coffee-bean supplier,
## cleaning service, copier lease, delivery-app subscription)

- A: all contracts SAFE (deadlines 121 and 170 days out, >60) → CLEAN, 0 flags.
- B: SaaS auto-renews, notice deadline in 9 days, 5% escalator → URGENT + draft
  cancel/renegotiate letter, escalator cost $9/mo ($108/yr) shown.
- C: lease renews in 120 days, 90-day notice → notice deadline 2026-12-31, 30 days
  out → URGENT, deadline date exactly end − 90 days.
- D: fixed-term, no auto-renew, ends in 200 days → SAFE, no flag.
- E: contract whose notice deadline already passed (−15 days) → MISSED flagged,
  locked-in cost $1,140 for the new term shown (never hidden).
- F: delivery-app subscription auto-renews, notice deadline 2027-01-15, 45 days
  out → SOON (31–60 days), no escalator.
Post text must use ACTUAL results only.

## Source re-check 2026-11-30 ~16:57 PST (proactivity run)
- WorldCC primary page re-opened live: the 11% average contract-value loss is CONFIRMED in the page text ("organizations lose an average of 11% of contract value... value leakage happens after signature"). Page live at https://info.worldcc.com/closing-the-procurement-value-gap.
- NOT confirmed on the fetched page: the claim that poorly planned renewals (auto-renewals at unfavourable terms, missed notice periods) are a named bucket of that 11%. The page lists missed savings, unmanaged clauses and unauthorized changes. Build run: either find the renewal bucket in the full report or drop that attribution and frame the 11% as post-signature leakage generally.

## ✅ WORLDCC VERDICT — DECIDED 2026-12-01 ~11:55 PST (build run, primary page re-opened live)

- 11% CONFIRMED from the primary page: "organizations lose an average of 11% of contract value" and "value leakage happens after signature".
- Renewal bucket NOT found: the page's own breakdown names only missed savings, unmanaged clauses and unauthorized changes — no auto-renewal / missed-notice bucket. **DECISION: DROP the renewal-bucket attribution.** Post text frames the 11% as post-signature leakage generally (WorldCC + Ironclad 2025). The 30–90-day notice-window mechanism stays as a widely corroborated mechanism, NOT attributed to WorldCC as a bucket. Do NOT write "poorly planned renewals are one of the named buckets" anywhere in the workflow, tests or post text.

## ✅ TIER-NAMING FLAG — RESOLVED 2026-12-01 ~10:55 PST (research run)

- The preview delivered to Fahad on 2026-11-30 ~17:04 PST used tiers **MISSED / URGENT (≤30 days) / SOON (31–60) / SAFE (>60)** — recorded in memory/2026-11-30.md and memory/2026-12-01.md.
- This file and renewal-tests.json previously used a DIFFERENT scheme: **ACT NOW (≤14d) / REVIEW (≤90d) / SAFE**, plus MISSED WINDOW. That clash is now FIXED: both files were rewritten to the previewed MISSED / URGENT / SOON / SAFE scheme — B is URGENT (9 days), C is URGENT (30 days), E is MISSED (−15 days), and a new test F exercises SOON (45 days out, delivery-app subscription). No ACT NOW / REVIEW / MISSED WINDOW wording should remain in the workflow, tests or post text.
- Fixture maths re-verified 2026-12-01 in Python (anchor 2026-12-01): all 6 deadlines, day counts and escalator/locked-in amounts recompute exactly (B: $9/mo, $108/yr; E: $1,140 locked-in; F: deadline 2027-01-15, 45 days).

## Build-run notes

- Build Tue 1 Dec morning from this file; objection window closes at the morning build.
  Silence = build, test, post on time at 21:00 PST.
- Single wide 1080-height white/light screenshot, NO close-ups; same-day public
  FahadAIForge repo ai-contract-renewal-watcher (GitHub sign-in always Continue with
  Google, ff9559644@gmail.com — never the password form).
- No dual-source (ChatGPT + Claude) ideation for this pick — do not claim it.
- Watch out: notice-deadline maths must be deterministic Code, never AI arithmetic.
