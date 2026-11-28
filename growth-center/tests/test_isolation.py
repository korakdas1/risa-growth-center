"""Per-visitor workspaces: each browser (cookie gc_vid) gets its own copy of the data on its first change; reads before
that come from a read-only template. Edits, uploads, tasks and chats must not leak between visitors, must survive a
refresh and a restart, and reset must only touch the visitor who asked."""
import os

import openpyxl
import pytest
from fastapi.testclient import TestClient

import app as appmod
import store
from conftest import SEED, strict


@pytest.fixture
def iso(monkeypatch):
    monkeypatch.setattr(store, "ISOLATE", True)
    store.build_template()
    yield
    store.build_template()


def visitors():
    return sorted(f for f in os.listdir(store.VISITORS) if f.endswith(".db")) if os.path.isdir(store.VISITORS) else []


def spend(cl, cid="C02"):
    return next(r for r in strict(cl.get("/api/campaigns"))["rows"] if r["campaign_id"] == cid)["spend"]


def bump_spend(cl, amount=50000):
    row = cl.get("/api/tables/daily_marketing?campaign_id=C02&limit=1").json()["rows"][0]
    assert cl.patch(f"/api/tables/daily_marketing/{row['_rowid']}", json={"marketing_spend_inr": row["marketing_spend_inr"] + amount}).status_code == 200


def test_reads_never_create_a_workspace(iso):
    before = visitors()
    a = TestClient(appmod.app)
    for u in ("/", "/api/health", "/api/meta", "/api/overview", "/api/campaigns", "/api/campaigns/C04", "/api/trend", "/api/diagnosis",
              "/api/signals", "/api/plan", "/api/dictionary", "/api/assumptions", "/api/tasks", "/api/changes", "/api/tables/people",
              "/api/chat/nothing-here"):
        assert a.get(u).status_code == 200, u
    assert a.post("/api/whatif", json={"changes": {"budget_scale": 1.1}}).status_code == 200
    assert a.post("/api/query", json={"view": "people"}).status_code == 200
    assert visitors() == before and "gc_vid" in a.cookies


def test_edits_stay_private_and_survive_refresh(iso):
    a, b = TestClient(appmod.app), TestClient(appmod.app)
    s0 = spend(a)
    assert spend(b) == s0
    bump_spend(a)
    assert spend(a) == s0 + 50000 and spend(b) == s0
    a2 = TestClient(appmod.app, cookies={"gc_vid": a.cookies["gc_vid"]})  # same browser, page refreshed
    assert spend(a2) == s0 + 50000


def test_upload_and_reset_only_touch_the_visitor(iso, tmp_path):
    a, b = TestClient(appmod.app), TestClient(appmod.app)
    bump_spend(b, 1000)  # b has its own workspace too
    wb = openpyxl.load_workbook(SEED)
    ws = wb["Daily Marketing"]
    h = [x.value for x in ws[1]]
    for row in ws.iter_rows(min_row=2):
        row[h.index("marketing_spend_inr")].value = 0
    p = tmp_path / "zero.xlsx"
    wb.save(p)
    with open(p, "rb") as f:
        assert a.post("/api/import", files={"file": ("zero.xlsx", f, "application/octet-stream")}).status_code == 200
    assert strict(a.get("/api/overview"))["totals"]["spend"] == 0
    assert strict(b.get("/api/overview"))["totals"]["spend"] == 274000 + 1000
    assert b.post("/api/reset").status_code == 200
    assert strict(b.get("/api/overview"))["totals"]["spend"] == 274000
    assert strict(a.get("/api/overview"))["totals"]["spend"] == 0  # b's reset did not touch a


def test_tasks_are_private_and_plan_tasks_seeded_once(iso):
    a, b = TestClient(appmod.app), TestClient(appmod.app)
    plan = [t for t in a.get("/api/tasks").json() if t["source"] == "plan"]
    assert len(plan) == 13 and all(t["status"] == "proposed" and t["due_date"] is None for t in plan)
    assert a.post("/api/tasks", json={"title": "only for a"}).status_code == 200
    assert any(t["title"] == "only for a" for t in a.get("/api/tasks").json())
    assert not any(t["title"] == "only for a" for t in b.get("/api/tasks").json())
    store.build_template()
    store.build_template()  # rebuilding the template (a restart) must not duplicate the plan tasks
    assert len([t for t in TestClient(appmod.app).get("/api/tasks").json() if t["source"] == "plan"]) == 13
    assert strict(a.get("/api/overview"))["tasks"]["open"] == 1  # proposed plan tasks are not counted as open work


def test_workspace_reset_restores_everything(iso):
    a = TestClient(appmod.app)
    bump_spend(a)
    a.post("/api/tasks", json={"title": "scratch"})
    plan = [t for t in a.get("/api/tasks").json() if t["source"] == "plan"]
    a.patch(f"/api/tasks/{plan[0]['id']}", json={"status": "todo"})
    assert a.post("/api/reset/workspace").status_code == 200
    ts = a.get("/api/tasks").json()
    assert spend(a) == 93000 and len(ts) == 13 and all(t["status"] == "proposed" for t in ts)


def test_restart_keeps_visitor_data(iso):
    a = TestClient(appmod.app)
    bump_spend(a, 7000)
    vid = a.cookies["gc_vid"]
    store.build_template()  # what a restart does
    store.migrate_visitors()
    assert spend(TestClient(appmod.app, cookies={"gc_vid": vid})) == 93000 + 7000


def test_bad_cookie_is_replaced_not_used_as_a_path(iso):
    before = set(os.listdir(store.DATA_DIR))
    a = TestClient(appmod.app, cookies={"gc_vid": "../../evil"})
    r = a.post("/api/tasks", json={"title": "x"})
    assert r.status_code == 200
    vid = r.cookies.get("gc_vid") or a.cookies.get("gc_vid")
    assert store.VID.match(vid) and os.path.exists(os.path.join(store.VISITORS, vid + ".db"))
    assert set(os.listdir(store.DATA_DIR)) - before <= {"visitors"}


def test_streamed_chat_writes_only_to_its_visitor(iso, fake):
    a, b = TestClient(appmod.app), TestClient(appmod.app)
    fake.script = [{"tools": [("get_overview", {})]}, {"text": "2,050 attendees (fact)."}]
    lines = [l for l in a.post("/api/chat/stream", json={"conversation_id": "conv-x", "message": "attendees?"}).iter_lines() if l]
    import json
    evs = [json.loads(l) for l in lines]
    assert evs[0]["type"] == "tool" and evs[0]["label"] and evs[-1]["type"] == "done" and evs[-1]["reply"].startswith("2,050")
    assert len(a.get("/api/chat/conv-x").json()["messages"]) == 2
    assert b.get("/api/chat/conv-x").json()["messages"] == []
