"""TOUR1: the Marine hosted tour (embedded walkthrough, FM1 pattern — never the in-app viewer's mediaBase) and the Atelier film, as two Films & walkthroughs
library entries linked to NO flat (the Owner links them). Insert by id only; nothing here ever touches tour_links."""
MARINE_ROOT = "https://vv-interio-marine.quick-hare-6379.chatgpt.site/"
ATELIER_URL = "https://customer-assets-lxgj4vgw.emergentagent.net/job_vv-interiors--7a7aqah4/artifacts/764dbcf0781194f4_Atelier_Mobile.mp4"
VIEWS = (("360° tour", "?view=pano"), ("Guided walk", "?view=walk&auto=1"), ("Free walk", "?view=walk"), ("Measured plan", "?view=plan"),
         ("Furniture planner", "?view=plan&edit=1"), ("3D cutaway", "?view=model"), ("Room gallery", "?view=gallery"), ("Walkthrough film", "?view=video"),
         ("Downloads", "download.html"))
MARINE_ID, ATELIER_ID = "tour1-marine", "tour1-atelier"
PLAYS = "Plays inside VV"


def base(at, **kw):
    ok = {"ok": True, "message": PLAYS, "reason": "", "checked_at": at}
    return {"rooms": [], "files": [], "cover": "", "embed": ok, "health": {"ok": True, "status": 200, "checked_at": at}, "opens": 0, "seconds": 0,
            "archived": False, "added_by": "TOUR1 (Owner upload, 17 Dec)", "created_at": at, "tour1": True, **kw}


def marine(at, cover_asset=None):
    return base(at, id=MARINE_ID, url=MARINE_ROOT, provider="chatgpt.site", type="Walkthrough", title="Marine · 2 BHK · A home in soft tones",
                rooms=[{"name": n, "url": MARINE_ROOT + q} for n, q in VIEWS], no_copies=True, cover_asset=cover_asset)


def atelier(at, cover_asset=None):
    return base(at, id=ATELIER_ID, url=ATELIER_URL, provider="Film file", type="Video", title="Atelier · Three Moods · 3 BHK film",
                direct_video=True, no_copies=True, cover_asset=cover_asset)


async def add(db, doc):
    """Add-only: an existing entry (and any Owner edit to it) is never touched."""
    if await db.tours.find_one({"id": doc["id"]}, {"_id": 1}):
        return 0
    await db.tours.insert_one(dict(doc))
    return 1
