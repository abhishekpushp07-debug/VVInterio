"""Cycle 10.3 · Why VV (F-63): Owner-editable blocks seeded with neutral 'Edit me' placeholders; public page shows only edited blocks."""
from typing import Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from core import AppError, current_user, db, now_iso
from routes_studio import roles_only

router = APIRouter(prefix="/api", tags=["why vv"])
OWNER = roles_only(["Owner"], "Only the owner can edit Why VV")
EDIT = "Edit me"
KEYS = [("materials", "Materials we use"), ("hardware", "Hardware brands"), ("warranty", "Warranty"), ("process", "How we work"),
        ("factory", "Factory-made vs local carpentry"), ("sample_kit", "Sample kit")]
SEED = {"id": "default", "blocks": [{"key": k, "title": t, "body": f"{EDIT} — describe {t.lower()} in your own words.", "items": [], "edited": False} for k, t in KEYS],
        "comparison": [{"aspect": f"{EDIT} — aspect", "factory": f"{EDIT}", "local": f"{EDIT}"}], "comparison_edited": False}


async def doc():
    d = await db.why_vv.find_one({"id": "default"}, {"_id": 0})
    if not d:
        await db.why_vv.insert_one(dict(SEED))
        d = dict(SEED)
    return d


def is_real(text):
    return bool(text and text.strip()) and EDIT.lower() not in text.lower()


@router.get("/why-vv", summary="Why VV blocks (all, incl. 'Edit me' placeholders) for staff / Present")
async def get_why(user=Depends(current_user)):
    return await doc()


class Block(BaseModel):
    key: str
    title: str = Field(min_length=1, max_length=80)
    body: str = Field(default="", max_length=2000)
    items: list[str] = Field(default_factory=list, max_length=20)


class Row(BaseModel):
    aspect: str = Field(max_length=80)
    factory: str = Field(max_length=200)
    local: str = Field(max_length=200)


class WhyIn(BaseModel):
    blocks: list[Block]
    comparison: list[Row] = Field(default_factory=list, max_length=12)


@router.put("/why-vv", summary="Owner: edit Why VV blocks + factory vs local table (blocks still saying 'Edit me' stay off the public page)")
async def put_why(b: WhyIn, user=Depends(OWNER)):
    if [x.key for x in b.blocks] != [k for k, _ in KEYS]:
        raise AppError(400, "Keep the six Why VV blocks in order", fields=["blocks"])
    blocks = [{**x.model_dump(), "items": [i.strip() for i in x.items if i.strip()], "edited": is_real(x.body)} for x in b.blocks]
    rows = [r.model_dump() for r in b.comparison]
    await db.why_vv.update_one({"id": "default"}, {"$set": {"blocks": blocks, "comparison": rows, "comparison_edited": bool(rows) and all(is_real(v) for r in rows for v in r.values()),
                                                          "updated_at": now_iso(), "updated_by": user["name"]}}, upsert=True)
    return await doc()


@router.get("/public/why-vv", summary="Public: only Why VV blocks the Owner has written (no placeholders)")
async def public_why(lang: Optional[str] = None):
    d = await doc()
    return {"blocks": [{k: x[k] for k in ("key", "title", "body", "items")} for x in d["blocks"] if x.get("edited") and is_real(x["body"])],
            "comparison": d["comparison"] if d.get("comparison_edited") else []}
