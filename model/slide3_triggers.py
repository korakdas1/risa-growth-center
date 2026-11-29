"""Slide 3: critical variables, early signals and scale / change / stop thresholds.

Pace and cost lines are derived from the 2025 data plus the Slide 1/2 model; the gates tagged [A] are chosen.
Part 2's dashboard and chatbot will call these functions on live data. (slide1_model still asserts
the 2025 totals and hardcodes the 2025 festival days; Part 2 must remove those before data can change.)
Run: cd model && <venv>/bin/python slide3_triggers.py
"""
import collections as C
import contextlib
import datetime as dt
import io
import math

with contextlib.redirect_stdout(io.StringIO()):
    import slide1_model as M
    import slide2_ideas as I

BASE, DOWN, STRETCH = (M.SCENARIOS[k] for k in ("base", "downside", "stretch"))
DOWN_BETS = I.merge(DOWN, I.plan_o())  # the funded plan (rollout + pilot budgets) still runs in a bad year
EVENT = min(e["event_starts_at"] for e in M.S["Event"])
regs = [r for r in M.S["Registrations"] if M.ext(r["person_id"])]
MIN_N = 30  # no channel trigger fires on fewer registrations to date, and it needs 2 weekly reads in a row [A]


def by_channel(sc):
    return {r["channel"]: r for r in M.project(sc)[0]}


# ---------- 1. Critical variables: one-at-a-time swing on the stretch plan ----------
def tornado():
    t0 = M.project(STRETCH)[2]
    cm = lambda f: {k: f * STRETCH.get("cap_mult", {}).get(k, 1) for k in M.CAPS}
    tests = {
        "Cost escalation e 0.25 -> 0.50": dict(e=0.50),
        "Budget -20% (Rs 4.8L)": dict(budget_scale=0.8),
        "Every warm ceiling x2/3": dict(cap_mult=cm(2 / 3)),
        "Commit-to-come show lift is zero": dict(show={}),
        "Cup signs no extra colleges": dict(cap_mult={}),
        "Referral rate 0.17 -> 0.12": dict(ref_rate=0.12),
        "Every warm ceiling x4/3": dict(cap_mult=cm(4 / 3)),
    }
    return t0, sorted(((k, M.project(dict(STRETCH) | o)[2] - t0) for k, o in tests.items()), key=lambda x: x[1])


# ---------- 2. Pace: expected attendees to date vs 2025's timing curve ----------
def pace_curve(weeks_out=(10, 8, 6, 4, 2, 1)):
    """Share of all 2025 registrations already in with w weeks to go."""
    return {w: sum(r["registered_at"] < EVENT - dt.timedelta(weeks=w) for r in regs) / len(regs) for w in weeks_out}


def expected_attendees(reg_by_channel, sc=STRETCH):
    """Lead metric: registrations so far x each channel's plan registration->attendance rate."""
    ch = by_channel(sc)
    return sum(n * ch[c]["att"] / ch[c]["reg"] for c, n in reg_by_channel.items())


# ---------- 3. Channel cost index: cumulative Rs/registration vs 2025 at the same campaign week ----------
def curve25(weeks=(2, 4, 6, 8, 99)):
    start = {}
    for r in M.dm:
        start[r["campaign_id"]] = min(start.get(r["campaign_id"], r["activity_date"]), r["activity_date"])
    out = {}
    for cid, name in M.camps.items():
        row = {}
        for w in weeks:
            cut = start[cid] + dt.timedelta(weeks=w)
            sp = sum(r["marketing_spend_inr"] for r in M.dm if r["campaign_id"] == cid and r["activity_date"] < cut)
            k = sum(1 for r in regs if r["campaign_id"] == cid and r["registered_at"] < cut)
            row[w] = (sp / k if k else None, k)
        out[name] = row
    return out


def paid_marginal(paid_row, e=STRETCH["e"]):
    """Rs per expected attendee for the NEXT rupee in Paid Social (the fill). With cost ~ spend^e,
    marginal = average / (1 - e). Live: recompute from Paid's actual cost per identified person and show rate."""
    return paid_row["spend"] / paid_row["att"] / (1 - e)


def bands(sc=STRETCH):
    """Index = channel's cumulative Rs/reg / 2025's Rs/reg at the same campaign week.
    green <= plan index (on plan; scale if the channel has headroom)
    red   >= index at which a registration here buys an expected attendee no cheaper than the next rupee in
             Paid Social (stop and move the money)
    amber in between (change creative / offer; hold budget)"""
    ch = by_channel(sc)
    pm = paid_marginal(ch[M.OVERFLOW], sc["e"])
    out = {}
    for name, r in ch.items():
        reg25 = M.base25[name]["spend"] / M.base25[name]["reg"]
        apr = r["att"] / r["reg"]
        out[name] = dict(reg25=reg25, plan_reg=r["spend"] / r["reg"], green=r["spend"] / r["reg"] / reg25,
                         red=None if name == M.OVERFLOW else pm * apr / reg25, apr=apr, capped=r["capped"])
    return out, pm


# ---------- 4. Bet gates and whether a test can see them in time ----------
def bet3_breakeven():
    """Recruiting drop at which pay-per-check-in adds nothing (cost per ambassador recruit x be)."""
    t0, lo, hi = M.project(BASE)[2], 1.0, 1.3
    for _ in range(40):
        mid = (lo + hi) / 2
        d = I.run(BASE, dict(show={"Campus Ambassadors": 0.07}, cpi_mult={"Campus Ambassadors": mid})) - t0
        lo, hi = (mid, hi) if d > 0 else (lo, mid)
    return 1 - 1 / lo


def bet3_detectable(pc):
    """Smallest recruiting drop a 50/50 ambassador split can detect (2-sided 95%), by weeks to go.
    Poisson counts, SE(log ratio) = sqrt(2/n_arm). shortcut: ignores clustering by ambassador, so the true
    detectable gap is larger; upgrade to a per-ambassador model once 2026 data exists."""
    total = by_channel(STRETCH)["Campus Ambassadors"]["reg"]
    return {w: 1 - math.exp(-1.96 * math.sqrt(2 / (total * s / 2))) for w, s in pc.items()}


def bet4_power(control=0.2):
    """Show-rate A/B among Paid + Creator confirmed registrants (measured on everyone originally confirmed).
    Returns n, control show rate, keep-cutoff on the OBSERVED lift (1.96 SE), 80%-power true lift (2.8 SE),
    power at the planned +10pp, and the attendees the control arm gives up vs the stretch."""
    cold = ("Paid Social", "Creator Partners")
    ch = by_channel(STRETCH)
    n = sum(ch[c]["conf"] for c in cold)
    p0 = sum(M.base25[c]["att"] for c in cold) / sum(M.base25[c]["conf"] for c in cold)
    se = math.sqrt(p0 * (1 - p0) * (1 / (n * (1 - control)) + 1 / (n * control)))
    lift = I.IDEAS["2 Commit-to-come"]["o"]["show"]["Paid Social"]  # the true effect being tested (+10pp), not this year's average
    power = 0.5 * (1 + math.erf((lift - 1.96 * se) / se / math.sqrt(2)))
    full = I.merge(BASE, I.plan_o(full=True))  # everyone treated
    sc = dict(full) | dict(show=full["show"] | {c: lift * (1 - control) for c in cold})
    return n, p0, 1.96 * se, 2.8 * se, power, M.project(full)[2] - M.project(sc)[2]


def guardrails():
    """2025 opt-out per identified person and cancellation per registrant, by channel [D]."""
    ie = M.dd("Interest and Engagement", "interaction_id")
    opt = C.Counter(r["campaign_id"] for r in ie if r["event_type"] == "opted_out" and M.ext(r["person_id"]))
    canc = C.Counter(v["campaign_id"] for v in M.last.values() if M.ext(v["person_id"]) and v["status"] == "cancelled")
    wait = sum(1 for v in M.last.values() if M.ext(v["person_id"]) and v["status"] == "waitlisted")
    return {M.camps[c]: (opt[c] / M.base25[M.camps[c]]["ident"], canc[c] / M.base25[M.camps[c]]["reg"]) for c in M.camps}, wait


if __name__ == "__main__":
    t0, tor = tornado()
    print(f"== Critical variables: one-at-a-time swing on the stretch plan ({t0:,.0f})")
    for k, d in tor:
        print(f"{k:36}{d:>+7,.0f}")

    pc = pace_curve()
    tgt = {k: M.project(s)[1]["att"] for k, s in (("downside+bets", DOWN_BETS), ("stretch", STRETCH))}
    print("\n== Pace: expected campaign attendees needed with w weeks to go (2025 timing x target)")
    print(f"{'to go':8}{'2025 share':>11}" + "".join(f"{k:>15}" for k in tgt) + f"{'gap':>7}")
    for w, s in pc.items():
        a, b = (s * v for v in tgt.values())
        print(f"{w:>2} wk   {s:>11.0%}{a:>15,.0f}{b:>15,.0f}{b-a:>7,.0f}")
    print(f"targets (campaign attendees, before walk-ins): " + ", ".join(f"{k} {v:,.0f}" for k, v in tgt.items()))
    t25 = M.S["Targets"][-1]
    print(f"2025 revised goal {t25['registration_goal']:.0f} registrations; actual {len(regs):,} ({len(regs)/t25['registration_goal']:.0%})")

    bd, pm = bands()
    cv = curve25()
    print(f"\n== Channel cost index (cumulative Rs/reg / 2025 at the same campaign week). "
          f"Red line uses Paid's marginal Rs {pm:.0f} per expected attendee (stretch plan)")
    print(f"{'channel':22}{'2025':>6}{'plan':>6}{'green<=':>8}{'red>=':>7}{'att/reg':>8}   2025 wk2 Rs (n) -> green|red   wk4 Rs (n) -> green|red")
    for n, b in sorted(bd.items(), key=lambda x: x[1]["plan_reg"]):
        red = f"{b['red']:>7.2f}" if b["red"] else f"{'-':>7}"
        cell = lambda w: (f"{cv[n][w][0]:.0f} ({cv[n][w][1]}) -> {cv[n][w][0]*b['green']:.0f}|"
                          + (f"{cv[n][w][0]*b['red']:.0f}" if b["red"] else "-")) if cv[n][w][0] else "-"
        print(f"{n:22}{b['reg25']:>6.0f}{b['plan_reg']:>6.0f}{b['green']:>8.2f}{red}{b['apr']:>8.0%}   {cell(2):30}{cell(4)}"
              + ("  [capped]" if b["capped"] else ""))
    dn = by_channel(DOWN_BETS)
    print("downside+bets index: " + ", ".join(f"{n[:10]} {dn[n]['spend']/dn[n]['reg']/b['reg25']:.2f}" for n, b in bd.items()))
    p = by_channel(STRETCH)[M.OVERFLOW]
    print(f"Paid Social: plan cost per identified person Rs {p['spend']/p['ident']:.0f}; 2025 Rs {M.base25[M.OVERFLOW]['spend']/M.base25[M.OVERFLOW]['ident']:.0f}; "
          f"plan Rs {p['cpa']:.0f} per attendee (the bar a retargeting pilot must beat)")
    print(f"Gate-proof entry (ops): 2025 unresolved admissions {len(M.UNRESOLVED & M.CONFIRMED_25)} of {len(M.CONFIRMED_25):,} confirmed "
          f"({M.UNRESOLVED_RATE:.1%}), cause unknown; nothing credited in the plan")
    print(f"min registrations before any channel trigger fires: {MIN_N}, two weekly reads in a row")

    print(f"\n== Optional pay-per-check-in split (not counted): break-even recruiting drop {bet3_breakeven():.1%}")
    print("   smallest drop a 50/50 split can detect: " + ", ".join(f"{w} wk to go {d:.0%}" for w, d in bet3_detectable(pc).items()))
    for c in (0.2, 0.5):
        n, p0, cut, mde, pw, cost = bet4_power(c)
        print(f"== Commit-to-come (idea 2), {c:.0%} control: {n:,.0f} confirmed, control show {p0:.0%}; keep if observed lift >= {cut*100:.1f}pp; "
              f"80%-power true lift {mde*100:.1f}pp; power at +10pp {pw:.0%}; control arm costs {cost:.0f} attendees")

    g, wait = guardrails()
    print("\n== Guardrails 2025 [D]: opt-out per identified person, cancellation per registrant")
    for n, (o, c) in sorted(g.items(), key=lambda x: -x[1][0]):
        print(f"{n:22}{o:>7.1%}{c:>7.1%}")
    print(f"waitlisted at the end, never admitted: {wait}")
