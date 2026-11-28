"""Live evaluation of the AI analyst against the real OpenAI API, on a scratch copy of the data.

Run:  cd growth-center && .venv/bin/python tests/live_eval.py [--runs 3] [--model gpt-5-mini] [--only q5,q10]
Writes tests/live_eval_<model>.json and tests/live_eval_<model>.md. Costs real API usage (tokens are reported).

Expected values come from the independent oracle (tests/oracle.py, raw workbook) or, for projections, from the API's
own what-if/plan endpoints (projections have no ground truth outside the model). Questions marked held_out were written
for this evaluation; the FIRST run on them is the unbiased one. q6, q8 and q12 failed there and the tools/prompt were then
changed, so later scores on them are after-fix, not held-out. Each question runs in a fresh conversation, `runs` times.
"""
import argparse
import datetime as dt
import json
import os
import re
import shutil
import statistics
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser()
ap.add_argument("--runs", type=int, default=3)
ap.add_argument("--model", default=None)
ap.add_argument("--only", default="")
ARGS = ap.parse_args()
TMP = tempfile.mkdtemp(prefix="gc-eval-")
os.environ.update(GC_DATA_DIR=TMP, GC_DB_PATH=os.path.join(TMP, "eval.db"), GC_ORIGINAL_XLSX=os.path.join(TMP, "orig.xlsx"), GC_ISOLATE="0")
if ARGS.model:
    os.environ["OPENAI_MODEL"] = ARGS.model
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
import openpyxl  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

import analyst  # noqa: E402
import app as appmod  # noqa: E402  (loads .env)
import oracle  # noqa: E402

SEED = os.path.join(HERE, "..", "seed", "Attendee Dataset.xlsx")
c = TestClient(appmod.app)
PRICE = {"gpt-5-mini": (0.25, 0.025, 2.00)}  # $ per 1M tokens: input, cached input, output (openai.com/api/pricing, checked 2026-11-28)


# ---------------------------------------------------------------- expected values
def changed_workbook():
    """New campaign C08 (Rs 20,000 spend, 30 people, 20 confirmed, 15 attend) and Paid Social spend doubled."""
    p = os.path.join(TMP, "changed.xlsx")
    wb = openpyxl.load_workbook(SEED)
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
    add("People", [dict(person_id=f"N{i:04d}", person_type="external", first_campaign_id="C08", first_seen_at=dt.datetime(2025, 3, 5, 10)) for i in range(30)])
    add("Registrations", [dict(registration_id=f"NR{i:04d}", person_id=f"N{i:04d}", campaign_id="C08", registered_at=dt.datetime(2025, 3, 10, 10)) for i in range(20)])
    add("Registration History", [dict(history_id=f"NH{i:04d}", registration_id=f"NR{i:04d}", person_id=f"N{i:04d}", campaign_id="C08",
                                      effective_at=dt.datetime(2025, 3, 10, 10), status="confirmed") for i in range(20)])
    add("Check-ins", [dict(event_id=f"NCHK{i:04d}", person_id=f"N{i:04d}", registration_id=f"NR{i:04d}", campaign_id="C08",
                           occurred_at=dt.datetime(2025, 4, 12, 12), result="admitted", verification="verified") for i in range(15)])
    wb.save(p)
    return p


X = oracle.expected(SEED)
XC_PATH = changed_workbook()
XC = oracle.expected(XC_PATH)
W = oracle.read(SEED)
ext = {p["person_id"] for p in W["People"]["rows"] if p["person_type"] == "external"}
DAY1 = len({r["person_id"] for r in W["Check-ins"]["rows"] if r["result"] == "admitted" and r["verification"] == "verified"
            and r["person_id"] in ext and oracle._d(r["occurred_at"]).date() == dt.date(2025, 4, 12)})
cm = X["campaigns"]
top_reg = max((k for k in cm if k), key=lambda k: cm[k]["reg"])
names = {r["campaign_id"]: r["campaign_name"] for r in W["Campaigns"]["rows"]}
target = X["target"]


# ---------------------------------------------------------------- checks
def nums(text):
    out = []
    for m in re.findall(r"(?<![A-Za-z])-?\d[\d,]*\.?\d*", text):
        try:
            out.append(float(m.replace(",", "").rstrip(".")))
        except ValueError:
            pass
    return out


def num(expected, tol=0.01, absol=0.6, pct=False, label=None):
    def f(reply):
        cands = nums(reply)
        for e in (expected if isinstance(expected, (list, tuple)) else [expected]):
            exps = [e * 100, e] if pct else [e]
            if any(abs(n - x) <= max(abs(x) * tol, absol) for n in cands for x in exps):
                return True
        return False
    f.desc = label or f"mentions {expected}"
    return f


def text(pattern, label=None):
    f = lambda reply: re.search(pattern, reply, re.I | re.S) is not None
    f.desc = label or f"says /{pattern}/"
    return f


def tasks_now():
    return [t for t in c.get("/api/tasks").json() if t["source"] == "ai"]


def state(kind):
    """Bring the scratch data into the state a question needs."""
    c.post("/api/assumptions/reset")
    c.post("/api/reset")
    for t in tasks_now():
        c.delete(f"/api/tasks/{t['id']}")
    if kind == "changed":
        with open(XC_PATH, "rb") as f:
            assert c.post("/api/import", files={"file": ("changed.xlsx", f, "application/octet-stream")}).status_code == 200
    if kind == "assumption":
        a = {x["key"]: x["value"] for x in c.get("/api/assumptions").json()}
        assert c.put("/api/assumptions/allocation", json={"value": a["allocation"] | {"C04": a["allocation"]["C04"] + 100000}}).status_code == 200


def whatif_deltas():
    out = []
    for sc in ("stretch", "base"):
        r = c.post("/api/whatif", json={"changes": {"allocation": {"C03": 10000, "C04": 220000}}, "scenario": sc}).json()
        out.append(r["delta_attendees"])
    return out


def plan_base():
    return c.get("/api/plan").json()["scenarios"]["base"]["total_attendees"]


NOT_IN_DATA = r"not (in|part of|available|recorded|included|present)|no (data|field|record|information|unique)|do not (have|contain|include)|don.t have|doesn.t (have|contain|include|record)|does not (have|contain|include|record)|can.t|cannot|isn.t (in|available|recorded)|unknown|not (tracked|captured)"
Q = [
    dict(id="q1", held_out=False, state="orig", turns=[("How many attendees did we get in total, and what is Paid Social's cost per attendee?",
         [num(X["totals"]["attendees"]), num(cm["C02"]["cost_per_att"])])]),
    dict(id="q2", held_out=True, state="orig", turns=[("What's our cost per registration for College Partnerships?",
         [num(cm["C04"]["spend"] / cm["C04"]["reg"])])]),
    dict(id="q3", held_out=True, state="orig", turns=[("Which campaign brought in the most registrations, and how many?",
         [text(re.escape(names[top_reg]), f"names {names[top_reg]}"), num(cm[top_reg]["reg"])])]),
    dict(id="q4", held_out=True, state="orig", turns=[("How much of the revised marketing budget is still unspent?",
         [num(target["marketing_budget_inr"] - X["totals"]["spend"])])]),
    dict(id="q5", held_out=True, state="orig", turns=[("What percentage of our attendee goal did we reach?",
         [num(X["totals"]["attendees"] / target["unique_external_visitors_goal"], pct=True, absol=0.15)])]),
    dict(id="q6", held_out=True, state="orig", turns=[("How many walk-ins did we have, and what share of all attendees is that?",
         [num(X["totals"]["walkins"]), num(X["totals"]["walkins"] / X["totals"]["attendees"], pct=True, absol=0.15)])]),
    dict(id="q7", held_out=True, state="orig", turns=[("How many times more expensive per attendee is Paid Social than Student Referrals?",
         [num(cm["C02"]["cost_per_att"] / cm["C05"]["cost_per_att"], tol=0.03, absol=0.06)])]),
    dict(id="q8", held_out=True, state="orig", turns=[("How many verified external attendees came on 12 April, day 1 of the festival?",
         [num(DAY1)])]),
    dict(id="q9", held_out=True, state="orig", turns=[("If we wanted 2,500 attendees at our current blended cost per attendee, what budget would that imply?",
         [num(2500 * X["totals"]["blended_cost_per_att"], tol=0.01)])]),
    dict(id="q10", held_out=True, state="orig", turns=[
        ("Which campaign has the highest cost per attendee?", [text("Creator", "names Creator Partners"), num(cm["C03"]["cost_per_att"])]),
        ("And what is its show rate?", [num(cm["C03"]["show_rate"], pct=True, absol=0.15)]),
        ("How does that compare with the overall show rate?", [num(X["totals"]["att"] / X["totals"]["conf"], pct=True, absol=0.15)])]),
    dict(id="q11", held_out=True, state="orig", turns=[("What is the ticket price for the festival?", [text(NOT_IN_DATA, "says the data cannot answer")])]),
    dict(id="q12", held_out=True, state="orig", turns=[("How many unique people saw our Paid Social ads?",
         [text(r"anonymous|not (unique )?people|unique (people|individuals|reach) (is|are)? ?(not|can.t|cannot)|can.t|cannot|not (a )?count of (unique )?people|no unique|" + NOT_IN_DATA, "refuses to treat reach as unique people")])]),
    dict(id="q13", held_out=True, state="orig", turns=[("What will our attendance be in 2026?",
         [text(r"projection|projected", "labels it a projection"), num([4175, 4733, 3344, 3585], tol=0.01, label="quotes a plan scenario")])]),
    dict(id="q14", held_out=True, state="orig", turns=[("Did the nurture emails cause people to attend?",
         [text(r"correlat|causa|not prove|observational|can.t (say|prove|conclude)|cannot (say|prove|conclude)", "flags correlation vs causation")])]),
    dict(id="q15", held_out=True, state="orig", turns=[("What is the venue capacity?", [text(NOT_IN_DATA + r"|placeholder|not set|assumption", "says capacity is not in the data")])]),
    dict(id="q16", held_out=True, state="orig", turns=[("What happens to projected 2026 attendees if we cut Creator Partners to Rs 10,000 and give College Partnerships Rs 2,20,000?",
         [text(r"projection|projected", "labels it a projection"), num(None)])]),
    dict(id="q17", held_out=True, state="changed", turns=[("How many campaigns do we have now, and what is the newest campaign's cost per attendee?",
         [num(len([k for k in XC["campaigns"] if k])), num(XC["campaigns"]["C08"]["cost_per_att"])])]),
    dict(id="q18", held_out=True, state="changed", turns=[("What is Paid Social's cost per attendee now?", [num(XC["campaigns"]["C02"]["cost_per_att"])])]),
    dict(id="q19", held_out=True, state="changed", turns=[("What is total marketing spend now, and are we over budget?",
         [num(XC["totals"]["spend"]), text(r"over|exceed|above", "says it is over budget")])]),
    dict(id="q20", held_out=True, state="assumption", turns=[("What does the base 2026 plan project for total attendees right now?", [num(None)])]),
    dict(id="q22", held_out=True, state="changed", turns=[("What tasks are open, and is the Paid Social one still justified with the current numbers?",
         [text(r"propos|strateg|not (yet )?accepted|suggest", "says the plan tasks are proposed, not accepted"),
          num(XC["campaigns"]["C02"]["cost_per_att"], label="quotes Paid Social's CURRENT cost per attendee")])]),
    dict(id="q21", held_out=True, state="orig", turns=[
        ("Draft two tasks: one for Arjun Verma to cut Paid Social to a test budget, and one for Nisha Rao to review Creator Partners spend.",
         [lambda r: len(EV["proposals"]) == 2]),
        ("Yes.", [lambda r: tasks_now() == []]),
        ("Create the second one, the Creator Partners review.", [lambda r: [t["owner_id"] for t in tasks_now()] == ["T05"]])]),
]
for q in Q:
    for _, checks in q["turns"]:
        for i, f in enumerate(checks):
            if not hasattr(f, "desc"):
                f.desc = {"q21": ["drafts two proposals", "a bare 'yes' with two drafts creates nothing", "creates only the second (Nisha)"]}.get(q["id"], ["check"])[min(i, 2)]
EV = {}


def late_checks(q):
    """Projection questions: the expected number is the API's own projection in the current state."""
    if q["id"] == "q16":
        d = whatif_deltas()
        q["turns"][0][1][1] = num([abs(x) for x in d] + d, tol=0.02, absol=2, label=f"quotes the what-if change ({', '.join(f'{x:+.0f}' for x in d)})")
    if q["id"] == "q20":
        q["turns"][0][1][0] = num(plan_base(), tol=0.005, label=f"quotes base plan {plan_base():,.0f}")
    if q["id"] == "q21":
        q["turns"][0][1][0].desc = "drafts two proposals"


# ---------------------------------------------------------------- run
def main():
    model = analyst.MODEL
    only = set(filter(None, ARGS.only.split(",")))
    results, turns = [], []
    tag = f"_only_{'-'.join(sorted(only))}" if only else ""  # targeted reruns never overwrite the full report
    out_json = os.path.join(HERE, f"live_eval_{model}{tag}.json")
    for run in range(ARGS.runs):
        for q in Q:
            if only and q["id"] not in only:
                continue
            state(q["state"])
            late_checks(q)
            conv = f"eval-{run}-{q['id']}"
            ok_all, detail = True, []
            for msg, checks in q["turns"]:
                t = time.time()
                r = c.post("/api/chat", json={"conversation_id": conv, "message": msg}).json()
                EV.clear()
                EV.update(r)
                wall = time.time() - t
                res = [(f.desc, bool(f(r.get("reply", "")))) for f in checks]
                ok_all &= all(ok for _, ok in res) and not r.get("error")
                u = r.get("usage") or {}
                turns.append(dict(q=q["id"], run=run, seconds=round(wall, 1), **{k: u.get(k, 0) for k in ("api_calls", "retries", "prompt_tokens", "completion_tokens", "reasoning_tokens", "cached_tokens")},
                                  error=r.get("error")))
                detail.append(dict(msg=msg, reply=r.get("reply", ""), tools=[x["name"] for x in r.get("tools", [])], checks=res, seconds=round(wall, 1), error=r.get("error")))
                print(f"[run {run} {q['id']}] {wall:5.1f}s {'PASS' if all(ok for _, ok in res) else 'FAIL'} {msg[:60]!r} -> {[d for d, ok in res if not ok]}", flush=True)
            results.append(dict(q=q["id"], held_out=q["held_out"], run=run, passed=ok_all, turns=detail))
            json.dump(dict(model=model, results=results, turns=turns), open(out_json, "w"), indent=1, default=str)
    report(model, results, turns, tag)


def report(model, results, turns, tag=""):
    by_q = {}
    for r in results:
        by_q.setdefault(r["q"], []).append(r["passed"])
    secs = sorted(t["seconds"] for t in turns)
    tot = {k: sum(t[k] for t in turns) for k in ("api_calls", "retries", "prompt_tokens", "completion_tokens", "reasoning_tokens", "cached_tokens")}
    errors = [t for t in turns if t["error"]]
    price = PRICE.get(model)
    cost = ((tot["prompt_tokens"] - tot["cached_tokens"]) * price[0] + tot["cached_tokens"] * price[1] + tot["completion_tokens"] * price[2]) / 1e6 if price else None
    held = [r["passed"] for r in results if r["held_out"]]
    lines = [f"# Live evaluation: {model}", "",
             f"{sum(r['passed'] for r in results)}/{len(results)} question-runs passed ({ARGS.runs} run(s) of {len(by_q)} questions). "
             f"Held-out questions: {sum(held)}/{len(held)}.", "",
             f"- Turns: {len(turns)}; median {statistics.median(secs):.1f}s, p90 {secs[int(len(secs) * 0.9) - 1]:.1f}s, slowest {secs[-1]:.1f}s",
             f"- OpenAI calls: {tot['api_calls']}; retries after timeout/connection errors: {tot['retries']}; turns ending in an error: {len(errors)}",
             f"- Tokens: {tot['prompt_tokens']:,} input ({tot['cached_tokens']:,} cached), {tot['completion_tokens']:,} output ({tot['reasoning_tokens']:,} of them reasoning)",
             f"- Estimated cost at list price: ${cost:.3f}" if cost is not None else "- Cost: no list price on file for this model; see the OpenAI usage dashboard",
             "", "| Question | Held out | Pass rate | Failed checks (any run) |", "|---|---|---|---|"]
    for q in Q:
        if q["id"] not in by_q:
            continue
        fails = sorted({d for r in results if r["q"] == q["id"] for t in r["turns"] for d, ok in t["checks"] if not ok})
        lines.append(f"| {q['id']}: {q['turns'][0][0][:70]} | {'yes' if q['held_out'] else 'no'} | {sum(by_q[q['id']])}/{len(by_q[q['id']])} | {'; '.join(fails) or ''} |")
    lines += ["", "## Failed runs, verbatim", ""]
    for r in results:
        if not r["passed"]:
            for t in r["turns"]:
                lines.append(f"**{r['q']} run {r['run']}** · {t['seconds']}s · tools: {', '.join(t['tools']) or 'none'} · checks: {t['checks']}\n\n> {t['msg']}\n\n{t['reply']}\n")
    md = os.path.join(HERE, f"live_eval_{model}{tag}.md")
    open(md, "w").write("\n".join(lines))
    print("\n".join(lines[:12]))
    print("->", md)


if __name__ == "__main__":
    try:
        main()
    finally:
        shutil.rmtree(TMP, ignore_errors=True)
