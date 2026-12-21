import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel, Field

from core import (COOKIE, ROLES, SESSION_HOURS, AppError, create_session, current_user, db, hash_pw, ist_label,
                  now_iso, owner_only, public_user, verify_pw)
from seed import STUDIO_ID

auth = APIRouter(prefix="/api/auth", tags=["auth"])
private = APIRouter(prefix="/api", tags=["studio"], dependencies=[Depends(current_user)])
people_owner = owner_only("Only the owner can manage people")
studio_owner = owner_only("Only the owner can edit the studio profile")


class LoginIn(BaseModel):
    email: str = Field(max_length=200)
    password: str = Field(max_length=200)


async def studio_doc():
    s = await db.studio.find_one({"id": STUDIO_ID}, {"_id": 0})
    s["updated_label"] = ist_label(s.get("updated_at"))
    return s


@auth.post("/login", summary="Sign in with email + password; sets the httpOnly session cookie")
async def login(body: LoginIn, response: Response):
    email = body.email.strip().lower()
    since = (datetime.now(timezone.utc) - timedelta(minutes=15)).isoformat()
    if await db.login_failures.count_documents({"email": email, "at": {"$gte": since}}) >= 5:
        raise AppError(429, "Too many attempts — try again in 15 minutes", code="throttled")
    user = await db.users.find_one({"email": email}, {"_id": 0})
    if not user or not user.get("active") or not verify_pw(body.password, user["password_hash"]):
        await db.login_failures.insert_one({"email": email, "at": now_iso()})
        raise AppError(401, "Email or password is incorrect", code="invalid_credentials")
    await db.login_failures.delete_many({"email": email})
    token = await create_session(user)
    response.set_cookie(COOKIE, token, httponly=True, secure=True, samesite="lax", max_age=SESSION_HOURS * 3600, path="/")
    s = await studio_doc()
    return {"user": public_user(user), "studio": {"name": s["name"]}, "token": token}


@auth.post("/logout", summary="End session")
async def logout(request: Request, response: Response, user=Depends(current_user)):
    await db.sessions.update_one({"jti": request.state.session_jti}, {"$set": {"revoked": True, "ended_at": now_iso()}})
    response.delete_cookie(COOKIE, path="/")
    return {"ok": True}


@auth.get("/me", summary="Current staff member")
async def me(user=Depends(current_user)):
    s = await studio_doc()
    return {"user": public_user(user), "studio": {"name": s["name"], "timezone": s["timezone"]}}


@auth.get("/session", summary="REL3: the signed-in staff member, or {user: null} with 200 when signed out (no 401 console noise on public pages)")
async def session(request: Request):
    try:
        user = await current_user(request)
    except AppError as e:
        if e.status == 401:
            return {"user": None, "studio": None}
        raise
    return await me(user)


class PasswordIn(BaseModel):
    current_password: str = Field(max_length=200)
    new_password: str = Field(max_length=200)
    confirm_password: str = Field(max_length=200)


@auth.post("/password", summary="Change my password; ends my other sessions")
async def change_password(body: PasswordIn, request: Request, user=Depends(current_user)):
    if not verify_pw(body.current_password, user["password_hash"]):
        raise AppError(400, "Current password is incorrect", code="wrong_password")
    if len(body.new_password) < 10:
        raise AppError(400, "Use at least 10 characters", code="weak_password")
    if body.new_password != body.confirm_password:
        raise AppError(400, "Passwords do not match", code="mismatch")
    await db.users.update_one({"id": user["id"]}, {"$set": {"password_hash": hash_pw(body.new_password), "pw_changed_at": now_iso()}})
    r = await db.sessions.update_many({"user_id": user["id"], "revoked": False, "jti": {"$ne": request.state.session_jti}},
                                      {"$set": {"revoked": True, "ended_at": now_iso(), "ended_by": "password_change"}})
    return {"ok": True, "message": "Password changed", "other_sessions_ended": r.modified_count}


class PersonIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    email: str = Field(min_length=3, max_length=200)
    role: str
    branch: str = Field(min_length=1, max_length=120)
    password: Optional[str] = Field(default=None, max_length=200)


@private.get("/people", summary="List staff (owner only)")
async def list_people(user=Depends(people_owner)):
    rows = [public_user(u) async for u in db.users.find({}, {"_id": 0}).sort("created_at", 1)]
    for r in rows:
        r["created_label"] = ist_label(r["created_at"])
    return {"people": rows, "roles": ROLES[:2] + ["Sales Manager"] + ROLES[2:]}


@private.post("/people", summary="Add an employee (owner only)")
async def add_person(body: PersonIn, user=Depends(people_owner)):
    email = body.email.strip().lower()
    if "@" not in email or "." not in email.split("@")[-1]:
        raise AppError(400, "Enter a valid email address")
    sm = body.role == "Sales Manager"  # PRES4: stored as a Consultant with the sales_manager flag
    if body.role not in ROLES and not sm:
        raise AppError(400, "Choose one of the studio roles")
    studio = await studio_doc()
    if body.branch not in studio["branches"]:
        raise AppError(400, "Choose one of the studio branches")
    if await db.users.find_one({"email": email}):
        raise AppError(409, "This email is already in the studio", code="duplicate_email")
    temp = body.password or ("VV-" + uuid.uuid4().hex[:8])
    name = body.name.strip()
    doc = {"id": str(uuid.uuid4()), "name": name, "first_name": name.split()[0], "email": email, "role": "Consultant" if sm else body.role, "sales_manager": sm,
           "branch": body.branch, "active": True, "password_hash": hash_pw(temp), "created_at": now_iso(), "created_by": user["id"]}
    await db.users.insert_one(dict(doc))
    await db.outbox.insert_one({"id": uuid.uuid4().hex, "channel": "email", "to": email, "subject": "Your VV Interio studio access",
                                "body": f"Hello {doc['first_name']}, the owner added you as {body.role} at {body.branch}. "
                                        f"Your temporary password is {temp}.", "status": "Not sent — outbound disabled",
                                "created_at": now_iso()})
    return {"person": public_user(doc), "temporary_password": temp}


class SalesManagerIn(BaseModel):
    on: bool


@private.post("/people/{person_id}/sales-manager", summary="Owner: make a Consultant a Sales Manager (or back)")
async def set_sales_manager(person_id: str, body: SalesManagerIn, user=Depends(people_owner)):
    p = await db.users.find_one({"id": person_id, "active": True}, {"_id": 0})
    if not p:
        raise AppError(404, "Staff member not found")
    if p["role"] != "Consultant":
        raise AppError(400, "Only a Consultant can be a Sales Manager")
    await db.users.update_one({"id": person_id}, {"$set": {"sales_manager": body.on}})
    return {"person": public_user({**p, "sales_manager": body.on})}


@private.post("/people/{person_id}/revoke", summary="Revoke an employee (owner only)")
async def revoke(person_id: str, user=Depends(people_owner)):
    if person_id == user["id"]:
        raise AppError(400, "You cannot revoke your own access")
    r = await db.users.update_one({"id": person_id}, {"$set": {"active": False, "revoked_at": now_iso()}})
    if not r.matched_count:
        raise AppError(404, "Staff member not found")
    await db.sessions.update_many({"user_id": person_id}, {"$set": {"revoked": True}})
    await db.users.update_one({"id": person_id}, {"$set": {"revoked_by": user["name"]}})
    return {"ok": True}


@private.post("/people/{person_id}/restore", summary="MAS1 Owner: give a revoked person access again (Recently deleted → Restore); they sign in with their old password")
async def restore_person(person_id: str, user=Depends(people_owner)):
    r = await db.users.update_one({"id": person_id, "active": False}, {"$set": {"active": True}, "$unset": {"revoked_at": "", "revoked_by": ""}})
    if not r.matched_count:
        raise AppError(404, "Revoked staff member not found")
    return {"ok": True, "message": "Access restored"}


@private.post("/people/{person_id}/reset-password", summary="Owner: set a new temporary password (shown once); ends their sessions")
async def reset_password(person_id: str, user=Depends(owner_only("Only the Owner can reset passwords"))):
    if person_id == user["id"]:
        raise AppError(400, "Use Change password for your own account")
    p = await db.users.find_one({"id": person_id, "active": True}, {"_id": 0})
    if not p:
        raise AppError(404, "Staff member not found")
    temp = "VV-" + uuid.uuid4().hex[:10]
    await db.users.update_one({"id": person_id}, {"$set": {"password_hash": hash_pw(temp), "pw_changed_at": now_iso(), "pw_reset_by": user["id"]}})
    await db.sessions.update_many({"user_id": person_id, "revoked": False}, {"$set": {"revoked": True, "ended_at": now_iso(), "ended_by": "password_reset"}})
    return {"person": public_user(p), "temporary_password": temp}


class StudioIn(BaseModel):
    name: str = Field(default="", max_length=160)
    branches: list[str] = Field(default_factory=list)
    business_hours: dict
    issuer: dict


@private.get("/studio", summary="Studio profile")
async def get_studio():
    return await studio_doc()


@private.put("/studio", summary="Update studio profile (owner only)")
async def put_studio(body: StudioIn, user=Depends(studio_owner)):
    if not body.name.strip():
        raise AppError(400, "Studio name is required", fields=["name"])
    branches = [b.strip() for b in body.branches if b.strip()]
    if not branches:
        raise AppError(400, "Add at least one branch", fields=["branches"])
    hours = {k: str(body.business_hours.get(k, "")).strip() for k in ("open", "close", "days")}
    for k in ("open", "close"):
        if len(hours[k]) != 5 or hours[k][2] != ":":
            raise AppError(400, "Business hours must be HH:MM", fields=["business_hours"])
    if hours["close"] <= hours["open"]:
        raise AppError(400, "Closing time must be after opening time", fields=["business_hours"])
    issuer = {k: str(body.issuer.get(k, "")).strip()[:300] for k in ("legal_name", "gstin", "address", "email", "phone")}
    await db.studio.update_one({"id": STUDIO_ID}, {"$set": {"name": body.name.strip(), "branches": list(dict.fromkeys(branches)),
                                                            "business_hours": hours, "issuer": issuer,
                                                            "updated_at": now_iso(), "updated_by": user["name"]}})
    return await studio_doc()


@private.get("/outbox", summary="In-app test outbox (outbound email/SMS disabled)")
async def outbox(user=Depends(owner_only("Only the owner can open the outbox"))):
    rows = [r async for r in db.outbox.find({}, {"_id": 0}).sort("created_at", -1).limit(200)]
    for r in rows:
        r["created_label"] = ist_label(r["created_at"])
    return {"messages": rows, "outbound_enabled": False}
