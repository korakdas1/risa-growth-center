"""Independent expected numbers, straight from a workbook with plain openpyxl.
Shares no code with calc / store / services, so it can catch a bug in the shared calculation layer.
Rules (from the workbook's Read me and the debate audit): dedupe stable IDs (first copy wins), external people only,
latest Registration History version per registration, attendee = external person with an admitted + verified check-in,
records cut at the end of `as_of` (default: the Event sheet's history_end)."""
import datetime as dt
from collections import defaultdict

import openpyxl

KEYS = {"Campaigns": "campaign_id", "Daily Marketing": "activity_id", "People": "person_id", "Registrations": "registration_id",
        "Registration History": "history_id", "Check-ins": "event_id", "Event": None, "Targets": None}


def _d(v):
    if v is None or v == "":
        return None
    if isinstance(v, dt.datetime):
        return v.replace(tzinfo=None) if v.tzinfo is None else (v.astimezone(dt.timezone(dt.timedelta(hours=5, minutes=30))).replace(tzinfo=None))
    if isinstance(v, dt.date):
        return dt.datetime(v.year, v.month, v.day)
    return _d(dt.datetime.fromisoformat(str(v).replace("Z", "+00:00")))


def read(path):
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    out = {}
    for name, key in KEYS.items():
        rows = wb[name].iter_rows(values_only=True)
        head = list(next(rows))
        seen, keep, raw = set(), [], 0
        for r in rows:
            if all(v is None for v in r):
                continue
            raw += 1
            d = dict(zip(head, r))
            if key:
                if d[key] in seen:
                    continue
                seen.add(d[key])
            keep.append(d)
        out[name] = dict(rows=keep, raw=raw)
    return out


def expected(path, as_of=None):
    W = read(path)
    ev = W["Event"]["rows"][0]
    end = _d(as_of) if as_of else _d(ev.get("history_end"))
    cut = dt.datetime(end.year, end.month, end.day) + dt.timedelta(days=1)
    ok = lambda r, k: _d(r.get(k)) is not None and _d(r.get(k)) < cut
    ptype = {p["person_id"]: p.get("person_type") for p in W["People"]["rows"]}
    ext = lambda pid: ptype.get(pid) == "external"

    spend = defaultdict(float)
    for r in W["Daily Marketing"]["rows"]:
        if ok(r, "activity_date"):
            spend[r["campaign_id"]] += float(r.get("marketing_spend_inr") or 0)
    ident = defaultdict(set)
    for p in W["People"]["rows"]:
        if p.get("person_type") == "external" and ok(p, "first_seen_at"):
            ident[p.get("first_campaign_id")].add(p["person_id"])
    reg = defaultdict(set)
    registered = set()
    for r in W["Registrations"]["rows"]:
        if ok(r, "registered_at") and ext(r["person_id"]):
            reg[r["campaign_id"]].add(r["person_id"])
            registered.add(r["person_id"])
    latest = {}
    for h in W["Registration History"]["rows"]:
        if ok(h, "effective_at"):
            cur = latest.get(h["registration_id"])
            if cur is None or _d(h["effective_at"]) >= _d(cur["effective_at"]):
                latest[h["registration_id"]] = h
    conf = defaultdict(set)
    for h in latest.values():
        if h["status"] == "confirmed" and ext(h["person_id"]):
            conf[h["campaign_id"]].add(h["person_id"])
    attendees = {c["person_id"] for c in W["Check-ins"]["rows"]
                 if ok(c, "occurred_at") and c.get("result") == "admitted" and c.get("verification") == "verified" and ext(c["person_id"])}

    ids = {c["campaign_id"] for c in W["Campaigns"]["rows"]} | set(spend) | {k for k in ident if k} | set(reg)
    camps = {}
    for cid in sorted(ids):
        att = len(attendees & ident[cid])
        camps[cid] = dict(spend=spend[cid], ident=len(ident[cid]), reg=len(reg[cid]), conf=len(conf[cid]), att=att,
                          cost_per_att=(spend[cid] / att) if att else None, show_rate=(att / len(conf[cid])) if conf[cid] else None)
    total_spend = sum(spend.values())
    targets = sorted((t for t in W["Targets"]["rows"] if ok(t, "effective_at")), key=lambda t: _d(t["effective_at"]))
    return dict(
        as_of=end.date().isoformat(), campaigns=camps,
        totals=dict(spend=total_spend, attendees=len(attendees), walkins=len(attendees - registered),
                    reg=sum(len(s) for s in reg.values()), conf=sum(len(s) for s in conf.values()),
                    att=sum(c["att"] for c in camps.values()), external_people=sum(len(s) for s in ident.values()),
                    blended_cost_per_att=(total_spend / len(attendees)) if attendees else None),
        target=targets[-1] if targets else None,
        raw_rows={k: v["raw"] for k, v in W.items()}, dedup_rows={k: len(v["rows"]) for k, v in W.items()})


def changed_workbook(seed, p):
    """New campaign C08 (Rs 20,000 spend, 30 people, 20 confirmed, 15 attend) and Paid Social spend doubled."""
    wb = openpyxl.load_workbook(seed)
    ws = wb["Daily Marketing"]
    h = [x.value for x in ws[1]]
    for row in ws.iter_rows(min_row=2):
        if row[h.index("campaign_id")].value == "C02":
            row[h.index("marketing_spend_inr")].value *= 2

    def add(name, rows):
        w = wb[name]
        hh = [x.value for x in w[1]]
        for d in rows:
            w.append([d.get(k) for k in hh])
    add("Campaigns", [dict(campaign_id="C08", campaign_name="Campus Radio", channel="radio", owner_id="T03", owner_name="Meera Iyer")])
    add("Daily Marketing", [dict(activity_id=f"AD-C08-{i}", campaign_id="C08", activity_date=dt.datetime(2025, 3, 1 + i), marketing_spend_inr=2000)
                            for i in range(10)])
    add("People", [dict(person_id=f"C08P{i:04d}", person_type="external", first_campaign_id="C08", first_seen_at=dt.datetime(2025, 3, 5, 10)) for i in range(30)])
    add("Registrations", [dict(registration_id=f"C08R{i:04d}", person_id=f"C08P{i:04d}", campaign_id="C08", registered_at=dt.datetime(2025, 3, 10, 10)) for i in range(20)])
    add("Registration History", [dict(history_id=f"C08H{i:04d}", registration_id=f"C08R{i:04d}", person_id=f"C08P{i:04d}", campaign_id="C08",
                                      effective_at=dt.datetime(2025, 3, 10, 10), status="confirmed") for i in range(20)])
    add("Check-ins", [dict(event_id=f"C08K{i:04d}", person_id=f"C08P{i:04d}", registration_id=f"C08R{i:04d}", campaign_id="C08",
                           occurred_at=dt.datetime(2025, 4, 12, 12), result="admitted", verification="verified") for i in range(15)])
    wb.save(p)
    return p
