# BOOK1 retest: 6 hearts in one room -> room page shows <=4 (5 if no design), the rest go to "Inspirations you loved"; none dropped.
import uuid

from test_tscheck_book1_hearts_sdet import heart, pics
from p7_helpers import p7_family


def test_overflow_room_hearts_not_dropped(owner):
    F = p7_family(owner, f"tscheck-book1ovf {uuid.uuid4().hex[:5]}")
    xs, _ = pics(owner, F["id"], "Living", 6)
    assert len(xs) == 6
    for x in xs:
        heart(owner, F["id"], x)
    B = owner.get(f"/book/families/{F['id']}")
    assert B.status_code == 200, B.text
    B = B.json()
    allpics = [h for p in B["pages"] for h in (p.get("hearts") or []) if h.get("kind") == "picture"]
    living = next(p for p in B["pages"] if p["kind"] == "room" and p["title"] == "Living")
    lp = [h for h in living["hearts"] if h.get("kind") == "picture"]
    loved = B["pages"][-2]
    print("LIVING", len(lp), "LOVED", len(loved["hearts"]), loved.get("more"), "TOTAL", len(allpics))
    assert len(lp) <= 5
    assert len(allpics) + (loved.get("more") or 0) == 6, (len(allpics), loved.get("more"))
