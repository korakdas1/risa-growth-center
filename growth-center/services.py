"""One service layer for both the dashboard API (app.py) and the AI analyst's tools (analyst.py).
Every call reads the database fresh: no cache, so an edit shows up in the next answer."""
import collections as C
import datetime as dt

import threading

import calc
import store

# CPU-bound under the GIL: parallel builds thrash (8 at once took 7.3 s vs ~1.4 s one by one), so build one at a time.
_BUILD = threading.Lock()


def _date(as_of):
    if not as_of:
        return None
    return as_of if isinstance(as_of, dt.date) else dt.date.fromisoformat(str(as_of)[:10])


def ctx(as_of=None):
    with _BUILD:
        return calc.Ctx(store.load(), _date(as_of))


def meta():
    D = store.load(["event", "campaigns", "daily_marketing"])
    ev = (D["event"] or [{}])[0]
    return dict(event=ev, campaigns=[dict(campaign_id=c["campaign_id"], campaign_name=c["campaign_name"], channel=c.get("channel"),
                                          owner_id=c.get("owner_id"), owner_name=c.get("owner_name")) for c in D["campaigns"]],
                owners=store.owners(), data_version=store.get_meta("data_version"), source=store.get_meta("source"),
                edits_since_load=store.edits_since_import(),
                data_loaded=store.get_meta("data_loaded"),
                first_date=str(min((r["activity_date"] for r in D["daily_marketing"]), default="")),
                last_date=str(ev.get("history_end") or ""), today=str(dt.date.today()))


def overview(as_of=None):
    c = ctx(as_of)
    f = calc.funnel(c)
    open_tasks = [t for t in store.tasks() if t["status"] not in ("done", "proposed")]
    overdue = [t for t in open_tasks if t["due_date"] and t["due_date"] < str(dt.date.today())]
    return dict(basis="fact", as_of=str(c.as_of), event=dict(name=c.event.get("event_name"), starts=str(c.event_start), ends=str(c.event_end)),
                totals=f["totals"], targets=calc.targets_vs_actuals(c), verdicts=calc.verdicts(c, store.assumptions()),
                day_pattern=calc.day_pattern(c), tasks=dict(open=len(open_tasks), overdue=len(overdue)),
                data=dict(version=store.get_meta("data_version"), source=store.get_meta("source"), recent_changes=store.change_log(5)))


def campaigns(as_of=None):
    c = ctx(as_of)
    A = store.assumptions()
    f = calc.funnel(c)
    v = {r["campaign_id"]: r for r in calc.verdicts(c, A)["rows"]}
    b = {r["campaign_id"]: r for r in calc.bottlenecks(c)["rows"]}
    T = C.Counter(t["campaign_id"] for t in store.tasks() if t["status"] not in ("done", "proposed"))
    rows = [r | dict(decision=v[r["campaign_id"]]["decision"], reason=v[r["campaign_id"]]["reason"],
                     bottleneck=b[r["campaign_id"]]["bottleneck"], open_tasks=T[r["campaign_id"]],
                     plan_allocation=A["allocation"].get(r["campaign_id"]), plan_allocation_basis="assumption",
                     decision_basis="assumption-based rule (verdict thresholds) applied to facts; not itself a fact", campaign_record=c.campaigns[r["campaign_id"]])
            for r in f["campaigns"]]
    return dict(basis="funnel numbers are fact; plan_allocation is an assumption; decision/reason apply the verdict thresholds (assumption) to facts", as_of=str(c.as_of), totals=f["totals"], rows=rows)


def campaign_detail(campaign_id, as_of=None):
    c = ctx(as_of)
    if campaign_id not in c.campaigns:
        raise KeyError(f"unknown campaign_id {campaign_id!r}")
    row = next(r for r in calc.funnel(c)["campaigns"] if r["campaign_id"] == campaign_id)
    return dict(basis="fact", as_of=str(c.as_of), kpis=row, weekly=calc.weekly(c, campaign_id)["rows"],
                lead_time=[r for r in calc.show_by_lead_time(c)["rows"] if r["campaign_id"] == campaign_id],
                guardrails=next((r for r in calc.guardrails(c)["rows"] if r["campaign_id"] == campaign_id), None),
                bottleneck=next(r for r in calc.bottlenecks(c)["rows"] if r["campaign_id"] == campaign_id),
                tasks=store.tasks({"campaign_id": campaign_id}), record=c.campaigns[campaign_id])


def trend(campaign_id=None, as_of=None):
    c = ctx(as_of)
    return calc.weekly(c, campaign_id) | {"as_of": str(c.as_of)}


def trend_by_campaign(as_of=None):
    """Every campaign's weekly series from ONE context (the chart used to make one call per campaign: ~14 s under load)."""
    c = ctx(as_of)
    return dict(basis="fact", as_of=str(c.as_of), campaigns={cid: calc.weekly(c, cid)["rows"] for cid in c.campaigns})


def diagnosis(as_of=None):
    c = ctx(as_of)
    return dict(basis="fact", as_of=str(c.as_of), bottlenecks=calc.bottlenecks(c)["rows"],
                show_by_lead_time=calc.show_by_lead_time(c)["rows"], email_effect=calc.email_effect(c),
                guardrails=calc.guardrails(c), day_pattern=calc.day_pattern(c))


def signals(as_of=None):
    c, A = ctx(as_of), store.assumptions()
    base = calc.Ctx(store.baseline())  # full original records: band edges need the whole 2025; curves cut by week themselves
    s = calc.signals(c, base, A)
    for r in s["rows"]:  # the model copies the nearest label, so mark judgements per row
        r["status_action_basis"] = "assumption-based rule (signal bands, gates) applied to facts; not itself a fact"
    return dict(s, as_of=str(c.as_of), pace=calc.pace_lines(base, A), bet_tests=calc.bet_tests(base, A),
                explainer="Cost index = this campaign's cumulative Rs per registration / the original 2025 records' at the same "
                          "campaign week. Green <= plan index; red >= the index where an expected attendee costs at least the next "
                          "rupee in the overflow campaign. Pace lines are projections for 2026 and have no 2026 actuals to compare yet.")


def plan():
    c, A = ctx(), store.assumptions()
    return dict(calc.plan(c, A), bets=calc.bets_table(c, A), bets_downside=calc.bets_table(c, A, "downside"),
                tornado=calc.tornado(c, A), assumptions=store.assumptions_full())


def what_if(changes, scenario="stretch"):
    return calc.what_if(ctx(), store.assumptions(), changes, scenario)


# ---------------------------------------------------------------- generic query over CLEANED views
VIEWS = {
    "people": "External people only (staff/internal/test removed). One row per person.",
    "registrations": "External registrations with their latest status as of the date. One row per registration.",
    "attendance": "Verified, admitted check-ins of external people (an attendee can have several).",
    "interactions": "Identified interest/engagement events of external people.",
    "daily_marketing": "Anonymous platform counts per campaign per day. NOT people; do not sum reach as unique people.",
    "campaigns": "Campaign records.",
    "tasks": "Tasks in the management tool.",
}


def _views(c):
    status = {v["registration_id"]: v["status"] for v in c.last.values()}
    first = {p["person_id"]: p for p in c.people}
    pstatus = {}
    for v in c.last.values():
        pstatus[v["person_id"]] = v["status"]
    ev = c.event_start
    return {
        "people": [dict(person_id=p["person_id"], first_campaign_id=p.get("first_campaign_id"), first_touch_source=p.get("first_touch_source"),
                        first_seen_at=p["first_seen_at"], registered=p["person_id"] in c.registered, latest_status=pstatus.get(p["person_id"]),
                        attended=p["person_id"] in c.att, walk_in=p["person_id"] in c.walkins) for p in c.people],
        "registrations": [dict(registration_id=r["registration_id"], person_id=r["person_id"], campaign_id=r["campaign_id"],
                               registered_at=r["registered_at"], latest_status=status.get(r["registration_id"]),
                               attended=r["person_id"] in c.att, lead_days=(ev - r["registered_at"]).days if ev else None) for r in c.regs],
        "attendance": [dict(person_id=a["person_id"], campaign_id=a.get("campaign_id"), occurred_at=a["occurred_at"], source=a.get("source"),
                            walk_in=a["person_id"] in c.walkins, first_campaign_id=(first.get(a["person_id"]) or {}).get("first_campaign_id"))
                       for a in c.admits],
        "interactions": [dict(person_id=r["person_id"], campaign_id=r.get("campaign_id"), event_type=r["event_type"], occurred_at=r["occurred_at"])
                         for r in c.ie],
        "daily_marketing": [{k: r.get(k) for k in ("campaign_id", "activity_date", "impressions", "clicks", "reported_reach",
                                                   "landing_page_sessions", "registration_starts", "marketing_spend_inr", "platform")} for r in c.dm],
        "campaigns": list(c.campaigns.values()),
        "tasks": store.tasks(),
    }


VIEW_FIELDS = {  # so an empty view (e.g. no check-ins yet) still knows its fields
    "people": ["person_id", "first_campaign_id", "first_touch_source", "first_seen_at", "registered", "latest_status", "attended", "walk_in"],
    "registrations": ["registration_id", "person_id", "campaign_id", "registered_at", "latest_status", "attended", "lead_days"],
    "attendance": ["person_id", "campaign_id", "occurred_at", "source", "walk_in", "first_campaign_id"],
    "interactions": ["person_id", "campaign_id", "event_type", "occurred_at"],
    "daily_marketing": ["campaign_id", "activity_date", "impressions", "clicks", "reported_reach", "landing_page_sessions",
                        "registration_starts", "marketing_spend_inr", "platform"],
}

OPS = {"=": lambda a, b: a == b, "!=": lambda a, b: a != b, ">": lambda a, b: a is not None and a > b,
       ">=": lambda a, b: a is not None and a >= b, "<": lambda a, b: a is not None and a < b,
       "<=": lambda a, b: a is not None and a <= b, "in": lambda a, b: a in b,
       "contains": lambda a, b: a is not None and str(b).lower() in str(a).lower()}


def _coerce(sample, v):
    if isinstance(sample, dt.datetime) and isinstance(v, str):
        return dt.datetime.fromisoformat(v.replace("T", " "))
    if isinstance(sample, bool) and isinstance(v, str):
        return v.lower() in ("true", "1", "yes")
    if isinstance(sample, (int, float)) and not isinstance(sample, bool) and isinstance(v, str):
        return float(v)
    return v


def _bucket(v, g):
    if not isinstance(v, dt.datetime):
        return v
    return {"day": v.date().isoformat(), "week": (v - dt.timedelta(days=v.weekday())).date().isoformat(),
            "month": v.strftime("%Y-%m"), "hour": v.hour}.get(g, v.isoformat(sep=" "))


def query(view, filters=None, group_by=None, metrics=None, as_of=None, sort=None, limit=50):
    """filters: [{field, op, value}]; group_by: ["field" or "field:day|week|month|hour"];
    metrics: [{agg: count|count_distinct|sum|avg|min|max, field}]. Returns grouped rows."""
    c = ctx(as_of)
    V = _views(c)
    if view not in V:
        raise ValueError(f"unknown view {view!r}; views: {list(VIEWS)}")
    rows = V[view]
    fields = set(rows[0]) if rows else set(VIEW_FIELDS.get(view) or store.columns(view))
    for f in filters or []:
        if f["field"] not in fields:
            raise ValueError(f"unknown field {f['field']!r} in {view}; fields: {sorted(fields)}")
        if f.get("op", "=") not in OPS:
            raise ValueError(f"op must be one of {list(OPS)}")
        sample = next((r[f["field"]] for r in rows if r[f["field"]] is not None), None)
        val = [_coerce(sample, x) for x in f["value"]] if isinstance(f["value"], list) else _coerce(sample, f["value"])
        rows = [r for r in rows if OPS[f.get("op", "=")](r[f["field"]], val)]
    metrics = list(metrics or [{"agg": "count"}])
    if view in EVENT_VIEWS and not any(m.get("agg") == "count_distinct" and m.get("field") == "person_id" for m in metrics):
        metrics.append({"agg": "count_distinct", "field": "person_id"})  # rows are events: always say how many people they are
    groups = C.defaultdict(list)
    gspec = [(g.split(":") + [None])[:2] for g in (group_by or [])]
    for g, _ in gspec:
        if g not in fields:
            raise ValueError(f"unknown group_by field {g!r}; fields: {sorted(fields)}")
    for r in rows:
        groups[tuple(_bucket(r[g], b) for g, b in gspec)].append(r)
    out = []
    for key, rs in groups.items():
        d = {f"{g}{':' + b if b else ''}": k for (g, b), k in zip(gspec, key)}
        for m in metrics:
            agg, fld = m["agg"], m.get("field")
            if agg != "count" and fld not in fields:
                raise ValueError(f"metric {agg} needs a valid field; fields: {sorted(fields)}")
            vals = [r[fld] for r in rs if fld and r.get(fld) is not None]
            nums = [float(v) for v in vals if isinstance(v, (int, float))]
            d[f"{agg}{'_' + fld if fld else ''}"] = {
                "count": len(rs), "count_distinct": len(set(vals)), "sum": sum(nums),
                "avg": calc.div(sum(nums), len(nums)), "min": min(vals, default=None), "max": max(vals, default=None)}[agg]
        out.append(d)
    if sort:
        k = sort.lstrip("-")
        out.sort(key=lambda d: (d.get(k) is None, d.get(k) if not isinstance(d.get(k), dt.datetime) else d.get(k).isoformat()),
                 reverse=sort.startswith("-"))
    basis = "fact (anonymous platform counts, not people)" if view == "daily_marketing" else "fact"
    res = dict(basis=basis, view=view, as_of=str(c.as_of), matched_rows=len(rows), groups=len(out), rows=out[:limit], truncated=len(out) > limit)
    if view in EVENT_VIEWS:
        res["matched_people"] = len({r["person_id"] for r in rows})
        res["note"] = EVENT_VIEWS[view]
    return res


EVENT_VIEWS = {
    "attendance": "Rows are check-in EVENTS; one attendee can have several. 'count' and matched_rows are events. "
                  "Attendees / walk-ins / people = count_distinct_person_id and matched_people. This view holds only verified, "
                  "admitted check-ins of external people; ALL check-in records (incl. denied, unverified, staff/test) = "
                  "data_dictionary.raw_table_rows.checkins.",
    "interactions": "Rows are interaction events; one person can have many. People = count_distinct_person_id and matched_people. "
                    "These are identified people who interacted, NOT everyone who saw an ad (ad reach is anonymous).",
}


NOT_IN_DATA = ["ticket price or revenue", "age, gender, college or city of people", "2026 actual results in the supplied historical workbook (forecast outputs are projections; separate experiment scorecards may contain labelled user observations)",
                     "venue capacity and entry lanes (placeholders)", "partner-college or ambassador counts",
                     "cost of anything except marketing spend", "competitor events", "why someone did or did not attend",
                     "how many unique people saw an ad: impressions and reported_reach are anonymous platform counts, and identified "
                     "people are only those who interacted, not everyone reached"]


def data_dictionary():
    D = store.load(["readme", "field_guide"])
    return dict(
        views={k: dict(description=v) for k, v in VIEWS.items()},
        raw_table_rows={t: store.page(t, limit=1)["total"] for t in ("people", "registrations", "registration_history", "checkins", "interest_engagement", "daily_marketing")},
        raw_vs_views="raw_table_rows are stored rows after de-duplication on stable IDs, before cleaning (denied, unverified, staff/test and repeat rows included). Views are cleaned.",
        view_fields={k: sorted(v[0].keys()) if v else VIEW_FIELDS.get(k, []) for k, v in _views(ctx()).items()},
        definitions={
            "attendee": "external person with an admitted + verified check-in (walk-ins included)",
            "walk-in": "attendee with no registration",
            "identified person": "external person in the People table; campaign = first_campaign_id",
            "registration status": "latest Registration History version effective on the as-of date",
            "campaign attendees": "attendees whose first campaign is this campaign (first-touch attribution)",
            "marketing counts": "impressions, clicks, reach, sessions, registration_starts are anonymous platform counts, not people",
            "spend": "net posted debits less credits (credits are negative rows)"},
        not_in_data=NOT_IN_DATA,
        readme=[r.get("description") for r in D["readme"]],
        field_guide=[{k: r.get(k) for k in ("source_table", "field", "meaning")} for r in D["field_guide"]])
