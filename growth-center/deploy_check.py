"""Final checks against a DEPLOYED Growth Center. Run from your machine, not on the host.

  .venv/bin/python deploy_check.py https://your-app.example.com before     # checks + leaves a marker task in a private workspace
  (restart or redeploy the service in the host's dashboard)
  .venv/bin/python deploy_check.py https://your-app.example.com after      # the marker must still be there, then it is removed
  .venv/bin/python deploy_check.py https://your-app.example.com chat       # one streamed question: buffering and timeout (uses the API, ~1 cent)
  .venv/bin/python deploy_check.py https://your-app.example.com full       # changed data vs the oracle, chatbot answers, confirmation, reset (~5 cents)

Exit code 0 = every check passed. Nothing here needs or prints the OpenAI key.
"""
import json
import os
import re
import sys
import tempfile
import time

import httpx

URL, PHASE = sys.argv[1].rstrip("/"), (sys.argv[2] if len(sys.argv) > 2 else "before")
STATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".deploy_check_state.json")  # cookie of the test workspace
fails = []


def check(name, ok, detail=""):
    print(f"{'PASS' if ok else 'FAIL'}  {name}{('  ' + detail) if detail else ''}")
    if not ok:
        fails.append(name)


def client(vid=None):
    # retries apply to failed CONNECTIONS only (nothing was sent), so they are safe even for uploads
    return httpx.Client(base_url=URL, timeout=httpx.Timeout(180, connect=15), follow_redirects=True,
                        transport=httpx.HTTPTransport(retries=4), cookies={"gc_vid": vid} if vid else None)


if PHASE == "before":
    a, b = client(), client()
    h = a.get("/api/health")
    check("health endpoint answers", h.status_code == 200, h.text[:200])
    hj = h.json() if h.status_code == 200 else {}
    check("isolated workspaces are on", hj.get("isolated") is True)
    check("AI analyst has a key", hj.get("ai_connected") is True)
    print(f"      model: {hj.get('model')}")
    sc = h.headers.get("set-cookie", "")
    check("visitor cookie set", "gc_vid=" in sc, sc[:120])
    check("cookie is HttpOnly and SameSite", "HttpOnly" in sc and "SameSite=Lax" in sc)
    check("cookie is Secure on https", not URL.startswith("https") or "Secure" in sc, "the host must send X-Forwarded-Proto: https")
    page = a.get("/")
    check("page loads", page.status_code == 200 and "Growth Center" in page.text)
    check("page is revalidated (no stale UI after a deploy)", "no-cache" in page.headers.get("cache-control", ""))
    ov = a.get("/api/overview").json()
    check("original data loaded", ov["totals"]["attendees"] == 2050 and ov["totals"]["spend"] == 274000,
          f"attendees {ov['totals']['attendees']}, spend {ov['totals']['spend']}")
    plan = [t for t in a.get("/api/tasks").json() if t["source"] == "plan"]
    check("13 proposed plan tasks seeded", len(plan) == 13 and all(t["status"] == "proposed" for t in plan), str(len(plan)))
    marker = f"deploy-check marker {int(time.time())}"
    r = a.post("/api/tasks", json={"title": marker})
    check("a change is saved", r.status_code == 200, r.text[:200])
    check("another visitor does not see it", not any(t["title"] == marker for t in b.get("/api/tasks").json()))
    json.dump({"vid": a.cookies.get("gc_vid"), "marker": marker}, open(STATE, "w"))
    print("\nNow restart (or redeploy) the service in the host's dashboard, wait until it is up, then run the 'after' phase.")

elif PHASE == "after":
    st = json.load(open(STATE))
    a = client(st["vid"])
    for _ in range(30):
        try:
            if a.get("/api/health").status_code == 200:
                break
        except httpx.HTTPError:
            pass
        time.sleep(5)
    tasks = a.get("/api/tasks").json()
    mine = [t for t in tasks if t["title"] == st["marker"]]
    check("the change survived the restart (disk is persistent)", len(mine) == 1)
    check("plan tasks not duplicated by the restart", len([t for t in tasks if t["source"] == "plan"]) == 13)
    for t in mine:
        a.delete(f"/api/tasks/{t['id']}")
    os.remove(STATE)

elif PHASE == "chat":
    a = client()
    t0, first, done = time.time(), None, None
    with a.stream("POST", "/api/chat/stream", json={"message": "Which campaign has the lowest cost per attendee, and what is it?"}) as r:
        check("chat stream starts", r.status_code == 200, str(r.status_code))
        for line in r.iter_lines():
            if not line.strip():
                continue
            ev = json.loads(line)
            if ev["type"] == "tool" and first is None:
                first = time.time() - t0
            if ev["type"] == "done":
                done = time.time() - t0
                reply = ev.get("reply", "")
                check("answer is grounded (names Student Referrals, about Rs 69)", "Referral" in reply and "69" in reply, reply[:160])
                check("no OpenAI error", not ev.get("error"), ev.get("error") or "")
    check("the turn finished (no proxy timeout)", done is not None, f"{done:.1f}s" if done else "no final event")
    if first is not None and done is not None:
        check("progress lines arrive before the answer (proxy is not buffering)", done - first > 1.0,
              f"first tool line at {first:.1f}s, answer at {done:.1f}s")
elif PHASE == "full":
    here = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, os.path.join(here, "tests"))
    import oracle  # independent expected numbers from the raw workbook (shares no code with the app)
    path = oracle.changed_workbook(os.path.join(here, "seed", "Attendee Dataset.xlsx"), os.path.join(tempfile.mkdtemp(), "changed.xlsx"))
    X = oracle.expected(path)
    a = client()
    with open(path, "rb") as f:
        r = a.post("/api/import", files={"file": ("changed.xlsx", f, "application/octet-stream")})
    check("changed workbook accepted (new campaign C08, Paid Social spend doubled)", r.status_code == 200, r.text[:160])
    t = a.get("/api/overview").json()["totals"]
    rows = {c["campaign_id"]: c for c in a.get("/api/campaigns").json()["rows"]}
    check("dashboard matches the oracle: spend and attendees", t["spend"] == X["totals"]["spend"] and t["attendees"] == X["totals"]["attendees"],
          f"spend {t['spend']:,.0f} / {X['totals']['spend']:,.0f}, attendees {t['attendees']} / {X['totals']['attendees']}")
    for cid in ("C02", "C08"):
        got, exp = rows.get(cid, {}).get("cost_per_att"), X["campaigns"][cid]["cost_per_att"]
        check(f"dashboard matches the oracle: {cid} cost per attendee", got is not None and abs(got - exp) < 0.01, f"Rs {got} / Rs {exp:.2f}")
    usage = {}

    def ask(conv, msg):
        r = a.post("/api/chat", json={"conversation_id": conv, "message": msg}, timeout=180).json()
        for k, v in (r.get("usage") or {}).items():
            if isinstance(v, (int, float)):
                usage[k] = usage.get(k, 0) + v
        print(f"      > {msg}\n      < {r.get('reply', '')[:220].replace(chr(10), ' ')}")
        return r
    nums = lambda s: [float(x.replace(",", "")) for x in re.findall(r"\d[\d,]*\.?\d*", s)]
    exp = X["campaigns"]["C02"]["cost_per_att"]
    r = ask("dc-1", "What is Paid Social's cost per attendee now?")
    check("chatbot answers from the changed data", any(abs(n - exp) <= 1 for n in nums(r["reply"])), f"expected about Rs {exp:.0f}")
    r = ask("dc-2", "Which age group attends most?")
    check("chatbot says the data cannot answer", re.search(r"not (in|available|include)|n.t (in|include|have)|no age|cannot|can.t", r["reply"], re.I) is not None)
    ai = lambda: [t for t in a.get("/api/tasks").json() if t["source"] == "ai"]
    r = ask("dc-3", "Draft a task for Arjun Verma to cut Paid Social to a test budget, high priority.")
    props = r.get("proposals") or []
    check("chatbot drafts a task (nothing created yet)", len(props) == 1 and ai() == [], f"{len(props)} draft(s), {len(ai())} created")
    if props:
        pid = props[0]["id"]
        ask("dc-3", f"What happens if I confirm proposal {pid}?")
        check("a question about confirming creates nothing", ai() == [])
        ask("dc-3", "Yes, create the task.")
        check("a plain yes creates exactly that task", len(ai()) == 1 and ai()[0]["owner_id"] == "T04")
    check("workspace reset", a.post("/api/reset/workspace").status_code == 200)
    t = a.get("/api/overview").json()["totals"]
    check("original data, no AI tasks after reset", t["spend"] == 274000 and t["attendees"] == 2050 and ai() == [])
    print(f"      OpenAI usage: {usage.get('api_calls', 0)} calls, {usage.get('retries', 0)} retries, {usage.get('prompt_tokens', 0):,} in "
          f"({usage.get('cached_tokens', 0):,} cached), {usage.get('completion_tokens', 0):,} out")
else:
    sys.exit(f"unknown phase {PHASE!r}: use before, after, chat or full")

print(f"\n{'ALL PASSED' if not fails else 'FAILED: ' + ', '.join(fails)}")
sys.exit(1 if fails else 0)
