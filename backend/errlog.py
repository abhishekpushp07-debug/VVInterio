"""CONF3 REQ-2963/2964 — Owner-only Error log: every server error that shows a Ref is kept 30 days (Ref, time, endpoint, role, error type,
short trace; ids only — e-mails / phone numbers in a trace are masked). Fed by a logging handler, so every module's existing
`log.error(... ref=XXXX ...)` / unhandled-error line lands here without touching those modules."""
import contextvars
import logging
import os
import re
import traceback
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, Query
from core import db, owner_only

router = APIRouter(prefix="/api/errlog", tags=["CONF3 Error log"])
OWNER = owner_only("The Error log is for the Owner only")
CTX = contextvars.ContextVar("errlog_ctx", default=None)  # {"request": Request, "role": str} — set per request by the middleware / current_user
KEEP_DAYS = 30
REF = re.compile(r"\b[Rr]ef(?:=|:\s?|\s)([A-Z0-9][A-Za-z0-9-]{5,23})\b")  # "ref=X", "Ref X", "Ref: X"
MASK = [(re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"), "<email>"), (re.compile(r"(?<![\w.])(?:\+?91[\s-]?)?[6-9]\d{4}[\s-]?\d{5}(?![\w.])"), "<phone>")]
_sync = None


def mask(t):
    for rx, rep in MASK:
        t = rx.sub(rep, t)
    return t


def _col():
    global _sync
    if _sync is None:
        from pymongo import MongoClient
        _sync = MongoClient(os.environ["MONGO_URL"], serverSelectionTimeoutMS=2000, connectTimeoutMS=2000)[os.environ["DB_NAME"]].error_log
        try:
            _sync.create_index("at_dt", expireAfterSeconds=KEEP_DAYS * 86400)
            _sync.create_index("refs")
        except Exception:  # noqa: BLE001
            pass
    return _sync


class Handler(logging.Handler):
    def emit(self, rec):
        if rec.levelno < logging.ERROR or rec.name.startswith("pymongo"):
            return
        try:
            msg = rec.getMessage()
            ctx = CTX.get() or {}
            req = ctx.get("request")
            refs = REF.findall(msg)
            req_ref = req is not None and getattr(req.state, "ref", None)
            if not refs and not (req_ref and rec.exc_info):
                return
            route = req is not None and req.scope.get("route")
            etype = rec.exc_info[0].__name__ if rec.exc_info and rec.exc_info[0] else "Logged error"
            trace = "".join(traceback.format_exception(*rec.exc_info)) if rec.exc_info else ""
            lines = [x for x in trace.splitlines() if x.strip()]
            now = datetime.now(timezone.utc)
            _col().insert_one({"id": uuid.uuid4().hex[:12], "refs": sorted(set(refs + ([req_ref] if req_ref else []))), "ref": (refs or [req_ref])[0],
                               "at": now.isoformat(), "at_dt": now, "what": mask(msg)[:300], "type": etype,
                               "method": req.method if req is not None else None, "path": req.url.path if req is not None else None,
                               "endpoint": getattr(route, "path", None) if route else None, "role": ctx.get("role"),
                               "ids": {k: str(v)[:40] for k, v in (req.path_params if req is not None else {}).items()},
                               "trace": mask("\n".join(lines[-16:]))[-3000:], "logger": rec.name})
        except Exception:  # noqa: BLE001 — the error log must never break the request or the logger
            pass


def install(app):
    h = Handler(level=logging.ERROR)
    logging.getLogger().addHandler(h)
    vv = logging.getLogger("vv")
    if not vv.propagate:
        vv.addHandler(h)

    @app.middleware("http")
    async def errlog_ctx(request, call_next):
        CTX.set({"request": request, "role": None})
        return await call_next(request)


def note_role(user):
    c = CTX.get()
    if c is not None and user:
        c["role"] = user.get("role")


@router.get("", summary="CONF3: the Error log (Owner only) — newest first, last 30 days; q = a Ref (full or part), an endpoint or an error type")
async def list_errors(q: str = Query("", max_length=60), limit: int = Query(50, ge=1, le=200), user=Depends(OWNER)):
    since = datetime.now(timezone.utc) - timedelta(days=KEEP_DAYS)
    f = {"at_dt": {"$gte": since}}
    t = q.strip().upper().removeprefix("REF").strip(" :#")
    if t:
        rx = {"$regex": re.escape(t), "$options": "i"}
        f["$or"] = [{"refs": rx}, {"endpoint": {"$regex": re.escape(q.strip()), "$options": "i"}}, {"type": {"$regex": re.escape(q.strip()), "$options": "i"}}]
    rows = [r async for r in db.error_log.find(f, {"_id": 0, "at_dt": 0}).sort("at", -1).limit(limit)]
    return {"errors": rows, "total": await db.error_log.count_documents(f), "keep_days": KEEP_DAYS}
