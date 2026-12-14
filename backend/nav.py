"""Cycle 10.5 · Navigation (F-76): Ctrl/⌘-K quick finder (role-aware, masked phones) and breadcrumb names for staff detail pages."""
import re
import time

from fastapi import APIRouter, Depends

from core import AppError, current_user, db
from leads import mask

router = APIRouter(prefix="/api/nav", tags=["navigation"])
FAMILY_ROLES = ("Owner", "Consultant", "Front desk", "Designer")
LEAD_ROLES = ("Owner", "Consultant", "Front desk")
LIVE = {"archived": {"$ne": True}}


async def flats(q, sites):
    import masters
    try:
        r = await masters.search(q)
    except AppError:
        return []
    demo = {s["id"] for s in sites if s.get("demo")}
    rows = sorted(r["flats"], key=lambda x: (x["project_id"] in demo, x["label"]))
    return [{"kind": "flat", "id": x["id"], "title": f"{x['project']} {x['label']}", "sub": x.get("flat_type_name") or "Flat type not set",
             "to": f"/societies/{x['project_id']}/flats/{x['label']}", "demo": x["project_id"] in demo} for x in rows if x["project_id"] in {s["id"] for s in sites}][:8]


@router.get("/find", summary="Quick finder: societies, towers, flats ('C-1102'), families, leads, looks, items — role-aware, phones masked; Q-419 ≤0.5 s")
async def find(q: str = "", user=Depends(current_user)):
    t0 = time.perf_counter()
    q = q.strip()[:60]
    if len(q) < 2:
        return {"query": q, "results": [], "ms": 0}
    rx = re.compile(re.escape(q), re.I)
    sites = [s async for s in db.sites.find({"kind": "development", **LIVE}, {"_id": 0, "id": 1, "name": 1, "city": 1, "demo": 1})]
    out = [{"kind": "society", "id": s["id"], "title": s["name"], "sub": s.get("city", ""), "to": f"/masters/{s['id']}", "demo": bool(s.get("demo"))} for s in sites if rx.search(s["name"])][:6]
    names = {s["id"]: s for s in sites}
    tq = re.sub(r"^tower\s+", "", q, flags=re.I)
    async for t in db.towers.find({"site_id": {"$in": list(names)}, "$or": [{"code": re.compile(f"^{re.escape(tq)}$", re.I)}, {"name": rx}]}, {"_id": 0, "id": 1, "code": 1, "name": 1, "site_id": 1}).limit(6):
        out.append({"kind": "tower", "id": t["id"], "title": f"{names[t['site_id']]['name']} · {t['name']}", "sub": "Tower", "to": f"/masters/{t['site_id']}?tab=flats&tower={t['code']}",
                    "demo": bool(names[t["site_id"]].get("demo"))})
    if re.search(r"\d", q):
        out += await flats(q, sites)
    if user["role"] in FAMILY_ROLES:
        async for f in db.projects.find({"kind": "family", **LIVE, "$or": [{"name": rx}, {"ref": rx}]}, {"_id": 0, "id": 1, "name": 1, "ref": 1, "status": 1, "family.mobile": 1, "demo": 1}).limit(6):
            out.append({"kind": "family", "id": f["id"], "title": f["name"], "sub": " · ".join(x for x in [f.get("ref"), f.get("status"), mask((f.get("family") or {}).get("mobile", ""))] if x),
                        "to": f"/families/{f['id']}", "demo": bool(f.get("demo"))})
    if user["role"] in LEAD_ROLES:
        lf = {"lead_v": 1, "merged_into": None, **LIVE, "name": rx}
        if user["role"] == "Consultant":
            lf["$or"] = [{"assigned_to": user["id"]}, {"assigned_to": None}]
        async for x in db.enquiries.find(lf, {"_id": 0, "id": 1, "name": 1, "stage": 1, "phone": 1, "demo": 1}).limit(6):
            out.append({"kind": "lead", "id": x["id"], "title": x["name"], "sub": f"{x.get('stage', '')} · {mask(x.get('phone', ''))}", "to": f"/leads/{x['id']}", "demo": bool(x.get("demo"))})
    async for st in db.indesign_styles.find({"name": rx}, {"_id": 0, "id": 1, "name": 1, "theme": 1}).limit(5):
        out.append({"kind": "look", "id": st["id"], "title": st["name"], "sub": f"InDesign style · {st['theme']}", "to": f"/indesign?style={st['id']}", "demo": False})
    async for it in db.items.find({"title": rx}, {"_id": 0, "key": 1, "title": 1}).limit(5):
        out.append({"kind": "item", "id": it["key"], "title": it["title"], "sub": "Interior library", "to": f"/library/item/{it['key']}", "demo": False})
    return {"query": q, "results": out, "ms": round((time.perf_counter() - t0) * 1000, 1)}


@router.get("/crumbs", summary="Breadcrumb names for a staff detail path (e.g. Societies › Green Meadows › Tower C › C-1102)")
async def crumbs(path: str, user=Depends(current_user)):
    p = [x for x in path.split("?")[0].split("/") if x]
    out = []

    async def site(sid):
        s = await db.sites.find_one({"id": sid}, {"_id": 0, "name": 1})
        out.extend([{"label": "Societies", "to": "/masters"}, {"label": (s or {}).get("name", "Society"), "to": f"/masters/{sid}"}])
    if len(p) >= 2 and p[0] in ("masters", "societies"):
        await site(p[1])
        if len(p) >= 3 and p[2] == "looks":
            out.append({"label": "InDesign matrix", "to": None})
        if len(p) >= 4 and p[2] == "flats":
            t = await db.towers.find_one({"site_id": p[1], "code": p[3].split("-")[0]}, {"_id": 0, "name": 1, "code": 1})
            if t:
                out.append({"label": t["name"] if t["name"].lower().startswith("tower") else f"Tower {t['code']} · {t['name']}", "to": f"/masters/{p[1]}?tab=flats&tower={t['code']}"})
            out.append({"label": p[3], "to": None})
    elif len(p) >= 2 and p[0] == "flat-types":
        lay = await db.layouts.find_one({"$or": [{"id": p[1]}, {"key": p[1]}]}, {"_id": 0, "site_id": 1, "name": 1})
        if lay and lay.get("site_id"):
            await site(lay["site_id"])
        out.append({"label": (lay or {}).get("name", "Flat type"), "to": None})
    elif len(p) >= 2 and p[0] == "families":
        f = await db.projects.find_one({"id": p[1]}, {"_id": 0, "name": 1}) if user["role"] in FAMILY_ROLES else None
        out += [{"label": "Families", "to": "/families"}, {"label": (f or {}).get("name", "Family"), "to": f"/families/{p[1]}" if len(p) > 2 else None}]
        if len(p) > 2:
            out.append({"label": p[2].replace("-", " ").capitalize(), "to": None})
    elif len(p) >= 2 and p[0] == "leads":
        x = await db.enquiries.find_one({"id": p[1]}, {"_id": 0, "name": 1}) if user["role"] in LEAD_ROLES else None
        out += [{"label": "Leads", "to": "/leads"}, {"label": (x or {}).get("name", "Lead"), "to": None}]
    elif len(p) >= 2 and p[0] == "projects":
        f = await db.projects.find_one({"id": p[1]}, {"_id": 0, "name": 1})
        out += [{"label": "Families", "to": "/families"}, {"label": "Family selections", "to": "/projects"}, {"label": (f or {}).get("name", "Selection"), "to": None}]
    else:
        simple = {"estimates": ("Estimates", "/estimates", "estimates", "ref"), "packages": ("Theme packages", "/packages", "packages", "name"), "layouts": ("Layouts", "/layouts", "layouts", "name"),
                  "sites": ("Sites", "/sites", "sites", "name"), "library": ("Interior library", "/library", "items", "title"), "woa": ("World of Aesthetics", "/woa", "items", "title"),
                  "indesign": ("InDesign styles", "/indesign", None, None), "design-studio": ("Design studio", "/design-studio", None, None)}
        if len(p) >= 2 and p[0] in simple:
            label, to, coll, field = simple[p[0]]
            key = p[-1]
            doc = coll and await db[coll].find_one({"$or": [{"id": key}, {"key": key}]}, {"_id": 0, field: 1})
            out += [{"label": label, "to": to}, {"label": (doc or {}).get(field) or key.replace("-", " "), "to": None}]
    return {"crumbs": out}
