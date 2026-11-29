"""API + analyst tests on a scratch database. The OpenAI client is replaced by a scripted fake, so these run offline."""
import json

import pytest
from fastapi.testclient import TestClient

import analyst
import app as appmod
import services

c = TestClient(appmod.app)


def camp(cid):
    return next(r for r in c.get("/api/campaigns").json()["rows"] if r["campaign_id"] == cid)


def test_dashboard_and_tool_share_numbers():
    api = c.get("/api/campaigns").json()["rows"]
    tool = analyst._slim(analyst.run_tool("get_campaigns", {}, "x", 1))["rows"]
    for a, t in zip(api, tool):
        assert a["campaign_id"] == t["campaign_id"] and a["att"] == t["att"] and round(a["spend"]) == round(t["spend"])


def test_every_tool_runs():
    for name, args in [("data_dictionary", {}), ("get_overview", {"as_of": "2025-03-01"}), ("get_campaign_detail", {"campaign_id": "C02"}),
                       ("get_trend", {}), ("get_diagnosis", {}), ("get_signals", {}), ("get_plan", {}), ("list_tasks", {}),
                       ("run_what_if", {"changes": {"allocation": {"C03": 10000, "C04": 220000}}}),
                       ("query_data", {"view": "attendance", "group_by": ["occurred_at:hour"], "sort": "-count"}),
                       ("calculate", {"expression": "round(274000 / 2050, 2)"})]:
        r = analyst.run_tool(name, args, "x", 1)
        json.dumps(analyst._slim(r), default=str)
    assert analyst.calculate("round(274000/2050, 2)")["result"] == 133.66
    with pytest.raises(ValueError):
        analyst.calculate("__import__('os')")


def test_query_uses_cleaned_views():
    r = services.query("registrations", metrics=[{"agg": "count"}])
    assert r["rows"][0]["count"] == 2800  # raw sheet has 2,840 (internal registrations)
    r = services.query("people", filters=[{"field": "attended", "op": "=", "value": True}])
    assert r["matched_rows"] == 2050


def test_edit_flows_into_analytics_and_reset_restores():
    before = camp("C02")
    rows = c.get("/api/tables/daily_marketing?campaign_id=C02&limit=500").json()["rows"]
    assert c.patch(f"/api/tables/daily_marketing/{rows[0]['_rowid']}", json={"marketing_spend_inr": rows[0]["marketing_spend_inr"] + 50000}).status_code == 200
    after = camp("C02")
    assert after["spend"] == before["spend"] + 50000 and after["cost_per_att"] > before["cost_per_att"]
    sig = {r["campaign_id"]: r for r in c.get("/api/signals").json()["rows"]}
    assert sig["C02"]["index"] > 1.0
    assert c.patch(f"/api/tables/daily_marketing/{rows[0]['_rowid']}", json={"marketing_spend_inr": "abc"}).status_code == 400
    assert c.post("/api/reset").status_code == 200
    assert camp("C02")["spend"] == before["spend"]


def test_assumption_change_moves_projection():
    p0 = c.get("/api/plan").json()["scenarios"]["base"]["total_attendees"]
    a = {x["key"]: x["value"] for x in c.get("/api/assumptions").json()}
    alloc = a["allocation"] | {"C02": a["allocation"]["C02"] + 100000}
    assert c.put("/api/assumptions/allocation", json={"value": alloc}).status_code == 200
    assert c.get("/api/plan").json()["scenarios"]["base"]["total_attendees"] > p0
    c.post("/api/assumptions/reset")
    assert abs(c.get("/api/plan").json()["scenarios"]["base"]["total_attendees"] - p0) < 1e-6


def test_task_needs_confirmation(fake):
    import store
    n0 = len(c.get("/api/tasks").json())
    with store.conn() as db:
        next_id = (db.execute("SELECT COALESCE(MAX(id), 0) FROM proposals").fetchone()[0]) + 1
    fake.script = [{"tools": [("propose_task", {"title": "Cut Creators to Rs 0", "campaign_id": "C03", "owner_id": "T05",
                                                 "due_date": "2026-12-05", "evidence": "Rs 337/attendee (fact)"}),
                              ("confirm_proposal", {"proposal_id": next_id})]},
                   {"text": "Drafted; please confirm."}]
    r = c.post("/api/chat", json={"message": "create a task to cut creators"}).json()
    conv, prop = r["conversation_id"], r["proposals"][0]
    assert prop["status"] == "pending" and len(c.get("/api/tasks").json()) == n0  # same-turn confirm refused
    tool_msgs = [m for m in fake.seen[-1] if m["role"] == "tool"]
    assert "refused" in tool_msgs[-1]["content"]
    # a later turn may confirm after the user said yes
    fake.script = [{"tools": [("confirm_proposal", {"proposal_id": prop["id"]})]}, {"text": "Created."}]
    c.post("/api/chat", json={"conversation_id": conv, "message": "yes, create it"})
    tasks = c.get("/api/tasks").json()
    assert len(tasks) == n0 + 1 and any(t["title"] == "Cut Creators to Rs 0" and t["source"] == "ai" for t in tasks)
    # the button path on an already-decided proposal is idempotent
    assert c.post(f"/api/proposals/{prop['id']}/confirm").json()["status"] == "created"
    assert len(c.get("/api/tasks").json()) == n0 + 1


def test_bad_task_proposal_is_rejected_not_carded(fake):
    fake.script = [{"tools": [("propose_task", {"title": "x", "owner_id": "NOPE", "evidence": "e"})]}, {"text": "That owner does not exist."}]
    r = c.post("/api/chat", json={"message": "assign to nobody"}).json()
    assert r["proposals"] == [] and r["tools"][0]["ok"] is False


def test_follow_up_sees_history_and_fresh_data(fake):
    fake.script = [{"tools": [("get_campaigns", {})]}, {"text": "Paid Social is the most expensive."}]
    r = c.post("/api/chat", json={"message": "most expensive campaign?"}).json()
    fake.script = [{"text": "Its show rate is low."}]
    c.post("/api/chat", json={"conversation_id": r["conversation_id"], "message": "and its show rate?"})
    roles = [m["role"] for m in fake.seen[-1]]
    assert roles.count("user") == 2 and "tool" in roles  # the follow-up carries the earlier turn


def test_no_key_message(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    r = c.post("/api/chat", json={"message": "hi"}).json()
    assert r["error"] == "no_api_key"


@pytest.mark.parametrize("as_of", ["2025-01-10", "2025-03-01", "2025-04-12", "2025-04-20"])
def test_every_view_and_tool_at_any_date(as_of):
    for u in ("overview", "campaigns", "campaigns/C04", "trend", "diagnosis", "signals"):
        assert c.get(f"/api/{u}?as_of={as_of}").status_code == 200, u
    s = c.get(f"/api/signals?as_of={as_of}").json()
    full = c.get("/api/signals").json()
    assert s["paid_marginal_cost_per_att"] == full["paid_marginal_cost_per_att"]  # band edges use the whole baseline
    for n in ("get_overview", "get_campaigns", "get_diagnosis", "get_signals", "get_trend"):
        analyst.run_tool(n, {"as_of": as_of}, "x", 1)
    analyst.run_tool("query_data", {"view": "registrations", "as_of": as_of}, "x", 1)


def test_bad_workbook_is_rejected_and_data_kept(tmp_path):
    import openpyxl
    import store
    before = camp("C02")["spend"]
    wb = openpyxl.load_workbook(store.ORIGINAL)
    ws = wb["Daily Marketing"]
    col = [c.value for c in ws[1]].index("marketing_spend_inr") + 1
    ws.cell(row=2, column=col, value="1,400")
    p = tmp_path / "bad.xlsx"
    wb.save(p)
    with open(p, "rb") as f:
        r = c.post("/api/import", files={"file": ("bad.xlsx", f, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")})
    assert r.status_code == 400 and "rejected" in r.json()["error"]
    assert camp("C02")["spend"] == before and c.get("/api/meta").status_code == 200


def test_upload_valid_changed_workbook_updates_numbers(tmp_path):
    import openpyxl
    import store
    wb = openpyxl.load_workbook(store.ORIGINAL)
    ws = wb["Daily Marketing"]
    h = [c.value for c in ws[1]]
    for row in ws.iter_rows(min_row=2):
        if row[h.index("campaign_id")].value == "C03":
            row[h.index("marketing_spend_inr")].value = 0
    p = tmp_path / "changed.xlsx"
    wb.save(p)
    with open(p, "rb") as f:
        assert c.post("/api/import", files={"file": ("changed.xlsx", f, "application/octet-stream")}).status_code == 200
    assert camp("C03")["spend"] == 0 and camp("C03")["cost_per_att"] == 0
    c.post("/api/reset")


def test_earlier_tool_results_are_stubbed(fake):
    fake.script = [{"tools": [("get_overview", {})]}, {"text": "2,050."}]
    r = c.post("/api/chat", json={"message": "attendees?"}).json()
    fake.script = [{"text": "ok"}]
    c.post("/api/chat", json={"conversation_id": r["conversation_id"], "message": "and now?"})
    tools = [m for m in fake.seen[-1] if m["role"] == "tool"]
    assert tools and all("earlier turn" in m["content"] for m in tools)


def test_chats_saved_by_the_old_chat_completions_loop_still_load():
    old = [{"role": "user", "content": "attendees?"},
           {"role": "assistant", "content": "", "tool_calls": [{"id": "c1", "type": "function", "function": {"name": "get_overview", "arguments": "{}"}}]},
           {"role": "tool", "tool_call_id": "c1", "content": "{\"attendees\": 2050}"},
           {"role": "assistant", "content": "2,050."}]
    items = analyst.to_items(old)
    assert items == [{"role": "user", "content": "attendees?"},
                     {"type": "function_call", "call_id": "c1", "name": "get_overview", "arguments": "{}"},
                     {"type": "function_call_output", "call_id": "c1", "output": "{\"attendees\": 2050}"},
                     {"role": "assistant", "content": "2,050."}]
    assert analyst.to_items(items) == items  # the new format passes through unchanged


def test_one_call_trend_matches_per_campaign_trend():
    both = c.get("/api/trend/campaigns?as_of=2025-03-01").json()["campaigns"]
    assert set(both) == {m["campaign_id"] for m in c.get("/api/meta").json()["campaigns"]}
    for cid, rows in both.items():
        assert rows == c.get(f"/api/trend?campaign_id={cid}&as_of=2025-03-01").json()["rows"], cid
