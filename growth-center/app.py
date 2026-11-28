"""Growth Center web app. Run: .venv/bin/uvicorn app:app --port 8000  (from growth-center/)"""
import os
import tempfile
import uuid

from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))

from fastapi import Body, FastAPI, File, HTTPException, Request, UploadFile  # noqa: E402
from fastapi.responses import FileResponse, JSONResponse  # noqa: E402
from fastapi.staticfiles import StaticFiles  # noqa: E402

import analyst  # noqa: E402
import services  # noqa: E402
import store  # noqa: E402

store.init()
app = FastAPI(title="CampusFest Growth Center")
HERE = os.path.dirname(os.path.abspath(__file__))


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
    try:
        return J({"ok": True, "report": store.import_xlsx(f.name, note=f"upload: {file.filename}")})
    finally:
        os.unlink(f.name)


@app.post("/api/reset")
def reset():
    return J({"ok": True, "report": store.reset_to_original()})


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
@app.post("/api/chat")
def chat(body: dict = Body(...)):
    cid = body.get("conversation_id") or uuid.uuid4().hex
    msg = (body.get("message") or "").strip()
    if not msg:
        raise ValueError("message is empty")
    return J(analyst.chat(cid, msg[:4000]) | {"conversation_id": cid})


@app.get("/api/chat/{cid}")
def chat_history(cid: str):
    shown = [m for m in store.chat_history(cid) if m["role"] in ("user", "assistant") and m.get("content")]
    return J({"messages": shown, "proposals": store.proposals(cid)})


@app.post("/api/proposals/{pid}/confirm")
def confirm(pid: int):
    return J(analyst.execute_proposal(pid))


@app.post("/api/proposals/{pid}/cancel")
def cancel(pid: int):
    if not store.decide_proposal(pid, "cancelled"):
        raise ValueError("proposal is not pending")
    return J({"ok": True})


# ---------------------------------------------------------------- page
app.mount("/static", StaticFiles(directory=os.path.join(HERE, "static")), name="static")


@app.get("/")
def index():
    return FileResponse(os.path.join(HERE, "static", "index.html"), headers={"Cache-Control": "no-cache"})  # always revalidate, so CSS/JS ?v= bumps reach users
