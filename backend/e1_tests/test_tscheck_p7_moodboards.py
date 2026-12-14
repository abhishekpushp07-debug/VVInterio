import json
from conftest import client_for
from p7_helpers import p7_family, op

def mb(c, fid):
    return c.get(f"/families/{fid}/moodboards").json()

def test_gallery_detail_inherit_custom_flat_undo_compare_samples_tv(consultant, designer, suffix):
    g = consultant.get("/moodboards").json()
    assert g["total"] >= 60 if "total" in g else len(g["boards"]) >= 60
    b0 = g["boards"][0]
    col = consultant.get("/moodboards", params={"collection": b0["collection"]}).json()
    assert col["boards"] and all(b["collection"] == b0["collection"] for b in col["boards"])
    d = consultant.get(f"/moodboards/{b0['code']}").json()
    assert len(d["roles"]) == 5 and all(r["name"] and r["hex"].startswith("#") for r in d["roles"]) and d["material_direction"]
    f = p7_family(consultant, f"tscheck-p7-mb-{suffix}", swaps=0, extra=False)
    fid = f["id"]
    m = mb(consultant, fid)
    assert all(r["state"] == "Inherited" and r["board"]["code"] == m["anchor"] for r in m["rooms"])
    assert all(r["room_id"] != f["balcony"] for r in m["rooms"])
    rid = m["rooms"][0]["room_id"]
    codes = [b["code"] for b in g["boards"] if not b["hidden"]][:5]
    assert op(consultant, fid, op="board_room", room_id=rid, value=codes[2]).status_code == 200
    assert op(consultant, fid, op="mood_words", room_id=rid, note="tscheck calm, warm").status_code == 200
    r0 = next(r for r in mb(consultant, fid)["rooms"] if r["room_id"] == rid)
    assert r0["state"] == "Custom" and r0["board"]["code"] == codes[2] and r0["mood_words"] == "tscheck calm, warm"
    assert op(consultant, fid, op="board_flat", value=codes[3]).status_code == 200
    assert all(r["board"]["code"] == codes[3] for r in mb(consultant, fid)["rooms"])
    assert op(consultant, fid, op="board_undo").status_code == 200
    assert next(r for r in mb(consultant, fid)["rooms"] if r["room_id"] == rid)["board"]["code"] == codes[2]
    for c in codes[:3]:
        assert op(consultant, fid, op="board_compare", value=c, note="on").status_code == 200
    r4 = op(consultant, fid, op="board_compare", value=codes[3], note="on")
    assert r4.status_code == 400 and "Compare up to 3 boards" in r4.text
    for x in d["swatches"][:2]:
        assert op(consultant, fid, op="sample_add", value=x["code"]).status_code == 200
    assert len(mb(consultant, fid)["samples"]) == 2
    p = consultant.post(f"/families/{fid}/present").json()
    code = consultant.post(f"/present/{p['id']}/tv").json()["code"]
    t = consultant.post("/public/tv/claim", json={"code": code}).json()["token"]
    consultant.patch(f"/present/{p['id']}", json={"chapter": "moodboards", "focus": {"board": codes[2]}})
    import httpx
    st = httpx.get("http://localhost:8001/api/public/tv/state", params={"token": t}).json()
    s = json.dumps(st)
    assert st["moodboards"]["board"]["code"] == codes[2] and "tscheck calm" not in s and "mood_words" not in s and "budget" not in s.lower()
    consultant.post(f"/present/{p['id']}/end")
    # designer adds a Modern board, hides it; it leaves gallery but stays on family
    nb = designer.post("/moodboards", json={"name": f"tscheck-board-{suffix}", "collection": b0["collection"], "roles": [{"hex": "#AABBCC"}] * 5, "approved_levels": ["modern"]})
    assert nb.status_code == 200, nb.text
    nc = nb.json()["code"]
    assert nc in [b["code"] for b in consultant.get("/moodboards", params={"level": "modern"}).json()["boards"]]
    assert op(consultant, fid, op="board_room", room_id=rid, value=nc).status_code == 200
    assert consultant.patch(f"/moodboards/{nc}", json={"hidden": True}).status_code == 403
    assert designer.patch(f"/moodboards/{nc}", json={"hidden": True}).status_code == 200
    assert nc not in [b["code"] for b in consultant.get("/moodboards").json()["boards"]]
    assert next(r for r in mb(consultant, fid)["rooms"] if r["room_id"] == rid)["board"]["code"] == nc
