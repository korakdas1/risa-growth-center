"""Fixes from the Claude vs Codex review (debate/ARENA-2.md): one read gate for every channel, the dashboard date reaching
the analyst, and Confirm/Cancel button presses recorded in the chat."""
import copy
import os

import pytest
from fastapi.testclient import TestClient

import app as appmod
import calc
import store
from conftest import strict
from test_confirmations import propose, say

c = TestClient(appmod.app)
SEED = os.path.join(os.path.dirname(__file__), "..", "..", "dataset", "Attendee Dataset.xlsx")


@pytest.fixture(scope="module")
def ctx():
    data, _ = store.read_xlsx(SEED)
    return calc.Ctx({t: [{k: store.from_db(k, store.to_db(v)) for k, v in r.items()} for r in rows] for t, (_, rows) in data.items()})


def statuses(ctx, n):
    A = copy.deepcopy(calc.DEFAULT_ASSUMPTIONS)
    A["signals"]["reads_in_a_row"] = n
    return {r["campaign_id"]: r["status"] for r in calc.signals(ctx, ctx, A)["rows"]}


def test_reads_in_a_row_setting_gates_every_channel_including_paid(ctx):
    one, many = statuses(ctx, 1), statuses(ctx, 52)
    assert not any(s.startswith("watch") for s in one.values()), one
    # 52 weekly reads can't exist yet, so no channel may fire a rule; Paid Social (the overflow channel) used to skip the gate
    assert all(s.startswith("watch") or s in ("insufficient data", "no data") for s in many.values()), many
    assert many["C02"].startswith("watch"), many["C02"]


def test_paid_social_task_matches_the_slide_bands():
    import plan_tasks
    txt = " ".join(t["description"] + t["evidence"] for t in plan_tasks.PLAN_TASKS if t["campaign_id"] == "C02")
    assert "Rs 78-97: narrow" in txt and "Rs 97 or more" in txt and "above it two weeks" not in txt


def test_dashboard_date_reaches_the_analysts_tools(fake):
    fake.script = [{"tools": [("get_overview", {}), ("get_overview", {"as_of": "2025-04-20"})]}, {"text": "ok"}]
    r = c.post("/api/chat", json={"message": "Are we on track?", "as_of": "2025-03-15"})
    assert r.status_code == 200, r.text[:300]
    system = fake.seen[-1][0]["content"]
    assert "DASHBOARD DATE" in system and "2025-03-15" in system
    outs = [m["content"] for m in fake.seen[-1] if m["role"] == "tool"]
    assert '"as_of": "2025-03-15"' in outs[0]  # filled in from the dashboard
    assert '"as_of": "2025-04-20"' in outs[1]  # a date the user names still wins
    assert c.post("/api/chat", json={"message": "hi", "as_of": "15/03/2025"}).status_code == 400


def test_confirm_button_is_recorded_in_the_chat_in_time_order(fake):
    conv, [pid] = propose(fake, "Button-confirmed task")
    r = strict(c.post(f"/api/proposals/{pid}/confirm"))
    assert r["status"] == "created" and "pressed Confirm" in r["note"] and f"#{r['task']['id']}" in r["note"]
    assert "note" not in strict(c.post(f"/api/proposals/{pid}/confirm"))  # a second press adds nothing
    msgs = strict(c.get(f"/api/chat/{conv}"))["messages"]
    assert msgs[-1]["content"] == r["note"]
    say(fake, "Did that go through?", [{"text": "Yes."}], conv)
    assert any(m["role"] == "assistant" and "pressed Confirm" in (m["content"] or "") for m in fake.seen[-1])


def test_cancel_button_is_recorded_in_the_chat(fake):
    conv, [pid] = propose(fake, "Button-cancelled task")
    r = strict(c.post(f"/api/proposals/{pid}/cancel"))
    assert "pressed Cancel" in r["note"]
    assert strict(c.get(f"/api/chat/{conv}"))["messages"][-1]["content"] == r["note"]
