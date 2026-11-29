"""Slide 1 model: 2025 baseline (from the dataset) -> 2026 base and stretch projections.

Tags: [D] dataset, [S] external source, [A] assumption.
Run: cd model && <venv>/bin/python slide1_model.py
"""
import collections as C
import datetime as dt
import openpyxl

XLSX = "/media/korak/workspace/5. HACKATHON/RISA Labs/dataset/Attendee Dataset.xlsx"

# ---------- 1. 2025 baseline [D] ----------
wb = openpyxl.load_workbook(XLSX, data_only=True, read_only=True)
S = {}
for ws in wb.worksheets:
    it = ws.iter_rows(values_only=True)
    h = next(it)
    S[ws.title] = [dict(zip(h, r)) for r in it if any(v is not None for v in r)]
dd = lambda s, k: list({r[k]: r for r in S[s]}.values())  # dedupe import retries on stable ID
dm, rh, ch = dd("Daily Marketing", "activity_id"), dd("Registration History", "history_id"), dd("Check-ins", "event_id")
ptype = {p["person_id"]: p["person_type"] for p in S["People"]}
ext = lambda pid: ptype.get(pid) == "external"
camps = {c["campaign_id"]: c["campaign_name"] for c in S["Campaigns"]}
last = {}
for r in sorted(rh, key=lambda r: r["effective_at"]):
    last[r["registration_id"]] = r
admits = [c for c in ch if c["result"] == "admitted" and c["verification"] == "verified" and ext(c["person_id"])]
att = {c["person_id"] for c in admits}

base25 = {}
for cid, name in camps.items():
    ident = {p["person_id"] for p in S["People"] if ext(p["person_id"]) and p["first_campaign_id"] == cid}
    reg = {r["person_id"] for r in S["Registrations"] if ext(r["person_id"]) and r["campaign_id"] == cid}
    conf = {v["person_id"] for v in last.values() if ext(v["person_id"]) and v["campaign_id"] == cid and v["status"] == "confirmed"}
    base25[name] = dict(
        spend=sum(r["marketing_spend_inr"] for r in dm if r["campaign_id"] == cid),
        impressions=sum(r["impressions"] for r in dm if r["campaign_id"] == cid),
        ident=len(ident), reg=len(reg), conf=len(conf), att=len(att & ident),
    )
walkins = len(att - {r["person_id"] for r in S["Registrations"]})
total25 = len(att)
assert total25 == sum(b["att"] for b in base25.values()) + walkins == 2050

# day pattern for capacity
day = C.defaultdict(set)
for c in admits:
    day[c["occurred_at"].date()].add(c["person_id"])
d1, d2 = (day[dt.date(2025, 4, 12)], day[dt.date(2025, 4, 13)])
day1_share, day2_share = len(d1) / total25, len(d2) / total25
hourly = C.Counter((c["occurred_at"].date(), c["occurred_at"].hour) for c in admits)
peak_hour_share = hourly.most_common(1)[0][1] / len(d1)  # peak-hour admits as share of that day's people

# ---------- 2. Market sizing [S] + [A] ----------
NATIONAL_ENROLMENT = 4.33e7      # [S] AISHE 2021-22, 4.33 crore
NATIONAL_GER = 0.284             # [S] AISHE 2021-22
TN_GER = 0.47                    # [S] AISHE 2021-22 via Lok Sabha answer / Economic Survey
CHENNAI_UA_2011 = 8_653_521      # [S] Census 2011 Chennai UA
INDIA_2011 = 1_210_854_977       # [S] Census 2011 India
age18_23_india = NATIONAL_ENROLMENT / NATIONAL_GER                 # derived
age18_23_chennai = age18_23_india * CHENNAI_UA_2011 / INDIA_2011   # [A] Chennai age mix = national
students_topdown = age18_23_chennai * TN_GER                       # [A] Chennai GER >= TN GER (conservative)
COLLEGES_CHENNAI = 415           # [S] third-party AISHE-directory count (unverified)
AVG_COLLEGE_SIZE = 1200          # [A]
students_bottomup = COLLEGES_CHENNAI * AVG_COLLEGE_SIZE

# ---------- 3. 2026 projections ----------
BUDGET = 600_000  # [A] 2x the 2025 revised budget of Rs 3L: "major fest, still limited"
# [A] allocation follows Slide 2 bets: warm channels up; Paid Social cut to retargeting (93k->50k); Creators cut (59k->30k)
ALLOC = {"College Partnerships": 200_000, "Campus Ambassadors": 160_000, "Student Referrals": 80_000,
         "Community Groups": 45_000, "Organic Search": 35_000, "Paid Social": 50_000, "Creator Partners": 30_000}
assert sum(ALLOC.values()) == BUDGET
OVERFLOW = "Paid Social"  # budget a capped channel cannot absorb spills here: the only channel with no audience ceiling

# [A] ceilings on identified people per channel. Scale-up multiples are placeholders until we know
# 2025 partner-college / ambassador counts (then: units x people per unit).
CAPS = {"Organic Search": 1.5 * base25["Organic Search"]["ident"],         # search demand grows slowly with awareness
        "Community Groups": 2.0 * base25["Community Groups"]["ident"],     # finite number of active groups
        "College Partnerships": 3.0 * base25["College Partnerships"]["ident"],
        "Campus Ambassadors": 3.0 * base25["Campus Ambassadors"]["ident"]}
REF_RATE_2025 = base25["Student Referrals"]["ident"] / (sum(b["reg"] for b in base25.values()) - base25["Student Referrals"]["reg"])

SCENARIOS = {
    # e: CPI26 = CPI25 * (spend26/spend25)^e -> diminishing returns as a channel scales [A, unevidenced: tested in first 2 weeks]
    # show_lift: +pp confirmed->attended on low-show channels from group/plus-one registration [A, A/B tested on Slide 3]
    # ref_rate: referred people per non-referral registrant (2025 = 0.17 [D]); stretch adds a double-sided incentive [A]
    # walkin_share: walk-ins as share of all attendees (2025 = 6.1% [D])
    "downside": dict(e=0.50, show_lift=0.00, ref_rate=REF_RATE_2025, walkin_share=walkins / total25),
    "base":     dict(e=0.25, show_lift=0.00, ref_rate=REF_RATE_2025, walkin_share=walkins / total25),
    # stretch = base + the four counted Slide 2 bets (slide2_ideas.py asserts this); no free efficiency gain
    "stretch":  dict(e=0.25, show_lift=0.00, ref_rate=REF_RATE_2025, walkin_share=walkins / total25,
                     cap_mult={"College Partnerships": 1.5},
                     show={"Campus Ambassadors": 0.07, "Paid Social": 0.10, "Creator Partners": 0.10},
                     cpi_mult={"Paid Social": 0.8},
                     fixed_cost=10_000),  # commit-to-come SMS
}
LOW_SHOW = {"Paid Social", "Creator Partners", "Campus Ambassadors"}


# Optional per-idea overrides a scenario may carry (used by slide2_ideas.py):
#   cap_mult {channel: x}  multiplies that channel's ceiling
#   show     {channel: pp} adds to that channel's confirmed->attended rate
#   cpi_mult {channel: x}  multiplies that channel's 2025 cost per identified person


def _ident(b, spend, e, m=1.0):
    """Identified people bought with `spend` under diminishing returns."""
    cpi25 = m * b["spend"] / b["ident"]
    return spend / (cpi25 * (spend / b["spend"]) ** e)


def _spend_for(b, ident, e, m=1.0):
    """Inverse of _ident: spend needed to reach `ident` people."""
    cpi25 = m * b["spend"] / b["ident"]
    return (ident * cpi25 / b["spend"] ** e) ** (1 / (1 - e))


def _row(name, spend, ident, sc):
    b = base25[name]
    reg = ident * b["reg"] / b["ident"]
    conf = reg * b["conf"] / b["reg"]
    lift = (sc["show_lift"] if name in LOW_SHOW else 0) + sc.get("show", {}).get(name, 0)
    show = min(0.92, b["att"] / b["conf"] + lift)
    att = conf * show
    return dict(channel=name, spend=spend, impressions=ident * b["impressions"] / b["ident"],  # anonymous, NOT unique people
                ident=ident, reg=reg, conf=conf, att=att, cpa=spend / att, capped=False)


def project(sc):
    # budget_scale: scales every allocation (e.g. 0.5 = 2025's Rs 3L) · fixed_cost: non-media cost taken from the Paid Social fill
    rows, spill = {}, -sc.get("fixed_cost", 0.0)
    bs = sc.get("budget_scale", 1.0)
    alloc = {k: v * bs for k, v in ALLOC.items()}
    caps = {k: v * sc.get("cap_mult", {}).get(k, 1.0) for k, v in CAPS.items()}
    m = lambda n: sc.get("cpi_mult", {}).get(n, 1.0)
    for name, spend in alloc.items():
        if name in (OVERFLOW, "Student Referrals"):
            continue
        b, ident = base25[name], _ident(base25[name], spend, sc["e"], m(name))
        capped = name in caps and ident > caps[name]
        if capped:
            ident = caps[name]
            used = _spend_for(b, ident, sc["e"], m(name))
            spill += spend - used
            spend = used
        rows[name] = _row(name, spend, ident, sc) | {"capped": capped}
    # referrals: ceiling scales with registrants from the other channels
    name = "Student Referrals"
    b, spend = base25[name], alloc[name]
    ref_cap = sc["ref_rate"] * sum(r["reg"] for r in rows.values())  # Paid Social regs added below are small; ignored
    ident = _ident(b, spend, sc["e"], m(name))
    if ident > ref_cap:
        used = _spend_for(b, ref_cap, sc["e"], m(name))
        spill, spend, ident = spill + spend - used, used, ref_cap
        rows[name] = _row(name, spend, ident, sc) | {"capped": True}
    else:
        rows[name] = _row(name, spend, ident, sc)
    spend = alloc[OVERFLOW] + spill
    rows[OVERFLOW] = _row(OVERFLOW, spend, _ident(base25[OVERFLOW], spend, sc["e"], m(OVERFLOW)), sc)
    rows = list(rows.values())
    assert abs(sum(r["spend"] for r in rows) + sc.get("fixed_cost", 0.0) - BUDGET * bs) < 1
    tot = C.Counter()
    for r in rows:
        tot.update({k: v for k, v in r.items() if k in ("spend", "impressions", "ident", "reg", "conf", "att")})
    total = tot["att"] / (1 - sc["walkin_share"])
    return rows, tot, total, spill


if __name__ == "__main__":
    print("== 2025 baseline [D]")
    print(f"{'channel':22}{'spend':>8}{'ident':>7}{'reg':>6}{'conf':>6}{'att':>6}{'reg/id':>8}{'show':>7}{'Rs/att':>8}")
    for n, b in sorted(base25.items(), key=lambda x: x[1]["spend"] / x[1]["att"]):
        print(f"{n:22}{b['spend']:>8.0f}{b['ident']:>7}{b['reg']:>6}{b['conf']:>6}{b['att']:>6}"
              f"{b['reg']/b['ident']:>8.0%}{b['att']/b['conf']:>7.0%}{b['spend']/b['att']:>8.0f}")
    T = {k: sum(b[k] for b in base25.values()) for k in ("spend", "ident", "reg", "conf", "att")}
    print(f"{'TOTAL campaigns':22}{T['spend']:>8.0f}{T['ident']:>7}{T['reg']:>6}{T['conf']:>6}{T['att']:>6}"
          f"{T['reg']/T['ident']:>8.0%}{T['att']/T['conf']:>7.0%}{T['spend']/T['att']:>8.0f}")
    print(f"walk-ins {walkins} | total {total25} | blended Rs/att {T['spend']/total25:.0f}")
    print(f"day1 {len(d1)} ({day1_share:.0%})  day2 {len(d2)} ({day2_share:.0%})  both {len(d1 & d2)}  peak-hour share of day {peak_hour_share:.0%}")

    print("\n== Market sizing")
    print(f"18-23 pop Chennai UA ~{age18_23_chennai:,.0f}; students top-down ~{students_topdown:,.0f}; bottom-up ~{students_bottomup:,.0f}")

    # nurture email vs show, only among confirmed registrants who were SENT an email
    ie = dd("Interest and Engagement", "interaction_id")
    ev = lambda t: {r["person_id"] for r in ie if r["event_type"] == t}
    sent, opened = ev("nurture_email_sent"), ev("nurture_email_opened")
    conf_ext = {v["person_id"] for v in last.values() if ext(v["person_id"]) and v["status"] == "confirmed"}
    s = conf_ext & sent
    show = lambda g: sum(p in att for p in g) / len(g)
    print(f"email (confirmed & sent, n={len(s)}): opened {show(s & opened):.0%} (n={len(s & opened)}) vs not opened {show(s - opened):.0%} (n={len(s - opened)}) | never sent {show(conf_ext - sent):.0%} (n={len(conf_ext - sent)})")
    print(f"referral rate 2025: {REF_RATE_2025:.3f} referred people per non-referral registrant")

    for name, sc in SCENARIOS.items():
        rows, tot, total, spill = project(sc)
        print(f"\n== 2026 {name.upper()}  (budget Rs {BUDGET:,}, e={sc['e']}, show_lift={sc['show_lift']}, ref_rate={sc['ref_rate']:.2f}, walk-in {sc['walkin_share']:.1%})")
        print(f"{'channel':22}{'spend':>8}{'impr':>9}{'ident':>7}{'reg':>6}{'conf':>6}{'att':>6}{'Rs/att':>8}")
        for r in sorted(rows, key=lambda r: r["cpa"]):
            print(f"{r['channel']:22}{r['spend']:>8.0f}{r['impressions']:>9.0f}{r['ident']:>7.0f}{r['reg']:>6.0f}{r['conf']:>6.0f}{r['att']:>6.0f}{r['cpa']:>8.0f}"
                  + ("  CAPPED" if r["capped"] else ""))
        print(f"TOTALS  impr {tot['impressions']:,.0f} ident {tot['ident']:,.0f} reg {tot['reg']:,.0f} conf {tot['conf']:,.0f} | spill to {OVERFLOW}: Rs {spill:,.0f}")
        print(f"campaign attendees {tot['att']:.0f} + walk-ins {total-tot['att']:.0f} = TOTAL {total:,.0f} "
              f"| x{total/total25:.2f} vs 2025 | blended Rs/att {BUDGET/total:.0f} | penetration {total/students_topdown:.2%}")
        print(f"capacity: day1 ~{total*day1_share:,.0f}, day2 ~{total*day2_share:,.0f}, peak-hour admits ~{total*day1_share*peak_hour_share:,.0f}")

    # Slide 1 "Why a Rs 6L budget": the base plan at other budgets (allocation scaled pro rata)
    print("\n== Budget sweep, base case [P]")
    prev = None
    for lakh in (3, 4, 5, 6, 7):
        rows, tot, total, spill = project(dict(SCENARIOS["base"], budget_scale=lakh / 6))
        full = sum(1 for r in rows if r["capped"])
        print(f"Rs {lakh}L: {total:,.0f} attendees | Rs/att {lakh * 1e5 / total:.0f} | spill to {OVERFLOW} Rs {spill:,.0f} | full channels {full}"
              + (f" | that lakh: +{total - prev:,.0f} attendees = Rs {1e5 / (total - prev):.0f} per extra attendee" if prev else ""))
        if lakh == 3:
            assert round(total) == 2719
        if lakh == 6:
            assert round(total) == 4175
        prev = total

    print("\n(Base -> stretch breakdown by idea: see slide2_ideas.py)")
