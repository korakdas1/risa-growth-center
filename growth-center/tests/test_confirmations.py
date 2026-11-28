"""Task creation needs the user's confirmation, and the server enforces it even if the model misbehaves.
The fake model below deliberately tries the wrong thing (confirming on a 'no', on a 'maybe', on an ambiguous 'yes',
the wrong proposal of two); the server must refuse and tell it to ask. Also: cancelling, stale evidence after data
edits, stale tool results, and token usage reporting."""
from fastapi.testclient import TestClient

import app as appmod
from conftest import strict

c = TestClient(appmod.app)


def task_payload(title, cid="C02", owner="T04"):
    return {"title": title, "campaign_id": cid, "owner_id": owner, "due_date": "2026-12-05", "evidence": "Rs 274 per attendee (fact)"}


def say(fake, msg, steps, conv=None):
    fake.script = list(steps)
    body = {"message": msg} | ({"conversation_id": conv} if conv else {})
    r = c.post("/api/chat", json=body)
    assert r.status_code == 200, r.text[:300]
    return strict(r)


def last_tool_results(fake):
    return [m["content"] for m in fake.seen[-1] if m["role"] == "tool"]


def propose(fake, *titles):
    r = say(fake, "Draft tasks please", [{"tools": [("propose_task", task_payload(t)) for t in titles]}, {"text": "Drafted, waiting for you."}])
    return r["conversation_id"], [p["id"] for p in r["proposals"]]


def n_tasks(title=None):
    return len([t for t in c.get("/api/tasks").json() if title is None or t["title"] == title])


def status(pid):
    from store import get_proposal
    return get_proposal(pid)["status"]


def test_no_is_refused_then_cancel_works(fake):
    conv, [pid] = propose(fake, "Cut paid social A")
    say(fake, "No, don't create that.", [{"tools": [("confirm_proposal", {"proposal_id": pid})]}, {"text": "ok"}], conv)
    assert "refused" in last_tool_results(fake)[-1] and n_tasks("Cut paid social A") == 0
    say(fake, "No, cancel it.", [{"tools": [("cancel_proposal", {"proposal_id": pid})]}, {"text": "Cancelled."}], conv)
    assert status(pid) == "cancelled"
    say(fake, "Actually yes, create it.", [{"tools": [("confirm_proposal", {"proposal_id": pid})]}, {"text": "ok"}], conv)
    assert n_tasks("Cut paid social A") == 0  # a cancelled draft cannot come back


def test_maybe_is_refused(fake):
    conv, [pid] = propose(fake, "Cut paid social B")
    say(fake, "Maybe later, not sure.", [{"tools": [("confirm_proposal", {"proposal_id": pid})]}, {"text": "ok"}], conv)
    assert "refused" in last_tool_results(fake)[-1] and n_tasks("Cut paid social B") == 0 and status(pid) == "pending"


def test_yes_with_changes_is_refused(fake):
    conv, [pid] = propose(fake, "Cut paid social C")
    say(fake, "Yes, but make it due Friday instead.", [{"tools": [("confirm_proposal", {"proposal_id": pid})]}, {"text": "ok"}], conv)
    assert "refused" in last_tool_results(fake)[-1] and n_tasks("Cut paid social C") == 0


def test_bare_yes_to_a_later_offer_does_not_confirm_an_older_draft(fake):
    conv, [pid] = propose(fake, "Cut paid social D")
    say(fake, "What is the show rate for Referrals?", [{"text": "86% (fact). Shall I break it down by week?"}], conv)
    say(fake, "yes", [{"tools": [("confirm_proposal", {"proposal_id": pid})]}, {"text": "ok"}], conv)
    assert "refused" in last_tool_results(fake)[-1] and n_tasks("Cut paid social D") == 0


def test_explicit_yes_after_an_unrelated_turn_confirms(fake):
    conv, [pid] = propose(fake, "Cut paid social E")
    say(fake, "Before that, what is the show rate for Referrals?", [{"text": "86% (fact)."}], conv)
    say(fake, "Yes, create the task.", [{"tools": [("confirm_proposal", {"proposal_id": pid})]}, {"text": "Created."}], conv)
    assert n_tasks("Cut paid social E") == 1 and status(pid) == "created"


def test_multiple_pending_need_an_explicit_choice(fake):
    conv, [a, b] = propose(fake, "Task one F", "Task two F")
    say(fake, "yes", [{"tools": [("confirm_proposal", {"proposal_id": a})]}, {"text": "Which one?"}], conv)
    assert "refused" in last_tool_results(fake)[-1] and n_tasks("Task one F") == 0
    say(fake, "Yes, the second one.", [{"tools": [("confirm_proposal", {"proposal_id": a})]}, {"text": "ok"}], conv)
    assert "refused" in last_tool_results(fake)[-1] and n_tasks("Task one F") == 0  # model picked the wrong one
    say(fake, "Yes, the second one.", [{"tools": [("confirm_proposal", {"proposal_id": b})]}, {"text": "Created."}], conv)
    assert n_tasks("Task two F") == 1 and n_tasks("Task one F") == 0 and status(a) == "pending"
    say(fake, f"Please confirm proposal {a} too.", [{"tools": [("confirm_proposal", {"proposal_id": a})]}, {"text": "Created."}], conv)
    assert n_tasks("Task one F") == 1


def test_same_turn_and_cross_conversation_confirm_refused(fake):
    conv, [pid] = propose(fake, "Task G")
    other = say(fake, "yes, create the task", [{"tools": [("confirm_proposal", {"proposal_id": pid})]}, {"text": "?"}])
    assert other["tools"][0]["ok"] is False and n_tasks("Task G") == 0


def test_stale_evidence_is_flagged_when_data_changed(fake):
    conv, [pid] = propose(fake, "Task H stale")
    row = c.get("/api/tables/daily_marketing?campaign_id=C02&limit=1").json()["rows"][0]
    assert c.patch(f"/api/tables/daily_marketing/{row['_rowid']}", json={"marketing_spend_inr": row["marketing_spend_inr"] + 1000}).status_code == 200
    try:
        r = strict(c.post(f"/api/proposals/{pid}/confirm"))
        assert r["status"] == "created" and r.get("stale_evidence") is True
        assert "data changed" in r["task"]["evidence"].lower()
    finally:
        c.post("/api/reset")


def test_evidence_not_flagged_when_only_tasks_changed(fake):
    conv, [pid] = propose(fake, "Task I fresh")
    c.post("/api/tasks", json={"title": "unrelated manual task"})
    r = strict(c.post(f"/api/proposals/{pid}/confirm"))
    assert r["status"] == "created" and not r.get("stale_evidence")


def test_earlier_tool_results_are_stubbed_and_version_moves_after_edit(fake):
    r = say(fake, "Paid social cost per attendee?", [{"tools": [("get_campaigns", {})]}, {"text": "Rs 274."}])
    v1 = next(m for m in fake.seen[-1] if m["role"] == "system")["content"]
    row = c.get("/api/tables/daily_marketing?campaign_id=C02&limit=1").json()["rows"][0]
    c.patch(f"/api/tables/daily_marketing/{row['_rowid']}", json={"marketing_spend_inr": row["marketing_spend_inr"] + 1000})
    try:
        say(fake, "And now?", [{"text": "Let me re-check."}], r["conversation_id"])
        msgs = fake.seen[-1]
        assert all("earlier turn" in m["content"] for m in msgs if m["role"] == "tool")
        v2 = next(m for m in msgs if m["role"] == "system")["content"]
        assert v1 != v2  # the data version in the prompt moved, so the model is told the data changed
    finally:
        c.post("/api/reset")


def test_usage_is_reported(fake):
    r = say(fake, "attendees?", [{"tools": [("get_overview", {})]}, {"text": "2,050."}])
    u = r["usage"]
    assert u["api_calls"] == 2 and u["prompt_tokens"] == 200 and u["completion_tokens"] == 40


def test_do_it_answering_a_newer_offer_does_not_confirm_an_older_draft(fake):
    conv, [pid] = propose(fake, "Cut paid social J")
    say(fake, "What is the show rate for Referrals?", [{"text": "86% (fact). Want me to break it down by week?"}], conv)
    say(fake, "yes, do it", [{"tools": [("confirm_proposal", {"proposal_id": pid})]}, {"text": "ok"}], conv)
    assert "refused" in last_tool_results(fake)[-1] and n_tasks("Cut paid social J") == 0
