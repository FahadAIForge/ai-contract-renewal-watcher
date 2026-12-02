#!/usr/bin/env python3
"""Generate the 6 live-test payloads for the AI Contract Renewal Watcher
from renewal-tests.json, and independently re-verify every expected value
(deadline, days_to_deadline, band, escalator, locked-in) in Python before
writing anything. Fixed as_of 2026-12-01 for deterministic deadline maths.
"""
import json
from datetime import date, timedelta

STAGED = "/home/hatch/workspace/linkedin/staged/2026-12-01-contract-renewal"
BUSINESS = "Spice House Cafe"

with open(STAGED + "/renewal-tests.json") as f:
    fx = json.load(f)

assert fx["anchor_scan_date"] == "2026-12-01"
as_of = date(2026, 12, 1)

LETTERS = {
    "A_all_safe": "a", "B_urgent_auto_renew_escalator": "b",
    "C_urgent_long_notice": "c", "D_fixed_term_safe": "d",
    "E_missed_window": "e", "F_soon_delivery_app": "f",
}


def band(days):
    if days < 0:
        return "MISSED"
    if days <= 30:
        return "URGENT"
    if days <= 60:
        return "SOON"
    return "SAFE"


for key, letter in LETTERS.items():
    t = fx["tests"][key]
    payload = {"business": BUSINESS, "as_of": "2026-12-01", "contracts": t["input"]}
    # Independent re-verification of every expected row.
    for exp in t["expected"]:
        src = next(c for c in t["input"] if c["supplier"] == exp["supplier"])
        end = date.fromisoformat(src["end_date"])
        deadline = end - timedelta(days=src["notice_days"])
        days = (deadline - as_of).days
        assert deadline.isoformat() == exp["notice_deadline"], (key, exp["supplier"], deadline, exp["notice_deadline"])
        assert days == exp["days_to_deadline"], (key, exp["supplier"], days, exp["days_to_deadline"])
        assert band(days) == exp["band"], (key, exp["supplier"], band(days), exp["band"])
        if "escalator_usd_per_month" in exp:
            assert round(src["price_per_month_usd"] * src["escalator_pct"] / 100, 2) == exp["escalator_usd_per_month"], key
            assert round(src["price_per_month_usd"] * src["escalator_pct"] / 100 * 12, 2) == exp["escalator_usd_per_year"], key
        if "locked_in_usd_per_year" in exp:
            assert round(src["price_per_month_usd"] * 12, 2) == exp["locked_in_usd_per_year"], key
    with open(f"{STAGED}/tests/test-{letter}.json", "w") as f:
        json.dump(payload, f, indent=1)
    print(f"test {letter} ({key}): {len(t['input'])} contract(s) -> {t['expected_summary']}")

print("all 6 fixtures re-verified in Python, payloads written")
