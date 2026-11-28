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
IDEAS = {
    "1 Club Captains": dict(
        o=dict(cap_mult={"College Partnerships": 1.5}),  # College ceiling x1.5 (~+25 colleges x 30 people) [A]
        conf=0.7, weeks=6, counted=True),
    "2 Paid retargeting + stop rule": dict(
        o=dict(cpi_mult={"Paid Social": 0.8}),  # -20% cost per identified person [A]
        conf=0.4, weeks=1, counted=True),
    "3 Pay-per-check-in ambassadors": dict(
        o=dict(show={"Campus Ambassadors": 0.07}),  # 81% -> 88% show [A]
        conf=0.4, weeks=1, counted=True),
    "4 Commit-to-come": dict(
        o=dict(show={"Paid Social": 0.10, "Creator Partners": 0.10}, fixed_cost=10_000),  # +10pp show; Rs 10k SMS [A]
        conf=0.4, weeks=2, counted=True),
    "5 Squad Referral (cash reward)": dict(
        o=dict(ref_rate=0.25, cpi_mult={"Student Referrals": 1.3}),  # 0.17 -> 0.25; double-sided cash reward +30% cost/person [A]
        conf=0.7, weeks=2, counted=False),  # negative given the other bets -> only a non-cash variant is tested
}  # keys numbered by Slide 2 rank
COUNTED = [n for n, i in IDEAS.items() if i["counted"]]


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


def table(sc0, label):
    """alone = bet on its own; in-plan = its marginal value inside the counted portfolio (leave-one-out,
    or for an uncounted bet: what adding it to the portfolio changes). EV = in-plan x confidence."""
    t0 = M.project(sc0)[2]
    all_o = merge(*(IDEAS[n]["o"] for n in COUNTED))
    t_all = run(sc0, all_o)
    print(f"\n== Bets vs {label} ({t0:,.0f}) -> counted portfolio {t_all:,.0f} (+{t_all-t0:,.0f})")
    print(f"{'bet':34}{'alone':>7}{'in-plan':>9}{'conf':>6}{'EV':>6}{'p-wk':>6}")
    s = 0
    for n, i in IDEAS.items():
        alone = run(sc0, i["o"]) - t0
        if i["counted"]:
            inplan = t_all - run(sc0, merge(*(IDEAS[m]["o"] for m in COUNTED if m != n)))
            s += alone
        else:
            inplan = run(sc0, merge(all_o, i["o"])) - t_all
        print(f"{n:34}{alone:>7.0f}{inplan:>9.0f}{i['conf']:>6.1f}{inplan*i['conf']:>6.0f}{i['weeks']:>6}" + ("" if i["counted"] else "  (not counted)"))
    print(f"counted: sum alone +{s:,.0f}; together +{t_all-t0:,.0f}; overlap {s-(t_all-t0):,.0f}")
    return t0, t_all, all_o


if __name__ == "__main__":
    t0, t_all, all_o = table(BASE, "BASE")
    assert abs(t_all - M.project(M.SCENARIOS["stretch"])[2]) < 0.5, "Slide 1 stretch out of sync with bets"
    p0, p1 = paid(BASE), paid(merge(BASE, all_o))
    print(f"Paid Social: base Rs {p0['spend']:,.0f} (marginal-ish avg Rs/att {p0['cpa']:.0f}) -> counted bets Rs {p1['spend']:,.0f} (Rs/att {p1['cpa']:.0f})")
    print(f"Bet 2 alone: Paid Rs/att {paid(merge(BASE, IDEAS['2 Paid retargeting + stop rule']['o']))['cpa']:.0f}")
    table(DOWN, "DOWNSIDE")

    print("\n== Sensitivity")
    for k in (2.0, 3.0, 4.0):
        mult = k / 3.0
        sc = merge(BASE, dict(cap_mult={"College Partnerships": mult}))
        b0 = M.project(sc)[2]
        d1 = run(sc, dict(cap_mult={"College Partnerships": mult * 1.5})) - b0
        print(f"College base ceiling {k:.0f}x 2025: base {b0:,.0f} | Bet 1 alone +{d1:,.0f}")
    for c in (1.0, 1.1, 1.3, 1.5):
        d = run(BASE, dict(ref_rate=0.25, cpi_mult={"Student Referrals": c})) - t0
        r = next(r for r in M.project(merge(BASE, dict(ref_rate=0.25, cpi_mult={"Student Referrals": c})))[0] if r["channel"] == "Student Referrals")
        print(f"Bet 5 with reward cost x{c}: +{d:,.0f} (referral spend Rs {r['spend']:,.0f} of Rs 80,000{' CAPPED' if r['capped'] else ' budget-bound'})")
    for c in (1.05, 1.15):
        d = run(BASE, dict(show={"Campus Ambassadors": 0.07}, cpi_mult={"Campus Ambassadors": c})) - t0
        print(f"Bet 3 if per-check-in pay cuts ambassador recruiting (cost/person x{c}): {d:+,.0f}")

    print("\n== Same budget as 2025 (Rs 3L, every allocation halved)")
    h = merge(BASE, dict(budget_scale=0.5))
    print(f"base plan {M.project(h)[2]:,.0f} | + counted bets {run(h, all_o):,.0f} | 2025 actual {M.total25:,}")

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
