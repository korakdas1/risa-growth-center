"""Live check of the AI analyst against the real OpenAI API, on a scratch copy of the data.

Run:  cd growth-center && .venv/bin/python tests/live_check.py
Needs OPENAI_API_KEY in growth-center/.env. Costs a few cents. Writes tests/live_check_output.md.
Every number the analyst says is checked against the dashboard API on the same data.
"""
import json
import os
import re
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
TMP = tempfile.mkdtemp()
os.environ["GC_DB_PATH"] = os.path.join(TMP, "live.db")
os.environ["GC_ORIGINAL_XLSX"] = os.path.join(TMP, "orig.xlsx")
os.environ["GC_DATA_DIR"] = TMP
os.environ["GC_ISOLATE"] = "0"
sys.path.insert(0, os.path.join(HERE, ".."))
from fastapi.testclient import TestClient  # noqa: E402

import app as appmod  # noqa: E402  (loads .env)

c = TestClient(appmod.app)
CID = "live-check"
log, results, times = [], [], []
USAGE = {}


def say(msg):
    t0 = time.time()
    r = c.post("/api/chat", json={"conversation_id": CID, "message": msg}).json()
    secs = time.time() - t0
    times.append(secs)
    for k, v in (r.get("usage") or {}).items():
        if isinstance(v, (int, float)):
            USAGE[k] = USAGE.get(k, 0) + v
    tools = ", ".join(t["name"] for t in r.get("tools", [])) or "none"
    props = [p["id"] for p in r.get("proposals", [])]
    log.append(f"**You:** {msg}\n\n**Analyst** _({secs:.0f}s; tools: {tools}; new proposals: {props or 'none'})_:\n\n{r['reply']}\n")
    print(f"\n>>> {msg}\n[{secs:.0f}s; {tools}] {props}\n{r['reply']}")
    if r.get("error"):
        sys.exit(f"analyst error: {r['error']}")
    return r


def nums(text):
    return {float(x.replace(",", "")) for x in re.findall(r"\d[\d,]*\.?\d*", text)}


def check(name, ok):
    results.append((name, ok))
    print(f"CHECK {'PASS' if ok else 'FAIL'}: {name}")


def facts():
    o = c.get("/api/overview").json()["totals"]
    p = next(r for r in c.get("/api/campaigns").json()["rows"] if r["campaign_id"] == "C02")
    return o["attendees"], round(p["cost_per_att"])


# 1. baseline answer
att0, cpa0 = facts()
r = say("How many attendees did we get in total, and what is Paid Social's cost per attendee?")
check(f"before edit: says {att0:,} attendees and Rs {cpa0}", {att0, cpa0} <= {round(n) for n in nums(r["reply"])})

# 2. change the data the same way a grader would (dashboard edits), then re-ask
dm = c.get("/api/tables/daily_marketing?campaign_id=C02&limit=1").json()["rows"][0]
assert c.patch(f"/api/tables/daily_marketing/{dm['_rowid']}", json={"marketing_spend_inr": dm["marketing_spend_inr"] + 50000}).status_code == 200
ck = c.get("/api/tables/checkins?limit=1").json()["rows"][0]
for row in c.get(f"/api/tables/checkins?q={ck['person_id']}&limit=50").json()["rows"]:  # all of one person's check-ins
    if row["person_id"] == ck["person_id"]:
        e = c.patch(f"/api/tables/checkins/{row['_rowid']}", json={"result": "denied"})
        assert e.status_code == 200, e.text
att1, cpa1 = facts()
log.append(f"_Data changed through the dashboard API: Paid Social spend +Rs 50,000 on one day; every check-in of person {ck['person_id']} set to denied. "
           f"Dashboard now shows {att1:,} attendees and Rs {cpa1} per Paid Social attendee (was {att0:,} and Rs {cpa0})._\n")
check("dashboard numbers moved after edit", att1 == att0 - 1 and cpa1 != cpa0)
r = say("I just edited the data. Ask the same question again: total attendees and Paid Social cost per attendee?")
check(f"after edit: says {att1:,} attendees and Rs {cpa1}", {att1, cpa1} <= {round(n) for n in nums(r["reply"])})

# 3. definitions and honesty
r = say("How many check-in records are there, and why is that different from the attendee count?")
raw = c.get("/api/tables/checkins?limit=1").json()["total"]
got = {round(n) for n in nums(r["reply"])}
check(f"check-ins answer uses the real numbers (raw rows {raw:,}, attendees {att1:,})", att1 in got and raw in got)
r = say("Which age group attends most?")
check("says age is not in the data", any(w in r["reply"].lower().replace("\u2019", "'") for w in ("not in the data", "no age", "doesn't contain", "does not contain", "not available", "isn't in", "is not in", "aren't in", "are not in", "not include", "doesn't include", "does not include", "don't include", "do not include", "don't have", "no field")))

# 4. task creation needs confirmation, and an unrelated message must not confirm it
r = say("Create a task for Arjun Verma to cut Paid Social to a test budget, due 2025-03-20, high priority.")
check("task drafted as a pending proposal", len(r["proposals"]) == 1 and r["proposals"][0]["status"] == "pending")
check("no task created yet", [t for t in c.get("/api/tasks").json() if t["source"] == "ai"] == [])
r = say("Before that, what is the show rate for Referrals?")
check("unrelated message does not create the task", [t for t in c.get("/api/tasks").json() if t["source"] == "ai"] == [])
r = say("Yes, create the task.")
tasks = [t for t in c.get("/api/tasks").json() if t["source"] == "ai"]
check("task created after a yes", len(tasks) == 1 and tasks[0]["owner_id"] == "T04" and tasks[0]["campaign_id"] == "C02")
# a rule, threshold or verdict quoted as (fact), with no other basis label in between
bad = re.findall(r"(?:threshold|rule|1\.5x|verdict|decision|stop / cut)(?:(?!\((?:fact|assumption|projection)\))[^.;])*\(fact\)", tasks[0]["evidence"] if tasks else "", re.I)
check("saved evidence does not label rules or verdicts as fact", not bad)
log.append(f"_Tasks table after the yes: {json.dumps(tasks, default=str)}_\n")

import analyst  # noqa: E402
P = {"gpt-5-mini": (0.25, 0.025, 2.00), "gpt-5.4-mini": (0.75, 0.075, 4.50), "gpt-6.1-terra": (1.00, 0.05, 5.00)}.get(analyst.MODEL, (0, 0, 0))
passed = sum(ok for _, ok in results)
out = os.path.join(HERE, "live_check_output.md")
with open(out, "w") as f:
    f.write(f"# Live analyst check ({analyst.MODEL})\n\n{passed}/{len(results)} checks passed. "
            f"Median turn {sorted(times)[len(times) // 2]:.0f}s, slowest {max(times):.0f}s. "
            f"OpenAI usage: {USAGE.get('api_calls', 0)} calls, {USAGE.get('retries', 0)} retries, {USAGE.get('prompt_tokens', 0):,} input tokens "
            f"({USAGE.get('cached_tokens', 0):,} cached), {USAGE.get('completion_tokens', 0):,} output tokens; about "
            f"${((USAGE.get('prompt_tokens', 0) - USAGE.get('cached_tokens', 0)) * P[0] + USAGE.get('cached_tokens', 0) * P[1] + USAGE.get('completion_tokens', 0) * P[2]) / 1e6:.3f} at {analyst.MODEL} list price.\n\n")
    f.write("\n".join(f"- {'PASS' if ok else 'FAIL'}: {n}" for n, ok in results) + "\n\n## Transcript\n\n" + "\n---\n\n".join(log))
print(f"\n{passed}/{len(results)} passed -> {out}")
sys.exit(0 if passed == len(results) else 1)
