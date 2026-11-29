"""The shared library must reproduce the slide numbers on the original data, and survive changed data."""
import copy
import datetime as dt
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import calc  # noqa: E402
import store  # noqa: E402

SEED = os.path.join(os.path.dirname(__file__), "..", "..", "dataset", "Attendee Dataset.xlsx")


@pytest.fixture(scope="module")
def D():
    data, report = store.read_xlsx(SEED)
    assert report["daily_marketing"]["duplicates_removed"] == 2
    return {t: [{k: store.from_db(k, store.to_db(v)) for k, v in r.items()} for r in rows] for t, (_, rows) in data.items()}


A = copy.deepcopy(calc.DEFAULT_ASSUMPTIONS)


def test_history(D):
    ctx = calc.Ctx(D)
    f = calc.funnel(ctx)["totals"]
    assert f["attendees"] == 2050 and f["walkins"] == 125 and f["reg"] == 2800 and f["att"] == 1925
    assert f["spend"] == 274_000  # net of credits
    tv = calc.targets_vs_actuals(ctx)
    assert tv["target_version"] == "Attendee revised plan"
    e = calc.email_effect(ctx)
    assert e["opened"]["n"] == 416 and e["not_opened"]["n"] == 210


def test_slide_numbers(D):
    ctx = calc.Ctx(D)
    p = calc.plan(ctx, A)["scenarios"]
    # same numbers as model/slide1_model.py and slide2_ideas.py (the slides)
    assert round(p["downside"]["total_attendees"]) == 3360
    assert round(p["base"]["total_attendees"]) == 4247
    assert round(p["stretch"]["total_attendees"]) == 4451  # commit-to-come runs as a 50/50 test this year
    assert round(calc.plan(ctx, A)["stretch_full_rollout"]["total_attendees"]) == 4479
    assert round(p["downside+bets"]["total_attendees"]) == 3308
    assert round(calc.plan(ctx, A)["same_budget_as_history"]["total_attendees"]) == 2754
    bt = {r["id"]: r for r in calc.bets_table(ctx, A)["rows"]}
    assert [round(bt[i]["in_plan"]) for i in (1, 2, 3, 4, 5)] == [207, -6, 89, -6, 63]
    assert [bt[i]["role"] for i in (1, 2, 3, 4, 5)] == ["rollout", "rollout", "pilot", "pilot", "ops"]
    bd, pm, _ = calc.bands(ctx, A)
    assert round(pm) == 285 and round(bd["C04"]["red"], 2) == 3.53 and round(bd["C03"]["red"], 2) == 0.91
    assert [round(r["change"]) for r in calc.tornado(ctx, A)["rows"]][:3] == [-1143, -676, -672]  # = model/slide3_triggers_output.txt


def test_as_of_hides_later_outcomes(D):
    early = calc.Ctx(D, as_of=dt.date(2025, 3, 1))
    f = calc.funnel(early)["totals"]
    assert f["attendees"] == 0 and 0 < f["reg"] < 2800
    assert early.targets[-1]["target_version"] == "Attendee launch plan"


def test_signals_unchanged_data_index_is_one(D):
    ctx = calc.Ctx(D)
    s = {r["campaign_id"]: r for r in calc.signals(ctx, ctx, A)["rows"]}
    assert abs(s["C04"]["index"] - 1) < 1e-9 and s["C04"]["status"] == "green"
    assert s["C03"]["status"] == "red"  # Creators: index 1.00 > 0.87


def test_mutations_do_not_crash_and_move_the_right_way(D):
    base = calc.funnel(calc.Ctx(D))["campaigns"]
    paid0 = next(r for r in base if r["campaign_id"] == "C02")
    D2 = copy.deepcopy(D)
    for r in D2["daily_marketing"]:
        if r["campaign_id"] == "C02":
            r["marketing_spend_inr"] *= 2
    D2["campaigns"].append(dict(campaign_id="C99", campaign_name="New Campus Radio", channel="radio", owner_id="T03", owner_name="Meera Iyer"))
    D2["campaigns"] = [c for c in D2["campaigns"] if c["campaign_id"] != "C07"]
    D2["checkins"].append(dict(event_id="X1", person_id=next(p["person_id"] for p in D2["people"] if p["person_type"] == "staff"),
                               result="admitted", verification="verified", occurred_at=dt.datetime(2025, 4, 12, 11)))
    A2 = copy.deepcopy(A)
    A2["allocation"]["C99"] = 20_000
    ctx = calc.Ctx(D2)
    f = calc.funnel(ctx)
    paid = next(r for r in f["campaigns"] if r["campaign_id"] == "C02")
    assert paid["cost_per_att"] == pytest.approx(2 * paid0["cost_per_att"])
    assert f["totals"]["attendees"] == 2050  # the staff check-in is not an attendee
    assert next(r for r in f["campaigns"] if r["campaign_id"] == "C99")["cost_per_att"] is None
    p = calc.plan(ctx, A2)
    assert any(s["campaign_id"] == "C99" for s in p["scenarios"]["base"]["skipped"])
    for fn in (calc.verdicts, ):
        fn(ctx, A2)
    calc.bottlenecks(ctx), calc.show_by_lead_time(ctx), calc.guardrails(ctx), calc.weekly(ctx, "C02")
    s = {r["campaign_id"]: r for r in calc.signals(ctx, calc.Ctx(D), A2)["rows"]}
    assert s["C02"]["cost_per_ident"] > 150 and s["C02"]["status"] == "red"
    calc.bets_table(ctx, A2), calc.tornado(ctx, A2), calc.pace_lines(ctx, A2), calc.bet_tests(ctx, A2)
