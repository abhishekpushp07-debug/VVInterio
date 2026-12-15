"""EXP2 brief 5.4 — IN-MEMORY import rehearsal (no database, no network, nothing saved except this report).
PROVISIONAL: the real v2 manifest + JSON Schema were not supplied. A provisional v2 is derived here from the v1 manifest
(/tmp/marine/x/manifest.json) and the page-21 asset directory.
Run:  python3 import_rehearsal.py                      → provisional v2 derived from the v1 manifest
      python3 import_rehearsal.py --manifest <v2.json> [--inventory <v1 manifest for checksum cross-check>]"""
import argparse
import copy
import hashlib
import json

ap = argparse.ArgumentParser()
ap.add_argument("--manifest", help="real v2 manifest (schemaVersion 2 with assets[]); omitted = provisional v2 from v1")
ap.add_argument("--inventory", default="/tmp/marine/x/manifest.json", help="file inventory used as checksum cross-check")
ARGS = ap.parse_args()
V1 = json.load(open(ARGS.inventory))
INV = V1["files"]  # v1 inventory = checksum cross-check only (brief 4.1)
ROOMS = list(V1["rooms"])  # living, dining, kitchen, guest, balcony, master, ensuite, common
P = "/experience/marine"


def vk(v):
    return v.get("stableVariantId") or v["variantId"]


def var(vid, file, role, page, version=1, **kw):
    f = INV[file]
    return {"variantId": vid, "version": version, "file": file, "bytes": f["bytes"], "sha256": f["sha256"], "mime": f["mime"], "role": role, "pagePath": page, **kw}


def asset(aid, kind, room, title, page, variants, level="minimal"):
    return {"assetId": aid, "collection": "marine", "kind": kind, "roomId": room, "level": level, "title": title,
            "caption": INV[variants[0]["file"]].get("caption"), "credit": INV[variants[0]["file"]].get("credit"), "pagePath": page, "variants": variants}


def provisional_v2():
    a = []
    for i, r in enumerate(ROOMS):
        name = V1["rooms"][r]["name"]
        files = V1["rooms"][r]["files"]
        idx = files[0].replace("gallery", "").split(".")[0]
        assert str(i) == idx, (r, files)
        rp = f"{P}/rooms/{r}"
        a.append(asset(f"marine-room-{r}-pano", "pano", r, f"{name} 360°", rp, [var(f"marine-room-{r}-pano-day", f"d{i}.jpg", "day", rp),
                                                                              var(f"marine-room-{r}-pano-night", f"n{i}.jpg", "night", rp + "?light=night"),
                                                                              var(f"marine-room-{r}-pano-poster", f"poster{i}.jpg", "poster", rp, support=True)]))
        a.append(asset(f"marine-room-{r}-ceiling", "image", r, f"{name} ceiling", rp + "?detail=ceiling", [var(f"marine-room-{r}-ceiling-original", f"c{i}.jpg", "original", rp + "?detail=ceiling")]))
        a.append(asset(f"marine-room-{r}-storage", "image", r, f"{name} storage", rp + "?detail=storage", [var(f"marine-room-{r}-storage-original", f"s{i}.jpg", "original", rp + "?detail=storage")]))
        a.append(asset(f"marine-room-{r}-gallery", "gallery", r, f"{name} concept", f"{P}/gallery/{r}", [var(f"marine-room-{r}-gallery-original", f"gallery{i}.jpg", "original", f"{P}/gallery/{r}")]))
    a.append(asset("marine-plan-furnished", "plan", None, "Furnished plan", f"{P}/plan?style=furnished", [var("marine-plan-furnished-image", "plan.jpg", "furnished", f"{P}/plan?style=furnished")]))
    a.append(asset("marine-model-cutaway", "model", None, "3D cutaway", f"{P}/model", [var("marine-model-cutaway-glb", "residence.glb", "cutaway", f"{P}/model")]))
    a.append(asset("marine-walkthrough", "walkthrough", None, "Walkthrough", f"{P}/walk", [var("marine-walkthrough-scene", "walk.glb", "scene", f"{P}/walk"),
                                                                                       var("marine-walkthrough-route", "route.json", "route", f"{P}/walk?auto=1", support=True),
                                                                                       var("marine-walkthrough-mask", "walkmap.png", "mask", f"{P}/walk", support=True),
                                                                                       var("marine-walkthrough-sky", "sky.jpg", "sky", f"{P}/walk", support=True)]))
    a.append(asset("marine-film", "film", None, "Marine film", f"{P}/film", [var("marine-film-1080p", "Marine-1080p.mp4", "1080p", f"{P}/film", downloadPagePath=f"{P}/downloads?file=Marine-1080p.mp4"),
                                                                           var("marine-film-720p", "Marine-720p.mp4", "720p", f"{P}/film", downloadPagePath=f"{P}/downloads?file=Marine-720p.mp4")]))
    a[-1]["posterRef"] = "marine-room-living-pano-poster"  # reused by reference, not a separate choice (brief 4.3)
    for aid, file in (("directory", "Marine_Start_Here.pdf"), ("interiors", "VV_Interio_Marine_Interiors.pdf"), ("details", "VV_Interio_Marine_Details.pdf"),
                      ("interactive-plan", "Marine_360_Plan.pdf"), ("measured-plan", "Marine_Plan.pdf")):
        pg = f"{P}/downloads?file={file}"
        a.append(asset(f"marine-pdf-{aid}", "pdf", None, INV[file].get("caption"), pg, [var(f"marine-pdf-{aid}-pdf", file, "pdf", pg)]))
    edit = ["living", "dining", "kitchen", "guest", "balcony", "master", "ensuite", "common"]  # film order (timeline.js)
    cues = [{"path": f"{P}/film", "t": 0}] + [{"path": f"{P}/film?room={r}" + (f"&part={p}" if p else ""), "t": 10 + 20 * i + o}
                                               for i, r in enumerate(edit) for p, o in (("", 0), ("s", 9), ("c", 13))] + [{"path": f"{P}/film?part=plan", "t": 170}]
    return {"schemaVersion": 2, "collection": "marine", "revision": 2, "provisional": True, "rooms": ROOMS, "assets": a, "filmCues": cues}


def validate(m):
    errs, ids, vids = [], set(), set()
    for x in m["assets"]:
        if x["assetId"] in ids:
            errs.append(f"duplicate assetId {x['assetId']}")
        ids.add(x["assetId"])
        if x["kind"] in ("pano", "image", "gallery") and x["roomId"] not in {r["roomId"] if isinstance(r, dict) else r for r in m["rooms"]}:
            errs.append(f"missing/unknown roomId on {x['assetId']}: {x['roomId']!r}")
        for v in x["variants"]:
            if vk(v) in vids:
                errs.append(f"duplicate variantId {vk(v)}")
            vids.add(vk(v))
            ref = INV.get(v["file"])
            if v.get("replaces") is None and ref and (ref["sha256"] != v["sha256"] or ref["bytes"] != v["bytes"]) and v["version"] == 1:
                errs.append(f"checksum mismatch {vk(v)} ({v['file']})")
    return errs


def plan_import(lib, m):
    """Returns the diff only. lib = {assetId: {libraryKey, revision, versions:{variantId:[...]}, assignments:[...]}}"""
    errs = validate(m)
    diff = {"new": [], "changed": [], "unchanged": 0, "stale": 0, "omitted_review": [], "rejected": errs}
    if errs:
        return diff
    for x in m["assets"]:
        cur = lib.get(x["assetId"])
        if not cur:
            diff["new"].append(x["assetId"])
            continue
        ch = []
        if m["revision"] < cur.get("revision", 0):  # replay of an older revision: ignored, never a downgrade
            diff["stale"] += 1
            continue
        for v in x["variants"]:
            old = cur["versions"].get(vk(v), [])
            last = old[-1] if old else None
            if last and (last["sha256"], last["bytes"], last["file"]) != (v["sha256"], v["bytes"], v["file"]):
                if v["version"] <= last["version"] or m["revision"] == cur.get("revision"):
                    diff["rejected"].append(f"conflicting revision: {vk(v)} changed under revision {m['revision']} / version {v['version']}")
                else:
                    ch.append(vk(v))
        if ch:
            diff["changed"].append({"assetId": x["assetId"], "variants": ch})
        else:
            diff["unchanged"] += 1
    diff["omitted_review"] = sorted(set(lib) - {x["assetId"] for x in m["assets"]})  # never auto-deleted
    if diff["rejected"]:
        diff["new"], diff["changed"] = [], []
    return diff


def apply(lib, m):  # in-memory only: keeps every earlier version and every assignment
    lib = copy.deepcopy(lib)
    for x in m["assets"]:
        cur = lib.setdefault(x["assetId"], {"libraryKey": f"exp:{x['assetId']}", "assignments": [], "versions": {}})
        if m["revision"] < cur.get("revision", 0):
            continue
        cur["revision"] = m["revision"]
        cur["pagePath"] = x["pagePath"]
        for v in x["variants"]:
            hist = cur["versions"].setdefault(vk(v), [])
            if not hist or (hist[-1]["sha256"], hist[-1]["file"]) != (v["sha256"], v["file"]):
                hist.append({k: v[k] for k in ("version", "file", "bytes", "sha256")} | {"pagePath": v["pagePath"], "revision": m["revision"]})
    return lib


def main():
    rep = {"label": "PROVISIONAL v2 (derived from v1 manifest; real v2 + JSON Schema not supplied)", "steps": []}
    m = json.load(open(ARGS.manifest)) if ARGS.manifest else provisional_v2()
    if ARGS.manifest:
        rep["label"] = f"REAL manifest {ARGS.manifest} (schemaVersion {m.get('schemaVersion')}, revision {m.get('revision')})"
    cues = m.get("filmCues") or next((x.get("cues") or [] for x in m["assets"] if x["kind"] == "film"), [])
    nfiles = len({v["file"] for x in m["assets"] for v in x["variants"]})
    rep["provisional_v2"] = {"assets": len(m["assets"]), "variants": sum(len(x["variants"]) for x in m["assets"]), "files": nfiles,
                             "supporting_files": sum(1 for x in m["assets"] for v in x["variants"] if v.get("support") or v.get("role") == "supporting"),
                             "roles": dict(__import__("collections").Counter(v.get("role") or ("supporting" if v.get("support") else "primary") for x in m["assets"] for v in x["variants"])),
                             "film_cues": len(cues), "rooms": len(m["rooms"]),
                             "unique_page_paths": len({v["pagePath"] for x in m["assets"] for v in x["variants"]} | {v["downloadPagePath"] for x in m["assets"] for v in x["variants"] if v.get("downloadPagePath")}
                                                      | {x["pagePath"] for x in m["assets"]} | {c.get("path") or c.get("pagePath") for c in cues}),
                             "bytes": sum(INV[f]["bytes"] for f in {v["file"] for x in m["assets"] for v in x["variants"]})}
    d = plan_import({}, m)
    rep["steps"].append({"step": "empty fixture", "expect": "41 new", "new": len(d["new"]), "changed": len(d["changed"]), "rejected": d["rejected"], "pass": len(d["new"]) == 41 and not d["rejected"]})
    lib = apply({}, m)
    lib["marine-room-living-pano"]["assignments"] = [{"kind": "tower", "target": "fixture-T1", "level": "minimal"}, {"kind": "flat", "target": "fixture-F1", "level": "minimal", "hidden": True}]
    d = plan_import(lib, m)
    rep["steps"].append({"step": "replay same revision", "expect": "0 new, 0 changed", "new": len(d["new"]), "changed": len(d["changed"]), "unchanged": d["unchanged"], "pass": not d["new"] and not d["changed"] and not d["rejected"]})
    m2 = copy.deepcopy(m)
    m2["revision"] = m["revision"] + 1
    nv = next(v for v in m2["assets"][0]["variants"] if vk(v).endswith("-night"))
    nv.update(version=2, sha256=hashlib.sha256(b"simulated new night image").hexdigest(), bytes=nv["bytes"] + 1, replaces=1)
    d = plan_import(lib, m2)
    lib2 = apply(lib, m2)
    hist = lib2["marine-room-living-pano"]["versions"]["marine-room-living-pano-night"]
    assert hist[0]["version"] == 1
    rep["steps"].append({"step": "new version of one night variant", "expect": "1 changed, assignments kept, old version retained", "changed": d["changed"], "new": len(d["new"]),
                         "assignments_after": lib2["marine-room-living-pano"]["assignments"], "night_versions_retained": [h["version"] for h in hist],
                         "pass": len(d["changed"]) == 1 and not d["new"] and lib2["marine-room-living-pano"]["assignments"] == lib["marine-room-living-pano"]["assignments"] and [h["version"] for h in hist] == [1, 2]})
    bad = {}
    b = copy.deepcopy(m); b["assets"].append(copy.deepcopy(b["assets"][1])); bad["duplicate id"] = b
    b = copy.deepcopy(m); b["assets"][2]["variants"][0]["sha256"] = "0" * 64; bad["checksum mismatch"] = b
    b = copy.deepcopy(m); v = b["assets"][0]["variants"][1]; v["sha256"] = "f" * 64; v["bytes"] += 7; v["replaces"] = 1; bad["conflicting revision (changed file, same version)"] = b
    b = copy.deepcopy(m); b["assets"][3]["roomId"] = None; bad["missing roomId"] = b
    for k, b in bad.items():
        d = plan_import(lib if "conflicting" in k else {}, b)
        rep["steps"].append({"step": f"reject: {k}", "rejected": d["rejected"], "new": len(d["new"]), "changed": len(d["changed"]), "pass": bool(d["rejected"]) and not d["new"] and not d["changed"]})
    # 001B: guest night chain n3.jpg → n3.v2.jpg (rev+1, replacement bytes) → n3.v3.jpg (rev+2, original bytes, new immutable name)
    G, K = "marine-room-guest-pano", "marine-room-guest-pano-night"
    lib_c = apply({}, m)
    lib_c[G]["assignments"] = [{"kind": "project", "target": "fixture-P1", "level": "minimal"}, {"kind": "flat", "target": "fixture-F7", "level": "minimal", "hidden": True}]
    orig = copy.deepcopy(next(v for x in m["assets"] if x["assetId"] == G for v in x["variants"] if vk(v) == K))
    revs, prev_files = [m], [orig["file"]]
    for step, (file, sha, nbytes) in enumerate([("n3.v2.jpg", hashlib.sha256(b"simulated replacement night").hexdigest(), orig["bytes"] + 123),
                                                ("n3.v3.jpg", orig["sha256"], orig["bytes"])], start=1):
        mn = copy.deepcopy(revs[-1])
        mn["revision"] = m["revision"] + step
        v = next(v for x in mn["assets"] if x["assetId"] == G for v in x["variants"] if vk(v) == K)
        v.update(file=file, sha256=sha, bytes=nbytes, version=orig["version"] + step, previousFiles=list(prev_files), replaces=orig["version"] + step - 1)
        d = plan_import(lib_c, mn)
        before = copy.deepcopy(lib_c)
        lib_c = apply(lib_c, mn)
        hist = lib_c[G]["versions"][K]
        same40 = all(lib_c[a]["versions"] == before[a]["versions"] for a in lib_c if a != G)
        links = {"pagePath": lib_c[G]["pagePath"], "stableVariantId": K, "variantPagePath": hist[-1]["pagePath"]}
        rp = plan_import(lib_c, mn)
        old = plan_import(lib_c, revs[0])
        rep["steps"].append({"step": f"guest night → {file} (revision {mn['revision']})", "changed": d["changed"], "unchanged": d["unchanged"], "new": len(d["new"]),
                             "versions_retained": [(h["version"], h["file"]) for h in hist], "assignments_after": lib_c[G]["assignments"], "links": links,
                             "replay_same_revision": {"changed": len(rp["changed"]), "new": len(rp["new"]), "rejected": rp["rejected"]},
                             "replay_revision_2": {"changed": len(old["changed"]), "stale_ignored": old["stale"], "rejected": old["rejected"]},
                             "pass": len(d["changed"]) == 1 and d["unchanged"] == 40 and not d["new"] and same40 and len(hist) == step + 1
                             and lib_c[G]["assignments"] == before[G]["assignments"] and links["variantPagePath"] == "/experience/marine/rooms/guest?light=night"
                             and not rp["changed"] and not rp["rejected"] and not old["changed"] and not old["rejected"]})
        revs.append(mn)
        prev_files.append(file)
    om = copy.deepcopy(m); om["assets"] = om["assets"][1:]
    d = plan_import(lib, om)
    rep["steps"].append({"step": "omitted asset", "expect": "flagged for review, never deleted", "omitted_review": d["omitted_review"], "pass": d["omitted_review"] == ["marine-room-living-pano"]})
    if not ARGS.manifest:
        json.dump(m, open("/app/memory/product/exp2/proofs/provisional_v2_manifest.json", "w"), indent=1)
    json.dump(rep, open("/app/memory/product/exp2/proofs/import_rehearsal.json", "w"), indent=1)
    print(json.dumps(rep["provisional_v2"]))
    for s in rep["steps"]:
        print("PASS" if s["pass"] else "FAIL", "|", s["step"], "|", {k: s[k] for k in s if k in ("new", "changed", "rejected", "night_versions_retained", "omitted_review")})


main()
