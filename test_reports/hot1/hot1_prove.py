"""HOT1 proof run (preview, TEST_ data only; cleaned at the end). python hot1_prove.py"""
import json
import sys
import time
import urllib.error
import urllib.request

sys.path.insert(0, "/app/test_reports/lg")
from lg_shots import BASE, PW, db  # noqa: E402

OUT = {}


def call(method, path, body=None, tok=None):
    req = urllib.request.Request(BASE + "/api" + path, method=method, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Content-Type": "application/json", "User-Agent": "hot1", **({"Authorization": "Bearer " + tok} if tok else {})})
    try:
        return json.loads(urllib.request.urlopen(req, timeout=120).read() or b"{}")
    except urllib.error.HTTPError as e:
        return {"_status": e.code, **json.loads(e.read() or b"{}")}


ROOMS4 = [("Living", "living", 16, 12), ("Kitchen", "kitchen", 10, 8), ("Master bedroom", "master_bedroom", 14, 12), ("Bath", "common_washroom", 8, 5)]
ROOMS8 = ROOMS4 + [("Bedroom 2", "bedroom", 12, 11), ("Dining", "dining", 10, 10), ("Balcony", "balcony", 10, 5), ("Study", "study", 10, 9)]
SUMAN = [("Living", "living", 16, 12), ("Kitchen", "kitchen", 10, 8), ("Master bedroom", "master_bedroom", 14, 12), ("Bedroom 2", "bedroom", 12, 11),
         ("Bath", "common_washroom", 8, 5), ("Balcony", "balcony", 10, 5), ("Pooja", "test_hot1_pooja", 5, 4)]


def ft(tok, sid, code, rooms):
    return call("POST", f"/societies/{sid}/flat-types", {"code": code, "name": f"TEST {code}", "bhk": "3BHK", "carpet_sqft": 1200,
                                                         "rooms": [{"name": n, "area_type": a, "L": L, "W": W} for n, a, L, W in rooms]}, tok)


def wait_ready(tok, fid, n_live, limit=90):
    t0 = time.perf_counter()
    while time.perf_counter() - t0 < limit:
        d = call("GET", f"/flat-types/{fid}", tok=tok)
        live = [x for x in d["looks"] if x["status"] == "Active"]
        if len(live) >= n_live:
            return round(time.perf_counter() - t0, 2)
        time.sleep(0.25)
    return None


def ui_timing(fid):
    from playwright.sync_api import sync_playwright
    tok = call("POST", "/auth/login", {"email": "owner@vvinterio.test", "password": PW})["token"]
    sid = call("POST", f"/families/{fid}/present", {}, tok)["id"]
    out = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        page = b.new_page(viewport={"width": 1440, "height": 900})
        page.goto(BASE + "/signin")
        page.fill("input[type=email]", "owner@vvinterio.test")
        page.fill("input[type=password]", PW)
        page.keyboard.press("Enter")
        page.wait_for_url("**/studio/**", timeout=30000)
        for _ in range(5):
            call("PATCH", f"/present/{sid}", {"chapter": "welcome"}, tok)
            page.goto(BASE + f"/present/{sid}")
            page.wait_for_selector("[data-testid=present-mode]", timeout=30000)
            page.wait_for_load_state("networkidle")
            t = time.perf_counter()
            page.click("[data-testid=present-chapters-indesign]")
            page.wait_for_function("document.querySelectorAll('[data-testid^=style-card-]').length >= 12", timeout=15000)
            out.append(round(time.perf_counter() - t, 2))
        page.screenshot(path="/app/test_reports/hot1/jrn524_indesign.jpg", type="jpeg", quality=70)
        b.close()
    return out


def main():
    tok = call("POST", "/auth/login", {"email": "owner@vvinterio.test", "password": PW})["token"]
    n_live = db.indesign_styles.count_documents({"status": {"$ne": "Draft"}})
    ai0 = db.ai_calls.count_documents({})
    area = call("POST", "/area-types", {"name": "TEST HOT1 Pooja", "families": []}, tok)
    proj = call("POST", "/masters/projects", {"name": "TEST_HOT1 Project", "city": "Pune"}, tok)
    sid = proj.get("id")
    try:
        # Q-737: create → all looks choosable (background prepare)
        runs = []
        for i in range(1, 4):
            for label, rooms in (("4-room", ROOMS4), ("8-room", ROOMS8)):
                t0 = time.perf_counter()
                f = ft(tok, sid, f"R{i}{label[0]}", rooms)
                create_s = round(time.perf_counter() - t0, 2)
                runs.append({"run": i, "flat_type": label, "create_api_s": create_s, "all_choosable_s": wait_ready(tok, f["id"], n_live)})
        OUT["Q-737_prep_speed"] = runs
        # JRN-524: Suman Uncle — new flat type, tower, flat, family, meeting at once
        t0 = time.perf_counter()
        f = ft(tok, sid, "SU7", SUMAN)
        tw = call("POST", f"/masters/projects/{sid}/towers", {"code": "S", "name": "TEST Tower S", "floor_from": 1, "floor_to": 2, "flats_per_floor": 1, "stacks": {"01": "SU7"}, "confirm": True}, tok)
        unit = db.units.find_one({"site_id": sid, "layout_id": f["id"]}, {"_id": 0, "id": 1, "label": 1})
        fam = call("POST", "/families", {"name": "TEST_HOT1 Suman Uncle", "mobile": "9876500524", "unit_id": unit["id"]}, tok)
        ses = call("POST", f"/families/{fam['id']}/present", {}, tok)
        ind = call("GET", f"/families/{fam['id']}/indesign?theme=minimal", tok=tok)
        OUT["JRN-524"] = {"tower": tw.get("created", tw.get("message", "ok")) if isinstance(tw, dict) else tw, "flat": unit["label"],
                          "seconds_create_to_indesign": round(time.perf_counter() - t0, 2),
                          "by_level": {}, "pooja": None}
        for th in ("minimal", "modern", "royal"):
            d = call("GET", f"/families/{fam['id']}/indesign?theme={th}", tok=tok)
            OUT["JRN-524"]["by_level"][d["theme_label"]] = {"designs": len(d["styles"]), "prepared": sum(s["prepared"] for s in d["styles"]), "preparing_note": d.get("preparing_note")}
        pooja = [r for r in ind["styles"][0]["rooms"] if r["name"] == "Pooja"]
        OUT["JRN-524"]["pooja"] = pooja and {"designed_with_you": pooja[0].get("designed_with_you"), "note": pooja[0].get("note")}
        # Q-740: InDesign API timing for this newly prepared flat (5 runs)
        ts = []
        for _ in range(5):
            t1 = time.perf_counter()
            call("GET", f"/families/{fam['id']}/indesign?theme=minimal", tok=tok)
            ts.append(round(time.perf_counter() - t1, 3))
        OUT["Q-740_indesign_api_s"] = ts
        # JRN-525 (API part): choose Minimal 06
        st = next(s for s in ind["styles"] if s.get("code") == "MIN-06" or s["name"].lower().startswith("chalk")) if any(s.get("code") == "MIN-06" for s in ind["styles"]) else ind["styles"][0]
        ch = call("PATCH", f"/families/{fam['id']}/selection", {"unit_id": unit["id"], "version": ind["version"], "op": "choose", "style_id": st["style_id"]}, tok)
        OUT["JRN-525_choose"] = {"style": st["name"], "code": st.get("code"), "result": ch.get("message") or ch}
        # JRN-531: one design truly cannot be prepared → hidden + staff note + readiness reason
        p = db.packages.find_one({"layout_id": f["id"], "theme": "minimal", "style_no": 2})
        db.packages.update_one({"id": p["id"]}, {"$set": {"active_rev": None, "draft_rev": 1}})
        db.package_revs.update_one({"package_id": p["id"], "rev": 1}, {"$set": {"status": "draft", "rooms.0.scene_asset": None, "rooms.0.slots.0.included": None}})
        d = call("GET", f"/families/{fam['id']}/indesign?theme=minimal", tok=tok)
        code = call("POST", f"/present/{ses['id']}/tv", {}, tok)["code"]
        tv = call("POST", "/public/tv/claim", {"code": code})
        call("PATCH", f"/present/{ses['id']}", {"chapter": "indesign", "focus": {"theme": "minimal"}}, tok)
        tvs = call("GET", f"/public/tv/state?token={tv['token']}")
        rd = call("GET", f"/flat-types/{f['id']}/readiness?theme=minimal", tok=tok)
        held = next(x for x in rd["styles"] if x["package_id"] == p["id"])
        tv_ids = json.dumps(tvs)
        print('held style', held['style_id'], flush=True)
        OUT["JRN-531"] = {"meeting_designs": len(d["styles"]), "held_hidden_in_meeting": all(s["style_id"] != held["style_id"] for s in d["styles"]),
                          "staff_note": d.get("preparing_note"), "held_on_tv": held["style_id"] in [x["style_id"] for x in tvs["indesign"]["styles"]], "tv_designs": len(tvs["indesign"]["styles"]),
                          "tv_has_staff_note": "preparing_note" in tv_ids,
                          "readiness_status": held["status"], "readiness_reasons": held["reasons"]}
        # JRN-529 / 530: status sticks; New ends the open meeting; End meeting keeps status
        f2 = call("GET", f"/families/{fam['id']}", tok=tok)
        seq = []
        for want in ["New", "In meeting", "Selected", "New", "Confirmed", "In meeting", "New", "Selected", "In meeting", "New"]:
            ses2 = call("POST", f"/families/{fam['id']}/present", {}, tok) if want == "In meeting" else None
            r = call("PATCH", f"/families/{fam['id']}", {"status": want}, tok)
            back = call("GET", f"/families/{fam['id']}", tok=tok)["status"]
            lst = next((x["status"] for x in call("GET", "/families?q=TEST_HOT1", tok=tok)["families"] if x["id"] == fam["id"]), None)
            open_s = db.present_sessions.count_documents({"family_id": fam["id"], "ended_at": None})
            seq.append({"set": want, "saved": r.get("status"), "family_page": back, "families_list": lst, "open_meetings": open_s, "meeting_started_now": bool(ses2)})
        OUT["JRN-529_Q-741_status"] = {"was": f2["status"], "changes": seq, "reverted": sum(1 for x in seq if x["family_page"] != x["set"] or x["families_list"] != x["set"])}
        s3 = call("POST", f"/families/{fam['id']}/present", {}, tok)
        call("PATCH", f"/families/{fam['id']}", {"status": "Selected"}, tok)
        e = call("POST", f"/present/{s3['id']}/end", {}, tok)
        OUT["JRN-530"] = {"meeting_ended": bool(e.get("ended_at")), "status_after_end": call("GET", f"/families/{fam['id']}", tok=tok)["status"]}
        OUT["Q-740_ui_tap_to_12_cards_s"] = ui_timing(fam["id"])
        OUT["JRN-532_ai_calls_added"] = db.ai_calls.count_documents({}) - ai0
    finally:
        lays = [x["id"] for x in db.layouts.find({"site_id": sid}, {"id": 1})]
        pk = [x["id"] for x in db.packages.find({"layout_id": {"$in": lays}}, {"id": 1})]
        fams = [x["id"] for x in db.projects.find({"name": {"$regex": "^TEST_HOT1"}}, {"id": 1})]
        sess = [x["id"] for x in db.present_sessions.find({"family_id": {"$in": fams}}, {"id": 1})]
        OUT["cleanup"] = {"package_revs": db.package_revs.delete_many({"package_id": {"$in": pk}}).deleted_count, "packages": db.packages.delete_many({"id": {"$in": pk}}).deleted_count,
                          "layout_revs": db.layout_revs.delete_many({"layout_id": {"$in": lays}}).deleted_count, "layouts": db.layouts.delete_many({"id": {"$in": lays}}).deleted_count,
                          "units": db.units.delete_many({"site_id": sid}).deleted_count, "floors": db.floors.delete_many({"site_id": sid}).deleted_count,
                          "towers": db.towers.delete_many({"site_id": sid}).deleted_count, "project": db.sites.delete_one({"id": sid}).deleted_count,
                          "families": db.projects.delete_many({"id": {"$in": fams}}).deleted_count, "sessions": db.present_sessions.delete_many({"id": {"$in": sess}}).deleted_count,
                          "tv_links": db.tv_links.delete_many({"session_id": {"$in": sess}}).deleted_count, "area_type": db.area_types.delete_one({"code": area.get("code")}).deleted_count}
    print(json.dumps(OUT, indent=1))
    json.dump(OUT, open("/app/test_reports/hot1/prove.json", "w"), indent=1)


main()
