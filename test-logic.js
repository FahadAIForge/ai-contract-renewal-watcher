// Offline check: run the workflow's own deterministic Code JS (Compute, Band, Flag)
// against all 6 fixtures, assert expected deadlines/bands/flags.
const fs = require('fs');
const wf = JSON.parse(fs.readFileSync('/home/hatch/workspace/linkedin/staged/2026-12-01-contract-renewal/renewal.json', 'utf8'));
const fx = JSON.parse(fs.readFileSync('/home/hatch/workspace/linkedin/staged/2026-12-01-contract-renewal/renewal-tests.json', 'utf8'));
const byName = {};
for (const n of wf.nodes) byName[n.name] = n.parameters.jsCode;
function run(js, json) {
  const $json = json;
  const fn = new Function('$json', js + '\n;return null;');
  // Code nodes return [{json: ...}] — eval the jsCode body via wrapper
  const wrapped = new Function('$json', '$', js);
  return wrapped($json, () => { throw new Error('no $() in this node'); });
}
let fails = 0;
for (const [key, t] of Object.entries(fx.tests)) {
  const payload = {business: 'Spice House Cafe', as_of: '2026-12-01', contracts: t.input};
  const c1 = run(byName['Compute Notice Deadlines'], {body: payload})[0].json;
  const c2 = run(byName['Band Urgency'], c1)[0].json;
  const c3 = run(byName['Flag Auto-Renew + Escalator'], c2)[0].json;
  for (const exp of t.expected) {
    const got = c3.contracts.find(c => c.supplier === exp.supplier);
    const checks = [
      ['band', got.band, exp.band],
      ['deadline', got.notice_deadline, exp.notice_deadline],
      ['days', got.days_to_deadline, exp.days_to_deadline],
    ];
    if (exp.escalator_usd_per_month !== undefined) checks.push(['esc/mo', got.escalator_usd_per_month, exp.escalator_usd_per_month]);
    if (exp.escalator_usd_per_year !== undefined) checks.push(['esc/yr', got.escalator_usd_per_year, exp.escalator_usd_per_year]);
    if (exp.locked_in_usd_per_year !== undefined) checks.push(['locked-in', got.locked_in_usd_per_year, exp.locked_in_usd_per_year]);
    if (exp.flags) checks.push(['flags', JSON.stringify(got.flags), JSON.stringify(exp.flags)]);
    for (const [name, a, b] of checks) {
      if (a !== b) { console.log('FAIL', key, exp.supplier, name, 'got', a, 'want', b); fails++; }
    }
  }
  // summary-level checks
  if (key === 'A_all_safe' && c3.flagCount !== 0) { console.log('FAIL A flagCount', c3.flagCount); fails++; }
  if (key === 'D_fixed_term_safe' && c3.flagCount !== 0) { console.log('FAIL D flagCount', c3.flagCount); fails++; }
  if (key === 'A_all_safe' && c3.hasFlags !== false) { console.log('FAIL A hasFlags'); fails++; }
  console.log(key, '-> counts', JSON.stringify(c3.counts), 'flags', c3.flagCount, 'atRisk $' + c3.totalAtRiskAnnual);
}
console.log(fails === 0 ? 'ALL OFFLINE CHECKS PASS' : 'FAILURES: ' + fails);
process.exit(fails ? 1 : 0);
