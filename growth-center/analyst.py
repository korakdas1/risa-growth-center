"""Embedded AI growth analyst: OpenAI tool-calling over the same service layer the dashboard uses.
The model never writes data. propose_task / propose_task_update only create a pending proposal; a person confirms it
(button in the UI, or a reply in a LATER turn that the model passes to confirm_proposal)."""
import ast
import datetime as dt
import json
import operator
import os

import services
import store

MODEL = os.environ.get("OPENAI_MODEL", "gpt-5-mini")
EFFORT = os.environ.get("OPENAI_REASONING_EFFORT", "low")  # low keeps multi-tool turns quick; accuracy checked by tests/live_check.py
EXTRA = {"reasoning_effort": EFFORT} if MODEL.startswith(("gpt-5", "o")) and EFFORT else {}
MAX_ROUNDS = 8
MAX_TOOL_CHARS = 40_000
STALE = json.dumps({"note": "Result from an earlier turn. The data may have changed since: call the tool again for current numbers."})


def system_prompt():
    m = services.meta()
    ev = m["event"]
    team = ", ".join(f"{k} = {v}" for k, v in m["owners"].items())
    camps = ", ".join(f"{c['campaign_id']} = {c['campaign_name']}" for c in m["campaigns"])
    return f"""You are the Growth Analyst inside the CampusFest Growth Center (attendee growth, Chennai). Today is {dt.date.today()}.
Data loaded: {ev.get('event_name')} (event {ev.get('event_starts_at')} to {ev.get('event_ends_at')}; records end {ev.get('history_end')}). Data version {m['data_version']}.
Campaigns: {camps}. Team (owner_id = name): {team}.

Rules:
1. Every number you state must come from a tool result in this conversation. Never use outside knowledge for figures, and never guess. If you need arithmetic, use the calculate tool.
2. Data can change between messages. For any new question, call the tools again; do not reuse numbers from earlier turns unless you re-check them.
3. Label numbers by basis: (fact) = computed from the records; (assumption) = a planning input; (projection) = model output from facts x assumptions. Decision rules and thresholds (verdict multiples, signal bands, gates, budgets, ceilings) are (assumption), never (fact). Say "2026 numbers are projections; there are no 2026 actuals" when relevant.
4. If the data cannot answer, say so plainly and name what is missing (check data_dictionary.not_in_data). Offer the closest thing the data does support. Do not fill gaps with generic marketing advice.
5. Correlation is not causation: say so when a comparison is observational (e.g. email openers vs non-openers).
6. Recommendations: say scale / change / stop, give the evidence (numbers + basis), and the rule or threshold used. Quote only rules and thresholds the tools return (e.g. a campaign's `reason`, signal bands, the assumptions); never invent a new cutoff, budget or success criterion, and if the user asks for one, call it "my suggestion (assumption)".
7. Tasks: to create or change a task, call propose_task or propose_task_update. That only drafts it. Tell the user it is waiting for their confirmation (button under your message). Never say a task was created unless a tool result says status "created". If the user confirms in words in a later message, call confirm_proposal with that proposal id.
8. Use campaign names (with ids) and Rs amounts. Be concise: lead with the answer, then the evidence, then caveats. Use short tables when comparing.
9. Default dates: as_of = the end of the records unless the user names a date. "Week N" of a campaign starts at its first spend day.
10. Three lenses, say which you use: verdicts (get_overview/get_campaigns) = how campaigns performed historically (Rs per attendee vs blended);
    signals (get_signals) = in-flight rules vs the original 2025 records at the same campaign week (index 1.00 when data is unchanged);
    plan (get_plan/run_what_if) = where 2026 money should go, including audience ceilings. For "where should money go" use the plan.
11. If asked what changed in the data, call get_change_log."""


def _f(name, desc, props=None, required=None):
    return {"type": "function", "function": {"name": name, "description": desc, "parameters": {
        "type": "object", "properties": props or {}, "required": required or [], "additionalProperties": False}}}


AS_OF = {"type": "string", "description": "Optional YYYY-MM-DD: compute as of the end of this day. Omit for all records."}
CID = {"type": "string", "description": "Campaign id, e.g. C02"}
TOOLS = [
    _f("data_dictionary", "What data exists, definitions (attendee, walk-in, attribution), view fields, and what is NOT in the data. Call this when unsure whether the data can answer."),
    _f("get_overview", "Headline totals, targets vs actuals, per-campaign scale/change/stop verdicts, day pattern, open tasks.", {"as_of": AS_OF}),
    _f("get_campaigns", "Funnel and KPIs for every campaign: spend, identified, registered, confirmed, attended, conversion rates, Rs per identified/registration/attendee, bottleneck, verdict, open tasks, 2026 allocation.", {"as_of": AS_OF}),
    _f("get_campaign_detail", "One campaign: KPIs, weekly trend, show rate by lead time, opt-outs/cancellations, bottleneck, tasks.", {"campaign_id": CID, "as_of": AS_OF}, ["campaign_id"]),
    _f("get_trend", "Weekly spend, impressions, sessions, identified, registrations and cumulative Rs/registration, for one campaign or all.", {"campaign_id": CID, "as_of": AS_OF}),
    _f("get_diagnosis", "Bottleneck stage per campaign, show rate by campaign x lead time (channel vs timing check), nurture email effect, opt-outs, cancellations, waitlist, day/peak-hour pattern.", {"as_of": AS_OF}),
    _f("get_signals", "Slide 3 decision rules: each campaign's cost index vs the original records at the same campaign week with green/amber/red bands and the action; 2026 pace lines; whether each bet's test can detect its effect.", {"as_of": AS_OF}),
    _f("get_plan", "2026 projection (downside/base/stretch), each bet's value alone and in-plan, sensitivity (tornado), capacity, and every assumption with its note."),
    _f("run_what_if", "Recompute the 2026 projection with temporary assumption changes (NOT saved). Use for 'what if we move Rs X from A to B', budget changes, ceilings, cost escalation.", {
        "changes": {"type": "object", "description": "Any of: allocation {campaign_id: Rs total for that campaign}, ceiling_mult {campaign_id: multiple of 2025 identified}, e (number), budget_scale (number), show {campaign_id: added show-rate points as a fraction}, cpi_mult {campaign_id: multiplier}, ref_rate (number)."},
        "scenario": {"type": "string", "enum": ["base", "stretch", "downside", "downside+bets"]}}, ["changes"]),
    _f("query_data", "Flexible count/sum/avg over CLEANED views (external people only, latest status, verified admits). Use for questions the other tools do not cover.", {
        "view": {"type": "string", "enum": list(services.VIEWS)},
        "filters": {"type": "array", "items": {"type": "object", "properties": {"field": {"type": "string"}, "op": {"type": "string", "enum": list(services.OPS)}, "value": {}}, "required": ["field", "value"]}},
        "group_by": {"type": "array", "items": {"type": "string"}, "description": "field names; dates may use field:day|week|month|hour"},
        "metrics": {"type": "array", "items": {"type": "object", "properties": {"agg": {"type": "string", "enum": ["count", "count_distinct", "sum", "avg", "min", "max"]}, "field": {"type": "string"}}, "required": ["agg"]}},
        "sort": {"type": "string", "description": "metric or group key, prefix - for descending, e.g. -count"},
        "as_of": AS_OF}, ["view"]),
    _f("get_change_log", "Recent changes to the data, assumptions and tasks (edits, uploads, resets), newest first.", {"limit": {"type": "integer"}}),
    _f("calculate", "Exact arithmetic on numbers taken from tool results (no thousands separators). + - * / ** ( ) and round, min, max, abs.", {"expression": {"type": "string"}}, ["expression"]),
    _f("list_tasks", "Tasks in the management tool, optionally filtered.", {"status": {"type": "string"}, "owner_id": {"type": "string"}, "campaign_id": {"type": "string"}}),
    _f("propose_task", "Draft a task for the user to confirm. Does NOT create it.", {
        "title": {"type": "string"}, "description": {"type": "string"}, "campaign_id": CID,
        "owner_id": {"type": "string", "description": "owner id from the team list"}, "due_date": {"type": "string", "description": "YYYY-MM-DD"},
        "priority": {"type": "string", "enum": list(store.PRIORITIES)},
        "evidence": {"type": "string", "description": "the numbers and rule behind this task, with basis labels"}}, ["title", "evidence"]),
    _f("propose_task_update", "Draft a change to an existing task (status, owner, due date, priority...) for the user to confirm.", {
        "task_id": {"type": "integer"}, "changes": {"type": "object"}, "reason": {"type": "string"}}, ["task_id", "changes"]),
    _f("confirm_proposal", "Execute a pending proposal ONLY after the user explicitly confirmed it in a message after the proposal was made.", {"proposal_id": {"type": "integer"}}, ["proposal_id"]),
]

_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv, ast.Pow: operator.pow,
        ast.USub: operator.neg, ast.UAdd: operator.pos, ast.Mod: operator.mod, ast.FloorDiv: operator.floordiv}
_FUN = {"round": round, "min": min, "max": max, "abs": abs}


def calculate(expression):
    def ev(n):
        if isinstance(n, ast.Expression):
            return ev(n.body)
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)):
            return n.value
        if isinstance(n, ast.BinOp) and type(n.op) in _OPS:
            if isinstance(n.op, ast.Pow) and abs(ev(n.right)) > 100:
                raise ValueError("exponent too large")
            return _OPS[type(n.op)](ev(n.left), ev(n.right))
        if isinstance(n, ast.UnaryOp) and type(n.op) in _OPS:
            return _OPS[type(n.op)](ev(n.operand))
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in _FUN and not n.keywords:
            return _FUN[n.func.id](*[ev(a) for a in n.args])
        raise ValueError("only numbers, + - * / ** % //, parentheses, round/min/max/abs")
    return dict(expression=expression, result=ev(ast.parse(expression, mode="eval")))


def _slim(x):
    if isinstance(x, float):
        return round(x, 4) if abs(x) < 100 else round(x, 1)
    if isinstance(x, dict):
        return {k: _slim(v) for k, v in x.items() if k not in ("campaign_record",)}
    if isinstance(x, list):
        return [_slim(v) for v in x]
    if isinstance(x, (dt.date, dt.datetime)):
        return str(x)
    return x


def run_tool(name, args, conversation_id, turn):
    a = args or {}
    if name == "data_dictionary":
        return services.data_dictionary()
    if name == "get_overview":
        return services.overview(a.get("as_of"))
    if name == "get_campaigns":
        return services.campaigns(a.get("as_of"))
    if name == "get_campaign_detail":
        return services.campaign_detail(a["campaign_id"], a.get("as_of"))
    if name == "get_trend":
        return services.trend(a.get("campaign_id"), a.get("as_of"))
    if name == "get_diagnosis":
        return services.diagnosis(a.get("as_of"))
    if name == "get_signals":
        return services.signals(a.get("as_of"))
    if name == "get_plan":
        return services.plan()
    if name == "run_what_if":
        return services.what_if(a["changes"], a.get("scenario", "stretch"))
    if name == "query_data":
        return services.query(a["view"], a.get("filters"), a.get("group_by"), a.get("metrics"), a.get("as_of"), a.get("sort"))
    if name == "get_change_log":
        return dict(changes=store.change_log(min(int(a.get("limit") or 20), 100)), edits_since_load=store.edits_since_import())
    if name == "calculate":
        return calculate(a["expression"])
    if name == "list_tasks":
        return dict(tasks=store.tasks(a))
    if name == "propose_task":
        payload = {k: a.get(k) for k in ("title", "description", "campaign_id", "owner_id", "due_date", "priority", "evidence") if a.get(k) is not None}
        store.validate_task(payload)  # reject bad owner / campaign / date before showing a card
        pid = store.add_proposal(conversation_id, turn, "create_task", payload)
        return dict(proposal_id=pid, status="pending_user_confirmation", task=payload | {"owner_name": store.owners().get(payload.get("owner_id"))})
    if name == "propose_task_update":
        tid = a["task_id"]
        if not any(t["id"] == tid for t in store.tasks()):
            raise ValueError(f"task {tid} not found")
        store.validate_task(a["changes"], partial=True)
        pid = store.add_proposal(conversation_id, turn, "update_task", dict(task_id=tid, changes=a["changes"], reason=a.get("reason")))
        return dict(proposal_id=pid, status="pending_user_confirmation", task_id=tid, changes=a["changes"])
    if name == "confirm_proposal":
        p = store.get_proposal(a["proposal_id"])
        if not p or p["conversation_id"] != conversation_id:
            raise ValueError("no such proposal in this conversation")
        if p["turn"] >= turn:
            return dict(status="refused", reason="A proposal cannot be confirmed in the same turn it was made. Ask the user to confirm.")
        return execute_proposal(p["id"])
    raise ValueError(f"unknown tool {name}")


def execute_proposal(pid):
    p = store.get_proposal(pid)
    if not p:
        raise KeyError("proposal not found")
    if p["status"] != "pending":
        return dict(status=p["status"], result=p["result"])
    if p["kind"] == "create_task":
        t = store.create_task(p["payload"], source="ai")
    else:
        t = store.update_task(p["payload"]["task_id"], p["payload"]["changes"])
    store.decide_proposal(pid, "created" if p["kind"] == "create_task" else "applied", t)
    return dict(status="created" if p["kind"] == "create_task" else "applied", task=t)


def chat(conversation_id, message):
    store.add_chat(conversation_id, "user", {"role": "user", "content": message})
    turn = store.user_turns(conversation_id)
    if not os.environ.get("OPENAI_API_KEY"):
        reply = ("The AI analyst is not connected: OPENAI_API_KEY is not set. Add it to growth-center/.env and restart. "
                 "Every dashboard number still works without it.")
        store.add_chat(conversation_id, "assistant", {"role": "assistant", "content": reply})
        return dict(reply=reply, proposals=[], tools=[], error="no_api_key")
    from openai import OpenAI
    client = OpenAI(timeout=45, max_retries=1)  # a hung request must not freeze the chat for the SDK's default 10 minutes
    history = store.chat_history(conversation_id)
    last_user = max(i for i, h in enumerate(history) if h["role"] == "user")
    history = [h | {"content": STALE} if h["role"] == "tool" and i < last_user else h for i, h in enumerate(history)]
    pending = [p for p in store.proposals(conversation_id) if p["status"] == "pending"]
    note = ("\n\nOPEN PROPOSALS in this chat, still waiting for the user (earlier tool results are stubbed, so this list is the truth): "
            + json.dumps([dict(proposal_id=p["id"], kind=p["kind"], payload=p["payload"]) for p in pending], default=str)
            + "\nIf the user's latest message clearly approves one, call confirm_proposal with that id. Do not draft it again."
            if pending else "")
    msgs = [{"role": "system", "content": system_prompt() + note}] + history
    used, new_props = [], []
    for _ in range(MAX_ROUNDS):
        try:
            r = client.chat.completions.create(model=MODEL, messages=msgs, tools=TOOLS, **EXTRA)
        except Exception as e:  # network, auth, quota, bad model name
            reply = f"The AI analyst could not reach OpenAI ({type(e).__name__}: {str(e)[:300]}). Dashboard numbers are unaffected."
            store.add_chat(conversation_id, "assistant", {"role": "assistant", "content": reply})
            return dict(reply=reply, proposals=new_props, tools=used, error="openai_error")
        m = r.choices[0].message
        am = {"role": "assistant", "content": m.content or ""}
        if m.tool_calls:
            am["tool_calls"] = [{"id": t.id, "type": "function", "function": {"name": t.function.name, "arguments": t.function.arguments}} for t in m.tool_calls]
        msgs.append(am)
        store.add_chat(conversation_id, "assistant", am)
        if not m.tool_calls:
            return dict(reply=m.content or "", proposals=[store.get_proposal(p) for p in new_props], tools=used)
        for t in m.tool_calls:
            args = {}
            try:
                args = json.loads(t.function.arguments or "{}")
                res = run_tool(t.function.name, args, conversation_id, turn)
                if isinstance(res, dict) and res.get("status") == "pending_user_confirmation":
                    new_props.append(res["proposal_id"])
            except Exception as e:
                res = dict(error=f"{type(e).__name__}: {e}")
            used.append(dict(name=t.function.name, args=args, ok="error" not in res))
            out = json.dumps(_slim(res), default=str)
            if len(out) > MAX_TOOL_CHARS:
                out = json.dumps({"error": "result too large", "hint": "use query_data with filters/group_by, or a narrower tool"})
            tm = {"role": "tool", "tool_call_id": t.id, "content": out}
            msgs.append(tm)
            store.add_chat(conversation_id, "tool", tm)
    try:  # round limit reached: answer from what was gathered, no more tools
        reply = client.chat.completions.create(model=MODEL, messages=msgs, tools=TOOLS, tool_choice="none", **EXTRA).choices[0].message.content or ""
    except Exception:
        reply = ""
    reply = reply or "I stopped after several tool calls without a final answer. Please ask a narrower question."
    store.add_chat(conversation_id, "assistant", {"role": "assistant", "content": reply})
    return dict(reply=reply, proposals=[store.get_proposal(p) for p in new_props], tools=used)
