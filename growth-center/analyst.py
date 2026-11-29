"""Embedded AI growth analyst: OpenAI tool-calling over the same service layer the dashboard uses.
The model never writes data. propose_task / propose_task_update only create a pending proposal; a person confirms it
(button in the UI, or a reply in a LATER turn that the model passes to confirm_proposal)."""
import ast
import datetime as dt
import json
import operator
import os
import re
import time

import services
import store
import workflows

MODEL = os.environ.get("OPENAI_MODEL", "gpt-6.1-terra")
EFFORT = os.environ.get("OPENAI_REASONING_EFFORT", "low")  # low keeps multi-tool turns quick; accuracy checked by tests/live_eval.py
REASONING = MODEL.startswith(("gpt-5", "gpt-6", "o"))
# Responses API: newer models only accept function tools with reasoning there (Chat Completions refuses them).
# store=False keeps no conversation state at OpenAI; encrypted reasoning items are passed back within a turn instead.
EXTRA = dict(store=False) | (dict(reasoning={"effort": EFFORT}, include=["reasoning.encrypted_content"]) if REASONING and EFFORT else {})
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
3. Label numbers by basis: (fact) = computed from the records; (assumption) = a planning input; (projection) = model output from facts x assumptions. Decision rules and thresholds (verdict multiples, signal bands, gates, budgets, ceilings) are (assumption), never (fact). For the provided historical workbook, explain that 2026 forecasts are projections, with no 2026 actuals in that workbook. Separately entered experiment observations must retain their own source label.
4. If the data cannot answer, say so plainly and name what is missing. NOT in the data: {"; ".join(services.NOT_IN_DATA)}. Offer the closest thing the data does support. Do not fill gaps with generic marketing advice.
5. Correlation is not causation: say so when a comparison is observational (e.g. email openers vs non-openers).
6. Recommendations: say scale / change / stop, give the evidence (numbers + basis), and the rule or threshold used. Quote only rules and thresholds the tools return (e.g. a campaign's `reason`, signal bands, the assumptions); never invent a new cutoff, budget or success criterion, and if the user asks for one, call it "my suggestion (assumption)".
7. Tasks: to create or change a task, call propose_task or propose_task_update. That only drafts it. Tell the user it is waiting for their confirmation (button under your message). Never say a task was created unless a tool result says status "created". If the user confirms in words in a later message, call confirm_proposal with that proposal id. If they decline, call cancel_proposal. If several drafts are open and the user's yes does not say which, ask which one. If they approve with changes, draft a new proposal instead.
8. Use campaign names (with ids) and Rs amounts. Round for people: rupees to whole numbers (Rs 69, Rs 2,74,000), percentages to one decimal (93.2%), ratios to two decimals. Be concise: lead with the answer, then the evidence, then caveats. Use short tables when comparing.
9. Default dates: as_of = the end of the records unless the user names a date. "Week N" of a campaign starts at its first spend day.
10. Three lenses, say which you use: verdicts (get_overview/get_campaigns) = how campaigns performed historically (Rs per attendee vs blended);
    signals (get_signals) = in-flight rules vs the original 2025 records at the same campaign week (index 1.00 when data is unchanged);
    plan (get_plan/run_what_if) = where 2026 money should go, including audience ceilings. For "where should money go" use the plan.
11. If asked what changed in the data, call get_change_log.
12. When reviewing whether a campaign task is still justified, refresh both the task and that campaign's KPIs. In the answer, include current spend, distinct verified attendees and Rs per attendee (fact), then the task-specific signal or planning rule (assumption) that supports your decision. Cost per identified person or registration can explain a signal but does not replace cost per attendee: name each metric separately. If there are no verified attendees at the selected date, say cost per attendee is unavailable, not zero, and use the available leading indicators without inventing attendance. Distinguish proposed suggestions from accepted/open work, identify stale task evidence, and recommend any update without changing the task unless the user confirms.
13. Saved plans are dated snapshots, not current forecasts when marked stale. Experiment scorecards are user-entered, separate from the historical workbook: not_collected means no results; simulated means hypothetical, never actual performance; observed means user-reported observations, not independently verified data. Rates and lift are descriptive, not proof of a causal effect or statistical significance. Experiment decisions never automatically change the forecast. You can read these records; ask the user to use their editor to save changes."""


def _f(name, desc, props=None, required=None):
    return {"type": "function", "name": name, "description": desc, "strict": False, "parameters": {
        "type": "object", "properties": props or {}, "required": required or [], "additionalProperties": False}}


AS_OF = {"type": "string", "description": "Optional YYYY-MM-DD: compute as of the end of this day. Omit for all records."}
CID = {"type": "string", "description": "Campaign id, e.g. C02"}
TOOLS = [
    _f('explain_metric', 'Formula, actual numerator and denominator, date, attribution and exclusions for a dashboard metric.',
       {'metric': {'type': 'string', 'enum': ['attendees', 'spend', 'cost_per_att', 'registrations', 'identified', 'show_rate']}, 'campaign_id': CID, 'as_of': AS_OF}, ['metric']),
    _f('get_saved_plans', 'User-saved forecast snapshots for comparison. Stale snapshots are historical projections, not recomputed current outcomes.'),
    _f('get_experiments', 'Five experiment scorecards: protocol, owner, results, source labels and user-recorded decisions. Empty is not zero; simulated results are not actual performance.'),
    _f('get_task_evidence', 'Compare a task checkpoint to latest data; a changed input calls for review, not automatic rejection. Written claims still need scrutiny.', {'task_id': {'type': 'integer'}}, ['task_id']),
    _f("data_dictionary", "What data exists, definitions (attendee, walk-in, attribution), view fields, and what is NOT in the data. Call this when unsure whether the data can answer."),
    _f("get_overview", "Headline totals, targets vs actuals, per-campaign scale/change/stop verdicts, day pattern, open tasks.", {"as_of": AS_OF}),
    _f("get_campaigns", "Funnel and KPIs for every campaign: spend, identified, registered, confirmed, attended, conversion rates, Rs per identified/registration/attendee, bottleneck, verdict, open tasks, 2026 allocation.", {"as_of": AS_OF}),
    _f("get_campaign_detail", "One campaign: KPIs, weekly trend, show rate by lead time, opt-outs/cancellations, bottleneck, tasks.", {"campaign_id": CID, "as_of": AS_OF}, ["campaign_id"]),
    _f("get_trend", "Weekly spend, impressions, sessions, identified, registrations and cumulative Rs/registration, for one campaign or all.", {"campaign_id": CID, "as_of": AS_OF}),
    _f("get_diagnosis", "Bottleneck stage per campaign, show rate by campaign x lead time (channel vs timing check), nurture email openers vs non-openers (observational, not a causal effect), opt-outs, cancellations, waitlist, day/peak-hour pattern.", {"as_of": AS_OF}),
    _f("get_signals", "Slide 3 decision rules: each campaign's cost index vs the original records at the same campaign week with green/amber/red bands and the action; 2026 pace lines; whether each bet's test can detect its effect.", {"as_of": AS_OF}),
    _f("get_plan", "2026 projection (downside/base/stretch), each bet's value alone and in-plan, sensitivity (tornado), capacity, and every assumption with its note."),
    _f("run_what_if", "Recompute the 2026 projection with temporary assumption changes (NOT saved). Use for 'what if we move Rs X from A to B', budget changes, ceilings, cost escalation.", {
        "changes": {"type": "object", "description": "Any of: allocation {campaign_id: Rs total for that campaign}, ceiling_mult {campaign_id: multiple of 2025 identified}, e (number), budget_scale (number), show {campaign_id: added show-rate points as a fraction}, cpi_mult {campaign_id: multiplier}, ref_rate (number)."},
        "scenario": {"type": "string", "enum": ["base", "stretch", "downside", "downside+bets"]}}, ["changes"]),
    _f("query_data", "Flexible count/sum/avg over CLEANED views (external people only, latest status, verified admits). Use for questions the other tools do not cover. "
       "The attendance and interactions views have one row per EVENT: count people with count_distinct of person_id (returned automatically), never row counts. "
       "Headline totals (attendees, walk-ins, registrations) are in get_overview.", {
        "view": {"type": "string", "enum": list(services.VIEWS)},
        "filters": {"type": "array", "items": {"type": "object", "properties": {"field": {"type": "string"}, "op": {"type": "string", "enum": list(services.OPS)}, "value": {}}, "required": ["field", "value"]}},
        "group_by": {"type": "array", "items": {"type": "string"}, "description": "field names; dates may use field:day|week|month|hour"},
        "metrics": {"type": "array", "items": {"type": "object", "properties": {"agg": {"type": "string", "enum": ["count", "count_distinct", "sum", "avg", "min", "max"]}, "field": {"type": "string"}}, "required": ["agg"]}},
        "sort": {"type": "string", "description": "metric or group key, prefix - for descending, e.g. -count"},
        "as_of": AS_OF}, ["view"]),
    _f("get_change_log", "Recent changes to the data, assumptions and tasks (edits, uploads, resets), newest first.", {"limit": {"type": "integer"}}),
    _f("calculate", "Exact arithmetic on numbers taken from tool results (no thousands separators). + - * / ** ( ) and round, min, max, abs.", {"expression": {"type": "string"}}, ["expression"]),
    _f("list_tasks", "Tasks in the management tool, optionally filtered. status 'proposed' (source 'plan') = suggestions from the Slide 2-3 strategy, "
       "not yet accepted and not counted as open work; their evidence quotes the ORIGINAL 2025 dataset. To review a campaign task, also call "
       "get_campaign_detail or get_campaigns for current KPIs and quote its spend, verified attendees and cost per attendee alongside the relevant decision rule.",
       {"status": {"type": "string"}, "owner_id": {"type": "string"}, "campaign_id": {"type": "string"}}),
    _f("propose_task", "Draft a task for the user to confirm. Does NOT create it.", {
        "title": {"type": "string"}, "description": {"type": "string"}, "campaign_id": CID,
        "owner_id": {"type": "string", "description": "owner id from the team list"}, "due_date": {"type": "string", "description": "YYYY-MM-DD"},
        "priority": {"type": "string", "enum": list(store.PRIORITIES)},
        "evidence": {"type": "string", "description": "the numbers and rule behind this task, with basis labels"}}, ["title", "evidence"]),
    _f("propose_task_update", "Draft a change to an existing task (status, owner, due date, priority...) for the user to confirm.", {
        "task_id": {"type": "integer"}, "changes": {"type": "object"}, "reason": {"type": "string"}}, ["task_id", "changes"]),
    _f("confirm_proposal", "Execute a pending proposal ONLY after the user explicitly confirmed it in a message after the proposal was made. "
       "The server checks the user's latest message and refuses vague, conditional or ambiguous approvals; if refused, ask the user.", {"proposal_id": {"type": "integer"}}, ["proposal_id"]),
    _f("cancel_proposal", "Withdraw a pending proposal when the user declines it.", {"proposal_id": {"type": "integer"}}, ["proposal_id"]),
]

_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv, ast.Pow: operator.pow,
        ast.USub: operator.neg, ast.UAdd: operator.pos, ast.Mod: operator.mod, ast.FloorDiv: operator.floordiv}
_FUN = {"round": round, "min": min, "max": max, "abs": abs}


AS_OF_TOOLS = {t["name"] for t in TOOLS if "as_of" in t["parameters"]["properties"]}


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
    if name == 'explain_metric':
        return workflows.explain(a['metric'], a.get('campaign_id'), a.get('as_of'))
    if name == 'get_saved_plans':
        return dict(plans=[p | {'payload': {k: v for k, v in p['payload'].items() if k != 'assumptions'}} for p in workflows.saved_plans()])
    if name == 'get_experiments':
        return dict(experiments=workflows.experiments())
    if name == 'get_task_evidence':
        return workflows.task_review(a['task_id'])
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
    if name in ("confirm_proposal", "cancel_proposal"):
        p = store.get_proposal(a["proposal_id"])
        if not p or p["conversation_id"] != conversation_id:
            raise ValueError("no such proposal in this conversation")
        if p["status"] != "pending":
            return dict(status=p["status"], note=f"proposal {p['id']} is already {p['status']}; nothing changed")
        if p["turn"] >= turn:
            return dict(status="refused", reason="A proposal cannot be confirmed or cancelled in the same turn it was made. Ask the user.")
        why = decision_check(p, conversation_id, turn, cancel=name == "cancel_proposal")
        if why:
            return dict(status="refused", reason=why + " Ask the user to say clearly which draft and whether to create it.")
        if name == "cancel_proposal":
            store.decide_proposal(p["id"], "cancelled")
            return dict(status="cancelled", proposal_id=p["id"])
        return execute_proposal(p["id"])
    raise ValueError(f"unknown tool {name}")


YES = re.compile(r"\b(yes|yeah|yep|yup|sure|ok|okay|confirm(ed)?|approved?|go ahead|do it|create|add it|please do|sounds good|lgtm|proceed)\b")
NO = re.compile(r"\b(no|nope|not|don'?t|do not|cancel|stop|wait|hold|maybe|unsure|never|decline|reject)\b")
CHANGE = re.compile(r"\b(but|except|instead|change|however|edit|modify|different|rather|unless)\b")
# Codex review: "What happens if I confirm proposal 1?" and "Confirm proposal 1 only if the budget is under Rs 10,000." were accepted.
CONDITION = re.compile(r"\b(if|only if|provided|as long as|assuming|on condition|subject to|once|when|after|depending)\b")
HYPOTHETICAL = re.compile(r"\?|\b(what (happens|would happen|if)|should (i|we)|do (i|we) need|would it|is it (ok|okay|safe|wise)|whether)\b")
ORDINALS = {"first": 0, "1st": 0, "second": 1, "2nd": 1, "third": 2, "3rd": 2, "fourth": 3, "4th": 3}
STOP = {"with", "from", "into", "that", "this", "task", "campaign", "the", "and", "for"}


def _refs(msg, p, pending):
    """Which pending proposal ids does the user's message point at? (by id, by ordinal, or by >=2 words of the title)"""
    hits = {q["id"] for q in pending if re.search(rf"(#|proposal\s*|draft\s*|id\s*|task\s*)#?{q['id']}\b", msg)}
    for w, i in ORDINALS.items():
        if re.search(rf"\b{w}\b", msg) and i < len(pending):
            hits.add(pending[i]["id"])
    if re.search(r"\blast (one|draft|task)\b", msg):
        hits.add(pending[-1]["id"])
    for q in pending:
        words = {w for w in re.findall(r"[a-z0-9]+", str(q["payload"].get("title") or "").lower()) if len(w) > 3 and w not in STOP}
        if len([w for w in words if re.search(rf"\b{w}\b", msg)]) >= 2:
            hits.add(q["id"])
    return hits


PLAIN = {"yes", "yeah", "yep", "yup", "sure", "ok", "okay", "confirm", "confirmed", "approve", "approved", "go", "ahead", "do",
         "create", "add", "proceed", "sounds", "good", "great", "fine", "lgtm", "please", "pls", "thanks", "thank", "you",
         "it", "that", "this", "one", "the", "a", "now", "task", "draft", "proposal", "too", "id", "number", "no"}  # "no" only as in "proposal no. 3"


def _draft_words(p):
    """Words that may point at this draft: its title, owner and campaign."""
    pl, words = p["payload"], set()
    camp = next((c for c in services.meta()["campaigns"] if c["campaign_id"] == pl.get("campaign_id")), {})
    for t in (pl.get("title"), pl.get("owner_name") or store.owners().get(pl.get("owner_id")), camp.get("campaign_name"), pl.get("campaign_id")):
        words |= set(re.findall(r"[a-z0-9]+", str(t or "").lower()))
    return words


def decision_check(p, conversation_id, turn, cancel=False):
    """Server-side check of the user's latest message before a proposal is executed or withdrawn. Fails closed:
    returns a reason to refuse, or None. The UI's Confirm button is an explicit choice and does not pass through here."""
    msg = next((h["content"] for h in reversed(store.chat_history(conversation_id)) if h.get("role") == "user"), "").lower().replace("\u2019", "'")
    pending = [q for q in store.proposals(conversation_id) if q["status"] == "pending"]
    refs = _refs(msg, p, pending)
    if refs and p["id"] not in refs:
        return f"The user's message points at proposal(s) {sorted(refs)}, not {p['id']}."
    if HYPOTHETICAL.search(msg):
        return "The user asked a question; a question is not a decision. Answer it, then ask whether to proceed."
    if CONDITION.search(msg):
        return "The user's approval has a condition. Check the condition with the tools, report it, and ask for a plain yes."
    if cancel:
        if not NO.search(msg):
            return "The user's latest message does not decline the draft."
    else:
        if NO.search(msg):
            return "The user's latest message does not clearly approve (it contains a no / not / cancel / maybe / wait)."
        if CHANGE.search(msg):
            return "The user approved with changes; draft a new proposal with those changes instead of confirming this one."
        if not YES.search(msg):
            return "The user's latest message is not an approval."
        allowed = PLAIN | set(ORDINALS) | {"last", str(p["id"])} | _draft_words(p)
        extra = [w for w in re.findall(r"[a-z0-9']+", msg) if w not in allowed]
        if extra:  # fail closed: anything beyond a plain yes (a change, a condition, a different action) needs the user to decide
            return f"The user's message says more than a plain yes ({', '.join(extra[:6])})."
    if p["id"] in refs or (cancel and len(pending) == 1):  # declining the only open draft is safe in either direction
        return None
    if len(pending) == 1 and (p["turn"] == turn - 1 or re.search(r"\b(task|draft|proposal)\b", msg)):  # not "it": "yes, do it" may answer a newer offer
        return None
    if len(pending) > 1:
        return f"{len(pending)} drafts are open and the user did not say which one."
    return "The draft was made before the analyst's last reply and the user's message does not refer to it."


def note_decision(pid, text):
    """A Confirm/Cancel button press goes into the chat, so the next turn and a reload see it in time order."""
    store.add_chat(store.get_proposal(pid)["conversation_id"], "assistant", {"role": "assistant", "content": text})
    return text


def execute_proposal(pid):
    p = store.get_proposal(pid)
    if not p:
        raise KeyError("proposal not found")
    if p["status"] != "pending":
        return dict(status=p["status"], result=p["result"])
    changed = store.data_changes_since(p.get("data_mark"))
    payload = dict(p["payload"])
    if changed and p["kind"] == "create_task":  # same rule for the chat and the Confirm button
        kinds = ", ".join(sorted({c["kind"] for c in changed}))
        payload["evidence"] = ((payload.get("evidence") or "") + f"\n\n[Warning: data changed after this evidence was gathered "
                               f"({len(changed)} change(s): {kinds}). Re-check the numbers before acting.]")[:4000]
    if p["kind"] == "create_task":
        t = store.create_task(payload, source="ai")
        if changed:  # A current-data checkpoint must not hide the known stale draft evidence.
            with store.LOCK, store.conn() as c:
                c.execute('DELETE FROM task_checkpoints WHERE task_id=?', (t['id'],))
    else:
        t = store.update_task(payload["task_id"], payload["changes"])
    store.decide_proposal(pid, "created" if p["kind"] == "create_task" else "applied", t)
    return dict(status="created" if p["kind"] == "create_task" else "applied", task=t, stale_evidence=bool(changed),
                data_changes_since_draft=len(changed))


LABELS = {"data_dictionary": "Checking what the data contains", "get_overview": "Reading headline totals and targets",
          "explain_metric": "Checking the calculation and counting rules", "get_saved_plans": "Reading saved plan comparisons",
          "get_experiments": "Reading experiment scorecards", "get_task_evidence": "Comparing task evidence with current inputs",
          "get_campaigns": "Reading every campaign's funnel and costs", "get_campaign_detail": "Opening campaign {campaign_id}",
          "get_trend": "Reading weekly trends", "get_diagnosis": "Looking for bottlenecks", "get_signals": "Checking the Slide 3 signals",
          "get_plan": "Reading the 2026 plan", "run_what_if": "Running a what-if projection", "query_data": "Querying {view}",
          "get_change_log": "Reading the change log", "calculate": "Calculating {expression}", "list_tasks": "Reading tasks",
          "propose_task": "Drafting a task for your confirmation", "propose_task_update": "Drafting a task change for your confirmation",
          "confirm_proposal": "Checking your confirmation", "cancel_proposal": "Withdrawing the draft"}


def label(name, args):
    try:
        return LABELS.get(name, name).format(**{k: str(v)[:60] for k, v in (args or {}).items()})
    except (KeyError, IndexError):
        return LABELS.get(name, name).split(" {")[0]


def to_items(history):
    """Stored chat -> Responses API input items. Also converts chats saved by the older Chat Completions loop."""
    out = []
    for h in history:
        if h.get("type") in ("function_call", "function_call_output"):
            out.append(h)
        elif h.get("role") == "tool":  # old format
            out.append({"type": "function_call_output", "call_id": h["tool_call_id"], "output": h.get("content") or ""})
        elif h.get("role") == "assistant":
            if h.get("content"):
                out.append({"role": "assistant", "content": h["content"]})
            for t in h.get("tool_calls") or []:  # old format
                out.append({"type": "function_call", "call_id": t["id"], "name": t["function"]["name"], "arguments": t["function"]["arguments"]})
        elif h.get("role") == "user":
            out.append({"role": "user", "content": h["content"]})
    return out


def chat(conversation_id, message, as_of=None):
    """Non-streaming: run the same loop as chat_stream and return its final event."""
    final = None
    for ev in chat_stream(conversation_id, message, as_of):
        final = ev
    return final


def chat_stream(conversation_id, message, as_of=None):
    """Yields {"type": "tool", ...} progress events, then one {"type": "done", reply, proposals, tools, usage, error?}."""
    t0 = time.time()
    usage = dict(api_calls=0, retries=0, prompt_tokens=0, completion_tokens=0, reasoning_tokens=0, cached_tokens=0, seconds=0.0, model=MODEL)

    def done(reply, error=None, props=(), used=()):
        store.add_chat(conversation_id, "assistant", {"role": "assistant", "content": reply})
        usage["seconds"] = round(time.time() - t0, 1)
        return dict(type="done", reply=reply, proposals=[store.get_proposal(p) for p in props], tools=list(used), usage=usage) | ({"error": error} if error else {})

    store.add_chat(conversation_id, "user", {"role": "user", "content": message})
    turn = store.user_turns(conversation_id)
    if not os.environ.get("OPENAI_API_KEY"):
        yield done("The AI analyst is not connected: OPENAI_API_KEY is not set. Add it to growth-center/.env and restart. "
                   "Every dashboard number still works without it.", "no_api_key")
        return
    import openai
    client = openai.OpenAI(timeout=45, max_retries=0)  # retries counted below; a hung request must not freeze the chat

    def call(**kw):
        for attempt in range(2):
            try:
                r = client.responses.create(model=MODEL, instructions=instructions, input=items, tools=TOOLS, **EXTRA, **kw)
                break
            except (openai.APITimeoutError, openai.APIConnectionError, openai.RateLimitError, openai.InternalServerError):
                if attempt:
                    raise
                usage["retries"] += 1
        usage["api_calls"] += 1
        u = getattr(r, "usage", None)
        if u:
            usage["prompt_tokens"] += u.input_tokens or 0
            usage["completion_tokens"] += u.output_tokens or 0
            usage["reasoning_tokens"] += getattr(getattr(u, "output_tokens_details", None), "reasoning_tokens", 0) or 0
            usage["cached_tokens"] += getattr(getattr(u, "input_tokens_details", None), "cached_tokens", 0) or 0
        return r

    history = to_items(store.chat_history(conversation_id))
    last_user = max(i for i, h in enumerate(history) if h.get("role") == "user")
    history = [h | {"output": STALE} if h.get("type") == "function_call_output" and i < last_user else h for i, h in enumerate(history)]
    pending = [p for p in store.proposals(conversation_id) if p["status"] == "pending"]
    note = ("\n\nOPEN PROPOSALS in this chat, still waiting for the user (earlier tool results are stubbed, so this list is the truth): "
            + json.dumps([dict(proposal_id=p["id"], kind=p["kind"], payload=p["payload"]) for p in pending], default=str)
            + "\nIf the user's latest message clearly approves one, call confirm_proposal with that id. Do not draft it again."
            if pending else "")
    changed = store.data_changes_since_previous_turn(conversation_id)
    if changed:  # without this the model "corrects" its earlier, then-correct answer instead of saying the data moved
        kinds = ", ".join(sorted({f"{c['kind']} ({c['target']})" for c in changed}))
        note += (f"\n\nDATA CHANGED since the user's previous message: {len(changed)} change(s): {kinds}. Numbers from earlier answers were "
                 "correct for the data at that time. If a number now differs, say the data changed (call get_change_log for details); "
                 "never describe an earlier answer as a mistake because of this.")
    if as_of:  # the dashboard's "Go back to a date": answers must match what the user is looking at
        note += (f"\n\nDASHBOARD DATE: the user is viewing the app as of {as_of}. Every tool call uses as_of={as_of} unless the user names "
                 f"another date. Say that your numbers are as of {as_of}.")
    instructions = system_prompt() + note
    items = list(history)
    used, new_props = [], []
    for _ in range(MAX_ROUNDS):
        try:
            r = call()
        except Exception as e:  # network, auth, quota, bad model name
            yield done(f"The AI analyst could not reach OpenAI ({type(e).__name__}: {str(e)[:300]}). Dashboard numbers are unaffected.",
                       "openai_error", new_props, used)
            return
        out_items = [o if isinstance(o, dict) else o.model_dump(exclude_none=True) for o in r.output]
        items += out_items  # reasoning + calls go back to the model within this turn
        calls = [o for o in out_items if o.get("type") == "function_call"]
        text = getattr(r, "output_text", "") or ""
        if text:
            store.add_chat(conversation_id, "assistant", {"role": "assistant", "content": text})
        if not calls:
            usage["seconds"] = round(time.time() - t0, 1)
            yield dict(type="done", reply=text, proposals=[store.get_proposal(p) for p in new_props], tools=used, usage=usage)
            return
        for t in calls:
            fc = {"type": "function_call", "call_id": t["call_id"], "name": t["name"], "arguments": t.get("arguments") or "{}"}
            store.add_chat(conversation_id, "tool_call", fc)
            args = {}
            try:
                args = json.loads(fc["arguments"])
            except ValueError:
                pass
            if as_of and fc["name"] in AS_OF_TOOLS and not args.get("as_of"):
                args["as_of"] = as_of
            yield dict(type="tool", name=fc["name"], label=label(fc["name"], args))
            try:
                res = run_tool(fc["name"], args, conversation_id, turn)
                if isinstance(res, dict) and res.get("status") == "pending_user_confirmation":
                    new_props.append(res["proposal_id"])
            except Exception as e:
                res = dict(error=f"{type(e).__name__}: {e}")
            used.append(dict(name=fc["name"], args=args, ok="error" not in res and res.get("status") != "refused"))
            out = json.dumps(_slim(res), default=str)
            if len(out) > MAX_TOOL_CHARS:
                out = json.dumps({"error": "result too large", "hint": "use query_data with filters/group_by, or a narrower tool"})
            fo = {"type": "function_call_output", "call_id": fc["call_id"], "output": out}
            items.append(fo)
            store.add_chat(conversation_id, "tool", fo)
    try:  # round limit reached: answer from what was gathered, no more tools
        reply = getattr(call(tool_choice="none"), "output_text", "") or ""
    except Exception:
        reply = ""
    yield done(reply or "I stopped after several tool calls without a final answer. Please ask a narrower question.", None, new_props, used)
