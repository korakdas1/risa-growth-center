"""SQLite persistence. Three kinds of table, never mixed:
  facts        imported records (deduplicated on stable IDs at import), editable row by row with an audit log
  assumptions  planning inputs (JSON), each with a note; always labelled 'assumption'
  workflow     tasks, pending AI proposals, chat history, change log
"""
import datetime as dt
import json
import os
import shutil
import sqlite3
import threading

import openpyxl

import calc

HERE = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get("GC_DB_PATH", os.path.join(HERE, "data", "growth.db"))
ORIGINAL = os.environ.get("GC_ORIGINAL_XLSX", os.path.join(HERE, "data", "original.xlsx"))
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
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    c = sqlite3.connect(DB_PATH, check_same_thread=False)
    c.row_factory = sqlite3.Row
    return c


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
        """)
    if not get_meta("data_loaded"):
        if not os.path.exists(ORIGINAL) and os.path.exists(SEED):
            os.makedirs(os.path.dirname(ORIGINAL), exist_ok=True)
            shutil.copy(SEED, ORIGINAL)
        if os.path.exists(ORIGINAL):
            import_xlsx(ORIGINAL, note="initial load of the original dataset")
    with LOCK, conn() as c:
        for k, v in calc.DEFAULT_ASSUMPTIONS.items():
            c.execute("INSERT OR IGNORE INTO assumptions VALUES (?,?,?,?)", (k, json.dumps(v), calc.ASSUMPTION_NOTES.get(k), now()))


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
    set_meta(c, "data_version", int(get_meta("data_version", 0) or 0) + 1)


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


def set_assumption(key, value):
    if key not in calc.DEFAULT_ASSUMPTIONS:
        raise ValueError(f"Unknown assumption {key!r}")
    d = calc.DEFAULT_ASSUMPTIONS[key]
    if type(d) is dict and not isinstance(value, dict) or type(d) is list and not isinstance(value, list):
        raise ValueError(f"{key} must be a {type(d).__name__}")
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
STATUSES = ("todo", "in_progress", "blocked", "done")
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


def tasks(filters=None):
    q, args = "SELECT * FROM tasks", []
    f = {k: v for k, v in (filters or {}).items() if v and k in ("status", "owner_id", "campaign_id", "priority", "source")}
    if f:
        q += " WHERE " + " AND ".join(f"{k}=?" for k in f)
        args = list(f.values())
    with conn() as c:
        return [dict(r) for r in c.execute(q + " ORDER BY (status='done'), due_date IS NULL, due_date, id", args)]


def create_task(t, source="manual"):
    v = validate_task(t)
    v.setdefault("status", "todo")
    v.setdefault("priority", "medium")
    v["source"], v["created_at"], v["updated_at"] = source, now(), now()
    with LOCK, conn() as c:
        cur = c.execute(f"INSERT INTO tasks ({', '.join(v)}) VALUES ({','.join('?' * len(v))})", list(v.values()))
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
        bump(c, "task", str(tid), "deleted")


# ---------------------------------------------------------------- AI proposals and chat
def add_proposal(conversation_id, turn, kind, payload):
    with LOCK, conn() as c:
        cur = c.execute("INSERT INTO proposals (conversation_id, turn, kind, payload, created_at) VALUES (?,?,?,?,?)",
                        (conversation_id, turn, kind, json.dumps(payload), now()))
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


def user_turns(conversation_id):
    with conn() as c:
        return c.execute("SELECT COUNT(*) FROM chat WHERE conversation_id=? AND role='user'", (conversation_id,)).fetchone()[0]
