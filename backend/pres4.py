"""PRES4 — prices out of the meeting (REQ-847..849), private Pricing module (REQ-854..857). No new AI call: the explanation stays the existing user-triggered /price/narrative."""
from typing import Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from core import AppError, current_user, db, now_iso, owner_only

router = APIRouter(prefix="/api", tags=["PRES4 pricing"])
SALES = ("Owner", "Consultant")  # a Sales Manager is a Consultant with the sales_manager flag
NO_ACCESS = "Only sales staff can see prices"


async def meeting_prices_on():
    return bool((await db.studio.find_one({"id": "studio"}, {"_id": 0, "prices_in_meetings": 1}) or {}).get("prices_in_meetings"))


def price_person(user):
    return bool(user) and (user.get("role") == "Owner" or bool(user.get("sales_manager")))


async def can_show(user):
    """The old 'Show prices' control: only while the Owner allows prices in meetings, and only for the Owner / a Sales Manager."""
    return price_person(user) and await meeting_prices_on()


async def sales(user=Depends(current_user)):
    if user["role"] not in SALES:
        raise AppError(403, NO_ACCESS)
    return user


class MeetingPrices(BaseModel):
    allowed: bool


@router.get("/settings/meeting-prices", summary="PRES4: is 'Allow prices in meetings' on, and may this user see the Show prices control")
async def get_meeting_prices(user=Depends(current_user)):
    return {"allowed": await meeting_prices_on(), "can_show": await can_show(user)}


@router.patch("/settings/meeting-prices", summary="PRES4 Owner: 'Allow prices in meetings' (default OFF). Switching it either way turns Show prices off in every open meeting")
async def set_meeting_prices(b: MeetingPrices, user=Depends(owner_only("Only the owner can allow prices in meetings"))):
    await db.studio.update_one({"id": "studio"}, {"$set": {"prices_in_meetings": b.allowed, "prices_in_meetings_by": user["name"], "prices_in_meetings_at": now_iso()}})
    await db.present_sessions.update_many({"ended_at": None, "show_prices": True}, {"$set": {"show_prices": False}})
    return {"allowed": b.allowed, "can_show": await can_show(user), "message": "Prices allowed in meetings for the Owner and Sales Managers" if b.allowed else "Prices are out of meetings"}


async def effective_show(s):
    return bool(s.get("show_prices")) and await meeting_prices_on()


async def session_out(s, user):
    """Present session for the tablet: no price flag unless the setting is on and this user may see prices."""
    show = bool(s.get("show_prices"))
    s = {k: v for k, v in s.items() if k != "show_prices"}
    if await can_show(user):
        s["prices_control"] = True
        s["show_prices"] = show
    return s


def money_range(m):
    from selprice import rupees
    return f"{rupees(m['low'])} – {rupees(m['high'])}"


def price_message(fam, flat, style, e, rooms_custom, user, studio):
    from collections import Counter
    from selprice import rupees
    cats = Counter()
    for x in e["lines"]:
        cats[x["category"] or x["slot"]] += x["amount"]["high"]
    top = [k for k, _ in cats.most_common(5)]
    m = next((x.get("name") for x in fam.get("members") or [] if x.get("name")), "")
    first = m.split()[0] if m else (fam.get("name") or "").strip()
    custom = sum(len(v) for v in rooms_custom.values())
    parts = [f"Namaste{(' ' + first) if first else ''}! Indicative price for your {flat} in our {style} design: {rupees(e['total']['low'])} – {rupees(e['total']['high'])} (GST extra, before site measurement).",
             f"Includes {', '.join(top)} and more — {len(e['lines'])} items across {len(e['by_room'])} rooms."]
    if custom:
        parts.append(f"{custom} custom item{'s' if custom > 1 else ''}: rate to be added.")
    parts.append(f"Happy to walk you through it. — {user['name']}, {studio}")
    return " ".join(parts)


@router.get("/families/{fid}/pricing", summary="PRES4 staff-only Pricing (Owner, Sales Manager, Consultant): price of the current selection incl. on/off, added and custom items, range, copy-ready message")
async def pricing(fid: str, unit_id: Optional[str] = None, user=Depends(sales)):
    from families import display_name
    from selection import context, customise_view
    from selprice import engine
    c = await context(fid, unit_id)
    if not c["sel"].get("chosen"):
        return {"chosen": None, "message": "No design chosen yet — choose one in a meeting first", "family": display_name(c["f"]["family"]["name"]), "family_id": fid}
    e = await engine(c)
    cz = await customise_view(c, public=True)
    by = {}
    for x in e["lines"]:
        by.setdefault(x["room_id"], []).append({"title": x["item"], "category": x["category"] or x["slot"], "kind": x["kind"], "amount": x["amount"], "state": "in"})
    rooms, custom = [], {}
    for r in cz["rooms"]:
        off = [{"title": (l.get("item") or {}).get("title") or l["slot"], "category": l["slot"], "kind": "slot", "amount": None, "state": "off"} for l in r["lines"] if l["off"]]
        off += [{"title": (x.get("item") or {}).get("title"), "category": "Added" if x.get("source") == "add" else "Extra", "kind": "extra", "amount": None, "state": "off"} for x in r["extras"] if x["off"]]
        off += [{"title": x["item"]["title"], "category": x["group"], "kind": "touch", "amount": None, "state": "off"} for x in r.get("touches", []) if x["off"]]
        cus = [{"title": x["name"], "category": "Custom item", "remarks": x.get("remarks"), "kind": "custom", "amount": None, "state": "off" if x["off"] else "custom"} for x in r.get("custom", [])]
        custom[r["room_id"]] = [x for x in cus if x["state"] == "custom"]
        rooms.append({"room_id": r["room_id"], "room": r["name"], "total": e["by_room"].get(r["name"]), "items": by.get(r["room_id"], []) + cus + off})
    custom = {k: v for k, v in custom.items() if v}
    fl = c["u"].get("label")
    st = await db.indesign_styles.find_one({"id": c["sel"]["chosen"]["style_id"]}, {"_id": 0, "name": 1})
    studio = (await db.brand.find_one({"id": "brand"}) or {}).get("studio_name") or "VV Interio"
    return {"chosen": True, "family": display_name(c["f"]["family"]["name"]), "family_id": fid, "unit_id": c["u"]["id"], "flat": fl, "style": (st or {}).get("name"),
            "total": e["total"], "change": e["change"], "label": e["label"], "rate_book_version": e["rate_book_version"], "bands_version": e["bands_version"],
            "rooms": rooms, "custom_count": sum(len(v) for v in custom.values()), "lines": len(e["lines"]),
            "message": price_message(c["f"]["family"],  " · ".join(x for x in ((c['site'] or {}).get('name'), fl) if x), (st or {}).get("name"), e, custom, user, studio)}
