"""Shared calculations for the Growth Center: the dashboard API and the AI analyst both call these.

Pure functions over in-memory data. No I/O. Generalised from model/slide1_model.py, slide2_ideas.py and
slide3_triggers.py (tests/test_golden.py checks they agree on the original data).

Basis labels used in every result:
  fact        computed from the loaded records (deduplicated, external people, latest status, verified admits)
  assumption  a planning input someone chose (stored in the assumptions table, editable)
  projection  model output = facts x assumptions
"""
import collections as C
import copy
import datetime as dt
import math

DAY = dt.timedelta(days=1)


def div(a, b):
    return a / b if b else None


def rnd(x, n=0):
    return None if x is None else (round(x) if n == 0 else round(x, n))


# ---------------------------------------------------------------- cleaned view of the facts
class Ctx:
    """The records as of the end of `as_of` (IST, as the dataset specifies), cleaned per the Read me:
    stable IDs already deduplicated at import; external people only; latest status version per registration;
    attendance = verified admitted check-ins of external people; marketing counts are anonymous, not people."""

    def __init__(self, D, as_of=None):
        ev = D["event"][0] if D.get("event") else {}
        self.event = ev
        self.event_start = ev.get("event_starts_at")
        self.event_end = ev.get("event_ends_at")
        end = as_of if as_of is not None else (ev.get("history_end") or dt.datetime.max - DAY)
        if isinstance(end, dt.date) and not isinstance(end, dt.datetime):
            end = dt.datetime.combine(end, dt.time())
        self.as_of = end.date() if isinstance(end, dt.datetime) else end
        self.cut = dt.datetime.combine(self.as_of, dt.time()) + DAY
        before = lambda rows, k: [r for r in rows if r.get(k) is not None and r[k] < self.cut]

        self.campaigns = {c["campaign_id"]: c for c in D.get("campaigns", [])}
        self.ptype = {p["person_id"]: p.get("person_type") for p in D.get("people", [])}
        self.people = [p for p in before(D.get("people", []), "first_seen_at") if p.get("person_type") == "external"]
        self.dm = before(D.get("daily_marketing", []), "activity_date")
        self.regs = [r for r in before(D.get("registrations", []), "registered_at") if self.ext(r["person_id"])]
        self.ie = [r for r in before(D.get("interest_engagement", []), "occurred_at") if self.ext(r["person_id"])]
        last = {}
        for r in sorted(before(D.get("registration_history", []), "effective_at"), key=lambda r: r["effective_at"]):
            last[r["registration_id"]] = r
        self.last = {k: v for k, v in last.items() if self.ext(v["person_id"])}
        self.checkins = [c for c in before(D.get("checkins", []), "occurred_at") if self.ext(c["person_id"])]
        self.admits = [c for c in self.checkins if c.get("result") == "admitted" and c.get("verification") == "verified"]
        self.att = {c["person_id"] for c in self.admits}
        self.registered = {r["person_id"] for r in self.regs}
        self.walkins = self.att - self.registered
        tg = sorted(before(D.get("targets", []), "effective_at"), key=lambda t: t["effective_at"])
        self.targets = tg
        seen = {r.get("campaign_id") for r in self.dm} | {p.get("first_campaign_id") for p in self.people} | {r.get("campaign_id") for r in self.regs}
        for cid in sorted(x for x in seen if x and x not in self.campaigns):  # removed from the sheet, but its records remain
            self.campaigns[cid] = dict(campaign_id=cid, campaign_name=f"{cid} (not in Campaigns sheet)", orphan=True)
        self.start = {}
        for r in self.dm:
            cid = r["campaign_id"]
            self.start[cid] = min(self.start.get(cid, r["activity_date"]), r["activity_date"])

    def ext(self, pid):
        return self.ptype.get(pid) == "external"

    def name(self, cid):
        return (self.campaigns.get(cid) or {}).get("campaign_name", cid)


# ---------------------------------------------------------------- 1. measure
def campaign_basis(ctx):
    """Per campaign: the funnel counts the projection model uses (same definitions as slide1_model)."""
    ident = C.defaultdict(set)
    for p in ctx.people:
        ident[p.get("first_campaign_id")].add(p["person_id"])
    reg = C.defaultdict(set)
    for r in ctx.regs:
        reg[r["campaign_id"]].add(r["person_id"])
    conf = C.defaultdict(set)
    for v in ctx.last.values():
        if v["status"] == "confirmed":
            conf[v["campaign_id"]].add(v["person_id"])
    m = C.defaultdict(lambda: C.Counter())
    for r in ctx.dm:
        for k in ("marketing_spend_inr", "impressions", "clicks", "reported_reach", "landing_page_sessions", "registration_starts"):
            m[r["campaign_id"]][k] += r.get(k) or 0
    out = {}
    for cid in ctx.campaigns:
        out[cid] = dict(spend=m[cid]["marketing_spend_inr"], impressions=m[cid]["impressions"], clicks=m[cid]["clicks"],
                        sessions=m[cid]["landing_page_sessions"], reg_starts=m[cid]["registration_starts"],
                        ident=len(ident[cid]), reg=len(reg[cid]), conf=len(conf[cid]), att=len(ctx.att & ident[cid]))
    return out


def funnel(ctx):
    """Campaign-level KPIs + totals. Every value is a fact."""
    B = campaign_basis(ctx)
    status = C.Counter(v["status"] for v in ctx.last.values())
    rows = []
    for cid, b in B.items():
        rows.append(dict(
            campaign_id=cid, campaign=ctx.name(cid), channel=ctx.campaigns[cid].get("channel"),
            owner=ctx.campaigns[cid].get("owner_name"), owner_id=ctx.campaigns[cid].get("owner_id"), **b,
            ctr=div(b["clicks"], b["impressions"]), reg_per_ident=div(b["reg"], b["ident"]),
            conf_per_reg=div(b["conf"], b["reg"]), show_rate=div(b["att"], b["conf"]), att_per_reg=div(b["att"], b["reg"]),
            cost_per_ident=div(b["spend"], b["ident"]), cost_per_reg=div(b["spend"], b["reg"]), cost_per_att=div(b["spend"], b["att"])))
    T = {k: sum(r[k] for r in rows) for k in ("spend", "impressions", "clicks", "sessions", "reg_starts", "ident", "reg", "conf", "att")}
    total_att = len(ctx.att)
    totals = dict(T, walkins=len(ctx.walkins), attendees=total_att, external_people=len(ctx.people),
                  reg_per_ident=div(T["reg"], T["ident"]), conf_per_reg=div(T["conf"], T["reg"]),
                  show_rate=div(T["att"], T["conf"]), cost_per_reg=div(T["spend"], T["reg"]),
                  blended_cost_per_att=div(T["spend"], total_att), status_counts=dict(status))
    return dict(basis="fact", as_of=str(ctx.as_of), campaigns=rows, totals=totals)


def targets_vs_actuals(ctx):
    f = funnel(ctx)["totals"]
    if not ctx.targets:
        return dict(basis="fact", note="No target version is effective on this date.", rows=[])
    t = ctx.targets[-1]
    pairs = [("Identified external people", "identified_external_people_goal", f["external_people"]),
             ("Registrations", "registration_goal", f["reg"]),
             ("Unique external visitors (attendees)", "unique_external_visitors_goal", f["attendees"]),
             ("Marketing spend vs budget (Rs)", "marketing_budget_inr", f["spend"])]
    rows = [dict(metric=m, target=t.get(k), actual=a, pct_of_target=div(a, t.get(k))) for m, k, a in pairs]
    return dict(basis="fact", target_version=t.get("target_version"), target_effective=str(t["effective_at"]),
                history=[dict(version=x.get("target_version"), effective=str(x["effective_at"]),
                              **{k: x.get(k) for _, k, _ in pairs}) for x in ctx.targets], rows=rows)


def weekly(ctx, campaign_id=None):
    """Weekly (Monday-start) activity. Spend/impressions/sessions are anonymous platform counts."""
    wk = lambda d: (d - dt.timedelta(days=d.weekday())).date()
    keep = lambda r: campaign_id is None or r.get("campaign_id") == campaign_id
    W = C.defaultdict(C.Counter)
    for r in ctx.dm:
        if keep(r):
            W[wk(r["activity_date"])].update(spend=r.get("marketing_spend_inr") or 0, impressions=r.get("impressions") or 0,
                                             sessions=r.get("landing_page_sessions") or 0)
    for p in ctx.people:
        if campaign_id is None or p.get("first_campaign_id") == campaign_id:
            W[wk(p["first_seen_at"])]["identified"] += 1
    for r in ctx.regs:
        if keep(r):
            W[wk(r["registered_at"])]["registrations"] += 1
    rows, cs, cr = [], 0, 0
    for w in sorted(W):
        cs += W[w]["spend"]
        cr += W[w]["registrations"]
        rows.append(dict(week=str(w), **{k: W[w][k] for k in ("spend", "impressions", "sessions", "identified", "registrations")},
                         cost_per_reg_week=div(W[w]["spend"], W[w]["registrations"]), cum_cost_per_reg=div(cs, cr)))
    return dict(basis="fact", campaign_id=campaign_id, rows=rows)


# ---------------------------------------------------------------- 2. diagnose
def bottlenecks(ctx):
    """For each campaign, the funnel stage furthest below the portfolio rate (in percentage points)."""
    f = funnel(ctx)
    T = f["totals"]
    stages = [("identified -> registered", "reg_per_ident"), ("registered -> confirmed", "conf_per_reg"),
              ("confirmed -> attended", "show_rate")]
    out = []
    for r in f["campaigns"]:
        gaps = [(s, r[k], T[k], (r[k] - T[k]) if r[k] is not None and T[k] is not None else None) for s, k in stages]
        valid = [g for g in gaps if g[3] is not None]
        worst = min(valid, key=lambda g: g[3]) if valid else None
        out.append(dict(campaign_id=r["campaign_id"], campaign=r["campaign"],
                        stages=[dict(stage=s, rate=v, portfolio=p, gap_pp=None if g is None else g * 100) for s, v, p, g in gaps],
                        bottleneck=None if not worst or worst[3] >= 0 else worst[0],
                        bottleneck_gap_pp=None if not worst or worst[3] >= 0 else worst[3] * 100))
    return dict(basis="fact", rows=out)


def show_by_lead_time(ctx, buckets=((0, 21), (22, 45), (46, 10_000))):
    """Show rate of confirmed registrants by campaign x days between registering and the event: tests whether a
    campaign's low show rate is about the channel or about when its people registered (Simpson's check)."""
    if not ctx.event_start:
        return dict(basis="fact", note="No event date in the data.", rows=[])
    reg_at = {r["registration_id"]: r for r in ctx.regs}
    cell = C.defaultdict(lambda: [0, 0])
    for rid, v in ctx.last.items():
        if v["status"] != "confirmed" or rid not in reg_at:
            continue
        days = (ctx.event_start - reg_at[rid]["registered_at"]).days
        b = next((f"{lo}-{hi if hi < 10_000 else '+'}" for lo, hi in buckets if lo <= days <= hi), None)
        if b:
            c = cell[(v["campaign_id"], b)]
            c[0] += 1
            c[1] += v["person_id"] in ctx.att
    rows = [dict(campaign_id=cid, campaign=ctx.name(cid), lead_days=b, confirmed=n, attended=a, show_rate=div(a, n))
            for (cid, b), (n, a) in sorted(cell.items())]
    return dict(basis="fact", rows=rows)


def email_effect(ctx):
    """Among confirmed registrants who were SENT a nurture email: did openers attend more than non-openers?"""
    ev = lambda t: {r["person_id"] for r in ctx.ie if r["event_type"] == t}
    sent, opened = ev("nurture_email_sent"), ev("nurture_email_opened")
    conf = {v["person_id"] for v in ctx.last.values() if v["status"] == "confirmed"}
    s = conf & sent
    rate = lambda g: div(sum(p in ctx.att for p in g), len(g))
    return dict(basis="fact", sent_confirmed=len(s),
                opened=dict(n=len(s & opened), show_rate=rate(s & opened)),
                not_opened=dict(n=len(s - opened), show_rate=rate(s - opened)),
                never_sent=dict(n=len(conf - sent), show_rate=rate(conf - sent)),
                caveat="Correlation only: opening is not randomly assigned.")


def guardrails(ctx):
    B = campaign_basis(ctx)
    opt = C.Counter(r["campaign_id"] for r in ctx.ie if r["event_type"] == "opted_out")
    canc = C.Counter(v["campaign_id"] for v in ctx.last.values() if v["status"] == "cancelled")
    wait = sum(1 for v in ctx.last.values() if v["status"] == "waitlisted")
    wait_att = sum(1 for v in ctx.last.values() if v["status"] == "waitlisted" and v["person_id"] in ctx.att)
    return dict(basis="fact", waitlisted=wait, waitlisted_attended=wait_att,
                rows=[dict(campaign_id=c, campaign=ctx.name(c), opt_outs=opt[c], opt_out_rate=div(opt[c], B[c]["ident"]),
                           cancellations=canc[c], cancel_rate=div(canc[c], B[c]["reg"])) for c in B])


def day_pattern(ctx):
    day = C.defaultdict(set)
    for c in ctx.admits:
        day[c["occurred_at"].date()].add(c["person_id"])
    hourly = C.Counter((c["occurred_at"].date(), c["occurred_at"].hour) for c in ctx.admits)
    total = len(ctx.att)
    days = sorted(day)
    peak = hourly.most_common(1)[0] if hourly else None
    return dict(basis="fact", days=[dict(date=str(d), people=len(day[d]), share=div(len(day[d]), total)) for d in days],
                peak_hour=None if not peak else dict(date=str(peak[0][0]), hour=peak[0][1], admits=peak[1],
                                                     share_of_day=div(peak[1], len(day[peak[0][0]]))))


STAGE_WORDS = {"identified -> registered": "people who showed interest didn't register",
               "registered -> confirmed": "people who registered didn't confirm",
               "confirmed -> attended": "people who confirmed didn't come"}


def verdicts(ctx, A):
    """Historical scale / change / stop per campaign: Rs per attendee vs the blended Rs per attendee.
    Thresholds are assumptions (A['verdict']), the bottleneck is a fact."""
    f, bn = funnel(ctx), {b["campaign_id"]: b for b in bottlenecks(ctx)["rows"]}
    capped = {r["campaign_id"] for r in project(ctx, A, scenario(A, "base"))["rows"] if r["capped"]}
    blended = f["totals"]["blended_cost_per_att"]
    v = A["verdict"]
    out = []
    for r in f["campaigns"]:
        cpa = r["cost_per_att"]
        if cpa is None or blended is None:
            d, why = "insufficient data", "No attendees or no spend recorded yet."
        elif cpa <= v["scale_max"] * blended:
            d, why = "scale", f"Rs {cpa:.0f} per attendee, at or below the Rs {blended:.0f} average across all campaigns."
            if r["campaign_id"] in capped:
                d, why = "scale with more colleges or referrers", why + (" It reaches its audience limit in the 2026 plan, so grow it with more colleges, "
                                                                          "groups or referrers, not more money.")
        elif cpa >= v["cut_min"] * blended:
            d, why = "stop / cut to a test budget", f"Rs {cpa:.0f} per attendee, {cpa / blended:.1f}x the Rs {blended:.0f} average (the stop line is {v['cut_min']}x)."
        else:
            d, why = "change", f"Rs {cpa:.0f} per attendee, {cpa / blended:.1f}x the Rs {blended:.0f} average (between 1x and the {v['cut_min']}x stop line)."
        b = bn[r["campaign_id"]]
        if b["bottleneck"]:
            why += f" Biggest drop-off: {STAGE_WORDS[b['bottleneck']]} ({-b['bottleneck_gap_pp']:.0f} points worse than the average campaign)."
        out.append(dict(campaign_id=r["campaign_id"], campaign=r["campaign"], decision=d, reason=why,
                        cost_per_att=cpa, show_rate=r["show_rate"], attendees=r["att"]))
    return dict(basis="fact + assumption (thresholds)", rule="historical: which campaigns performed well (Rs per attendee vs blended)",
                blended_cost_per_att=blended,
                thresholds=dict(scale_if_cost_per_att_at_most=f"{v['scale_max']}x blended", cut_if_at_least=f"{v['cut_min']}x blended"),
                rows=sorted(out, key=lambda x: (x["cost_per_att"] is None, x["cost_per_att"] or 0)))


# ---------------------------------------------------------------- 3. project (assumptions x facts)
DEFAULT_ASSUMPTIONS = {
    "allocation": {"C04": 200_000, "C01": 182_000, "C05": 80_000, "C07": 45_000, "C06": 35_000, "C02": 28_000, "C03": 30_000},
    "ceiling_mult": {"C06": 1.5, "C07": 2.0, "C04": 3.0, "C01": 3.0},
    "overflow_campaign": "C02",
    "referral_campaign": "C05",
    "show_cap": 0.92,
    "scenarios": {"downside": {"e": 0.50}, "base": {"e": 0.25}},
    # role: rollout = funded and counted; pilot = its budget (pilot_cost) is spent in the stretch, its benefit is not counted until
    # it passes; ops = an operational requirement paid from the operations budget, never credited. None = computed from the data.
    "bets": [
        {"id": 1, "name": "Attendance Cup", "conf": 0.7, "weeks": 6, "role": "rollout", "counted": True,
         "o": {"cap_mult": {"C04": 1.5}, "fixed_costs": {"cup": 15_000}}},
        {"id": 2, "name": "Commit-to-come", "conf": 0.4, "weeks": 2, "role": "rollout", "counted": True, "holdout": 0.5,
         "o": {"show": {"C02": 0.10, "C03": 0.10}, "fixed_costs": {"commit": 10_000}}},
        {"id": 3, "name": "Show-Up League (non-cash)", "conf": 0.4, "weeks": 2, "role": "pilot", "counted": False, "pilot_cost": 5_000,
         "o": {"ref_rate": 0.25, "cpi_mult": {"C05": 1.1}}},
        {"id": 4, "name": "Paid retargeting", "conf": 0.4, "weeks": 1, "role": "pilot", "counted": False, "pilot_cost": 5_000,
         "o": {"retarget": {"eligible": None, "reach": 0.70, "conv": 0.20, "cost": 40}}},
        {"id": 5, "name": "Gate-proof entry", "conf": 0.4, "weeks": 2, "role": "ops", "counted": False, "ops_cost": 20_000,
         "o": {"gate": {"rate": None, "recover": 0.50}}},  # ops_cost: venue operations budget, outside the marketing budget [A]
    ],
    "venue": {"day_capacity": None, "lanes": None, "admits_per_lane_hour": 250},
    "verdict": {"scale_max": 1.0, "cut_min": 1.5},
    "signals": {"min_n": 30, "reads_in_a_row": 2},
}
ASSUMPTION_NOTES = {
    "allocation": "2026 budget by campaign (Rs). Budget = sum. Placeholder: 2x 2025's Rs 3L.",
    "ceiling_mult": "Ceiling on identified people per campaign, as a multiple of 2025. Placeholder until partner-college / ambassador counts are known.",
    "overflow_campaign": "Campaign that absorbs budget other campaigns cannot use (no audience ceiling).",
    "referral_campaign": "Campaign whose audience is limited to referred friends of other registrants.",
    "show_cap": "Highest confirmed -> attended rate any campaign can reach.",
    "scenarios": "e = cost escalation: cost per identified person rises with (spend / 2025 spend)^e. Unevidenced; read from the cost index.",
    "bets": "Slide 2 ideas as model overrides. Stretch = base + rollout bets + pilot budgets. retarget.eligible and gate.rate = null means computed from the records.",
    "venue": "Entry capacity inputs. day_capacity and lanes are unknown (None).",
    "verdict": "Historical verdict thresholds: Rs per attendee vs the blended Rs per attendee.",
    "signals": "Minimum registrations and consecutive weekly reads before a signal fires.",
}


def merge(*os):
    out = {}
    for o in os:
        for k, v in o.items():
            out[k] = (out.get(k, {}) | v) if isinstance(v, dict) else v
    return out


def role(b):
    return b.get("role") or ("rollout" if b.get("counted") else "pilot")


def as_run(b, full=False):
    """A bet's overrides as it runs this year: a show lift tested with a holdout reaches only the treated share."""
    o = dict(b["o"])
    if b.get("holdout") and not full:
        o["show"] = {k: v * (1 - b["holdout"]) for k, v in (o.get("show") or {}).items()}
    return o


def funded(A, full=False):
    """The funded plan: rolled-out bets as run this year (holdouts included) plus the pilots' budgets (their benefit is not
    counted until they pass). full=True: the full-rollout counterfactual."""
    pilots = {f"pilot {b['name']}": b.get("pilot_cost") or 0 for b in A["bets"] if role(b) == "pilot"}
    return merge(*(as_run(b, full) for b in A["bets"] if role(b) == "rollout" and b.get("counted", True)), {"fixed_costs": pilots})


def scenario(A, name):
    """downside / base from A['scenarios']; stretch = base + the funded plan; '<scenario>+bets' also works."""
    if name == "stretch":
        return merge(A["scenarios"]["base"], funded(A))
    if name.endswith("+bets"):
        return merge(A["scenarios"][name[:-5]], funded(A))
    return dict(A["scenarios"][name])


def bet_facts(ctx):
    """Data behind the bets: unresolved admissions among confirmed people (cause unknown) and the retargetable share of
    unregistered leads; confirm and show rates for retargeted registrants."""
    unresolved = {c["person_id"] for c in ctx.checkins} - ctx.att
    confirmed = {v["person_id"] for v in ctx.last.values() if v["status"] == "confirmed"}
    unreg = [p for p in ctx.people if p.get("first_campaign_id") and p["person_id"] not in ctx.registered]
    opted = {r["person_id"] for r in ctx.ie if r["event_type"] == "opted_out"}
    return dict(unresolved_rate=div(len(unresolved & confirmed), len(confirmed)) or 0.0,
                eligible_share=div(sum(p["person_id"] not in opted for p in unreg), len(unreg)) or 0.0)


def check_overrides(o):
    """Bounds on bet inputs: a bad edit is refused instead of producing a silent nonsense total."""
    rt, g = o.get("retarget") or {}, o.get("gate") or {}
    for k in ("eligible", "reach", "conv"):
        if rt.get(k) is not None and not 0 <= rt[k] <= 1:
            raise ValueError(f"retarget.{k} must be between 0 and 1")
    if "cost" in rt and not (isinstance(rt["cost"], (int, float)) and rt["cost"] > 0):
        raise ValueError("retarget.cost must be > 0")
    for k in ("rate", "recover"):
        if g.get(k) is not None and not 0 <= g[k] <= 1:
            raise ValueError(f"gate.{k} must be between 0 and 1")
    if any(not isinstance(v, (int, float)) or v < 0 for v in (o.get("fixed_costs") or {}).values()) or (o.get("fixed_cost") or 0) < 0:
        raise ValueError("fixed costs must be numbers >= 0")


def _ident(b, spend, e, m=1.0):
    cpi = m * b["spend"] / b["ident"]
    return spend / (cpi * (spend / b["spend"]) ** e) if spend > 0 else 0.0


def _spend_for(b, ident, e, m=1.0):
    cpi = m * b["spend"] / b["ident"]
    return (ident * cpi / b["spend"] ** e) ** (1 / (1 - e))


def usable(b):
    return b["spend"] > 0 and b["ident"] > 0 and b["reg"] > 0 and b["conf"] > 0


def project(ctx, A, sc, B=None):
    """Slide 1 model, keyed by campaign id. Campaigns with no usable 2025 cost basis are reported, not projected."""
    B = B or campaign_basis(ctx)
    total_att, walk = len(ctx.att), len(ctx.walkins)
    walkin_share = sc.get("walkin_share", div(walk, total_att) or 0.0)
    ref = A["referral_campaign"]
    other_reg = sum(b["reg"] for c, b in B.items() if c != ref)
    ref_rate = sc.get("ref_rate", div(B.get(ref, {}).get("ident", 0), other_reg) or 0.0)
    bs = sc.get("budget_scale", 1.0)
    alloc = {c: v * bs for c, v in A["allocation"].items()}
    caps = {c: B[c]["ident"] * k * sc.get("cap_mult", {}).get(c, 1.0) for c, k in A["ceiling_mult"].items() if c in B}
    m = lambda c: sc.get("cpi_mult", {}).get(c, 1.0)
    e, over = sc["e"], A["overflow_campaign"]
    skipped = [dict(campaign_id=c, campaign=ctx.name(c), allocation=v, reason="no usable 2025 cost basis (spend, identified, registered or confirmed is zero)")
               for c, v in alloc.items() if c not in B or not usable(B[c])]
    skipped += [dict(campaign_id=c, campaign=ctx.name(c), allocation=0, reason="no 2026 allocation in the assumptions (not in the plan)")
                for c in B if c not in alloc]
    check_overrides(sc)
    fixed = (sc.get("fixed_cost") or 0.0) + sum((sc.get("fixed_costs") or {}).values())
    spill = -fixed + sum(s["allocation"] for s in skipped)
    rows = {}

    def row(c, spend, ident, capped=False):
        b = B[c]
        reg = ident * b["reg"] / b["ident"]
        conf = reg * b["conf"] / b["reg"]
        show = min(A["show_cap"], b["att"] / b["conf"] + sc.get("show", {}).get(c, 0))
        att = conf * show
        return dict(campaign_id=c, campaign=ctx.name(c), spend=spend, ident=ident, reg=reg, conf=conf, att=att,
                    impressions=ident * b["impressions"] / b["ident"], cost_per_reg=div(spend, reg), cost_per_att=div(spend, att), capped=capped)

    ok = [c for c in alloc if c in B and usable(B[c])]
    for c in ok:
        if c in (over, ref):
            continue
        spend = alloc[c]
        ident = _ident(B[c], spend, e, m(c))
        capped = c in caps and ident > caps[c]
        if capped:
            ident = caps[c]
            used = _spend_for(B[c], ident, e, m(c))
            spill += spend - used
            spend = used
        rows[c] = row(c, spend, ident, capped)
    if ref in ok:
        spend = alloc[ref]
        cap = ref_rate * sum(r["reg"] for r in rows.values())
        ident = _ident(B[ref], spend, e, m(ref))
        if ident > cap:
            used = _spend_for(B[ref], cap, e, m(ref))
            spill, spend, ident = spill + spend - used, used, cap
            rows[ref] = row(ref, spend, ident, True)
        else:
            rows[ref] = row(ref, spend, ident)
    over_budget, rt_out = 0.0, None
    rt, gate = sc.get("retarget"), sc.get("gate") or {}
    facts = bet_facts(ctx) if (rt and rt.get("eligible") is None) or (gate and gate.get("rate") is None) else {}
    if over in ok:
        avail = alloc[over] + spill  # Paid's allocation + money capped channels could not use - fixed costs
        over_budget, avail = max(0.0, -avail), max(avail, 0.0)  # costs beyond what is left: reported, never hidden
        cold = lambda x: row(over, avail - x, _ident(B[over], avail - x, e, m(over)))
        rt_spend = 0.0
        if rt:  # "retargeting only": Paid's money first re-engages identified, unregistered, not-opted-out leads (no double count)
            elig = rt["eligible"] if rt.get("eligible") is not None else facts["eligible_share"]

            def wanted(x):
                rows[over] = cold(x)
                return min(sum(r["ident"] - r["reg"] for r in rows.values()) * elig * rt["reach"] * rt["cost"], avail)
            lo, hi = 0.0, avail
            for _ in range(60):  # wanted(x) - x falls as x rises, so bisection always converges
                mid = (lo + hi) / 2
                lo, hi = (mid, hi) if wanted(mid) > mid else (lo, mid)
            rt_spend = lo
        rows[over] = cold(rt_spend)
        if rt and rt_spend > 0:
            b = {k: sum(x[k] for x in B.values()) for k in ("reg", "conf", "att")}
            reg = rt_spend / rt["cost"] * rt["conv"]
            conf, att = reg * div(b["conf"], b["reg"]), reg * div(b["conf"], b["reg"]) * div(b["att"], b["conf"])
            r = rows[over]
            rows[over] = r | dict(spend=r["spend"] + rt_spend, reg=r["reg"] + reg, conf=r["conf"] + conf, att=r["att"] + att,
                                  cost_per_reg=div(r["spend"] + rt_spend, r["reg"] + reg), cost_per_att=div(r["spend"] + rt_spend, r["att"] + att),
                                  retarget_spend=rt_spend)
            rt_out = dict(spend=rt_spend, reached=rt_spend / rt["cost"], reg=reg, att=att)
        spill = 0.0
    rows = list(rows.values())
    tot = {k: sum(r[k] for r in rows) for k in ("spend", "impressions", "ident", "reg", "conf", "att")}
    rate = gate.get("rate") if gate.get("rate") is not None else facts.get("unresolved_rate", 0.0)
    # recoveries come only from confirmed people not already counted as attending, so attendees never exceed confirmations
    gate_recovered = min(tot["conf"] * rate * gate.get("recover", 0.0), max(tot["conf"] - tot["att"], 0.0)) if gate else 0.0
    tot["att"] += gate_recovered
    if tot["att"] > tot["reg"] + 1e-6:
        raise ValueError("these assumptions give more registered attendees than registrations")
    total = tot["att"] / (1 - walkin_share) if walkin_share < 1 else tot["att"]
    budget = sum(alloc.values())
    return dict(rows=rows, totals=tot, total_attendees=total, walkins=total - tot["att"], unspent=spill,
                budget=budget, fixed_cost=fixed, over_budget=over_budget, retarget=rt_out, gate_recovered=gate_recovered,
                cost_per_att=div(budget, total), ref_rate=ref_rate, walkin_share=walkin_share, skipped=skipped)


def capacity(ctx, A, total):
    dp = day_pattern(ctx)
    if not dp["days"] or not dp["peak_hour"]:
        return dict(note="No check-in history to derive the day pattern.")
    top = max(d["share"] for d in dp["days"])
    day = total * top
    peak = day * dp["peak_hour"]["share_of_day"]
    v = A["venue"]
    lanes = math.ceil(peak / v["admits_per_lane_hour"]) if v.get("admits_per_lane_hour") else None
    return dict(busiest_day_people=day, peak_hour_admits=peak, lanes_needed=lanes,
                day_capacity=v.get("day_capacity"), lanes_available=v.get("lanes"),
                fits=None if v.get("day_capacity") is None else day <= v["day_capacity"])


def plan(ctx, A):
    """Projection for every scenario, labelled projection; the 2025 facts beside it."""
    B = campaign_basis(ctx)
    out = {}
    for s in ("downside", "base", "stretch", "downside+bets"):
        p = project(ctx, A, scenario(A, s), B)
        p["capacity"] = capacity(ctx, A, p["total_attendees"])
        out[s] = p
    half = project(ctx, A, merge(scenario(A, "base"), {"budget_scale": 0.5}), B)
    full = project(ctx, A, merge(A["scenarios"]["base"], funded(A, full=True)), B)
    return dict(basis="projection", actual_attendees=len(ctx.att), scenarios=out,
                same_budget_as_history=dict(budget=half["budget"], total_attendees=half["total_attendees"]),
                stretch_full_rollout=dict(total_attendees=full["total_attendees"],
                                          note="the funded plan if commit-to-come reached everyone (no 50/50 holdout); this year's stretch includes the holdout"))


def bets_table(ctx, A, scen="base"):
    """Slide 2: each bet alone, its in-plan (leave-one-out) value, EV = in-plan x confidence."""
    B = campaign_basis(ctx)
    sc0 = scenario(A, scen)
    run = lambda o: project(ctx, A, merge(sc0, o), B)["total_attendees"]
    t0 = run({})
    all_o = funded(A)
    t_all = run(all_o)
    rows = []
    for b in A["bets"]:
        alone = run(b["o"]) - t0
        if role(b) == "rollout" and b.get("counted", True):  # what removing it from the funded plan loses (its own cost returns)
            rest = merge(*(as_run(x) for x in A["bets"] if role(x) == "rollout" and x.get("counted", True) and x is not b), {"fixed_costs": {}})
            rest["fixed_costs"] = {k: v for k, v in all_o.get("fixed_costs", {}).items() if k not in (b["o"].get("fixed_costs") or {})}
            inplan = t_all - run(rest)
        else:  # pilot / ops: what scaling it on top of the funded plan would add
            inplan = run(merge(all_o, b["o"])) - t_all
        rows.append(dict(id=b["id"], name=b["name"], role=role(b), counted=role(b) == "rollout", conf=b["conf"], people_weeks=b["weeks"],
                         pilot_cost=b.get("pilot_cost"), ops_cost=b.get("ops_cost"), holdout=b.get("holdout"),
                         alone=alone, in_plan=inplan, ev=inplan * b["conf"]))
    return dict(basis="projection", scenario=scen, start=t0, with_counted_bets=t_all, rows=rows)


def tornado(ctx, A):
    B = campaign_basis(ctx)
    st = scenario(A, "stretch")
    t0 = project(ctx, A, st, B)["total_attendees"]
    cm = lambda f: {c: f * st.get("cap_mult", {}).get(c, 1) for c in A["ceiling_mult"]}
    tests = {"Cost escalation e = 0.50": {"e": 0.5}, "Budget -20%": {"budget_scale": 0.8},
             "Every ceiling x2/3": {"cap_mult": cm(2 / 3)}, "Commit-to-come lift is zero": {"show": {}},
             "Cup signs no extra colleges": {"cap_mult": {}}, "Referral rate 0.12": {"ref_rate": 0.12},
             "Every ceiling x4/3": {"cap_mult": cm(4 / 3)}}
    rows = [dict(variable=k, change=project(ctx, A, dict(st) | o, B)["total_attendees"] - t0) for k, o in tests.items()]
    return dict(basis="projection", stretch=t0, rows=sorted(rows, key=lambda r: r["change"]))


def what_if(ctx, A, changes, scen="stretch"):
    """Apply temporary assumption changes (not saved) and compare. changes: allocation {cid: Rs},
    ceiling_mult {cid: x}, e, budget_scale, show {cid: pp}, cpi_mult {cid: x}."""
    A2 = copy.deepcopy(A)
    for k in ("allocation", "ceiling_mult"):
        A2[k].update(changes.get(k) or {})
    sc_over = {k: changes[k] for k in ("e", "budget_scale", "show", "cpi_mult", "ref_rate") if k in changes}
    before = project(ctx, A, scenario(A, scen))
    after = project(ctx, A2, merge(scenario(A2, scen), sc_over))
    by = lambda p: {r["campaign_id"]: r for r in p["rows"]}
    b, a = by(before), by(after)
    return dict(basis="projection", scenario=scen, saved=False, changes=changes,
                before=dict(total_attendees=before["total_attendees"], budget=before["budget"], cost_per_att=before["cost_per_att"]),
                after=dict(total_attendees=after["total_attendees"], budget=after["budget"], cost_per_att=after["cost_per_att"]),
                delta_attendees=after["total_attendees"] - before["total_attendees"],
                campaigns=[dict(campaign_id=c, campaign=ctx.name(c), att_before=(b.get(c) or {}).get("att"), att_after=(a.get(c) or {}).get("att"),
                                spend_before=(b.get(c) or {}).get("spend"), spend_after=(a.get(c) or {}).get("spend"),
                                capped_after=(a.get(c) or {}).get("capped")) for c in sorted(set(a) | set(b))],
                skipped=after["skipped"])


# ---------------------------------------------------------------- 4. signals (Slide 3)
def pace_curve(ctx, weeks_out=(10, 8, 6, 4, 2, 1)):
    n = len(ctx.regs)
    if not n or not ctx.event_start:
        return {}
    return {w: sum(r["registered_at"] < ctx.event_start - dt.timedelta(weeks=w) for r in ctx.regs) / n for w in weeks_out}


def pace_lines(ctx, A):
    """Projection: expected campaign attendees needed with w weeks to go, for downside+bets and stretch."""
    pc = pace_curve(ctx)
    tg = {s: project(ctx, A, scenario(A, s))["totals"]["att"] for s in ("downside+bets", "stretch")}
    return dict(basis="projection (history's timing x plan target)", targets=tg,
                rows=[dict(weeks_to_go=w, history_share=s, downside_line=s * tg["downside+bets"], stretch_line=s * tg["stretch"])
                      for w, s in pc.items()])


def curve(ctx, cid, weeks):
    """Cumulative Rs per registration at campaign week N (week 1 starts at the campaign's first spend day)."""
    if cid not in ctx.start:
        return None, 0
    cut = ctx.start[cid] + dt.timedelta(weeks=weeks)
    sp = sum(r.get("marketing_spend_inr") or 0 for r in ctx.dm if r["campaign_id"] == cid and r["activity_date"] < cut)
    n = sum(1 for r in ctx.regs if r["campaign_id"] == cid and r["registered_at"] < cut)
    return div(sp, n), n


def bands(ctx, A, scen="stretch"):
    """Per campaign: green = plan cost index; red = index where a registration buys an expected attendee no cheaper
    than the next rupee in the overflow campaign (marginal = average / (1 - e))."""
    B = campaign_basis(ctx)
    sc = scenario(A, scen)
    p = {r["campaign_id"]: r for r in project(ctx, A, sc, B)["rows"]}
    over = p.get(A["overflow_campaign"])
    pm = div(over["spend"], over["att"]) / (1 - sc["e"]) if over and over["att"] else None
    out = {}
    for c, r in p.items():
        reg_hist = div(B[c]["spend"], B[c]["reg"])
        apr = div(r["att"], r["reg"])
        out[c] = dict(campaign=ctx.name(c), hist_cost_per_reg=reg_hist, plan_cost_per_reg=r["cost_per_reg"],
                      green=div(r["cost_per_reg"], reg_hist),
                      red=None if c == A["overflow_campaign"] or pm is None else div(pm * apr, reg_hist),
                      att_per_reg=apr, capped=r["capped"])
    return out, pm, p


def signals(ctx, base_ctx, A):
    """Slide 3 rules on the loaded data, read as the in-flight campaign against the original (baseline) records at the
    same campaign week. With unchanged data every index is 1.00; edits move it."""
    bd, pm, prow = bands(base_ctx, A)
    over = A["overflow_campaign"]
    mn = A["signals"]["min_n"]
    N = max(1, int(A["signals"].get("reads_in_a_row", 2)))

    def gate(reads, n):  # reads: weekly bands, newest first. No rule fires on noise: N reads in a row in one band.
        if n < mn or reads[0] is None:
            return "insufficient data", f"{n} registrations to date; rules need {mn}."
        if any(x != reads[0] for x in reads[:N]) or len(reads) < N:
            return f"watch ({reads[0]})", f"Fewer than {N} weekly reads in a row in this band; rules need {N}."
        return reads[0], f"{N} weekly reads in a row."

    rows = []
    for c, b in bd.items():
        if c not in ctx.start:
            rows.append(dict(campaign_id=c, campaign=b["campaign"], status="no data", reason="No spend recorded yet."))
            continue
        week = max(1, ((ctx.cut - ctx.start[c]).days + 6) // 7)
        cur, n = curve(ctx, c, week)
        prev, n_prev = curve(ctx, c, week - 1) if week > 1 else (None, 0)
        hist, hn = curve(base_ctx, c, week)
        histp, _ = curve(base_ctx, c, week - 1) if week > 1 else (None, 0)
        idx, idx_prev = div(cur, hist), div(prev, histp)
        base_row = dict(campaign_id=c, campaign=b["campaign"], campaign_week=week, registrations_to_date=n,
                        cost_per_reg_to_date=cur, baseline_cost_per_reg_same_week=hist, index=idx, index_last_week=idx_prev,
                        green_max=b["green"], red_min=b["red"], capped_in_plan=b["capped"])
        if c == over:
            def cpi_at(cut):  # cumulative Rs per identified person up to a cut-off
                return div(sum(r.get("marketing_spend_inr") or 0 for r in ctx.dm if r["campaign_id"] == c and r["activity_date"] < cut),
                           sum(1 for p in ctx.people if p.get("first_campaign_id") == c and p["first_seen_at"] < cut))
            plan_cpi = div(prow[c]["spend"], prow[c]["ident"]) if c in prow else None
            hist_cpi = div(campaign_basis(base_ctx)[c]["spend"], campaign_basis(base_ctx)[c]["ident"])
            cband = lambda x: None if x is None or plan_cpi is None else "green" if x <= plan_cpi else "red" if x >= hist_cpi else "amber"
            cpis = [cpi_at(ctx.cut - dt.timedelta(weeks=k)) for k in range(N)]
            st, why = gate([cband(x) for x in cpis], n)
            rows.append(base_row | dict(rule="cost per identified person", cost_per_ident=cpis[0], green_cpi_max=plan_cpi,
                                        red_cpi_min=hist_cpi, status=st, reason=why,
                                        action={"green": "keep the extra budget here", "amber": "narrow the audience",
                                                "red": "cut to its floor allocation"}.get(st, "wait")))
            continue
        def band(i):
            if i is None:
                return None
            return "green" if i <= b["green"] else ("red" if b["red"] is not None and i >= b["red"] else "amber")
        reads = [band(idx), band(idx_prev)] + [band(div(curve(ctx, c, week - k)[0], curve(base_ctx, c, week - k)[0])) if week - k >= 1 else None
                                                for k in range(2, N)]
        st, why = gate(reads, n)
        act = {"green": "add budget" if not b["capped"] else "on plan; grow it with more colleges or groups, not more money",
               "amber": "change the offer or creative; hold budget", "red": "move the money to the next-best use"}
        rows.append(base_row | dict(rule="cost index", status=st, reason=why, action=act.get(st, "wait")))
    return dict(basis="fact (current vs baseline) + projection (band edges)", paid_marginal_cost_per_att=pm, rows=rows)


def bet_tests(ctx, A):
    """Can each test detect its effect in time? (Slide 3 backup)"""
    B = campaign_basis(ctx)
    st = project(ctx, A, scenario(A, "stretch"), B)
    rows = {r["campaign_id"]: r for r in st["rows"]}
    pc = pace_curve(ctx)
    amb = rows.get("C01")
    det = {w: 1 - math.exp(-1.96 * math.sqrt(2 / (amb["reg"] * s / 2))) for w, s in pc.items() if s} if amb else {}
    cold = [c for c in ("C02", "C03") if c in rows and B[c]["conf"]]
    out = dict(basis="projection", ambassador_pay_split_detectable_drop_by_weeks_to_go=det,
               gate_unresolved_admissions_rate=bet_facts(ctx)["unresolved_rate"])
    if cold:
        n = sum(rows[c]["conf"] for c in cold)
        p0 = div(sum(B[c]["att"] for c in cold), sum(B[c]["conf"] for c in cold))
        se = math.sqrt(p0 * (1 - p0) * (1 / (n * 0.8) + 1 / (n * 0.2)))
        out["commit_to_come_80_20"] = dict(confirmed=n, control_show=p0, keep_if_observed_lift_pp=1.96 * se * 100, mde80_pp=2.8 * se * 100)
    return out
