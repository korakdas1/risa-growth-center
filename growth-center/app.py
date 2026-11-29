"""Growth Center web app. Run: .venv/bin/uvicorn app:app --port 8000  (from growth-center/)"""
import datetime as dt
import json
import os
import tempfile
import uuid

from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))

from fastapi import Body, FastAPI, File, HTTPException, Request, UploadFile  # noqa: E402
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse  # noqa: E402
from fastapi.staticfiles import StaticFiles  # noqa: E402
from starlette.concurrency import run_in_threadpool  # noqa: E402

import analyst  # noqa: E402
import services  # noqa: E402
import store  # noqa: E402
import workflows  # noqa: E402

if store.ISOLATE:
    store.build_template()  # pristine workspace from the seed; each visitor gets a copy on their first change
    store.migrate_visitors()
else:
    store.init()
app = FastAPI(title="CampusFest Growth Center")
HERE = os.path.dirname(os.path.abspath(__file__))
READ_ONLY_POSTS = {"/api/whatif", "/api/query", "/api/plans/preview"}  # POSTs that only compute; they never need a private copy


class VisitorWorkspace:
    """Pure ASGI middleware: picks this browser's database from the gc_vid cookie. Reads use the shared read-only template
    until the visitor first changes something; then they get a private copy that persists across refreshes and restarts."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or not store.ISOLATE:
            return await self.app(scope, receive, send)
        cookies = {}
        for k, v in scope.get("headers", []):
            if k == b"cookie":
                for part in v.decode("latin-1").split(";"):
                    if "=" in part:
                        a, b = part.strip().split("=", 1)
                        cookies[a] = b
        vid = cookies.get("gc_vid", "")
        fresh = not store.VID.match(vid)
        if fresh:
            vid = uuid.uuid4().hex
        writes = scope["method"] in ("POST", "PUT", "PATCH", "DELETE") and scope["path"] not in READ_ONLY_POSTS
        path = store.visitor_db(vid, create=writes)
        token = store._CUR.set((path, False) if path else (store.TEMPLATE, True))
        secure = any(k == b"x-forwarded-proto" and v == b"https" for k, v in scope.get("headers", [])) or scope.get("scheme") == "https"

        async def send_with_cookie(msg):
            if fresh and msg["type"] == "http.response.start":
                c = f"gc_vid={vid}; Path=/; Max-Age=31536000; HttpOnly; SameSite=Lax" + ("; Secure" if secure else "")
                msg = dict(msg, headers=list(msg.get("headers", [])) + [(b"set-cookie", c.encode())])
            await send(msg)
        try:
            await self.app(scope, receive, send_with_cookie)
        finally:
            store._CUR.reset(token)


app.add_middleware(VisitorWorkspace)


@app.exception_handler(ValueError)
async def bad_request(_: Request, e: ValueError):
    return JSONResponse(status_code=400, content={"error": str(e)})


@app.exception_handler(KeyError)
async def not_found(_: Request, e: KeyError):
    return JSONResponse(status_code=404, content={"error": str(e).strip("'\"")})


def J(x):
    return JSONResponse(content=_json(x))


def _json(x):
    import datetime as dt
    if isinstance(x, dict):
        return {str(k): _json(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_json(v) for v in x]
    if isinstance(x, (dt.date, dt.datetime)):
        return x.isoformat(sep=" ") if isinstance(x, dt.datetime) else x.isoformat()
    if isinstance(x, float) and (x != x or x in (float("inf"), float("-inf"))):
        return None
    return x


# ---------------------------------------------------------------- analytics (read)
@app.get("/api/health")
def health():
    return J({"ok": True, "isolated": store.ISOLATE, "model": analyst.MODEL, "ai_connected": bool(os.environ.get("OPENAI_API_KEY"))})


@app.get("/api/meta")
def meta():
    return J(services.meta() | {"ai_enabled": bool(os.environ.get("OPENAI_API_KEY")), "model": analyst.MODEL})


@app.get("/api/overview")
def overview(as_of: str | None = None):
    return J(services.overview(as_of))


@app.get("/api/campaigns")
def campaigns(as_of: str | None = None):
    return J(services.campaigns(as_of))


@app.get("/api/campaigns/{cid}")
def campaign(cid: str, as_of: str | None = None):
    return J(services.campaign_detail(cid, as_of))


@app.get("/api/trend")
def trend(campaign_id: str | None = None, as_of: str | None = None):
    return J(services.trend(campaign_id, as_of))


@app.get("/api/trend/campaigns")
def trend_campaigns(as_of: str | None = None):
    return J(services.trend_by_campaign(as_of))


@app.get("/api/diagnosis")
def diagnosis(as_of: str | None = None):
    return J(services.diagnosis(as_of))


@app.get("/api/signals")
def signals(as_of: str | None = None):
    return J(services.signals(as_of))


@app.get("/api/plan")
def plan():
    return J(services.plan())


@app.post("/api/whatif")
def whatif(body: dict = Body(...)):
    return J(services.what_if(body.get("changes", {}), body.get("scenario", "stretch")))


@app.post("/api/query")
def query(body: dict = Body(...)):
    return J(services.query(body["view"], body.get("filters"), body.get("group_by"), body.get("metrics"), body.get("as_of"), body.get("sort")))


@app.get("/api/dictionary")
def dictionary():
    return J(services.data_dictionary())


@app.get('/api/explain/{metric}')
def explain(metric: str, campaign_id: str | None = None, as_of: str | None = None):
    return J(workflows.explain(metric, campaign_id, as_of))


@app.get('/api/task-reviews')
def task_reviews():
    return J(workflows.task_reviews())


@app.get('/api/tasks/{tid}/review')
def task_review(tid: int):
    return J(workflows.task_review(tid))


@app.post('/api/tasks/{tid}/review')
def confirm_task_review(tid: int, body: dict = Body(...)):
    return J(workflows.confirm_review(tid, body))


@app.post('/api/plans/preview')
def preview_plan(body: dict = Body(...)):
    with store.LOCK:
        return J(dict(result=workflows.forecast(body.get('changes', {}), body.get('scenario', 'stretch')), data_mark=store.data_mark()))


@app.get('/api/plans')
def saved_plans():
    return J(workflows.saved_plans())


@app.post('/api/plans')
def save_plan(body: dict = Body(...)):
    return J(workflows.save_plan(body))


@app.delete('/api/plans/{pid}')
def delete_plan(pid: int):
    workflows.delete_plan(pid)
    return J({'ok': True})


@app.get('/api/experiments')
def experiments():
    return J(workflows.experiments())


@app.put('/api/experiments/{eid}')
def save_experiment(eid: str, body: dict = Body(...)):
    return J(workflows.save_experiment(eid, body))


# ---------------------------------------------------------------- assumptions (write)
@app.get("/api/assumptions")
def get_assumptions():
    return J(store.assumptions_full())


@app.put("/api/assumptions/{key}")
def put_assumption(key: str, body: dict = Body(...)):
    store.set_assumption(key, body["value"])
    return J({"ok": True})


@app.post("/api/assumptions/reset")
def reset_assumptions():
    store.reset_assumptions()
    return J({"ok": True})


# ---------------------------------------------------------------- facts (write)
@app.get("/api/tables/{table}")
def table(table: str, q: str | None = None, offset: int = 0, limit: int = 50, campaign_id: str | None = None):
    if table not in store.FACT_TABLES:
        raise KeyError(f"unknown table {table}")
    return J(store.page(table, q, offset, min(limit, 500), {"campaign_id": campaign_id} if campaign_id else None))


@app.patch("/api/tables/{table}/{rowid}")
def edit_row(table: str, rowid: int, body: dict = Body(...)):
    if table not in store.FACT_TABLES:
        raise KeyError(f"unknown table {table}")
    store.update_row(table, rowid, body)
    return J({"ok": True})


@app.post("/api/tables/{table}")
def add_row(table: str, body: dict = Body(...)):
    if table not in store.FACT_TABLES:
        raise KeyError(f"unknown table {table}")
    return J({"ok": True, "rowid": store.insert_row(table, body)})


@app.delete("/api/tables/{table}/{rowid}")
def del_row(table: str, rowid: int):
    if table not in store.FACT_TABLES:
        raise KeyError(f"unknown table {table}")
    store.delete_row(table, rowid)
    return J({"ok": True})


@app.post("/api/import")
async def import_file(file: UploadFile = File(...)):
    if not (file.filename or "").lower().endswith(".xlsx"):
        raise ValueError("Upload an .xlsx workbook with the same sheets as the original dataset.")
    with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as f:
        f.write(await file.read())
    try:  # on a worker thread: a slow import must not freeze every other request (one process serves everyone)
        report = await run_in_threadpool(store.import_xlsx, f.name, note=f"upload: {file.filename}")
        return J({"ok": True, "report": report})
    finally:
        os.unlink(f.name)


@app.post("/api/reset")
def reset():
    return J({"ok": True, "report": store.reset_to_original()})


@app.post("/api/reset/workspace")
def reset_workspace():
    """Start over: original data, default assumptions, the strategy's proposed tasks, no chats."""
    return J(store.reset_workspace())


@app.get("/api/changes")
def changes(limit: int = 50):
    return J(store.change_log(limit))


# ---------------------------------------------------------------- tasks
@app.get("/api/tasks")
def list_tasks(status: str | None = None, owner_id: str | None = None, campaign_id: str | None = None):
    return J(store.tasks(dict(status=status, owner_id=owner_id, campaign_id=campaign_id)))


@app.post("/api/tasks")
def new_task(body: dict = Body(...)):
    return J(store.create_task(body))


@app.patch("/api/tasks/{tid}")
def edit_task(tid: int, body: dict = Body(...)):
    return J(store.update_task(tid, body))


@app.delete("/api/tasks/{tid}")
def remove_task(tid: int):
    store.delete_task(tid)
    return J({"ok": True})


# ---------------------------------------------------------------- AI analyst
def _as_of(body):
    a = body.get("as_of")
    return dt.date.fromisoformat(a).isoformat() if a else None  # bad dates -> ValueError -> 400


@app.post("/api/chat")
def chat(body: dict = Body(...)):
    cid = body.get("conversation_id") or uuid.uuid4().hex
    msg = (body.get("message") or "").strip()
    if not msg:
        raise ValueError("message is empty")
    return J(analyst.chat(cid, msg[:4000], _as_of(body)) | {"conversation_id": cid})


@app.post("/api/chat/stream")
def chat_stream(body: dict = Body(...)):
    """Same loop as /api/chat, streamed as JSON lines: {"type":"tool","label":...} while tools run, then {"type":"done",...}."""
    cid = body.get("conversation_id") or uuid.uuid4().hex
    msg = (body.get("message") or "").strip()
    if not msg:
        raise ValueError("message is empty")
    db = store._CUR.get()
    as_of = _as_of(body)

    def lines():  # each step runs on a worker thread in a copy of this request's context, so the visitor's database follows
        for ev in analyst.chat_stream(cid, msg[:4000], as_of):
            assert store._CUR.get() == db
            if ev["type"] == "done":
                ev = ev | {"conversation_id": cid}
            yield json.dumps(_json(ev)) + "\n"
    return StreamingResponse(lines(), media_type="application/x-ndjson", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@app.get("/api/chat/{cid}")
def chat_history(cid: str):
    shown = [m for m in store.chat_history(cid) if m.get("role") in ("user", "assistant") and m.get("content")]
    return J({"messages": shown, "proposals": store.proposals(cid)})


@app.post("/api/proposals/{pid}/confirm")
def confirm(pid: int):
    p = store.get_proposal(pid)
    r = analyst.execute_proposal(pid)
    if p and p["status"] == "pending" and r.get("task"):
        t = r["task"]
        r["note"] = analyst.note_decision(pid, f'✅ Task #{t["id"]} "{t["title"]}" was {"created" if r["status"] == "created" else "updated"} when you pressed Confirm.'
                                               + (" Data changed after the evidence was gathered: re-check it." if r.get("stale_evidence") else ""))
    return J(r)


@app.post("/api/proposals/{pid}/cancel")
def cancel(pid: int):
    if not store.decide_proposal(pid, "cancelled"):
        raise ValueError("proposal is not pending")
    return J({"ok": True, "note": analyst.note_decision(pid, "Draft cancelled when you pressed Cancel. Nothing was created.")})


# ---------------------------------------------------------------- page
app.mount("/static", StaticFiles(directory=os.path.join(HERE, "static")), name="static")


@app.get("/")
def index():
    return FileResponse(os.path.join(HERE, "static", "index.html"), headers={"Cache-Control": "no-cache"})  # always revalidate, so CSS/JS ?v= bumps reach users


@app.get('/strategy.pdf')
def strategy_pdf():
    return FileResponse(os.path.join(HERE, 'static', 'Growth-Strategy.pdf'), media_type='application/pdf', headers={'Cache-Control': 'no-cache'})
