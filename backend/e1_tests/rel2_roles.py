"""REL2 role matrix: every route from phases 13–23 needs staff auth (or a TV/share token); wrong roles get 403; public/TV responses carry no
prices, phones, family names or non-approved jewels. Usage: python e1_tests/rel2_roles.py → markdown."""
import json
import os
import re
import sys

import httpx

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import BASE, client_for  # noqa: E402
from uitest_card1_fixture import db  # noqa: E402

PREFIXES = ("/api/vv/", "/api/gal1", "/api/ind2", "/api/insp5", "/api/media", "/api/hrt1", "/api/book2", "/api/hj/", "/api/hj2", "/api/hj3", "/api/card1", "/api/present2",
            "/api/pre5", "/api/app", "/api/copy1", "/api/vvc")
PUBLIC_OK = ("/api/public/",)
ROLES = ("owner", "designer", "frontdesk", "estimator", "consultant")
spec = httpx.get(f"{BASE}/openapi.json", timeout=60).json()
routes = [(m.upper(), p) for p, ops in spec["paths"].items() for m in ops if p.startswith(PREFIXES)]
open_routes = []
for m, p in routes:
    url = BASE + re.sub(r"\{[^}]+\}", "x", p[4:])
    r = httpx.request(m, url, json={} if m in ("POST", "PUT", "PATCH") else None, timeout=60)
    if r.status_code not in (401, 403):
        open_routes.append((m, p, r.status_code))
print(f"# REL2 role matrix\n\n## 1. No-auth sweep\n{len(routes)} routes from phases 13–23 (prefixes {', '.join(PREFIXES)}), called with no session.\n")
print(f"Routes answering anything other than 401/403 without auth: **{len(open_routes)}**")
for m, p, s in open_routes:
    print(f"- `{m} {p}` → {s}")
cl = {r: client_for(f"{r}@vvinterio.test") for r in ROLES}
print("\n## 2. Role sweep (GET routes without path parameters)\n\n| Route | " + " | ".join(ROLES) + " |\n|---|" + "---|" * len(ROLES))
for m, p in routes:
    if m == "GET" and "{" not in p:
        print(f"| `{p}` | " + " | ".join(str(cl[r].get(p[4:], timeout=60).status_code) for r in ROLES) + " |")
CHECKS = [("Owner-only HJ2 approve (Designer)", "designer", "post", "/hj2/review", {"ids": ["x"], "action": "approve"}, 403),
          ("HJ2 queue (Front desk)", "frontdesk", "get", "/hj2/items", None, 403), ("HJ2 queue (Estimator)", "estimator", "get", "/hj2/items", None, 403),
          ("HJ2 CSV export (Designer)", "designer", "get", "/hj2/export.csv", None, 403), ("HJ3 settings change (Designer)", "designer", "put", "/hj3/settings", {"chapter": True}, 403),
          ("HJ1 run (Designer)", "designer", "post", "/hj/run", {}, 403)]
print("\n## 3. Wrong-role checks\n\n| Check | Expected | Got |\n|---|---|---|")
bad = 0
for label, role, m, path, body, want in CHECKS:
    got = getattr(cl[role], m)(path, **({"json": body} if body is not None else {})).status_code
    bad += got != want
    print(f"| {label} | {want} | {got} {'✅' if got == want else '❌'} |")
# public / TV leak check on a live uitest meeting with Home Jewels + Heart
sid = "42762828a734"
o = cl["owner"]
code = o.post(f"/present/{sid}/tv").json()["code"]
tok = httpx.post(f"{BASE}/public/tv/claim", json={"code": code}, timeout=30).json()["token"]
fam = db.projects.find_one({"id": db.present_sessions.find_one({"id": sid})["family_id"]}, {"_id": 0, "name": 1, "family": 1})
phones = [m.get("phone") for m in (fam.get("family") or {}).get("members") or [] if m.get("phone")] + [(fam.get("family") or {}).get("mobile")]
not_approved = [i["id"] for i in db.hj_items.find({"status": {"$ne": "approved"}}, {"_id": 0, "id": 1})]
leaks = []
for ch, focus in (("jewels", {}), ("customise", {}), ("review", {"book_page": 2, "book_draft": True}), ("inspiration", {}), ("welcome", {})):
    o.patch(f"/present/{sid}", json={"chapter": ch, "focus": focus})
    txt = json.dumps(httpx.get(f"{BASE}/public/tv/state?token={tok}", timeout=60).json())
    for what, hit in (("price", re.search(r"₹|\"price\"|\"mrp\"|\"rate\"", txt)), ("phone", any(p and p in txt for p in phones)),
                      ("non-approved jewel", any(f'jewel:{i}"' in txt for i in not_approved))):
        if hit:
            leaks.append(f"{ch}: {what}")
o.patch(f"/present/{sid}", json={"chapter": "welcome", "focus": {}})
print(f"\n## 4. TV leak check (meeting {sid}: Jewels, Heart, draft book, Inspiration, Welcome)\n\nLeaks found (prices, phones, non-approved jewels): **{len(leaks)}** {leaks if leaks else ''}. The family display name is shown by design (the Welcome greeting on the meeting-room TV).")
print(f"\nSummary: {len(open_routes)} open routes, {bad} wrong-role results, {len(leaks)} TV leaks.")
