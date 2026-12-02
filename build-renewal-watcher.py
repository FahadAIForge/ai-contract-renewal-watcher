#!/usr/bin/env python3
"""Build the AI Contract Renewal Watcher workflow JSON (n8n 2.47.7).

Pattern source: build-payroll-checker.py (same stack, live-tested 5/5).
Design: PREVIEW for 2026-12-01 (RENEWALPREVIEW.md) — a small business POSTs its
contract register (supplier, type, end date, notice days, auto-renew Y/N,
current price, annual escalator %). Code nodes compute the notice deadline
deterministically (end date - notice days) and band each contract MISSED
(deadline passed) / URGENT (<=30 days) / SOON (31-60) / SAFE (>60). Only
non-SAFE contracts get flags (auto-renew trap, escalator, MISSED locked-in).
An AI agent reviews ONLY the flagged contracts and writes a renewal decision
brief (cancel / renegotiate / let renew) plus a draft notice letter; the
output is a dated renewal action report. Nobody is messaged, no money moves.
No Gmail/Sheets nodes (VM egress proxy blocks them). No Form Trigger.
Deadline maths is deterministic Code, NEVER AI arithmetic.
"""
import json
import uuid

STAGED = "/home/hatch/workspace/linkedin/staged/2026-12-01-contract-renewal"
OUT = STAGED + "/renewal.json"
WEBHOOK_ID = 'aa0390c3-9a06-4d83-b3e8-e7a666c42115'


def uid():
    return str(uuid.uuid4())


COMPUTE_JS = r"""const body = $json.body || $json;
const business = body.business || 'Business';
const asOfStr = body.as_of || '2026-12-01';
const contractsIn = Array.isArray(body.contracts) ? body.contracts : [];
function parseDate(s) {
  if (typeof s !== 'string') return null;
  const m = s.match(/^(\d{4})-(\d{2})-(\d{2})$/);
  if (!m) return null;
  const d = new Date(Date.UTC(+m[1], +m[2] - 1, +m[3]));
  return isNaN(d.getTime()) ? null : d;
}
function fmt(d) { return d.toISOString().slice(0, 10); }
function round2(x) { return Math.round(x * 100) / 100; }
const asOf = parseDate(asOfStr);
if (!asOf) throw new Error('Invalid as_of date: ' + asOfStr);
const contracts = [];
let dropped = 0;
for (const c of contractsIn) {
  const end = parseDate(c.end_date);
  const noticeDays = Number(c.notice_days);
  const price = Number(c.price_per_month_usd);
  const esc = Number(c.escalator_pct || 0);
  if (!c.supplier || !end || !isFinite(noticeDays) || noticeDays < 0 || !isFinite(price) || price < 0 || !isFinite(esc) || esc < 0) { dropped++; continue; }
  const deadline = new Date(end.getTime() - noticeDays * 86400000);
  const daysToDeadline = Math.round((deadline.getTime() - asOf.getTime()) / 86400000);
  const escalatorPerMonth = round2(price * esc / 100);
  const escalatorPerYear = round2(escalatorPerMonth * 12);
  const annualCost = round2(price * 12);
  contracts.push({
    supplier: String(c.supplier), type: String(c.type || 'vendor'),
    end_date: fmt(end), notice_days: noticeDays,
    auto_renew: c.auto_renew === true,
    price_per_month_usd: price, escalator_pct: esc,
    notice_deadline: fmt(deadline), days_to_deadline: daysToDeadline,
    escalator_usd_per_month: escalatorPerMonth, escalator_usd_per_year: escalatorPerYear,
    annual_cost_usd: annualCost, locked_in_usd_per_year: annualCost
  });
}
if (!contracts.length) throw new Error('No valid contracts after parsing');
return [{json: {business, as_of: asOfStr, contracts, contractCount: contracts.length, dropped}}];"""

BAND_JS = r"""const d = $json;
const contracts = d.contracts.map(c => {
  const days = c.days_to_deadline;
  const band = days < 0 ? 'MISSED' : days <= 30 ? 'URGENT' : days <= 60 ? 'SOON' : 'SAFE';
  return Object.assign({}, c, {band});
});
return [{json: Object.assign({}, d, {contracts})}];"""

FLAG_JS = r"""const d = $json;
const counts = {MISSED: 0, URGENT: 0, SOON: 0, SAFE: 0};
let totalAtRiskAnnual = 0;
const contracts = d.contracts.map(c => {
  counts[c.band]++;
  const flags = [];
  if (c.band !== 'SAFE') {
    if (c.auto_renew) flags.push('auto-renew trap');
    if (c.escalator_pct > 0) flags.push(c.escalator_pct + '% escalator');
    if (c.band === 'MISSED') flags.push('MISSED — deadline passed, locked in for a new term');
    totalAtRiskAnnual = Math.round((totalAtRiskAnnual + c.annual_cost_usd) * 100) / 100;
  }
  return Object.assign({}, c, {flags});
});
const flaggedContracts = contracts.filter(c => c.flags.length > 0);
const hasFlags = flaggedContracts.length > 0;
return [{json: Object.assign({}, d, {contracts, flaggedContracts, flagCount: flaggedContracts.length, hasFlags, counts, totalAtRiskAnnual})}];"""

PARSE_REVIEW_JS = r"""// The AI Agent outputs {output: '<json>'} only — recover the decisions via paired item.
const base = $('Flag Auto-Renew + Escalator').first().json;
const raw = $json.output;
let rec = null, text = '';
if (raw && typeof raw === 'object') { rec = raw; text = JSON.stringify(raw); }
else if (typeof raw === 'string') {
  text = raw.trim().replace(/^```(?:json)?\s*/i, '').replace(/\s*```$/, '').trim();
  try { rec = JSON.parse(text); }
  catch (e) {
    const m = text.match(/\{[\s\S]*\}/);
    if (m) { try { rec = JSON.parse(m[0]); } catch (e2) { rec = null; } }
  }
}
let decisions = (rec && Array.isArray(rec.decisions)) ? rec.decisions : [];
let letter = (rec && typeof rec.letter_supplier === 'string' && rec.letter_supplier) ? {supplier: rec.letter_supplier, subject: String(rec.letter_subject || ''), body: String(rec.letter_body || '')} : null;
if (!decisions.length) {
  // Deterministic fallback: one decision per flagged contract, from computed data only.
  decisions = base.flaggedContracts.map(c => {
    if (c.band === 'MISSED') return {supplier: c.supplier, band: c.band, decision: 'renegotiate', reason: 'The notice deadline ' + c.notice_deadline + ' has passed and the contract has rolled for a new term at $' + c.annual_cost_usd.toFixed(2) + '/yr. Renegotiate now and diary the next notice deadline so it is not missed again.', action_by: c.notice_deadline};
    if (c.band === 'URGENT') return {supplier: c.supplier, band: c.band, decision: c.auto_renew ? 'cancel' : 'renegotiate', reason: 'Notice deadline ' + c.notice_deadline + ' is ' + c.days_to_deadline + ' days away' + (c.auto_renew ? ' and the contract auto-renews' : '') + (c.escalator_pct > 0 ? ' with a ' + c.escalator_pct + '% escalator (+$' + c.escalator_usd_per_month.toFixed(2) + '/mo, $' + c.escalator_usd_per_year.toFixed(2) + '/yr).' : '.'), action_by: c.notice_deadline};
    return {supplier: c.supplier, band: c.band, decision: 'renegotiate', reason: 'Notice deadline ' + c.notice_deadline + ' is ' + c.days_to_deadline + ' days away — start renegotiating before the window closes.', action_by: c.notice_deadline};
  });
}
if (!letter) {
  const top = base.flaggedContracts.slice().sort((a, b) => a.days_to_deadline - b.days_to_deadline)[0];
  if (top) {
    letter = {
      supplier: top.supplier,
      subject: 'Notice regarding renewal — ' + top.supplier + ' contract',
      body: 'Dear ' + top.supplier + ' team,\n\nWe are writing about our ' + top.type + ' contract, which ends on ' + top.end_date + '. Our notice deadline is ' + top.notice_deadline + '.\n\nPlease treat this letter as formal notice that we do not wish the contract to renew automatically on its current terms. We would like to discuss renewal terms before the deadline, or confirm the contract ends on ' + top.end_date + '.\n\nPlease confirm receipt of this notice in writing.\n\nKind regards,\n' + base.business
    };
  }
}
return {json: Object.assign({}, base, {decisions, letter, aiRawReview: text})};"""

DRAFT_LETTER_JS = r"""const d = $('Parse Review').first().json;
let draftLetter = null;
if (d.letter) {
  draftLetter = 'Subject: ' + d.letter.subject + '\n\n' + d.letter.body;
}
return [{json: Object.assign({}, d, {draftLetter})}];"""

CLEAN_JS = r"""return {json: Object.assign({}, $json, {decisions: [], letter: null, draftLetter: null, reviewNote: 'No renewals need action — every contract is SAFE (notice deadline more than 60 days away).'})};"""

BUILD_REPORT_JS = r"""// Report data comes from the Merge node (Parse Review + Draft Letter, or Clean Review).
const d = $('Merge').first().json;
function money(n) { return '$' + Number(n).toFixed(2); }
const rows = d.contracts.map(c => {
  const fl = c.flags.length ? c.flags.join('; ') : '—';
  const esc = c.escalator_pct > 0 ? money(c.escalator_usd_per_month) + '/mo' : '—';
  return '<tr><td>' + c.supplier + '</td><td>' + c.type + '</td><td>' + c.end_date + '</td><td>' + c.notice_deadline + '</td><td>' + c.days_to_deadline + '</td><td><b>' + c.band + '</b></td><td>' + money(c.price_per_month_usd) + '/mo</td><td>' + esc + '</td><td>' + fl + '</td></tr>';
}).join('');
const decisionRows = d.decisions.length ? d.decisions.map(x => '<li><b>' + x.supplier + ' (' + x.band + ') — ' + x.decision.toUpperCase() + ':</b> ' + x.reason + ' Action by: ' + x.action_by + '.</li>').join('') : '<li>No decisions — nothing flagged.</li>';
const letterBlock = d.draftLetter ? '<h2>Draft notice letter (most urgent contract — review before sending)</h2><pre>' + d.draftLetter.replace(/</g, '&lt;') + '</pre>' : '';
const missedNote = d.contracts.some(c => c.band === 'MISSED') ? '<p><b>Missed deadlines are shown, never hidden:</b> a contract whose notice deadline passed is already locked in for a new term at the annual cost shown.</p>' : '';
const html = '<!DOCTYPE html><html><head><meta charset="utf-8"><title>Renewal Action Report</title><style>body{font-family:Arial,sans-serif;margin:32px;color:#222}table{border-collapse:collapse;width:100%}th,td{border:1px solid #ccc;padding:8px;text-align:left}th{background:#f2f2f2}pre{background:#f7f7f7;padding:16px;white-space:pre-wrap}</style></head><body><h1>Renewal Action Report — ' + d.business + '</h1><p>Scan date: ' + d.as_of + ' · ' + d.contractCount + ' contracts · MISSED ' + d.counts.MISSED + ' · URGENT ' + d.counts.URGENT + ' · SOON ' + d.counts.SOON + ' · SAFE ' + d.counts.SAFE + ' · <b>Total at-risk annual spend ' + money(d.totalAtRiskAnnual) + '</b></p><table><tr><th>Supplier</th><th>Type</th><th>Ends</th><th>Notice deadline</th><th>Days left</th><th>Band</th><th>Price</th><th>Escalator</th><th>Flags</th></tr>' + rows + '</table><h2>Renewal decisions</h2><ul>' + decisionRows + '</ul>' + letterBlock + missedNote + '<p>Notice deadline = contract end date minus the notice window in days. Bands: MISSED = deadline passed, URGENT = 30 days or less, SOON = 31–60 days, SAFE = over 60 days. Nobody was messaged and no money moves — this is an action report for the owner to approve.</p></body></html>';
return [{json: {html, business: d.business, as_of: d.as_of, contractCount: d.contractCount, counts: d.counts, totalAtRiskAnnual: d.totalAtRiskAnnual, contracts: d.contracts, flaggedContracts: d.flaggedContracts, flagCount: d.flagCount, decisions: d.decisions, draftLetter: d.draftLetter, reviewNote: d.reviewNote || null}}];"""


def code_node(name, js, pos, mode=None):
    params = {"jsCode": js}
    if mode:
        params["mode"] = mode
    return {
        "id": uid(), "name": name, "type": "n8n-nodes-base.code",
        "typeVersion": 2, "position": pos, "parameters": params,
    }


def agent_node(name, text_expr, system_msg, pos):
    return {
        "id": uid(), "name": name, "type": "@n8n/n8n-nodes-langchain.agent",
        "typeVersion": 3.1, "position": pos,
        "parameters": {
            "promptType": "define",
            "text": text_expr,
            "options": {"systemMessage": system_msg},
        },
    }


REVIEW_TEXT = """={{ '<context>You are a contract assistant for a small cafe. A deterministic checker has already computed every notice deadline and band — your job is only to decide what to do with the flagged contracts and draft one notice letter.</context>' + '<task>Return ONE JSON object.</task>' + '<input>Business: ' + $json.business + '. Scan date: ' + $json.as_of + '. Flagged contracts: ' + JSON.stringify($json.flaggedContracts) + '. Total at-risk annual spend: $' + $json.totalAtRiskAnnual + '.</input>' + '<format>Return ONLY this JSON, no other text: {"decisions": [{"supplier": "...", "band": "...", "decision": "cancel" | "renegotiate" | "let renew", "reason": "...", "action_by": "YYYY-MM-DD"}], "letter_supplier": "...", "letter_subject": "...", "letter_body": "..."}. One decision per flagged contract. The letter is a short formal non-renewal / renegotiation notice for the MOST urgent flagged contract (smallest days_to_deadline), addressed to that supplier, mentioning the end date and the notice deadline.</format>' + '<rules>Use only the numbers given — never invent a date, price or escalator. A MISSED contract is already locked in for a new term: never say it can still be cancelled before its deadline; say renegotiate and diary the next deadline. An URGENT auto-renew contract should be cancelled in writing before its deadline unless the reason says otherwise. Never recommend letting a contract renew silently.</rules>' }}"""

nodes = [
    {
        "id": uid(), "name": "README Note", "type": "n8n-nodes-base.stickyNote",
        "typeVersion": 1, "position": [0, 0],
        "parameters": {
            "color": 4,
            "content": "## AI Contract Renewal Watcher (demo cafe, Peshawar)\nA small business POSTs its contract register (supplier, type, end date, notice days, auto-renew Y/N, price, escalator %). Code computes each notice deadline deterministically (end date − notice days) and bands it MISSED (deadline passed) / URGENT (≤30 days) / SOON (31–60) / SAFE (>60). Only non-SAFE contracts get flags (auto-renew trap, escalator, MISSED locked-in). AI reviews ONLY the flagged contracts and writes a renewal decision brief (cancel / renegotiate / let renew) plus a draft notice letter. Output is a dated renewal action report. Nobody is messaged and no money moves. Demo contracts — Spice House Cafe, scan date 2026-12-01. No email/sheet step (no Google APIs on this VM).",
            "height": 300, "width": 460,
        },
    },
    {
        "id": uid(), "name": "Submit Contract Register", "type": "n8n-nodes-base.webhook",
        "typeVersion": 2, "position": [0, 320],
        "notes": "POST the contract register here (JSON): {business, as_of: '2026-12-01', contracts: [{supplier, type, end_date: 'YYYY-MM-DD', notice_days, auto_renew, price_per_month_usd, escalator_pct}]}.",
        "parameters": {"httpMethod": "POST", "options": {}, "path": "renewal", "responseMode": "responseNode"},
        "webhookId": WEBHOOK_ID,
    },
    code_node("Compute Notice Deadlines", COMPUTE_JS, [260, 320]),
    code_node("Band Urgency", BAND_JS, [520, 320]),
    code_node("Flag Auto-Renew + Escalator", FLAG_JS, [780, 320]),
    {
        "id": uid(), "name": "Route Flags", "type": "n8n-nodes-base.if",
        "typeVersion": 2.2, "position": [1040, 320],
        "parameters": {
            "conditions": {
                "options": {"caseSensitive": True, "leftValue": "", "typeValidation": "loose", "version": 2},
                "conditions": [{
                    "id": uid(),
                    "leftValue": "={{ $json.hasFlags }}",
                    "rightValue": True,
                    "operator": {"type": "boolean", "operation": "equals"},
                }],
                "combinator": "and",
            },
            "looseTypeValidation": False, "options": {},
        },
    },
    agent_node("Review Flagged", REVIEW_TEXT,
               "You are a contract assistant for a small cafe. Return ONLY the JSON object in the requested format — no other text, no markdown.",
               [1300, 160]),
    code_node("Parse Review", PARSE_REVIEW_JS, [1560, 160], mode="runOnceForEachItem"),
    code_node("Draft Notice Letter", DRAFT_LETTER_JS, [1820, 160]),
    code_node("Clean Review", CLEAN_JS, [1300, 480], mode="runOnceForEachItem"),
    {
        "id": uid(), "name": "Merge", "type": "n8n-nodes-base.merge",
        "typeVersion": 3, "position": [2080, 320],
        "parameters": {"mode": "append", "numberInputs": 2, "options": {}},
    },
    {
        "id": uid(), "name": "Groq Chat Model", "type": "@n8n/n8n-nodes-langchain.lmChatGroq",
        "typeVersion": 1, "position": [2340, 160],
        "parameters": {"model": "openai/gpt-oss-120b", "options": {"temperature": 0.3, "maxTokensToSample": 8000}},
        "credentials": {"groqApi": {"id": "7JX1ltl0qs1xrSEY", "name": "Groq account"}},
    },
    code_node("Build Renewal Report", BUILD_REPORT_JS, [2340, 320]),
    {
        "id": uid(), "name": "Respond — Renewal Report", "type": "n8n-nodes-base.respondToWebhook",
        "typeVersion": 1.1, "position": [2600, 320],
        "parameters": {
            "respondWith": "text",
            "responseBody": "={{ JSON.stringify($json) }}",
            "options": {"responseHeaders": {"entries": [{"name": "Content-Type", "value": "application/json; charset=utf-8"}]}},
        },
    },
]

connections = {
    "Submit Contract Register": {"main": [[{"index": 0, "node": "Compute Notice Deadlines", "type": "main"}]]},
    "Compute Notice Deadlines": {"main": [[{"index": 0, "node": "Band Urgency", "type": "main"}]]},
    "Band Urgency": {"main": [[{"index": 0, "node": "Flag Auto-Renew + Escalator", "type": "main"}]]},
    "Flag Auto-Renew + Escalator": {"main": [[{"index": 0, "node": "Route Flags", "type": "main"}]]},
    "Route Flags": {"main": [
        [{"index": 0, "node": "Review Flagged", "type": "main"}],
        [{"index": 0, "node": "Clean Review", "type": "main"}],
    ]},
    "Review Flagged": {"main": [[{"index": 0, "node": "Parse Review", "type": "main"}]]},
    "Parse Review": {"main": [[{"index": 0, "node": "Draft Notice Letter", "type": "main"}]]},
    "Draft Notice Letter": {"main": [[{"index": 0, "node": "Merge", "type": "main"}]]},
    "Clean Review": {"main": [[{"index": 1, "node": "Merge", "type": "main"}]]},
    "Merge": {"main": [[{"index": 0, "node": "Build Renewal Report", "type": "main"}]]},
    "Build Renewal Report": {"main": [[{"index": 0, "node": "Respond — Renewal Report", "type": "main"}]]},
    "Groq Chat Model": {"ai_languageModel": [[
        {"index": 0, "node": "Review Flagged", "type": "ai_languageModel"},
    ]]},
}

wf = {
    "id": "5CmgdJHNvOLeDbaG",
    "active": False,
    "connections": connections,
    "name": "AI Contract Renewal Watcher",
    "nodes": nodes,
    "pinData": {},
    "settings": {"executionOrder": "v1"},
}

with open(OUT, "w") as f:
    json.dump(wf, f, indent=1)

print("wrote", OUT, "nodes:", len(nodes), "webhookId:", WEBHOOK_ID)
