"""FM2 JRN-618 — pin/hide/move, Made-for designs + cover, caption + private note, undo; all reflected in the meeting."""
import json
from fm2_helpers import OWNER_L, meet, mopt, undo
from fm2_lock import fm2_serial  # noqa: F401,E402  (autouse: FM2 suites run one at a time across xdist workers)

G = "plan-own-bed1"


def _beds(d):
    return next(c for r in d["rooms"] if r["group_id"] == G for c in r["categories"] if c["category"] == "Beds")["options"]


def test_shape_and_revert(owner, designer, suffix):
    base = owner.get(f"/fm2/layouts/{OWNER_L}").json()
    nh = len(base.get("hist") or [])
    before_ids = [o["id"] for o in _beds(meet(owner, "minimal"))]
    designs = [x["style_id"] for x in base["designs"] if x["theme"] == "modern"]
    pick = designs[-3:][::-1]
    pins, hid = "own-bed1-beds-7", "own-bed1-beds-4"
    drag = next(i for i in reversed(before_ids) if i not in (pins, hid))  # LIB1: the meeting only lists options with a real picture
    cover = owner.get("/fm2/library", params={"room": "bedroom"}).json()["cards"][0]["id"]
    n = 0
    try:
        r = designer.patch(f"/fm2/layouts/{OWNER_L}", json={"pins": [pins], "hidden": [hid], "made_for": {"modern": pick}, "covers": {pick[0]: cover}})
        assert r.status_code == 200, r.text
        n += 1
        ids = [o["id"] for o in _beds(meet(owner, "minimal"))]
        assert ids[0] == pins and hid not in ids, ids
        r = designer.patch(f"/fm2/layouts/{OWNER_L}", json={"order": {f"{G}:Beds": [drag] + [i for i in before_ids if i != drag]}})
        assert r.status_code == 200
        n += 1
        ids = [o["id"] for o in _beds(meet(owner, "minimal"))]
        assert ids[0] == pins and ids[1] == drag, ids  # pin first, then dragged-to-first
        m = meet(owner, "modern")
        assert [x["style_id"] for x in m["made_for_flat"]] == pick
        assert cover in json.dumps(m["made_for_flat"][0]), m["made_for_flat"][0]
    finally:
        for _ in range(n):
            assert owner.post(f"/fm2/layouts/{OWNER_L}/undo").status_code == 200
    assert len(owner.get(f"/fm2/layouts/{OWNER_L}").json().get("hist") or []) == nh
    assert [o["id"] for o in _beds(meet(owner, "minimal"))] == before_ids

    oid = "own-bed1-beds-1"
    old = mopt(meet(owner, "minimal"), oid)["caption"]
    cap, note = f"tscheck-cap-{suffix}", f"tscheck-secret-{suffix}"
    p = designer.patch(f"/fm2/options/{oid}", json={"caption": cap, "note": note})
    assert p.status_code == 200, p.text
    try:
        d = meet(owner, "minimal")
        assert mopt(d, oid)["caption"] == cap and note not in json.dumps(d)
        undo(designer, oid)  # undo one field (caption or note — last written)
        undo(designer, oid)
    except Exception:
        undo(owner, oid, 2)
        raise
    assert mopt(meet(owner, "minimal"), oid)["caption"] == old
