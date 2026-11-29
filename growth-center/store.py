"""SQLite persistence. Three kinds of table, never mixed:
  facts        imported records (deduplicated on stable IDs at import), editable row by row with an audit log
  assumptions  planning inputs (JSON), each with a note; always labelled 'assumption'
  workflow     tasks, pending AI proposals, chat history, change log
"""
import contextlib
import contextvars
import datetime as dt
import json
import os
import re
import shutil
import sqlite3
import threading
import urllib.parse

import openpyxl

import calc

HERE = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.environ.get("GC_DATA_DIR", os.path.join(HERE, "data"))  # on a host: the persistent disk / volume
DB_PATH = os.environ.get("GC_DB_PATH", os.path.join(DATA_DIR, "growth.db"))  # single-workspace mode (GC_ISOLATE=0), scripts, tests
ORIGINAL = os.environ.get("GC_ORIGINAL_XLSX", os.path.join(DATA_DIR, "original.xlsx"))
ISOLATE = os.environ.get("GC_ISOLATE", "1") == "1"  # each browser gets its own copy of the data (cookie gc_vid)
TEMPLATE = os.path.join(DATA_DIR, "template.db")  # pristine workspace, rebuilt from the seed at startup; read-only while serving
VISITORS = os.path.join(DATA_DIR, "visitors")
MAX_VISITORS = int(os.environ.get("GC_MAX_VISITORS", "300"))
VID = re.compile(r"^[0-9a-f]{32}$")
_CUR = contextvars.ContextVar("gc_db", default=None)  # (path, read_only) for the current request
SEED = os.environ.get("GC_SEED_XLSX", os.path.join(HERE, "seed", "Attendee Dataset.xlsx"))

SHEETS = {  # sheet -> (table, stable id or None)
    "Event": ("event", None), "Targets": ("targets", None), "Campaigns": ("campaigns", "campaign_id"),
    "Daily Marketing": ("daily_marketing", "activity_id"), "People": ("people", "person_id"),
    "Interest and Engagement": ("interest_engagement", "interaction_id"), "Registrations": ("registrations", "registration_id"),
    "Registration History": ("registration_history", "history_id"), "Check-ins": ("checkins", "event_id"),
    "Read me": ("readme", None), "Field guide": ("field_guide", None),
}
FACT_TABLES = {t: k for t, k in SHEETS.values()}
REQUIRED = {"event": {"event_starts_at"}, "campaigns": {"campaign_id", "campaign_name"},
            "daily_marketing": {"activity_id", "campaign_id", "activity_date", "marketing_spend_inr"},
            "people": {"person_id", "person_type", "first_campaign_id", "first_seen_at"},
            "registrations": {"registration_id", "person_id", "campaign_id", "registered_at"},
            "registration_history": {"history_id", "registration_id", "person_id", "campaign_id", "effective_at", "status"},
            "checkins": {"event_id", "person_id", "result", "verification", "occurred_at"},
            "interest_engagement": {"interaction_id", "person_id", "event_type", "occurred_at"}, "targets": {"effective_at"}}
NUMERIC = {"impressions", "clicks", "reported_reach", "landing_page_sessions", "registration_starts", "marketing_spend_inr",
           "identified_external_people_goal", "registration_goal", "unique_external_visitors_goal", "marketing_budget_inr"}
is_date_col = lambda c: c.endswith("_at") or c.endswith("_date") or c in ("history_start", "history_end")
LOCK = threading.RLock()


def conn():
    path, ro = _CUR.get() or (DB_PATH, False)
    if ro:  # the shared template: a request that has not written anything yet reads it, and can never change it
        c = sqlite3.connect(f"file:{urllib.parse.quote(path)}?mode=ro", uri=True, check_same_thread=False)
    else:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        c = sqlite3.connect(path, check_same_thread=False)
    c.row_factory = sqlite3.Row
    return c


@contextlib.contextmanager
def use_db(path, read_only=False):
    token = _CUR.set((path, read_only))
    try:
        yield
    finally:
        _CUR.reset(token)


def current_db():
    return (_CUR.get() or (DB_PATH, False))[0]


# ---------------------------------------------------------------- per-visitor workspaces
def build_template():
    """Pristine workspace from the seed workbook (never from a working database), with the plan tasks. Atomic swap."""
    os.makedirs(DATA_DIR, exist_ok=True)
    tmp = TEMPLATE + ".building"
    if os.path.exists(tmp):
        os.remove(tmp)
    with use_db(tmp):
        init()
    os.replace(tmp, TEMPLATE)


def visitor_db(vid, create=False):
    """This visitor's database path, or None if they have not changed anything yet (copy on first write)."""
    if not VID.match(vid or ""):
        raise ValueError("bad visitor id")
    path = os.path.join(VISITORS, vid + ".db")
    if os.path.exists(path):
        return path
    if not create:
        return None
    os.makedirs(VISITORS, exist_ok=True)
    tmp = path + ".tmp"
    shutil.copyfile(TEMPLATE, tmp)
    os.replace(tmp, path)
    _prune()
    return path


def _prune():
    """Keep disk use bounded: drop the least recently used workspaces beyond MAX_VISITORS."""
    files = sorted((os.path.join(VISITORS, f) for f in os.listdir(VISITORS) if f.endswith(".db")), key=os.path.getmtime)
    for f in files[:-MAX_VISITORS] if len(files) > MAX_VISITORS else []:
        with contextlib.suppress(OSError):
            os.remove(f)


def migrate_visitors():
    """Bring workspaces created by an older version up to the current schema (adds tables/columns only)."""
    if os.path.isdir(VISITORS):
        for f in os.listdir(VISITORS):
            if f.endswith(".db"):
                with use_db(os.path.join(VISITORS, f)):
                    ensure_schema()


def reset_workspace():
    """Everything back to the start: data, assumptions, tasks (plan tasks re-seeded), chats."""
    path = current_db()
    if ISOLATE and os.path.dirname(path) == VISITORS:
        tmp = path + ".tmp"
        shutil.copyfile(TEMPLATE, tmp)
        os.replace(tmp, path)
        return dict(ok=True, scope="workspace")
    with LOCK, conn() as c:
        for t in ("tasks", "proposals", "chat", "task_checkpoints", "saved_plans", "experiments"):
            c.execute(f"DELETE FROM {t}")
    reset_to_original()
    reset_assumptions()
    seed_plan_tasks()
    return dict(ok=True, scope="workspace")


def now():
    return dt.datetime.now().isoformat(timespec="seconds")


def to_db(v):
    if isinstance(v, dt.datetime):
        if v.tzinfo:  # the dataset is Asia/Kolkata; store naive IST
            v = v.astimezone(dt.timezone(dt.timedelta(hours=5, minutes=30))).replace(tzinfo=None)
        return v.isoformat(sep=" ")
    if isinstance(v, dt.date):
        return dt.datetime.combine(v, dt.time()).isoformat(sep=" ")
    return v


def from_db(col, v):
    if v is None or v == "":
        return None
    if is_date_col(col) and isinstance(v, str):
        d = dt.datetime.fromisoformat(v.replace("T", " ").replace("Z", "+00:00"))
        if d.tzinfo:
            d = d.astimezone(dt.timezone(dt.timedelta(hours=5, minutes=30))).replace(tzinfo=None)
        return d
    if col in NUMERIC and isinstance(v, str):
        return float(v)
    return v


# ---------------------------------------------------------------- schema
def init():
    ensure_schema()
    if not get_meta("data_loaded"):
        if not os.path.exists(ORIGINAL) and os.path.exists(SEED):
            os.makedirs(os.path.dirname(ORIGINAL), exist_ok=True)
            shutil.copy(SEED, ORIGINAL)
        if os.path.exists(ORIGINAL):
            import_xlsx(ORIGINAL, note="initial load of the original dataset")
    with LOCK, conn() as c:
        for k, v in calc.DEFAULT_ASSUMPTIONS.items():
            c.execute("INSERT OR IGNORE INTO assumptions VALUES (?,?,?,?)", (k, json.dumps(v), calc.ASSUMPTION_NOTES.get(k), now()))
    seed_plan_tasks()


def ensure_schema():
    with LOCK, conn() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT);
        CREATE TABLE IF NOT EXISTS assumptions (key TEXT PRIMARY KEY, value TEXT NOT NULL, note TEXT, updated_at TEXT);
        CREATE TABLE IF NOT EXISTS tasks (id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL, description TEXT,
            campaign_id TEXT, owner_id TEXT, owner_name TEXT, due_date TEXT, status TEXT NOT NULL DEFAULT 'todo',
            priority TEXT NOT NULL DEFAULT 'medium', source TEXT NOT NULL DEFAULT 'manual', evidence TEXT,
            created_at TEXT, updated_at TEXT);
        CREATE TABLE IF NOT EXISTS proposals (id INTEGER PRIMARY KEY AUTOINCREMENT, conversation_id TEXT, turn INTEGER,
            kind TEXT, payload TEXT, status TEXT NOT NULL DEFAULT 'pending', result TEXT, created_at TEXT, decided_at TEXT);
        CREATE TABLE IF NOT EXISTS chat (id INTEGER PRIMARY KEY AUTOINCREMENT, conversation_id TEXT, role TEXT,
            content TEXT, created_at TEXT);
        CREATE TABLE IF NOT EXISTS changes (id INTEGER PRIMARY KEY AUTOINCREMENT, at TEXT, kind TEXT, target TEXT, detail TEXT);
        CREATE TABLE IF NOT EXISTS task_checkpoints (task_id INTEGER PRIMARY KEY, payload TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS saved_plans (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL,
            payload TEXT NOT NULL, data_mark INTEGER NOT NULL, created_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS experiments (id TEXT PRIMARY KEY, payload TEXT NOT NULL);
        """)
        if "data_mark" not in {r["name"] for r in c.execute("PRAGMA table_info(proposals)")}:
            c.execute("ALTER TABLE proposals ADD COLUMN data_mark INTEGER")


def get_meta(k, default=None):
    with conn() as c:
        try:
            r = c.execute("SELECT value FROM meta WHERE key=?", (k,)).fetchone()
        except sqlite3.OperationalError:
            return default
    return r["value"] if r else default


def set_meta(c, k, v):
    c.execute("INSERT OR REPLACE INTO meta VALUES (?,?)", (k, str(v)))


def bump(c, kind, target, detail):
    c.execute("INSERT INTO changes (at, kind, target, detail) VALUES (?,?,?,?)", (now(), kind, target, json.dumps(detail, default=str)))
    # read on the SAME connection: a second connection would wait out the write lock (5 s) and then silently read 0
    row = c.execute("SELECT value FROM meta WHERE key='data_version'").fetchone()
    set_meta(c, "data_version", int((row[0] if row else 0) or 0) + 1)


# ---------------------------------------------------------------- import
def read_xlsx(path):
    wb = openpyxl.load_workbook(path, data_only=True, read_only=True)
    out, report = {}, {}
    for ws in wb.worksheets:
        if ws.title not in SHEETS:
            continue
        table, key = SHEETS[ws.title]
        it = ws.iter_rows(values_only=True)
        header = [str(h).strip() if h is not None else None for h in next(it, [])]
        rows, seen, dupes = [], set(), 0
        for r in it:
            if not any(v is not None for v in r):
                continue
            d = {h: v for h, v in zip(header, r) if h}
            if key:
                if d.get(key) in seen:  # import retry: identical stable ID
                    dupes += 1
                    continue
                seen.add(d.get(key))
            rows.append(d)
        out[table] = (header, rows)
        report[table] = dict(rows=len(rows), duplicates_removed=dupes)
    missing = [f"{t}: {sorted(cols - set(out[t][0]))}" for t, cols in REQUIRED.items() if t in out and cols - set(out[t][0])]
    missing += [f"sheet for {t} not found" for t in REQUIRED if t not in out]
    if missing:
        raise ValueError("Workbook rejected, current data kept. Missing: " + "; ".join(missing))
    try:  # every cell must parse and the core analytics must run before anything is replaced
        D = {t: [{k: from_db(k, to_db(v)) for k, v in r.items()} for r in rows] for t, (_, rows) in out.items()}
        ctx = calc.Ctx(D)
        calc.funnel(ctx), calc.plan(ctx, calc.DEFAULT_ASSUMPTIONS), calc.signals(ctx, ctx, calc.DEFAULT_ASSUMPTIONS)
    except Exception as e:
        raise ValueError(f"Workbook rejected, current data kept: a value could not be read or computed ({type(e).__name__}: {e})")
    return out, report


def import_xlsx(path, note="upload"):
    data, report = read_xlsx(path)  # validates before touching the database
    with LOCK, conn() as c:
        c.execute("BEGIN")  # one transaction: the swap is all or nothing
        for table, (header, rows) in data.items():
            cols = [h for h in header if h]
            key = FACT_TABLES[table]
            c.execute(f'DROP TABLE IF EXISTS "{table}"')
            coldefs = ", ".join(f'"{h}"' + (" PRIMARY KEY" if h == key else "") for h in cols)
            c.execute(f'CREATE TABLE "{table}" ({coldefs})')
            c.executemany(f'INSERT INTO "{table}" VALUES ({",".join("?" * len(cols))})',
                          [[to_db(r.get(h)) for h in cols] for r in rows])
        set_meta(c, "data_loaded", now())
        set_meta(c, "source", note)
        bump(c, "import", os.path.basename(path), dict(note=note, report=report))
    return report


def reset_to_original():
    return import_xlsx(ORIGINAL, note="reset to the original dataset")


# ---------------------------------------------------------------- read facts
def load(tables=None):
    """All fact tables as {table: [row dicts]} with dates parsed: the input to calc."""
    D = {}
    with conn() as c:
        have = {r["name"] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        for t in (tables or FACT_TABLES):
            if t not in have:
                D[t] = []
                continue
            cur = c.execute(f'SELECT * FROM "{t}"')
            cols = [d[0] for d in cur.description]
            D[t] = [{k: from_db(k, v) for k, v in zip(cols, row)} for row in cur]
    return D


def baseline():
    """The original dataset (untouched by edits), for the Slide 3 'same campaign week' comparison."""
    global _BASE
    if _BASE is None:
        data, _ = read_xlsx(ORIGINAL)
        _BASE = {t: [{k: from_db(k, to_db(v)) for k, v in r.items()} for r in rows] for t, (_, rows) in data.items()}
    return _BASE


_BASE = None


def columns(table):
    with conn() as c:
        return [r["name"] for r in c.execute(f'PRAGMA table_info("{table}")')]


def page(table, q=None, offset=0, limit=50, filters=None):
    cols = columns(table)
    where, args = [], []
    if q:
        where.append("(" + " OR ".join(f'CAST("{h}" AS TEXT) LIKE ?' for h in cols) + ")")
        args += [f"%{q}%"] * len(cols)
    for k, v in (filters or {}).items():
        if k in cols:
            where.append(f'"{k}" = ?')
            args.append(v)
    w = (" WHERE " + " AND ".join(where)) if where else ""
    with conn() as c:
        n = c.execute(f'SELECT COUNT(*) FROM "{table}"{w}', args).fetchone()[0]
        rows = [dict(r) for r in c.execute(f'SELECT rowid AS _rowid, * FROM "{table}"{w} LIMIT ? OFFSET ?', args + [limit, offset])]
    return dict(table=table, key=FACT_TABLES.get(table), columns=cols, total=n, rows=rows)


def _clean(table, values):
    cols = set(columns(table))
    bad = [k for k in values if k not in cols]
    if bad:
        raise ValueError(f"Unknown column(s) for {table}: {bad}")
    out = {}
    for k, v in values.items():
        if v == "" or v is None:
            out[k] = None
        elif k in NUMERIC:
            try:
                out[k] = float(v)
            except (TypeError, ValueError):
                raise ValueError(f"{k} must be a number, got {v!r}")
        elif is_date_col(k):
            try:
                out[k] = to_db(dt.datetime.fromisoformat(str(v).replace("T", " ")))
            except ValueError:
                raise ValueError(f"{k} must be a date/time like 2025-03-01 or 2025-03-01 10:00, got {v!r}")
        else:
            out[k] = v
    return out


def update_row(table, rowid, values):
    vals = _clean(table, values)
    with LOCK, conn() as c:
        old = c.execute(f'SELECT * FROM "{table}" WHERE rowid=?', (rowid,)).fetchone()
        if not old:
            raise KeyError(f"{table} row {rowid} not found")
        c.execute(f'UPDATE "{table}" SET {", ".join(f"{chr(34)}{k}{chr(34)}=?" for k in vals)} WHERE rowid=?', [*vals.values(), rowid])
        bump(c, "edit", table, dict(rowid=rowid, before={k: old[k] for k in vals}, after=vals))


def insert_row(table, values):
    vals = _clean(table, values)
    key = FACT_TABLES.get(table)
    if key and not vals.get(key):
        raise ValueError(f"{key} is required")
    with LOCK, conn() as c:
        try:
            cur = c.execute(f'INSERT INTO "{table}" ({", ".join(chr(34) + k + chr(34) for k in vals)}) VALUES ({",".join("?" * len(vals))})',
                            list(vals.values()))
        except sqlite3.IntegrityError:
            raise ValueError(f"{key} {vals.get(key)!r} already exists")
        bump(c, "insert", table, dict(rowid=cur.lastrowid, values=vals))
        return cur.lastrowid


def delete_row(table, rowid):
    with LOCK, conn() as c:
        old = c.execute(f'SELECT * FROM "{table}" WHERE rowid=?', (rowid,)).fetchone()
        if not old:
            raise KeyError(f"{table} row {rowid} not found")
        c.execute(f'DELETE FROM "{table}" WHERE rowid=?', (rowid,))
        bump(c, "delete", table, dict(rowid=rowid, row=dict(old)))


def edits_since_import():
    with conn() as c:
        last = c.execute("SELECT MAX(id) FROM changes WHERE kind='import'").fetchone()[0] or 0
        return c.execute("SELECT COUNT(*) FROM changes WHERE id > ? AND kind IN ('edit','insert','delete')", (last,)).fetchone()[0]


def change_log(limit=50):
    with conn() as c:
        return [dict(r) | {"detail": json.loads(r["detail"])} for r in c.execute("SELECT * FROM changes ORDER BY id DESC LIMIT ?", (limit,))]


# ---------------------------------------------------------------- assumptions
def assumptions():
    with conn() as c:
        return {r["key"]: json.loads(r["value"]) for r in c.execute("SELECT key, value FROM assumptions")}


def assumptions_full():
    with conn() as c:
        return [dict(key=r["key"], value=json.loads(r["value"]), note=r["note"], updated_at=r["updated_at"], basis="assumption")
                for r in c.execute("SELECT * FROM assumptions ORDER BY key")]


def _num(v, what, lo=None, hi=None, none_ok=False):
    if v is None and none_ok:
        return
    if isinstance(v, bool) or not isinstance(v, (int, float)) or v != v:
        raise ValueError(f"{what} must be a number, got {v!r}")
    if (lo is not None and v < lo) or (hi is not None and v > hi):
        raise ValueError(f"{what} must be between {lo} and {hi}, got {v}")


def validate_assumption(key, v):
    """Type and range checks, so a bad value is refused instead of breaking every projection that reads it."""
    if key not in calc.DEFAULT_ASSUMPTIONS:
        raise ValueError(f"Unknown assumption {key!r}")
    camps = {c["campaign_id"] for c in load(["campaigns"])["campaigns"]}
    need = lambda cond, msg: None if cond else (_ for _ in ()).throw(ValueError(f"{key}: {msg}"))
    if key in ("allocation", "ceiling_mult"):
        need(isinstance(v, dict), "must be an object of campaign_id -> number")
        for cid, x in v.items():
            _num(x, f"{key}.{cid}", 0 if key == "allocation" else 0.01, 1e8 if key == "allocation" else 100)
    elif key in ("overflow_campaign", "referral_campaign"):
        need(isinstance(v, str) and v in camps, f"must be an existing campaign id, one of {sorted(camps)}")
    elif key == "show_cap":
        _num(v, key, 0.01, 1)
    elif key == "scenarios":
        need(isinstance(v, dict) and {"base", "downside"} <= set(v), "needs 'base' and 'downside', each {\"e\": number}")
        for name, s in v.items():
            need(isinstance(s, dict), f"{name} must be an object")
            _num(s.get("e"), f"scenarios.{name}.e", 0, 2)
    elif key == "bets":
        need(isinstance(v, list) and all(isinstance(b, dict) for b in v), "must be a list of bet objects")
        for b in v:
            _num(b.get("conf"), f"bet {b.get('id')} conf", 0, 1)
            need(isinstance(b.get("counted"), bool) and isinstance(b.get("o", {}), dict), f"bet {b.get('id')} needs counted (true/false) and o (object)")
            need(b.get("role", "rollout") in ("rollout", "pilot", "ops"), f"bet {b.get('id')} role must be rollout, pilot or ops")
            _num(b.get("pilot_cost"), f"bet {b.get('id')} pilot_cost", 0, 1e8, none_ok=True)
            _num(b.get("ops_cost"), f"bet {b.get('id')} ops_cost", 0, 1e8, none_ok=True)
            _num(b.get("holdout"), f"bet {b.get('id')} holdout", 0, 0.9, none_ok=True)
            calc.check_overrides(b.get("o") or {})
    elif key == "venue":
        need(isinstance(v, dict), "must be an object")
        _num(v.get("day_capacity"), "venue.day_capacity", 1, 1e6, none_ok=True)
        _num(v.get("lanes"), "venue.lanes", 1, 1000, none_ok=True)
        _num(v.get("admits_per_lane_hour"), "venue.admits_per_lane_hour", 1, 1e5)
    elif key == "verdict":
        need(isinstance(v, dict), "must be an object")
        _num(v.get("scale_max"), "verdict.scale_max", 0, 100)
        _num(v.get("cut_min"), "verdict.cut_min", 0, 100)
        need(v["scale_max"] <= v["cut_min"], "scale_max must not exceed cut_min")
    elif key == "signals":
        need(isinstance(v, dict), "must be an object")
        _num(v.get("min_n"), "signals.min_n", 0, 1e6)
        _num(v.get("reads_in_a_row"), "signals.reads_in_a_row", 1, 52)


def set_assumption(key, value):
    validate_assumption(key, value)
    with LOCK, conn() as c:
        old = c.execute("SELECT value FROM assumptions WHERE key=?", (key,)).fetchone()
        c.execute("UPDATE assumptions SET value=?, updated_at=? WHERE key=?", (json.dumps(value), now(), key))
        bump(c, "assumption", key, dict(before=json.loads(old["value"]) if old else None, after=value))


def reset_assumptions():
    with LOCK, conn() as c:
        for k, v in calc.DEFAULT_ASSUMPTIONS.items():
            c.execute("INSERT OR REPLACE INTO assumptions VALUES (?,?,?,?)", (k, json.dumps(v), calc.ASSUMPTION_NOTES.get(k), now()))
        bump(c, "assumption", "*", "reset to defaults")


# ---------------------------------------------------------------- tasks
STATUSES = ("proposed", "todo", "in_progress", "blocked", "done")  # proposed = suggested by the strategy, not yet accepted
PRIORITIES = ("low", "medium", "high")


def owners():
    """Owners known from the campaigns table (the team), id -> name."""
    D = load(["campaigns"])
    return {c["owner_id"]: c["owner_name"] for c in D["campaigns"] if c.get("owner_id")}


def validate_task(t, partial=False):
    out = {}
    if not partial or "title" in t:
        title = (t.get("title") or "").strip()
        if not title:
            raise ValueError("title is required")
        out["title"] = title[:200]
    for k in ("description", "evidence"):
        if k in t:
            out[k] = (t.get(k) or "")[:4000]
    if "campaign_id" in t:
        cid = t.get("campaign_id") or None
        if cid and cid not in {c["campaign_id"] for c in load(["campaigns"])["campaigns"]}:
            raise ValueError(f"unknown campaign_id {cid!r}")
        out["campaign_id"] = cid
    if "owner_id" in t:
        oid = t.get("owner_id") or None
        team = owners()
        if oid and oid not in team:
            raise ValueError(f"unknown owner_id {oid!r}; known owners: {team}")
        out["owner_id"], out["owner_name"] = oid, team.get(oid)
    if "due_date" in t:
        d = t.get("due_date") or None
        if d:
            try:
                d = dt.date.fromisoformat(str(d)[:10]).isoformat()
            except ValueError:
                raise ValueError(f"due_date must be YYYY-MM-DD, got {d!r}")
        out["due_date"] = d
    if "status" in t:
        if t["status"] not in STATUSES:
            raise ValueError(f"status must be one of {STATUSES}")
        out["status"] = t["status"]
    if "priority" in t:
        if t["priority"] not in PRIORITIES:
            raise ValueError(f"priority must be one of {PRIORITIES}")
        out["priority"] = t["priority"]
    return out


def seed_plan_tasks():
    """Idempotent: adds the strategy's proposed tasks only if this workspace has none from the plan yet."""
    import plan_tasks
    team = owners()
    with LOCK, conn() as c:
        if c.execute("SELECT COUNT(*) FROM tasks WHERE source='plan'").fetchone()[0]:
            return 0
        for t in plan_tasks.PLAN_TASKS:
            oid = t["owner_id"] if t["owner_id"] in team else None
            c.execute("INSERT INTO tasks (title, description, campaign_id, owner_id, owner_name, due_date, status, priority, source, evidence, created_at, updated_at) "
                      "VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                      (t["title"], f"When: {t['when']}. {t['description']}", t["campaign_id"], oid, team.get(oid), None,
                       "proposed", t["priority"], "plan", "From the original 2025 dataset and the plan's assumptions; re-check after data changes. " + t["evidence"], now(), now()))
    # Newly seeded strategy tasks get a checkpoint; legacy tasks retain an honest 'not reviewed' state.
    import workflows
    context = workflows.checkpoint_context()
    for t in tasks({'source': 'plan'}):
        workflows.save_checkpoint(t['id'], workflows.checkpoint(t, context))
    return len(plan_tasks.PLAN_TASKS)


def tasks(filters=None):
    q, args = "SELECT * FROM tasks", []
    f = {k: v for k, v in (filters or {}).items() if v and k in ("status", "owner_id", "campaign_id", "priority", "source")}
    if f:
        q += " WHERE " + " AND ".join(f"{k}=?" for k in f)
        args = list(f.values())
    with conn() as c:
        return [dict(r) for r in c.execute(q + " ORDER BY (status='done'), (status='proposed'), due_date IS NULL, due_date, id", args)]


def create_task(t, source="manual"):
    v = validate_task(t)
    v.setdefault("status", "todo")
    v.setdefault("priority", "medium")
    v["source"], v["created_at"], v["updated_at"] = source, now(), now()
    with LOCK:
        import workflows
        checkpoint = workflows.checkpoint(v)
        with conn() as c:
            cur = c.execute(f"INSERT INTO tasks ({', '.join(v)}) VALUES ({','.join('?' * len(v))})", list(v.values()))
            workflows.save_checkpoint(cur.lastrowid, checkpoint, c)
            bump(c, "task", str(cur.lastrowid), dict(created=v))
            return dict(c.execute("SELECT * FROM tasks WHERE id=?", (cur.lastrowid,)).fetchone())


def update_task(tid, t):
    v = validate_task(t, partial=True)
    if not v:
        raise ValueError("nothing to update")
    v["updated_at"] = now()
    with LOCK, conn() as c:
        if not c.execute("SELECT 1 FROM tasks WHERE id=?", (tid,)).fetchone():
            raise KeyError(f"task {tid} not found")
        c.execute(f"UPDATE tasks SET {', '.join(f'{k}=?' for k in v)} WHERE id=?", [*v.values(), tid])
        bump(c, "task", str(tid), dict(updated=v))
        return dict(c.execute("SELECT * FROM tasks WHERE id=?", (tid,)).fetchone())


def delete_task(tid):
    with LOCK, conn() as c:
        if not c.execute("DELETE FROM tasks WHERE id=?", (tid,)).rowcount:
            raise KeyError(f"task {tid} not found")
        c.execute('DELETE FROM task_checkpoints WHERE task_id=?', (tid,))
        bump(c, "task", str(tid), "deleted")


# ---------------------------------------------------------------- AI proposals and chat
DATA_KINDS = ("import", "edit", "insert", "delete", "assumption")  # changes that can make drafted evidence stale (not task edits)


def data_mark():
    with conn() as c:
        return c.execute(f"SELECT COALESCE(MAX(id), 0) FROM changes WHERE kind IN ({','.join('?' * len(DATA_KINDS))})", DATA_KINDS).fetchone()[0]


def data_changes_since(mark):
    with conn() as c:
        return [dict(r) for r in c.execute(f"SELECT id, at, kind, target FROM changes WHERE id > ? AND kind IN ({','.join('?' * len(DATA_KINDS))}) ORDER BY id",
                                           (mark or 0, *DATA_KINDS))]


def add_proposal(conversation_id, turn, kind, payload):
    mark = data_mark()
    with LOCK, conn() as c:
        cur = c.execute("INSERT INTO proposals (conversation_id, turn, kind, payload, created_at, data_mark) VALUES (?,?,?,?,?,?)",
                        (conversation_id, turn, kind, json.dumps(payload), now(), mark))
        return cur.lastrowid


def get_proposal(pid):
    with conn() as c:
        r = c.execute("SELECT * FROM proposals WHERE id=?", (pid,)).fetchone()
    return None if not r else dict(r) | {"payload": json.loads(r["payload"]), "result": json.loads(r["result"]) if r["result"] else None}


def decide_proposal(pid, status, result=None):
    with LOCK, conn() as c:
        n = c.execute("UPDATE proposals SET status=?, result=?, decided_at=? WHERE id=? AND status='pending'",
                      (status, json.dumps(result, default=str) if result is not None else None, now(), pid)).rowcount
        return n == 1


def proposals(conversation_id):
    with conn() as c:
        rows = c.execute("SELECT id FROM proposals WHERE conversation_id=? ORDER BY id", (conversation_id,)).fetchall()
    return [get_proposal(r["id"]) for r in rows]


def add_chat(conversation_id, role, content):
    with LOCK, conn() as c:
        c.execute("INSERT INTO chat (conversation_id, role, content, created_at) VALUES (?,?,?,?)",
                  (conversation_id, role, json.dumps(content), now()))


def chat_history(conversation_id):
    with conn() as c:
        return [json.loads(r["content"]) for r in c.execute("SELECT content FROM chat WHERE conversation_id=? ORDER BY id", (conversation_id,))]


def data_changes_since_previous_turn(conversation_id):
    """Data/assumption changes made after the user's previous message in this chat (the current message is the latest)."""
    with conn() as c:
        prev = c.execute("SELECT created_at FROM chat WHERE conversation_id=? AND role='user' ORDER BY id DESC LIMIT 1 OFFSET 1",
                         (conversation_id,)).fetchone()
        if not prev:
            return []
        return [dict(r) for r in c.execute(f"SELECT at, kind, target FROM changes WHERE at >= ? AND kind IN ({','.join('?' * len(DATA_KINDS))}) ORDER BY id",
                                           (prev[0], *DATA_KINDS))]


def user_turns(conversation_id):
    with conn() as c:
        return c.execute("SELECT COUNT(*) FROM chat WHERE conversation_id=? AND role='user'", (conversation_id,)).fetchone()[0]
