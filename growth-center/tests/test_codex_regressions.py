"""Codex's independent findings (debate/round-1.md and the audited fact ledger in debate/ARENA.md) as regression tests.
Each is checked twice: against the independent oracle (raw workbook) and against the app's API. Kept even where already
handled, so a later change cannot quietly undo them."""
import pytest
from fastapi.testclient import TestClient

import app as appmod
import oracle
from conftest import SEED, strict

c = TestClient(appmod.app)
X = oracle.expected(SEED)


def api(path):
    r = c.get(path)
    assert r.status_code == 200, (path, r.text[:300])
    return strict(r)


def test_codex_dedup_counts():
    """Import retries repeat stable IDs with identical payloads; dedup must remove exactly these."""
    assert X["raw_rows"]["Daily Marketing"] == 483 and X["dedup_rows"]["Daily Marketing"] == 481
    assert X["raw_rows"]["Registration History"] == 5911 and X["dedup_rows"]["Registration History"] == 5907
    assert X["raw_rows"]["Check-ins"] == 3390 and X["dedup_rows"]["Check-ins"] == 3370
    d = api("/api/dictionary")["raw_table_rows"]
    assert d["daily_marketing"] == 481 and d["registration_history"] == 5907 and d["checkins"] == 3370


def test_codex_attendance_chain():
    """3,310 raw admitted rows -> 3,290 deduplicated events -> 2,090 people -> 2,050 external people."""
    W = oracle.read(SEED)
    admitted_dedup = [r for r in W["Check-ins"]["rows"] if r["result"] == "admitted" and r["verification"] == "verified"]
    assert len(admitted_dedup) == 3290
    assert len({r["person_id"] for r in admitted_dedup}) == 2090
    assert X["totals"]["attendees"] == 2050
    assert api("/api/overview")["totals"]["attendees"] == 2050


def test_codex_spend_and_post_event_credits():
    """Rs 2,76,500 spent through 13 Apr; -Rs 2,500 credits posted 16 and 18 Apr; net Rs 2,74,000."""
    assert oracle.expected(SEED, "2025-04-13")["totals"]["spend"] == 276_500
    assert X["totals"]["spend"] == 274_000
    assert api("/api/overview?as_of=2025-04-13")["totals"]["spend"] == 276_500
    assert api("/api/overview")["totals"]["spend"] == 274_000


def test_codex_registered_attended_and_walkins():
    """1,925 of 2,800 registered external people attended (68.75%); 125 walk-ins."""
    t = api("/api/overview")["totals"]
    assert (X["totals"]["att"], X["totals"]["reg"], X["totals"]["walkins"]) == (1925, 2800, 125)
    assert (t["att"], t["reg"], t["walkins"]) == (1925, 2800, 125)
    assert t["att"] / t["reg"] == pytest.approx(0.6875)


def test_codex_no_show_rates():
    """No-show 23.0% of confirmed; 31.25% of all registered."""
    t = api("/api/overview")["totals"]
    assert 1 - t["show_rate"] == pytest.approx(0.23, abs=0.0005)
    assert 1 - t["att"] / t["reg"] == pytest.approx(0.3125)


def test_codex_targets_and_budget_change():
    """Budget Rs 2.4L (launch) -> Rs 3.0L (revised 15 Mar); attendee goal 2,200; registrations goal 3,200."""
    early = api("/api/overview?as_of=2025-03-01")["targets"]
    late = api("/api/overview")["targets"]
    get = lambda tv, m: next(r for r in tv["rows"] if r["metric"].startswith(m))["target"]
    assert get(early, "Marketing spend") == 240_000 and get(late, "Marketing spend") == 300_000
    assert get(late, "Unique external visitors") == 2200 and get(late, "Registrations") == 3200
    assert X["target"]["unique_external_visitors_goal"] == 2200


@pytest.mark.parametrize("cid,rs", [("C05", 69), ("C06", 72), ("C04", 81), ("C07", 97), ("C01", 108), ("C02", 274), ("C03", 337)])
def test_codex_cost_per_attendee_by_first_campaign(cid, rs):
    """F15 cost per attendee by first campaign, and blended Rs 134."""
    row = next(r for r in api("/api/campaigns")["rows"] if r["campaign_id"] == cid)
    assert round(X["campaigns"][cid]["cost_per_att"]) == rs
    assert round(row["cost_per_att"]) == rs
    assert round(api("/api/overview")["totals"]["blended_cost_per_att"]) == 134


def test_codex_history_is_not_marginal_return():
    """'Historical cost does not establish future marginal returns': the plan must charge more per person as spend rises."""
    A = {x["key"]: x["value"] for x in api("/api/assumptions")}
    base = c.post("/api/whatif", json={"changes": {}, "scenario": "base"})
    more = c.post("/api/whatif", json={"changes": {"allocation": {"C04": A["allocation"]["C04"] * 2}}, "scenario": "base"})
    b, m = strict(base)["after"], strict(more)["after"]
    assert m["total_attendees"] > b["total_attendees"] and m["cost_per_att"] > b["cost_per_att"]


def test_codex_cannot_establish_capacity_or_market_size():
    """Codex: A cannot establish venue capacity, audience-market size, unique reach or causal uplift. The app must say so."""
    nd = " ".join(api("/api/dictionary")["not_in_data"]).lower()
    for gap in ("capacity", "market", "age"):
        assert gap in nd, gap
    assert api("/api/assumptions") and all(a["basis"] == "assumption" for a in api("/api/assumptions"))


def test_event_views_report_people_not_rows():
    """Live-eval finding: the analyst counted check-in rows (3,250) as attendees (2,050). Event views must carry distinct people."""
    r = strict(c.post("/api/query", json={"view": "attendance", "filters": [{"field": "walk_in", "op": "=", "value": True}]}))
    assert r["rows"][0]["count"] == 150 and r["rows"][0]["count_distinct_person_id"] == 125 and r["matched_people"] == 125
    day = {x["occurred_at:day"]: x for x in strict(c.post("/api/query", json={"view": "attendance", "group_by": ["occurred_at:day"]}))["rows"]}
    assert day["2025-04-12"]["count_distinct_person_id"] == 1430 and "EVENTS" in r["note"]
