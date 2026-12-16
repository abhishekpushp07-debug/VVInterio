"""ASSET1 exports for the Experience team: option-type vocabulary, the clearance rules the fit engine really uses, a sample master-bedroom card.
python scripts/asset1_exports.py  → /app/memory/product/asset1/"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import eng0_fit as F  # noqa: E402

OUT = "/app/memory/product/asset1"
MM = 304.8
mm = lambda f: round(f * MM)  # noqa: E731


def option_types():
    t = []
    for k, (w, l) in F.BEDS.items():
        t += [{"optionType": f"bed.{k}", "category": "Beds", "room": "bedroom", "mattress_mm": [mm(w), mm(l)], "frames": {b: {"extra_mm": [mm(a), mm(c)], "levels": list(lv)} for b, (a, c, lv) in F.BED_TYPES.items()}}]
    t += [{"optionType": f"wardrobe.{n.replace(' ', '-')}.{mm(w)}", "category": "Wardrobes", "room": "bedroom", "W_mm": mm(w), "D_mm": mm(2.0), "H_mm": mm(7.5)} for n, w in F.WARDROBES]
    t += [{"optionType": f"ceiling.{n.replace(' ', '-')}", "category": "False ceiling", "room": "any", "levels": list(lv), "min_area_sqft": a or 0, "fallback": fb} for n, lv, a, fb in F.CEILINGS]
    t += [{"optionType": f"sofa.{n.replace(' ', '-')}", "category": "Sofa", "room": "living", "W_mm": mm(w), "D_mm": mm(d)} for n, w, d in F.SOFAS]
    t += [{"optionType": f"dining.{x[0].replace(' ', '-')}", "category": "Dining", "room": "dining", "W_mm": mm(x[1]), "D_mm": mm(x[2])} for x in F.DINING]
    t += [{"optionType": f"study.{x[0].replace(' ', '-')}", "category": "Study", "room": "bedroom / study", "W_mm": mm(x[1]), "D_mm": mm(x[2])} for x in F.STUDY]
    t += [{"optionType": f"pooja.{x[0].replace(' ', '-')}", "category": "Pooja", "room": "living / pooja", "W_mm": mm(x[1]), "D_mm": mm(x[2]), "H_mm": mm(x[3])} for x in F.POOJA]
    t += [{"optionType": f"kitchen.{s}", "category": "Kitchen", "room": "kitchen", "counter_D_mm": mm(2.0), "counter_H_mm": mm(3.0)} for s in ("straight", "L-shaped", "parallel", "U-shaped")]
    t += [{"optionType": "tv-unit", "category": "TV unit", "room": "living", "W_mm": mm(6.0), "viewing_distance_mm": mm(7.0)},
          {"optionType": "crockery-bar", "category": "Crockery / bar", "room": "dining"},
          {"optionType": "coffee-table", "category": "Sofa", "room": "living", "W_mm": mm(4.0), "D_mm": mm(2.0), "gap_to_sofa_mm": mm(1.5)}]
    return {"source": "backend/eng0_fit.py (fit engine constants)", "size_classes": {"S": "room ≤ 120 sq ft", "M": "121–180 sq ft", "L": "> 180 sq ft", "rule": "a picture's size class must be ≤ the room's (fit.room_band)"},
            "categories_by_room": {k: [c for c, _ in v] for k, v in F.CATS.items()}, "optionTypes": t}


def clearance():
    R = lambda name, v, used, note="": {"rule": name, "engine_mm": v, "used_for": used, **({"note": note} if note else {})}  # noqa: E731
    rules = [R("walkway (bed long sides)", mm(F.SIDE), "both long sides of a bed; one side may go to the wall when nothing else fits (relaxed rule, said in the spec line)"),
             R("bed foot", mm(F.FOOT), "foot of the bed"),
             R("front of units", mm(F.FRONT), "wardrobes (hinged and sliding alike), TV unit, crockery, pooja, study chair space, kitchen counters"),
             R("dining chair pull-back", mm(F.FRONT), "each side of the table that has chairs"),
             R("door swing (inward)", "door width (square)", "an inward door keeps a clear square as deep as the door is wide"),
             R("door / opening access (outward or open)", mm(F.FRONT), "in front of outward doors and openings"),
             R("kitchen counter gap (aisle)", mm(F.FRONT), "counters need 762 mm in front; the parallel aisle is the reported 'working aisle'"),
             R("drawer pull-out", "not yet in engine", "—"),
             R("hinged wardrobe = swing + 300", "not yet in engine", "—", "hinged and sliding both use the 762 mm front rule"),
             R("Comfortable / Tight / Not workable bands", "not yet in engine", "—", "the engine is pass / fail at the thresholds above; no Tight band")]
    indicative = [("walkway ≥ 900 (tight 750–899)", "engine 610 mm at bed sides and 762 mm front of units, pass/fail, no tight band"),
                  ("bed side ≥ 600", "engine 610 mm (2′0″) — matches within 10 mm"),
                  ("sliding wardrobe front ≥ 600", "engine 762 mm (2′6″) — engine is stricter"),
                  ("hinged = swing + 300", "not in engine — hinged uses the same 762 mm front"),
                  ("drawer = depth + 300", "not in engine"),
                  ("counter gap ≥ 1000 (tight 900–999)", "engine 762 mm in front of counters — engine is looser"),
                  ("dining edge to wall ≥ 750", "engine 762 mm chair pull-back — matches within 12 mm")]
    return {"source": "backend/eng0_fit.py SIDE / FOOT / FRONT + zones() + walkways()", "units": "mm (engine works in feet: 1 ft = 304.8 mm)",
            "rules": rules, "differences_from_indicative": [{"indicative": a, "engine": b} for a, b in indicative]}


def sample():
    L, W = 10 + 1 / 12, 12 + 5 / 12  # Marine master bedroom 10′1″ × 12′5″ (rooms.json / manifest v2)
    room = {"L": L, "W": W, "openings": []}
    boxes = F.bed_fit(room, "queen", "upholstered", ("2-door sliding", 6.0)) or F.bed_fit(room, "queen", "upholstered", ("2-door sliding", 6.0), relaxed=True)
    bad, mins = F.walkways(room, boxes)
    items = [{"itemId": f"i{n + 1}", "optionType": {"bed": "bed.queen", "wardrobe": "wardrobe.2-door-sliding.1829"}.get(b["kind"], b["kind"]), "W": mm(b["w"]), "D": mm(b["d"]), "H": mm(b["h"]),
              "x": mm(b["x"]), "y": mm(b["y"]), "rotation": 0, "mountHeight": 0,
              "openingZones": [{"side": s, "depth": 0, "label": "sliding doors: no sweep (front use zone applies)"} for s in b["needs"]] if b["kind"] == "wardrobe" else [],
              "useZones": [{"side": s, "depth": mm(v)} for s, v in b["needs"].items()], "finish": "oak veneer"} for n, b in enumerate(x for x in boxes if x["kind"] in ("bed", "wardrobe"))]
    items.append({"itemId": f"i{len(items) + 1}", "optionType": "bedside-table", "W": 450, "D": 400, "H": 550, "x": 0, "y": items[0]["y"] + items[0]["D"], "rotation": 0, "mountHeight": 0,
                  "openingZones": [{"side": "front", "depth": 400, "label": "drawer pull-out (not yet in engine)"}], "useZones": [], "finish": "oak"})
    card = {"assetId": "marine-room-master-sample", "source": "experience", "collection": "marine", "kind": "pano", "roomType": "master", "level": "minimal",
            "credit": "VV Interio · Marine", "licence": "VV Interio internal",
            "room": {"L": mm(L), "W": mm(W), "H": 3048, "openings": []}, "items": items,
            "captureNotes": "Worked example. Openings are not in rooms.json yet, so no door clear zone is drawn. The bed and wardrobe positions come from the fit engine (bed_fit); the bedside table is illustrative: it sits at the head end of the north walkway, against the head wall (the engine does not model bedside tables yet)."}
    spacing = {"engine": "eng0_fit.walkways", "pass": not bad, "violations": bad,
               "gaps": [{"item": m["box"], "side": m["side"], "gap_mm": mm(m["gap"]), "need_mm": mm(m["need"]), "result": "Comfortable" if m["gap"] >= m["need"] else "Not workable"} for m in mins],
               "note": "The engine is pass/fail; 'Comfortable' = meets the engine threshold. A Tight band is not yet in engine."}
    measure = {"assetId": card["assetId"], "rows": [{"itemId": "i1", "basis": "nos", "quantity": 1, "spec": "queen bed, upholstered headboard"},
                                                    {"itemId": "i2", "basis": "sqft", "quantity": round(6.0 * 7.5, 1), "spec": "2-door sliding wardrobe, 6′ × 7′6″ shutter face"},
                                                    {"itemId": "i3", "basis": "nos", "quantity": 2, "spec": "bedside table with one drawer"},
                                                    {"itemId": "ceiling", "basis": "rft", "quantity": round(2 * (L + W), 1), "spec": "peripheral cove, perimeter run"}]}
    return {"card": card, "spacing": spacing, "private_measure": measure}


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for n, f in (("vv_option_types.json", option_types), ("vv_clearance_rules.json", clearance), ("sample_room_master.json", sample)):
        json.dump(f(), open(f"{OUT}/{n}", "w"), indent=1, ensure_ascii=False)
        print(n, "ok")
