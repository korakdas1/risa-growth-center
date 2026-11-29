"""The revised bets (debate/ARENA-3.md): budget conservation, no double counting, bounds, over-budget reporting,
and every combination of the five ideas running under changed inputs."""
import copy
import itertools
import os

import pytest
from fastapi.testclient import TestClient

import app as appmod
import calc
import store

c = TestClient(appmod.app)
SEED = os.path.join(os.path.dirname(__file__), "..", "..", "dataset", "Attendee Dataset.xlsx")
A = copy.deepcopy(calc.DEFAULT_ASSUMPTIONS)


@pytest.fixture(scope="module")
def ctx():
    data, _ = store.read_xlsx(SEED)
    return calc.Ctx({t: [{k: store.from_db(k, store.to_db(v)) for k, v in r.items()} for r in rows] for t, (_, rows) in data.items()})


def test_facts_behind_the_bets(ctx):
    f = calc.bet_facts(ctx)
    assert f["unresolved_rate"] == pytest.approx(60 / 2500) and f["eligible_share"] == pytest.approx(540 / 700)


@pytest.mark.parametrize("setting", [{}, {"e": 0.5}, {"budget_scale": 0.5}, {"budget_scale": 0.2}, {"e": 0.9, "budget_scale": 0.3}])
def test_every_combination_conserves_budget(ctx, setting):
    B = calc.campaign_basis(ctx)
    bets = A["bets"]
    for k in range(len(bets) + 1):
        for combo in itertools.combinations(bets, k):
            sc = calc.merge(A["scenarios"]["base"], *(b["o"] for b in combo), setting)
            p = calc.project(ctx, A, sc, B)
            spent = sum(r["spend"] for r in p["rows"]) + p["fixed_cost"]
            assert spent - p["over_budget"] == pytest.approx(p["budget"], abs=1), [b["name"] for b in combo]  # budget is already scaled
            assert p["total_attendees"] >= 0


def test_retargeting_adds_registrations_not_people(ctx):
    B = calc.campaign_basis(ctx)
    rt = next(b for b in A["bets"] if b["name"] == "Paid retargeting")["o"]
    p = calc.project(ctx, A, calc.merge(A["scenarios"]["base"], rt), B)
    paid = next(r for r in p["rows"] if r["campaign_id"] == "C02")
    assert p["retarget"]["reg"] > 0 and paid["reg"] > paid["ident"] * B["C02"]["reg"] / B["C02"]["ident"]
    unreg = sum(r["ident"] - r["reg"] for r in p["rows"]) + p["retarget"]["reg"]  # the pool it drew from
    assert p["retarget"]["reached"] <= unreg * 540 / 700 * 0.7 + 1


def test_over_budget_is_reported_not_hidden(ctx):
    B = calc.campaign_basis(ctx)
    p = calc.project(ctx, A, calc.merge(A["scenarios"]["base"], {"fixed_costs": {"huge": 900_000}}), B)
    assert p["over_budget"] == pytest.approx(900_000 - (p["budget"] - sum(r["spend"] for r in p["rows"] if r["campaign_id"] != "C02")), rel=0.01)


@pytest.mark.parametrize("bad", [{"gate": {"rate": None, "recover": 1.5}}, {"retarget": {"eligible": None, "reach": 2, "conv": 0.2, "cost": 40}},
                                 {"retarget": {"eligible": None, "reach": 0.7, "conv": 0.2, "cost": 0}}, {"fixed_costs": {"x": -5}}])
def test_out_of_range_bet_inputs_are_refused(bad):
    bets = copy.deepcopy(A["bets"])
    bets[4]["o"] = bad
    r = c.put("/api/assumptions/bets", json={"value": bets})
    assert r.status_code == 400, r.text[:200]


def test_gate_recovery_never_exceeds_confirmed_non_attendees(ctx):
    """Codex: rate 100% and recovery 100% used to give 8,928 registered attendees from 5,447 registrations."""
    B = calc.campaign_basis(ctx)
    p = calc.project(ctx, A, calc.merge(A["scenarios"]["base"], {"gate": {"rate": 1.0, "recover": 1.0}}), B)
    t = p["totals"]
    assert t["att"] <= t["conf"] + 1e-6 <= t["reg"] + 1e-6
    for bets in itertools.chain.from_iterable(itertools.combinations(A["bets"], k) for k in range(len(A["bets"]) + 1)):
        for g in ({"rate": None, "recover": 0.5}, {"rate": 1.0, "recover": 1.0}):
            o = [dict(b["o"], gate=g) if "gate" in b["o"] else b["o"] for b in bets]
            t = calc.project(ctx, A, calc.merge(A["scenarios"]["downside"], *o), B)["totals"]
            assert t["att"] <= t["reg"] + 1e-6


def test_holdout_is_in_this_years_forecast(ctx):
    p = calc.plan(ctx, A)
    full, run = p["stretch_full_rollout"]["total_attendees"], p["scenarios"]["stretch"]["total_attendees"]
    assert 20 < full - run < 40  # the 50/50 split gives up about 28 attendees


def test_old_workspace_assumptions_still_compute(ctx):
    """Workspaces created before the revision keep their saved bets (scalar fixed_cost, no role): they must still work."""
    old = copy.deepcopy(A)
    old["allocation"] |= {"C01": 160_000, "C02": 50_000}
    old["bets"] = [
        {"id": 1, "name": "Club Captains", "conf": 0.7, "weeks": 6, "counted": True, "o": {"cap_mult": {"C04": 1.5}}},
        {"id": 2, "name": "Paid retargeting + stop rule", "conf": 0.4, "weeks": 1, "counted": True, "o": {"cpi_mult": {"C02": 0.8}}},
        {"id": 3, "name": "Pay-per-check-in ambassadors", "conf": 0.4, "weeks": 1, "counted": True, "o": {"show": {"C01": 0.07}}},
        {"id": 4, "name": "Commit-to-come", "conf": 0.4, "weeks": 2, "counted": True, "o": {"show": {"C02": 0.10, "C03": 0.10}, "fixed_cost": 10_000}},
        {"id": 5, "name": "Squad Referral (cash reward)", "conf": 0.7, "weeks": 2, "counted": False, "o": {"ref_rate": 0.25, "cpi_mult": {"C05": 1.3}}}]
    p = calc.plan(ctx, old)
    assert round(p["scenarios"]["base"]["total_attendees"]) == 4175 and round(p["scenarios"]["stretch"]["total_attendees"]) == 4733
    assert len(calc.bets_table(ctx, old)["rows"]) == 5
