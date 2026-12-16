"""FM2 JRN-615 — approve 3 / reject 1 dropped VV pictures by hand; meeting shows approved as 'VV visualisation'; no AI call."""
import io
import zipfile
from fm2_helpers import DB, OWNER_L, meet, mopt, jpg, undo, ai_calls
from fm2_lock import fm2_serial  # noqa: F401,E402  (autouse: FM2 suites run one at a time across xdist workers)


def _empty_kits(c, n):
    z = zipfile.ZipFile(io.BytesIO(c.get(f"/fm2/layouts/{OWNER_L}/kit.zip", timeout=180).content))
    folders = sorted({x.split("/")[0] for x in z.namelist() if "/" in x and "Bed" in x and "_Beds_" in x})
    return [f.split("_")[0] for f in folders][:n]


def test_approve_reject_by_hand(owner, designer, suffix):
    n_ai = ai_calls()
    kits = _empty_kits(owner, 4)
    assert len(kits) == 4, kits
    files = [("files", (f"tscheck-fm2vv-{suffix}-{k}.jpg", jpg(col), "image/jpeg")) for k, col in zip(kits, ["white", "grey", "beige", "black"])]
    b = designer.post("/fm2/bulk-drop", files=files, timeout=120)
    assert b.status_code == 200, b.text
    placed = b.json()["placed"]
    assert len(placed) == 4, b.json()
    done = []
    try:
        for p in placed[:3]:
            a = designer.post(f"/fm2/vv/{p['picture_id']}/approve")
            assert a.status_code == 200 and a.json()["judge"]["manual"] is True, a.text
            done.append(p["oid"])
        rj = owner.post(f"/fm2/vv/{placed[3]['picture_id']}/reject")
        assert rj.status_code == 200 and rj.json()["judge"]["pass"] is False
        done.append(placed[3]["oid"])
        for p in placed[:3]:
            lv = DB.eng0_pictures.find_one({"id": p["picture_id"]}).get("level") or "minimal"
            found = [mopt(meet(owner, t), p["oid"]) for t in ("minimal", "modern", "royal")]
            o = next(x for x in found if x)
            assert o["source"] == "VV visualisation" and p["picture_id"] in str(o["picture"]), (lv, o)
        found = [mopt(meet(owner, t), placed[3]["oid"]) for t in ("minimal", "modern", "royal")]
        assert all(placed[3]["picture_id"] not in str(x) for x in found)
    finally:
        for oid in done:
            undo(owner, oid)
        for p in placed:
            DB.eng0_pictures.update_one({"id": p["picture_id"]}, {"$set": {"archived": True, "archived_by": "tscheck fm2"}})
    assert ai_calls() == n_ai
