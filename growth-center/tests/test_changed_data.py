"""Graders will change the data. Each variant workbook is uploaded through the API, every endpoint and every analyst tool
must answer with strict JSON (no NaN / Infinity, no 500), and the headline numbers must match the independent oracle
computed from the same file. Also covers changed assumptions, changed targets and zero denominators."""
import copy
import datetime as dt
import json
import time

import openpyxl
import pytest
from fastapi.testclient import TestClient

import analyst
import app as appmod
import oracle
from conftest import SEED, strict

c = TestClient(appmod.app)
TIMINGS = {}


# ---------------------------------------------------------------- workbook variants
def sheet(wb, name):
    ws = wb[name]
    head = [x.value for x in ws[1]]
    return ws, head


def drop_rows(wb, name, pred):
    ws, head = sheet(wb, name)
    keep = [r for r in ws.iter_rows(min_row=2, values_only=True) if not pred(dict(zip(head, r)))]
    ws.delete_rows(2, ws.max_row)
    for r in keep:
        ws.append(list(r))


def add_rows(wb, name, rows):
    ws, head = sheet(wb, name)
    for d in rows:
        ws.append([d.get(h) for h in head])


def map_cells(wb, fn):
    for ws in wb.worksheets:
        head = [x.value for x in ws[1]]
        for row in ws.iter_rows(min_row=2):
            for h, cell in zip(head, row):
                cell.value = fn(ws.title, h, cell.value)


def v_new_campaign(wb):
    """C08: a new campaign with spend, people, registrations, confirmations and check-ins. C09: a new campaign with nothing yet."""
    add_rows(wb, "Campaigns", [dict(campaign_id="C08", campaign_name="Campus Radio", channel="radio", owner_id="T03", owner_name="Meera Iyer",
                                    created_at=dt.datetime(2025, 2, 1, 9)),
                               dict(campaign_id="C09", campaign_name="Hostel Posters", channel="offline", owner_id="T05", owner_name="Nisha Rao",
                                    created_at=dt.datetime(2025, 4, 1, 9))])
    add_rows(wb, "Daily Marketing", [dict(activity_id=f"AD-C08-{i}", campaign_id="C08", activity_date=dt.datetime(2025, 3, 1 + i),
                                          marketing_spend_inr=2000, impressions=500, clicks=20) for i in range(10)])
    people, regs, hist, chk = [], [], [], []
    for i in range(30):
        pid, rid = f"C08P{i:04d}", f"C08R{i:04d}"
        people.append(dict(person_id=pid, person_type="external", first_campaign_id="C08", first_seen_at=dt.datetime(2025, 3, 5, 10)))
        if i < 20:
            regs.append(dict(registration_id=rid, person_id=pid, campaign_id="C08", registered_at=dt.datetime(2025, 3, 10, 10)))
            hist.append(dict(history_id=f"C08H{i:04d}", registration_id=rid, person_id=pid, campaign_id="C08",
                             effective_at=dt.datetime(2025, 3, 10, 10), status="confirmed"))
        if i < 15:
            chk.append(dict(event_id=f"C08K{i:04d}", person_id=pid, registration_id=rid if i < 20 else None, campaign_id="C08",
                            occurred_at=dt.datetime(2025, 4, 12, 12), result="admitted", verification="verified"))
    add_rows(wb, "People", people)
    add_rows(wb, "Registrations", regs)
    add_rows(wb, "Registration History", hist)
    add_rows(wb, "Check-ins", chk)


def v_orphan_c02(wb):
    """C02 removed from the Campaigns sheet only: its spend, people and registrations remain."""
    drop_rows(wb, "Campaigns", lambda d: d["campaign_id"] == "C02")


def v_remove_c02(wb):
    """C02 (the overflow campaign in the assumptions) removed with its spend."""
    drop_rows(wb, "Campaigns", lambda d: d["campaign_id"] == "C02")
    drop_rows(wb, "Daily Marketing", lambda d: d["campaign_id"] == "C02")


def v_remove_c05(wb):
    """C05 (the referral campaign in the assumptions) removed with its spend."""
    drop_rows(wb, "Campaigns", lambda d: d["campaign_id"] == "C05")
    drop_rows(wb, "Daily Marketing", lambda d: d["campaign_id"] == "C05")


def v_shift_year(wb):
    """Every date moves forward one year (a 2026 edition of the same data)."""
    map_cells(wb, lambda s, h, v: v + dt.timedelta(days=365) if isinstance(v, dt.datetime) else v)


def v_zero_spend(wb):
    map_cells(wb, lambda s, h, v: 0 if h == "marketing_spend_inr" and v is not None else v)


def v_no_checkins(wb):
    drop_rows(wb, "Check-ins", lambda d: True)


def v_targets(wb):
    """A new target version raises the attendee goal and budget."""
    add_rows(wb, "Targets", [dict(effective_at=dt.datetime(2025, 4, 1, 9), identified_external_people_goal=4000, registration_goal=3500,
                                  unique_external_visitors_goal=3000, marketing_budget_inr=350000, target_version="Stretch plan")])


def v_scale(wb, k=10):
    """k x the people, registrations, history and check-ins (new IDs); spend unchanged."""
    for name, key, refs in [("People", "person_id", ()), ("Registrations", "registration_id", ("person_id",)),
                            ("Registration History", "history_id", ("person_id", "registration_id")),
                            ("Check-ins", "event_id", ("person_id", "registration_id"))]:
        ws, head = sheet(wb, name)
        base = [dict(zip(head, r)) for r in ws.iter_rows(min_row=2, values_only=True)]
        extra = []
        for j in range(1, k):
            for d in base:
                e = dict(d)
                for f in (key, *refs):
                    if e.get(f):
                        e[f] = f"{e[f]}x{j}"
                extra.append(e)
        add_rows(wb, name, extra)


VARIANTS = {"new_campaign": v_new_campaign, "orphan_c02": v_orphan_c02, "remove_c02": v_remove_c02, "remove_c05": v_remove_c05,
            "shift_year": v_shift_year, "zero_spend": v_zero_spend, "no_checkins": v_no_checkins, "targets": v_targets, "scale10x": v_scale}


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    d = tmp_path_factory.mktemp("variants")
    cache = {}

    class Lazy(dict):  # build a variant workbook only when a test asks for it
        def __missing__(self, name):
            wb = openpyxl.load_workbook(SEED)
            VARIANTS[name](wb)
            p = d / f"{name}.xlsx"
            wb.save(p)
            self[name] = p
            return p
    return Lazy(cache)


def upload(p):
    t = time.time()
    with open(p, "rb") as f:
        r = c.post("/api/import", files={"file": (p.name, f, "application/octet-stream")})
    TIMINGS[f"upload {p.stem}"] = round(time.time() - t, 2)
    return r


GETS = ["/api/meta", "/api/overview", "/api/campaigns", "/api/trend", "/api/diagnosis", "/api/signals", "/api/plan", "/api/dictionary",
        "/api/assumptions", "/api/changes", "/api/tasks", "/api/tables/daily_marketing", "/api/overview?as_of=2025-03-01"]


def sweep(label):
    """Every GET endpoint, each campaign detail, the what-if and query endpoints and every analyst tool."""
    out = {}
    for u in GETS:
        t = time.time()
        r = c.get(u)
        TIMINGS[f"{label} {u}"] = round(time.time() - t, 2)
        assert r.status_code == 200, (label, u, r.text[:400])
        out[u] = strict(r)
    for row in out["/api/campaigns"]["rows"]:
        assert c.get(f"/api/campaigns/{row['campaign_id']}").status_code == 200, (label, row["campaign_id"])
    for body in ({"changes": {}}, {"changes": {"budget_scale": 1.2}}, {"changes": {"e": 0.5}}):
        r = c.post("/api/whatif", json=body)
        assert r.status_code == 200, (label, body, r.text[:400])
        strict(r)
    r = c.post("/api/query", json={"view": "attendance", "group_by": ["campaign_id"], "metrics": [{"agg": "count_distinct", "field": "person_id"}]})
    assert r.status_code == 200, (label, r.text[:300])
    for name, args in [("data_dictionary", {}), ("get_overview", {}), ("get_campaigns", {}), ("get_trend", {}), ("get_diagnosis", {}),
                       ("get_signals", {}), ("get_plan", {}), ("run_what_if", {"changes": {"budget_scale": 1.1}}), ("list_tasks", {}),
                       ("query_data", {"view": "registrations", "group_by": ["latest_status"]}), ("get_change_log", {})]:
        res = analyst._slim(analyst.run_tool(name, args, "sweep", 1))
        s = json.dumps(res, default=str, allow_nan=False)  # raises on NaN / Infinity
        assert len(s) <= analyst.MAX_TOOL_CHARS or name in ("get_plan",), (label, name, len(s))
    return out


def compare(out, X, label):
    t, xt = out["/api/overview"]["totals"], X["totals"]
    for k in ("spend", "attendees", "walkins", "reg", "conf", "att", "external_people"):
        assert t[k] == pytest.approx(xt[k]), (label, k, t[k], xt[k])
    assert (t["blended_cost_per_att"] is None) == (xt["blended_cost_per_att"] is None), label
    rows = {r["campaign_id"]: r for r in out["/api/campaigns"]["rows"]}
    for cid, x in X["campaigns"].items():
        if cid in (None, ""):
            continue
        assert cid in rows, (label, f"campaign {cid} has data but is missing from the dashboard")
        for k in ("spend", "ident", "reg", "conf", "att"):
            assert rows[cid][k] == pytest.approx(x[k]), (label, cid, k, rows[cid][k], x[k])
        if x["cost_per_att"] is None:
            assert rows[cid]["cost_per_att"] is None, (label, cid)
        else:
            assert rows[cid]["cost_per_att"] == pytest.approx(x["cost_per_att"]), (label, cid)


@pytest.mark.parametrize("name", list(VARIANTS))
def test_variant_uploads_and_matches_oracle(built, name):
    r = upload(built[name])
    assert r.status_code == 200, (name, r.text[:500])
    try:
        out = sweep(name)
        compare(out, oracle.expected(built[name]), name)
        if name == "targets":
            tv = {r["metric"]: r for r in out["/api/overview"]["targets"]["rows"]}
            assert tv["Unique external visitors (attendees)"]["target"] == 3000
        if name == "new_campaign":
            names = " ".join(x["campaign_name"] for x in out["/api/meta"]["campaigns"])
            assert "Campus Radio" in names and "Hostel Posters" in names
            assert "C08" in analyst.system_prompt() and "C09" in analyst.system_prompt()
            plan = out["/api/plan"]["scenarios"]["base"]
            assert {s["campaign_id"] for s in plan["skipped"]} >= {"C08", "C09"}  # no 2026 allocation yet: skipped, and said so
        if name == "no_checkins":
            assert out["/api/overview"]["totals"]["attendees"] == 0
    finally:
        assert c.post("/api/reset").status_code == 200


def test_reset_restores_original_after_variants():
    out = sweep("after-reset")
    compare(out, oracle.expected(SEED), "after-reset")


# ---------------------------------------------------------------- assumptions
def plan_total(sc="base"):
    return strict(c.get("/api/plan"))["scenarios"][sc]["total_attendees"]


def put(key, value):
    r = c.put(f"/api/assumptions/{key}", json={"value": value})
    assert r.status_code == 200, (key, r.text[:300])


@pytest.mark.parametrize("key,mutate,direction", [
    ("allocation", lambda v: {k: x * 1.5 for k, x in v.items()}, +1),
    ("ceiling_mult", lambda v: {k: x * 2 for k, x in v.items()}, +1),
    ("show_cap", lambda v: 0.6, -1),
    ("scenarios", lambda v: {**v, "base": {"e": 0.6}}, -1),
    ("overflow_campaign", lambda v: "C06", 0),
    ("referral_campaign", lambda v: "C01", 0),
    ("venue", lambda v: {**v, "day_capacity": 3000, "lanes": 4}, 0),
    ("verdict", lambda v: {"scale_max": 0.5, "cut_min": 3.0}, 0),
    ("signals", lambda v: {"min_n": 1000, "reads_in_a_row": 5}, 0),
    ("bets", lambda v: [dict(b, counted=False, role="ops") for b in v], 0),
])
def test_changed_assumption_recomputes(key, mutate, direction):
    A = {x["key"]: x["value"] for x in strict(c.get("/api/assumptions"))}
    before = plan_total()
    put(key, mutate(copy.deepcopy(A[key])))
    try:
        sweep(f"assumption {key}")
        after = plan_total()
        if direction > 0:
            assert after > before, (key, before, after)
        elif direction < 0:
            assert after < before, (key, before, after)
        if key == "bets":
            s = strict(c.get("/api/plan"))["scenarios"]
            assert s["stretch"]["total_attendees"] == pytest.approx(s["base"]["total_attendees"])
        if key == "verdict":
            decisions = {r["decision"] for r in strict(c.get("/api/campaigns"))["rows"]}
            assert decisions, decisions
    finally:
        c.post("/api/assumptions/reset")
    assert plan_total() == pytest.approx(before)


def test_bad_assumption_values_rejected_not_crashing():
    for key, val in [("allocation", "lots"), ("show_cap", {"x": 1}), ("nope", 1), ("allocation", {"C02": "abc"}), ("show_cap", -1)]:
        r = c.put(f"/api/assumptions/{key}", json={"value": val})
        assert r.status_code in (400, 404), (key, val, r.status_code, r.text[:200])
    assert c.get("/api/plan").status_code == 200
    c.post("/api/assumptions/reset")


# ---------------------------------------------------------------- zero denominators via row edits
def test_zero_denominators_from_edits():
    new = {"campaign_id": "C77", "campaign_name": "Empty Test Campaign", "owner_id": "T03", "owner_name": "Meera Iyer"}
    assert c.post("/api/tables/campaigns", json=new).status_code == 200
    try:
        rows = {r["campaign_id"]: r for r in sweep("zero-denominators")["/api/campaigns"]["rows"]}
        z = rows["C77"]
        assert z["spend"] == 0 and z["att"] == 0
        for k in ("cost_per_att", "cost_per_reg", "cost_per_ident", "show_rate", "reg_per_ident", "ctr"):
            assert z[k] is None, (k, z[k])
        assert c.get("/api/campaigns/C77").status_code == 200
        assert c.get("/api/trend?campaign_id=C77").status_code == 200
    finally:
        c.post("/api/reset")


def test_timings_report():
    """Not a check: prints how long uploads and endpoints took, for the report."""
    slow = sorted(TIMINGS.items(), key=lambda kv: -kv[1])[:12]
    print("\nSLOWEST:", json.dumps(slow, indent=0))


def test_import_is_fast_and_moves_the_data_version(built):
    """Live-deploy finding: bump() read the version on a second connection, which waited out the import's write lock
    (5 s) and then silently read 0, so every upload reset the data version to 1."""
    path = built["targets"]  # build the workbook before timing
    v0 = int(strict(c.get("/api/meta"))["data_version"])
    t = time.time()
    assert upload(path).status_code == 200
    took = time.time() - t
    v1 = int(strict(c.get("/api/meta"))["data_version"])
    c.post("/api/reset")
    assert v1 == v0 + 1, (v0, v1)
    assert took < 5, f"import took {took:.1f}s"
