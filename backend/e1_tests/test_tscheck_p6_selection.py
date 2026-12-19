import random
import httpx
import pytest
from conftest import BASE, client_for

GM_C1102 = "5c8e99951de3"
GM_PH_A1801 = "d650895c19ca"
AR_B502 = "7f39a60bb18b"


def mob():
    return "9" + "".join(random.SystemRandom().choice("0123456789") for _ in range(9))


def fam(c, name, unit=GM_C1102, **kw):
    r = c.post("/families", json={"name": name, "mobile": mob(), "unit_id": unit, **kw})
    assert r.status_code == 200, r.text
    return r.json()


def ver(c, fid):
    return c.get(f"/families/{fid}/indesign").json()["version"]


def op(c, fid, **b):
    b.setdefault("version", ver(c, fid))
    return c.patch(f"/families/{fid}/selection", json=b)


def test_indesign_chapter_flat_type_tour_draft(consultant, suffix):
    f = fam(consultant, f"tscheck-p6-ind-{suffix}")
    fid = f["id"]
    rooms = f["flats"][0]["rooms"]
    bal = next(x for x in rooms if "balcony" in x["name"].lower())
    liv = next(x for x in rooms if "living" in x["name"].lower())
    consultant.patch(f"/families/{fid}/rooms", json={"unit_id": GM_C1102, "room_id": bal["room_id"], "scope": "deferred"})
    consultant.patch(f"/families/{fid}/rooms", json={"unit_id": GM_C1102, "room_id": liv["room_id"], "retained": "Sofa"})
    v = consultant.get(f"/families/{fid}/indesign", params={"theme": "minimal"}).json()
    assert [c["label"] for c in v["categories"]] == ["Minimal", "Modern", "Luxe"]
    assert v["flat_type"]["name"] == "3 BHK Type C" and len(v["styles"]) == 24  # ID2: 24 designs per level
    assert "price_label" not in v  # PRES4: prices are out of the meeting
    st = v["styles"][0]
    names = [r["name"] for r in st["rooms"]]
    assert "Balcony" not in names
    assert next(r for r in st["rooms"] if r["room_id"] == liv["room_id"])["retained"] == "Sofa"
    # penthouse: Luxe Champagne Mist being prepared and not choosable
    p = fam(consultant, f"tscheck-p6-ph-{suffix}", unit=GM_PH_A1801)
    pv = consultant.get(f"/families/{p['id']}/indesign", params={"theme": "royal"}).json()
    # stale after HOT1 (JRN-531): a design not prepared for this flat is hidden from the meeting instead of shown greyed out
    cm_id = next(x["id"] for c_ in consultant.get("/indesign-styles").json()["categories"] for x in c_["styles"] if x["name"] == "Champagne Mist")
    assert all(s["prepared"] for s in pv["styles"]) and cm_id not in {s["style_id"] for s in pv["styles"]}
    r = op(consultant, p["id"], op="choose", style_id=cm_id)
    assert r.status_code == 400 and "being prepared" in r.text.lower()


def test_reactions_compare_notes_choose_undo_why(consultant, suffix):
    f = fam(consultant, f"tscheck-p6-rx-{suffix}", brief="warm oak wood, calm light")
    fid = f["id"]
    assert op(consultant, fid, op="react", style_id="minimal-1", value="love").status_code == 200
    assert op(consultant, fid, op="react", style_id="minimal-2", value="no").status_code == 200
    for s in ("minimal-1", "minimal-2", "minimal-3", "minimal-4"):  # ID2: compare up to 4 designs (was 3 styles)
        assert op(consultant, fid, op="compare", style_id=s, value="on").status_code == 200
    r4 = op(consultant, fid, op="compare", style_id="minimal-5", value="on")
    assert r4.status_code == 400 and "Compare up to 4 designs" in r4.text
    cmp_ = consultant.get(f"/families/{fid}/indesign/compare").json()
    assert len(cmp_["styles"]) == 4 and cmp_["rooms"]
    assert op(consultant, fid, op="note", style_id="minimal-1", note="tscheck-secret-note").status_code == 200
    v = consultant.get(f"/families/{fid}/indesign").json()
    by = {s["style_id"]: s for s in v["styles"]}
    assert by["minimal-1"]["reaction"] == "love" and by["minimal-2"]["reaction"] == "no"
    assert by["minimal-1"]["note"] == "tscheck-secret-note"
    w = by["minimal-1"]["why"]
    assert by["minimal-1"]["name"] in w and ("oak" in w.lower() or "warm" in w.lower() or "calm" in w.lower()), w
    r = op(consultant, fid, op="choose", style_id="minimal-1")
    assert r.status_code == 200 and r.json()["message"].startswith("Chose ") and "(Minimal)" in r.json()["message"]
    v = consultant.get(f"/families/{fid}/indesign").json()
    assert v["chosen"]["style_id"] == "minimal-1" and v["chosen"]["rev_id"]
    tl = str(consultant.get(f"/families/{fid}").json()["timeline"])
    assert "Chose " in tl and "(Minimal)" in tl
    assert op(consultant, fid, op="choose", style_id="minimal-3").status_code == 200
    u = op(consultant, fid, op="undo_choose")
    assert u.status_code == 200, u.text
    v = consultant.get(f"/families/{fid}/indesign").json()
    assert v["chosen"]["style_id"] == "minimal-1"
    assert sum(1 for h in v["history"] if h["action"] == "chose") >= 2


def test_tv_state_privacy_follows(consultant, suffix):
    m = mob()
    f = consultant.post("/families", json={"name": f"tscheck-p6tv-{suffix}", "mobile": m, "unit_id": GM_C1102,
                                           "brief": "SECRETBRIEF6", "budget_band": "SECRETBAND6"}).json()
    fid = f["id"]
    op(consultant, fid, op="note", style_id="minimal-2", note="SECRETNOTE6")
    op(consultant, fid, op="react", style_id="minimal-2", value="love")
    s = consultant.post(f"/families/{fid}/present").json()
    code = consultant.post(f"/present/{s['id']}/tv").json()["code"]
    tok = httpx.post(f"{BASE}/public/tv/claim", json={"code": code}).json()["token"]
    consultant.patch(f"/present/{s['id']}", json={"chapter": "indesign", "theme": "modern", "style_id": "modern-2", "show_prices": False})
    st = httpx.get(f"{BASE}/public/tv/state", params={"token": tok})
    assert st.status_code == 200
    body = st.text
    for secret in ("SECRETBRIEF6", "SECRETBAND6", "SECRETNOTE6", m, "budget", "reaction", '"price"'):
        assert secret not in body, secret
    js = st.json()
    assert js["chapter"] == "indesign"
    assert "modern" in body.lower()
    consultant.post(f"/present/{s['id']}/end")


def _chosen(consultant, suffix, tag, unit=GM_C1102, style="minimal-1"):
    f = fam(consultant, f"tscheck-p6-{tag}-{suffix}", unit=unit)
    assert op(consultant, f["id"], op="choose", style_id=style, unit_id=unit).status_code == 200
    return f


def test_customise_swap_restore_extra_fav_retained_undo(consultant, suffix):
    nf = fam(consultant, f"tscheck-p6-nostyle-{suffix}")
    assert consultant.get(f"/families/{nf['id']}/customise").json()["message"] == "Choose an InDesign style first"
    f = fam(consultant, f"tscheck-p6-cu-{suffix}")
    fid = f["id"]
    liv = next(x for x in f["flats"][0]["rooms"] if "living" in x["name"].lower())
    consultant.patch(f"/families/{fid}/rooms", json={"unit_id": GM_C1102, "room_id": liv["room_id"], "retained": "Sofa"})
    assert op(consultant, fid, op="choose", style_id="minimal-1").status_code == 200
    cu = consultant.get(f"/families/{fid}/customise").json()
    lr = next(r for r in cu["rooms"] if r["room_id"] == liv["room_id"])
    sofa = next(l for l in lr["lines"] if l["slot_id"] == "sofa")
    assert sofa["retained"] is True
    rs = op(consultant, fid, op="swap", room_id=liv["room_id"], slot_id="sofa", item_key="sofas:15")
    assert rs.status_code == 400 and "retained" in rs.text.lower()
    alts = consultant.get(f"/families/{fid}/customise/alternatives", params={"room_id": liv["room_id"], "slot_id": "coffee"}).json()["items"]
    inc = next(l for l in lr["lines"] if l["slot_id"] == "coffee")["included"]["key"]
    alt = next(a["key"] for a in alts if a["key"] != inc)
    assert op(consultant, fid, op="swap", room_id=liv["room_id"], slot_id="coffee", item_key=alt).status_code == 200
    cu = consultant.get(f"/families/{fid}/customise").json()
    lr = next(r for r in cu["rooms"] if r["room_id"] == liv["room_id"])
    ln = next(l for l in lr["lines"] if l["slot_id"] == "coffee")
    assert ln["changed"] and ln["item"]["key"] == alt and lr["changes"] == 1
    assert cu["changes"][0]["kind"] == "Changed" and cu["changes"][0]["old"] and cu["changes"][0]["new"]
    assert op(consultant, fid, op="restore", room_id=liv["room_id"], slot_id="coffee").status_code == 200
    lr = next(r for r in consultant.get(f"/families/{fid}/customise").json()["rooms"] if r["room_id"] == liv["room_id"])
    assert lr["changes"] == 0
    assert op(consultant, fid, op="extra_add", room_id=liv["room_id"], item_key=alt).status_code == 200
    lr = next(r for r in consultant.get(f"/families/{fid}/customise").json()["rooms"] if r["room_id"] == liv["room_id"])
    assert len(lr["extras"]) == 1
    assert op(consultant, fid, op="extra_remove", target_id=lr["extras"][0]["id"]).status_code == 200
    # favourites + one final pick
    a2 = [a["key"] for a in alts][:2]
    for k in a2:
        assert op(consultant, fid, op="fav_add", room_id=liv["room_id"], slot_id="coffee", item_key=k).status_code == 200
    favs = [x for r in consultant.get(f"/families/{fid}/favourites").json()["by_room"].values() for x in r]
    assert len(favs) == 2
    for x in favs:
        assert op(consultant, fid, op="fav_final", target_id=x["id"]).status_code == 200
    favs = [x for r in consultant.get(f"/families/{fid}/favourites").json()["by_room"].values() for x in r]
    assert sum(x["final"] for x in favs) == 1
    # undo last
    assert op(consultant, fid, op="swap", room_id=liv["room_id"], slot_id="coffee", item_key=alt).status_code == 200
    assert op(consultant, fid, op="undo_last").status_code == 200
    ln = next(l for r in consultant.get(f"/families/{fid}/customise").json()["rooms"] if r["room_id"] == liv["room_id"] for l in r["lines"] if l["slot_id"] == "coffee")
    assert not ln["changed"]


def test_customise_search_fit_apply_conflict_switch(consultant, designer, suffix):
    f = _chosen(consultant, suffix, "adv")
    fid = f["id"]
    a = consultant.get(f"/families/{fid}/customise/alternatives", params={"room_id": "LIV01", "slot_id": "sofa"}).json()
    n = a["count"]
    e = consultant.get(f"/families/{fid}/customise/alternatives", params={"room_id": "LIV01", "slot_id": "sofa", "q": "zzqqxx-none"}).json()
    assert e["count"] == 0 and e["message"] == "No matching items"
    mats = {m for i in a["items"] for m in i["materials"]}
    if mats:
        mf = consultant.get(f"/families/{fid}/customise/alternatives", params={"room_id": "LIV01", "slot_id": "sofa", "material": sorted(mats)[0]}).json()
        assert 0 < mf["count"] <= n
    # apply to rooms (bed across 2 bedrooms)
    alts = consultant.get(f"/families/{fid}/customise/alternatives", params={"room_id": "BED01", "slot_id": "bed"}).json()["items"]
    key = next(i["key"] for i in alts if i["key"] != "beds:01")
    pv = op(consultant, fid, op="apply_rooms", item_key=key)
    assert pv.status_code == 200 and pv.json()["preview"]
    rids = [x["room_id"] for x in pv.json()["rooms"]]
    assert "BED01" in rids and "MBR01" in rids
    ap = op(consultant, fid, op="apply_rooms", item_key=key, rooms=["BED01", "MBR01"], confirm=True)
    assert ap.status_code == 200, ap.text
    cu = consultant.get(f"/families/{fid}/customise").json()
    for rid in ("BED01", "MBR01"):
        ln = next(l for r in cu["rooms"] if r["room_id"] == rid for l in r["lines"] if l["slot_id"] == "bed")
        assert ln["changed"] and ln["item"]["key"] == key
    # stale version conflict
    v = ver(consultant, fid)
    assert op(consultant, fid, op="react", style_id="minimal-2", value="love", version=v).status_code == 200
    stale = op(designer, fid, op="react", style_id="minimal-2", value="no", version=v)
    assert stale.status_code == 409 and "Updated on another device" in stale.text
    assert next(s for s in consultant.get(f"/families/{fid}/indesign").json()["styles"] if s["style_id"] == "minimal-2")["reaction"] == "love"
    # style switch -> carried / dropped
    r = op(consultant, fid, op="choose", style_id="royal-2")
    assert r.status_code == 200, r.text
    js = r.json()
    cu = consultant.get(f"/families/{fid}/customise").json()
    kept = sum(1 for rr in cu["rooms"] for l in rr["lines"] if l["changed"])
    assert kept + len(js["dropped"]) == 2, (kept, js["dropped"])
    assert cu["dropped"] == js["dropped"]


def test_check_fit_flag_exists(consultant, suffix):
    f = _chosen(consultant, suffix, "fit")
    fid = f["id"]
    cu = consultant.get(f"/families/{fid}/customise").json()
    hits = []
    for r in cu["rooms"]:
        for l in r["lines"]:
            a = consultant.get(f"/families/{fid}/customise/alternatives", params={"room_id": r["room_id"], "slot_id": l["slot_id"]}).json()
            assert all(i["fit"] in ("fits", "tbc") for i in a["items"]), a["items"][:2]  # PRES3: too-big options are hidden, the rest carry a fit state
            hits += [(r["room_id"], l["slot_id"], i["key"]) for i in a["items"] if i["check_fit"] or i["fit"] == "fits"]
    # stale after PRES3 / HOT1: C-1102's regenerated looks carry no slot width rule, so 'Check fit' cannot appear here; a fitting alternative must
    assert hits, "No fitting alternative in C-1102 / minimal-1"
    rid, sid, key = hits[0]
    assert op(consultant, fid, op="swap", room_id=rid, slot_id=sid, item_key=key).status_code == 200


def test_isolation_second_family(consultant, suffix):
    a = _chosen(consultant, suffix, "isoA")
    op(consultant, a["id"], op="fav_add", room_id="LIV01", item_key="sofas:15")
    alts = consultant.get(f"/families/{a['id']}/customise/alternatives", params={"room_id": "LIV01", "slot_id": "coffee"}).json()["items"]
    op(consultant, a["id"], op="swap", room_id="LIV01", slot_id="coffee", item_key=alts[-1]["key"])
    b = fam(consultant, f"tscheck-p6-isoB-{suffix}", unit=AR_B502)
    fv = consultant.get(f"/families/{b['id']}/favourites").json()
    assert fv["count"] == 0
    cu = consultant.get(f"/families/{b['id']}/customise").json()
    assert cu.get("chosen") is None


def test_woa_guest_share_report(consultant, owner, suffix):
    menu = consultant.get("/woa/menu").json()
    assert [e["label"] for e in menu["entries"]] == ["Shop by room", "Shop by category", "Mood boards & colours", "Inspiration & films"]
    assert menu["rooms"][0]["count"] > 0 and menu["categories"][0]["count"] > 0
    assert next(e for e in menu["entries"] if e["key"] == "moodboards")["count"] >= 60
    lx = consultant.get("/woa/items", params={"level": "royal", "limit": 48}).json()["items"]
    assert lx and all("royal" in i["approved_themes"] for i in lx)
    # guest board -> attach
    g = consultant.get("/woa/guest").json()["items"]
    for i in g:  # clear own staff guest board residue (toggle off)
        consultant.post("/woa/guest", json={"item_key": i["item_key"]})
    k1, k2 = lx[0]["key"], lx[1]["key"]
    for k in (k1, k2):
        assert consultant.post("/woa/guest", json={"item_key": k}).json()["favourite"] is True
    f = _chosen(consultant, suffix, "woa")
    fid = f["id"]
    at = consultant.post("/woa/guest/attach", json={"family_id": fid})
    assert at.status_code == 200 and at.json()["moved"] == 2
    assert consultant.get("/woa/guest").json()["items"] == []
    fv = consultant.get(f"/families/{fid}/favourites").json()
    assert fv["count"] == 2 and fv["by_category"]
    rows = [x for r in fv["by_room"].values() for x in r]
    assert op(consultant, fid, op="fav_move", target_id=rows[0]["id"], room_id="LIV01").status_code == 200
    assert op(consultant, fid, op="fav_remove", target_id=rows[1]["id"]).status_code == 200
    fv = consultant.get(f"/families/{fid}/favourites").json()
    assert fv["count"] == 1 and "Living" in fv["by_room"]
    # fits your flat
    fit = consultant.get("/woa/items", params={"family_id": fid, "category": "sofas"}).json()["items"]
    assert fit and all(i["fits"] for i in fit)
    # detail deep link: recent + similar
    d = consultant.get(f"/woa/items/{k1}").json()
    assert d["key"] == k1 and "similar" in d
    assert consultant.get("/woa/recent").json()["items"][0]["key"] == k1
    # share
    sh = consultant.post(f"/families/{fid}/favourites/share").json()
    pub = httpx.get(f"{BASE}/public/favourites/{sh['token']}")
    assert pub.status_code == 200 and pub.json()["count"] == 1
    for bad in ("price", "item_key", "version", "phone", "budget", "note"):
        assert bad not in pub.text, bad
    assert consultant.delete(f"/families/{fid}/favourites/share/{sh['token']}").status_code == 200
    gone = httpx.get(f"{BASE}/public/favourites/{sh['token']}")
    assert gone.status_code == 410 and "expired" in gone.text
    # report
    assert owner.get("/woa/report/most-favourited").status_code == 200
    assert consultant.get("/woa/report/most-favourited").status_code == 403
