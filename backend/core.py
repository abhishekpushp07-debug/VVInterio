import os
import re
import unicodedata
import uuid
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import bcrypt
import jwt
from fastapi import Depends, Request
from motor.motor_asyncio import AsyncIOMotorClient

client = AsyncIOMotorClient(os.environ["MONGO_URL"])
import twg  # noqa: E402
db = twg.GuardedDB(client[os.environ["DB_NAME"]])

JWT_SECRET = os.environ["JWT_SECRET"]
COOKIE = "vv_session"
SESSION_HOURS = 12
IST = ZoneInfo("Asia/Kolkata")
NS = uuid.UUID("5b1f0c7e-3a51-4f0e-9b7a-2f9e1d6c4a10")
ROLES = ["Owner", "Consultant", "Designer", "Publisher", "Estimator", "Finance maker", "Finance checker", "Front desk"]


class AppError(Exception):
    def __init__(self, status: int, message: str, code: str = None, fields: list = None):
        self.status, self.message, self.code, self.fields = status, message, code or _code(status), fields


def _code(status):
    return {400: "bad_request", 401: "unauthenticated", 403: "forbidden", 404: "not_found",
            409: "conflict", 422: "invalid", 500: "server_error"}.get(status, "error")


IN_REPO_SOURCE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "source_data")
# Q2: /opt is wiped on every container restart, so the Owner's source files live in a git-ignored folder under /app; /opt (VV_SOURCE_DIR) is the fallback
LOCAL_SOURCE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".vv_local", "vv_source")
SOURCE_DIRS = tuple(dict.fromkeys(d for d in (LOCAL_SOURCE, os.environ.get("VV_SOURCE_DIR"), IN_REPO_SOURCE) if d))
SOURCE_DIR = next((d for d in SOURCE_DIRS if os.path.isdir(d)), IN_REPO_SOURCE)


def source_path(name):
    """First existing copy of a source file: /app/.vv_local/vv_source, then VV_SOURCE_DIR (/opt/vv_source), then backend/source_data. None when absent (callers skip)."""
    for d in SOURCE_DIRS:
        p = os.path.join(d, name)
        if os.path.exists(p):
            return p
    return None


def public_origin(request=None):
    """Public site origin for share links / QR: the request's own host first (so production never reuses the preview URL), else PUBLIC_BASE_URL."""
    if request is not None:
        h = request.headers
        host = (h.get("x-forwarded-host") or h.get("host") or "").split(",")[0].strip()
        if host and not host.split(":")[0] in ("localhost", "127.0.0.1", "0.0.0.0"):
            return f"{(h.get('x-forwarded-proto') or 'https').split(',')[0].strip()}://{host}"
    return (os.environ.get("PUBLIC_BASE_URL") or "").rstrip("/")


def now_iso():
    return datetime.now(timezone.utc).isoformat()


def ist_label(iso: str):
    if not iso:
        return None
    return datetime.fromisoformat(iso).astimezone(IST).strftime("%d %b %Y, %H:%M IST")


def stable_id(*parts) -> str:
    return str(uuid.uuid5(NS, "|".join(str(p) for p in parts)))


def fold(text: str) -> str:
    t = unicodedata.normalize("NFKD", text or "")
    t = "".join(c for c in t if not unicodedata.combining(c)).lower()
    return re.sub(r"\s+", " ", t).strip()


def hash_pw(pw: str) -> str:
    return bcrypt.hashpw(pw.encode(), bcrypt.gensalt()).decode()


def verify_pw(pw: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(pw.encode(), hashed.encode())
    except ValueError:
        return False


def public_user(u: dict) -> dict:
    out = {k: u.get(k) for k in ("id", "name", "first_name", "email", "role", "branch", "active", "created_at")}
    out["sales_manager"] = bool(u.get("sales_manager"))  # PRES4: a Consultant who leads sales (sees Show prices when the Owner allows it)
    out["role_label"] = "Sales Manager" if out["sales_manager"] else u.get("role")
    return out


async def create_session(user: dict) -> str:
    jti = uuid.uuid4().hex
    exp = datetime.now(timezone.utc) + timedelta(hours=SESSION_HOURS)
    await db.sessions.insert_one({"jti": jti, "user_id": user["id"], "revoked": False,
                                  "created_at": now_iso(), "expires_at": exp.isoformat()})
    return jwt.encode({"sub": user["id"], "jti": jti, "exp": exp}, JWT_SECRET, algorithm="HS256")


def _token(request: Request):
    tok = request.cookies.get(COOKIE)
    if tok:
        return tok
    auth = request.headers.get("authorization") or ""
    return auth[7:] if auth.lower().startswith("bearer ") else None


async def current_user(request: Request) -> dict:
    tok = _token(request)
    if not tok:
        raise AppError(401, "Sign in to continue")
    try:
        claims = jwt.decode(tok, JWT_SECRET, algorithms=["HS256"])
    except jwt.PyJWTError:
        raise AppError(401, "Your session has ended. Sign in again")
    sess = await db.sessions.find_one({"jti": claims.get("jti"), "revoked": False}, {"_id": 0})
    if not sess:
        raise AppError(401, "Your session has ended. Sign in again")
    user = await db.users.find_one({"id": claims.get("sub"), "active": True}, {"_id": 0})
    if not user:
        raise AppError(401, "Your access has been revoked")
    request.state.session_jti = claims["jti"]
    await _slide(request, claims, sess)
    import errlog  # CONF3: the role of the signed-in user goes with any error this request logs
    errlog.note_role(user)
    return user


ABS_DAYS = 7  # LIVE2: a session renews while used (idle limit SESSION_HOURS) but never beyond 7 days from sign-in


async def _slide(request: Request, claims, sess):
    """Renew a used session once less than half its time is left: same jti, new exp = now + SESSION_HOURS, capped at sign-in + 7 days."""
    now = datetime.now(timezone.utc)
    exp = datetime.fromtimestamp(claims["exp"], timezone.utc)
    if exp - now > timedelta(hours=SESSION_HOURS / 2):
        return
    cap = datetime.fromisoformat(sess["created_at"]) + timedelta(days=ABS_DAYS)
    new = min(now + timedelta(hours=SESSION_HOURS), cap)
    if new <= exp + timedelta(minutes=1):
        return
    await db.sessions.update_one({"jti": claims["jti"]}, {"$set": {"expires_at": new.isoformat(), "renewed_at": now.isoformat()}})
    request.state.renew = (jwt.encode({"sub": claims["sub"], "jti": claims["jti"], "exp": new}, JWT_SECRET, algorithm="HS256"), int((new - now).total_seconds()))


def owner_only(message: str):
    async def dep(user=Depends(current_user)):
        if user["role"] != "Owner":
            raise AppError(403, message)
        return user
    return dep


MB_VISIBLE = {"$or": [{"mb23": {"$ne": True}}, {"mb23_status": "approved"}]}  # MB23R: library boards reach meetings / Inspiration / galleries only once approved
