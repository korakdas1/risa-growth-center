"""Slide 2: five bets, each a model override on the Slide 1 BASE plan.

Counterfactual = Slide 1 base (reallocated budget, channel ceilings, spill to Paid Social).
Each bet carries its own cost. Reported: alone, leave-one-out (given the other four), all together.
Stretch (Slide 1) = base + all five bets (asserted). e stays at the base value: no free efficiency.
Run: cd model && <venv>/bin/python slide2_ideas.py
"""
import collections as C
import contextlib
import io

with contextlib.redirect_stdout(io.StringIO()):
    import slide1_model as M

BASE = M.SCENARIOS["base"]
DOWN = M.SCENARIOS["downside"]

# conf tier: 0.7 = inferred (mechanism mirrors an observed 2025 pattern) · 0.4 = assumed (no 2025 evidence)
# role: rollout = funded and counted · pilot = a small explicit budget is counted, the benefit is not until the pilot passes ·
#       ops = an operational requirement paid from the operations budget, never credited in the forecast.
# Every parameter was fixed before totals were seen (debate/ARENA-3.md). fixed_costs add up across bets.
IDEAS = {
    "1 Attendance Cup": dict(
        # partner-college clubs compete on verified Day-1 arrivals per 100 students; the winner opens the Day-2 main stage;
        # captains sell group tickets. College ceiling x1.5 (~+25 colleges x 30 people) [A]; leaderboard, trophy, stage slot Rs 15k [A]
        o=dict(cap_mult={"College Partnerships": 1.5}, fixed_costs={"cup": 15_000}),
        conf=0.7, weeks=6, role="rollout"),
    "2 Commit-to-come": dict(
        o=dict(show={"Paid Social": 0.10, "Creator Partners": 0.10}, fixed_costs={"commit": 10_000}),  # +10pp show; Rs 10k SMS [A]
        conf=0.4, weeks=2, role="rollout", holdout=0.5),  # 50/50 split this year: only the treated half gets the lift
    "3 Show-Up League (non-cash)": dict(
        # friend squads of 4 from Student Referrals; a squad whose 4 members all check in unlocks Day-2 perks (pit access, artist
        # meet). Referral rate 0.17 -> 0.25 [A] at 1.1x cost per person [A]. Pilot at 10 colleges, Rs 5k of perks [A].
        o=dict(ref_rate=0.25, cpi_mult={"Student Referrals": 1.1}),
        conf=0.4, weeks=2, role="pilot", pilot_cost=5_000),
    "4 Paid retargeting": dict(
        # Paid Social's money first re-engages identified, unregistered, not-opted-out leads (540/700 in 2025 [D]):
        # 70% reachable [A], 20% of those register vs a holdout [A], Rs 40 per person reached [A]; then 89% confirm, 77% show [D].
        # Pilot Rs 5k on a random part of the pool; scale only if its cost per extra attendee beats cold prospecting.
        o=dict(retarget=dict(eligible=M.ELIGIBLE_SHARE, reach=0.70, conv=0.20, cost=40)),
        conf=0.4, weeks=1, role="pilot", pilot_cost=5_000),
    "5 Gate-proof entry": dict(
        # 60 of 2,500 confirmed (2.4%) reached the gate and were never admitted; cause unknown [D]. T-7 dry run, offline-capable
        # scanners, a manual verify desk. Operations budget (to be quoted), not marketing; no recovery credited until the dry run
        # passes. Shown: half recovered [A]. Ambassadors' observed 390/480 stays the baseline.
        o=dict(gate=dict(rate=M.UNRESOLVED_RATE, recover=0.50)),
        conf=0.4, weeks=2, role="ops"),
}  # keys numbered by Slide 2 rank
ROLLOUT = [n for n, i in IDEAS.items() if i["role"] == "rollout"]
PILOT_COSTS = {n.split(" ", 1)[1]: i["pilot_cost"] for n, i in IDEAS.items() if i["role"] == "pilot"}
COUNTED = ROLLOUT  # kept for slide3_triggers.py


def merge(*os):
    out = {}
    for o in os:
        for k, v in o.items():
            out[k] = (out.get(k, {}) | v) if isinstance(v, dict) else v
    return out


def run(sc_base, o):
    return M.project(merge(sc_base, o))[2]


def paid(sc):
    return next(r for r in M.project(sc)[0] if r["channel"] == M.OVERFLOW)


def as_run(i, full=False):
    """A bet's overrides as it runs this year: a show lift tested with a holdout reaches only the treated share."""
    o = dict(i["o"])
    if i.get("holdout") and not full:
        o["show"] = {k: v * (1 - i["holdout"]) for k, v in o.get("show", {}).items()}
    return o


def plan_o(full=False):
    """The funded plan: rolled-out bets (as run this year, holdouts included) + the pilots' budgets.
    full=True: the full-rollout counterfactual (no holdout)."""
    return merge(*(as_run(IDEAS[n], full) for n in ROLLOUT), dict(fixed_costs={f"pilot {k}": v for k, v in PILOT_COSTS.items()}))


def table(sc0, label):
    """alone = bet on its own; in-plan = rollout: what removing it from the funded plan loses (leave-one-out);
    pilot / ops: what scaling it on top of the funded plan would add. EV = in-plan x confidence."""
    t0 = M.project(sc0)[2]
    all_o = plan_o()
    t_all = run(sc0, all_o)
    print(f"\n== Bets vs {label} ({t0:,.0f}) -> funded plan {t_all:,.0f} ({t_all-t0:+,.0f})")
    print(f"{'bet':32}{'role':>9}{'alone':>7}{'in-plan':>9}{'conf':>6}{'EV':>6}{'p-wk':>6}")
    for n, i in IDEAS.items():
        alone = run(sc0, i["o"]) - t0
        if i["role"] == "rollout":
            rest = merge(*(as_run(IDEAS[m]) for m in ROLLOUT if m != n), dict(fixed_costs=all_o["fixed_costs"]))
            rest["fixed_costs"] = {k: v for k, v in rest["fixed_costs"].items() if k not in i["o"].get("fixed_costs", {})}
            inplan = t_all - run(sc0, rest)
        else:
            inplan = run(sc0, merge(all_o, i["o"])) - t_all
        print(f"{n:32}{i['role']:>9}{alone:>7.0f}{inplan:>9.0f}{i['conf']:>6.1f}{inplan*i['conf']:>6.0f}{i['weeks']:>6}")
    return t0, t_all, all_o


def combinations():
    """Every combination of the five ideas at full scale: base, downside, Rs 3L, fixed cost, over-budget."""
    import itertools
    out = []
    for k in range(len(IDEAS) + 1):
        for combo in itertools.combinations(IDEAS, k):
            o = merge(*(IDEAS[n]["o"] for n in combo)) if combo else {}
            b, d = M.project(merge(BASE, o)), M.project(merge(DOWN, o))
            h = M.project(merge(merge(BASE, dict(budget_scale=0.5)), o))
            out.append(dict(combo="+".join(n.split()[0] for n in combo) or "none", base=b[2], down=d[2], half=h[2],
                            cost=sum(o.get("fixed_costs", {}).values()), over=max(b[1]["over_budget"], d[1]["over_budget"])))
    return out


if __name__ == "__main__":
    t0, t_all, all_o = table(BASE, "BASE")
    assert abs(t_all - M.project(M.SCENARIOS["stretch"])[2]) < 0.5, "Slide 1 stretch out of sync with the funded plan"
    print(f"Full-rollout counterfactual (no commit-to-come holdout): {run(BASE, plan_o(full=True)):,.0f}; the 50/50 holdout costs {run(BASE, plan_o(full=True)) - t_all:,.0f}")
    print("\n== Combinations at full scale (5 ideas, 32 ways), best base first; over = Rs over budget in base or downside")
    for r in sorted(combinations(), key=lambda r: -r["base"])[:12]:
        print(f"{r['combo']:12} base {r['base']:>6,.0f}  downside {r['down']:>6,.0f}  at Rs 3L {r['half']:>6,.0f}  fixed Rs {r['cost']:>7,.0f}  over Rs {r['over']:>6,.0f}")
    c = {r["combo"]: r for r in combinations()}
    print("chosen rollout 1+2 (Cup + Commit):", {k: round(v) for k, v in c["1+2"].items() if k != "combo"}, "| none:", {k: round(v) for k, v in c["none"].items() if k != "combo"})
    p0, p1 = paid(BASE), paid(merge(BASE, all_o))  # all_o = the funded plan
    print(f"Paid Social: base Rs {p0["spend"]:,.0f} (marginal-ish avg Rs/att {p0["cpa"]:.0f}) -> funded plan Rs {p1['spend']:,.0f} (Rs/att {p1['cpa']:.0f})")
    rt = M.project(merge(BASE, IDEAS['4 Paid retargeting']['o']))[1]
    print(f"Retargeting (idea 4) alone: retargeted registrations {rt['retargeted_reg']:,.0f}, attendees {rt['retargeted_att']:,.0f}")
    table(DOWN, "DOWNSIDE")

    print("\n== Sensitivity")
    for k in (2.0, 3.0, 4.0):
        mult = k / 3.0
        sc = merge(BASE, dict(cap_mult={"College Partnerships": mult}))
        b0 = M.project(sc)[2]
        d1 = run(sc, dict(cap_mult={"College Partnerships": mult * 1.5})) - b0
        print(f"College base ceiling {k:.0f}x 2025: base {b0:,.0f} | Bet 1 alone +{d1:,.0f}")
    print("League = idea 3 (modelled: +141 alone at x1.1 before; see 'alone' above for the current plan)")
    for c in (1.0, 1.1, 1.3, 1.5):
        d = run(BASE, dict(ref_rate=0.25, cpi_mult={"Student Referrals": c})) - t0
        r = next(r for r in M.project(merge(BASE, dict(ref_rate=0.25, cpi_mult={"Student Referrals": c})))[0] if r["channel"] == "Student Referrals")
        print(f"League with reward cost x{c}: +{d:,.0f} (referral spend Rs {r['spend']:,.0f} of Rs 80,000{' CAPPED' if r['capped'] else ' budget-bound'})")
    d = run(BASE, dict(ref_rate=0.25, cpi_mult={"Student Referrals": 1.3})) - t0
    print(f"Rejected cash version of the League (cost x1.3): alone {d:+,.0f}")
    print("\n== Gate-proof entry (idea 5) sensitivity: cause of the 60 unknown, not credited in the plan")
    for rec in (0.25, 0.50, 0.75):
        print(f"recover {rec:.0%} of the 2.4% portfolio-wide: +{run(BASE, dict(gate=dict(rate=M.UNRESOLVED_RATE, recover=rec))) - t0:,.0f} attendees (operations cost not in the marketing budget)")
    amb = next(r for r in M.project(BASE)[0] if r["channel"] == "Campus Ambassadors")
    amb_rate = len(M.UNRESOLVED & M.CONFIRMED_25) / M.base25["Campus Ambassadors"]["conf"]
    print(f"scope = Ambassadors only (60/480 = {amb_rate:.1%} of their confirmed), recover 50%: +{amb['conf'] * amb_rate * 0.5 / (1 - BASE['walkin_share']):,.0f} attendees")
    for c in (1.05, 1.15):
        d = run(BASE, dict(show={"Campus Ambassadors": 0.07}, cpi_mult={"Campus Ambassadors": c})) - t0
        print(f"Optional pay-per-check-in split (not counted; +7pp is unproven) if it cuts recruiting (cost/person x{c}): {d:+,.0f}")

    print("\n== Same money as 2025 (every allocation scaled)")
    for label, k in (("Rs 3L approved budget", 0.5), ("Rs 2.74L actual 2025 spend", 274_000 / M.BUDGET)):
        h = merge(BASE, dict(budget_scale=k))
        print(f"{label}: base plan {M.project(h)[2]:,.0f} | + funded plan {run(h, all_o):,.0f} | 2025 actual {M.total25:,}")

    # 2025 cumulative Rs per registration by campaign week (week 1 = channel's first spend day): trigger calibration
    print("\n== 2025 cumulative Rs per external registration at campaign week N [D]")
    start = {}
    for r in M.dm:
        start[r["campaign_id"]] = min(start.get(r["campaign_id"], r["activity_date"]), r["activity_date"])
    regs = [r for r in M.S["Registrations"] if M.ext(r["person_id"])]
    print(f"{'channel':22}" + "".join(f"{'wk'+str(w):>7}" for w in (2, 4, 6, 8)) + f"{'final':>7}")
    for cid, name in M.camps.items():
        cells = []
        for w in (2, 4, 6, 8, 99):
            cut = start[cid] + M.dt.timedelta(weeks=w)
            sp = sum(r["marketing_spend_inr"] for r in M.dm if r["campaign_id"] == cid and r["activity_date"] < cut)
            n = sum(1 for r in regs if r["campaign_id"] == cid and r["registered_at"] < cut)
            cells.append(f"{sp/n:>7.0f}" if n else f"{'-':>7}")
        print(f"{name:22}" + "".join(cells))
