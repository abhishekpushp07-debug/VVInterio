"""CONT1 gap fill (CTO ₹600 → cap ₹2,100): 22 false ceilings + 18 bedside tables from a proper matrix — every image a different layout / silhouette,
buildable materials, palette and room assigned independently of style. ONE call at a time, ledger checked before each; hard stop at ₹2,100.
Then the free steer + pHash look-alike check and one sheet per category (cont1/gap)."""
import asyncio
import io
import json
import os
import sys

sys.path.insert(0, "/app/backend")
from dotenv import load_dotenv  # noqa: E402

load_dotenv("/app/backend/.env")
from PIL import Image  # noqa: E402

import cont1_ai  # noqa: E402
import hj5  # noqa: E402
import pictures_quality as pq  # noqa: E402
from cont1_pilot import QA  # noqa: E402

OUT = "/app/memory/product/cont1/gap"
STOP, EST = 2100.0, 13.2
PAL = ["sage green and ivory", "soft navy and warm white", "muted terracotta and cream", "ivory and light oak", "walnut and soft grey", "warm grey and linen", "dusty rose and beige", "olive and natural wood"]
BASE = ("Photoreal interior photograph of a real upper-middle-class Indian 3 BHK apartment, {room}, normal room size and a normal 10 ft ceiling height. {hero} "
        "Buildable by a good local carpenter and false-ceiling contractor with laminate, wood veneer, PU paint, fluted MDF, cane, gypsum or POP and slim profile LED. "
        "Calm, elegant and liveable: colour palette {pal}, warm natural daylight, uncluttered styling. Not a hotel, not a palace: no chandelier, no heavy gold, no marble cladding. "
        "No people, no text, no logos, no watermark.")
CEIL = ["a simple perimeter cove with a hidden warm profile LED", "a single-step tray ceiling with a soft cove", "a double-step layered tray ceiling", "a shallow coffered grid in gypsum",
        "linear wood-veneer battens across the centre of a white ceiling", "three slim wooden rafter beams in veneer", "a floating rectangular gypsum island panel with a shadow gap",
        "a grid of wood-veneer ceiling panels with fine grooves", "a POP border with one slim brass inlay line", "a circular recess over the dining table with a cove",
        "thin linear profile-light lines set into a flat gypsum ceiling", "a partial false ceiling bulkhead only over the TV wall", "a wood-veneer panel over the bed that wraps down the headboard wall",
        "a cove around a rectangular fluted MDF centre panel", "a criss-cross of shallow V-grooves in POP", "a perimeter drop hiding the curtain track, with a cove",
        "a small square tray with wooden beading over the mandir", "a woven cane panel inset in a wooden ceiling frame", "a recessed black track-light channel in gypsum",
        "a two-level ceiling separating the dining zone from the living zone", "a wooden frame border with a white centre panel", "a minimal flat ceiling with a slim shadow-gap border and spotlights"]
CROOM = ["living room", "master bedroom", "dining room", "entrance foyer", "puja corner with a simple wooden mandir", "premium kids bedroom (elegant, not cartoonish)", "guest bedroom", "study"]
CROOM_FOR = {9: "dining room", 11: "living room", 12: "master bedroom", 16: "puja corner with a simple wooden mandir", 19: "living and dining room"}
SIDE = ["a fluted MDF front in PU paint with two drawers", "a cane-panel door in a teak frame", "an open shelf over one drawer on slim tapered legs, oak veneer",
        "a floating wall-hung single drawer with a soft under-glow", "a rounded pill-shaped body in matte laminate", "a waterfall-edge walnut-veneer box", "a tambour slatted sliding front",
        "a wooden box with a honed travertine top only", "two-tone: veneer frame and PU-painted drawers, three drawers", "an open C-shaped frame", "a fabric-wrapped front with a thin brass trim",
        "a ribbed half-round front", "a built-in ledge that is part of the headboard panel", "an arched open niche over a drawer", "mid-century splayed legs in teak veneer",
        "rattan-woven drawer fronts", "a solid plinth-base block with a leather pull", "a clear glass top on a slim wooden frame with a lower shelf"]
SROOM = ["master bedroom", "guest bedroom", "parents' bedroom", "premium teen bedroom (elegant, not cartoonish)"]


def matrix():
    rows = [("ceiling", i, CROOM_FOR.get(i, CROOM[(i * 3) % len(CROOM)]), f"The false ceiling is the hero: {c}. A wide shot angled slightly upward so the ceiling is clearly visible.",
             PAL[(i * 5 + 2) % len(PAL)]) for i, c in enumerate(CEIL)]
    rows += [("bedside", i, SROOM[(i * 3) % len(SROOM)], f"Close, hero-forward framing: a bedside table with {s} fills the foreground, sharply in focus, "
              "with a lamp and one or two decor pieces; the bed is partly visible.", PAL[(i * 3 + 1) % len(PAL)]) for i, s in enumerate(SIDE)]
    return rows


async def main():
    os.makedirs(OUT, exist_ok=True)
    cont1_ai.CAP = STOP
    path = f"{OUT}/gap.json"
    done = json.load(open(path)) if os.path.exists(path) else {}
    for cat, i, room, hero, pal in matrix():  # one at a time, ledger checked before each call
        pid = f"{cat}_{i + 1}"
        if pid in done:
            continue
        if await cont1_ai.spent() + EST > STOP:
            print("stop: ₹2,100", flush=True)
            break
        prompt = BASE.format(room=room, hero=hero, pal=pal)
        try:
            data = await cont1_ai.gen(prompt, "gpt-image-2")
        except Exception as e:
            done[pid] = {"id": pid, "cat": cat, "prompt": prompt, "error": str(e)[:200]}
            json.dump(done, open(path, "w"), indent=1)
            continue
        im = Image.open(io.BytesIO(data)).convert("RGB")
        qa = await cont1_ai.look(data, QA, kind="cont1_qa")
        why = [k for k in ("text_or_watermark", "person", "distorted_object") if qa.get(k) is True] + (["short side < 1024"] if min(im.size) < 1024 else [])
        im.save(f"{OUT}/{pid}.png")
        done[pid] = {"id": pid, "cat": cat, "model": "gpt-image-2", "prompt": prompt, "cell": hero.split(": ", 1)[-1][:90], "room": room, "palette": pal, "size": list(im.size), "qa": qa,
                     "dropped": why, "label": cont1_ai.LABEL, "status": "hidden"}
        json.dump(done, open(path, "w"), indent=1)
        print(pid, why or "ok", await cont1_ai.spent(), flush=True)
    for cat in ("ceiling", "bedside"):
        keep = []
        for r in [r for r in done.values() if r["cat"] == cat and r.get("size")]:
            if r["dropped"]:
                continue
            ph = pq.phash(Image.open(f"{OUT}/{r['id']}.png"))
            twin = next((k for k in keep if pq.hamming(k["phash"], ph) <= 10), None)
            if twin:
                r["dropped"] = [f"looks like {twin['id']}"]
                continue
            keep.append({**r, "phash": ph})
        tiles = []
        for n, r in enumerate(keep, 1):
            b = io.BytesIO()
            Image.open(f"{OUT}/{r['id']}.png").convert("RGB").save(b, "JPEG", quality=85)
            tiles.append((n, b.getvalue(), f"{r['id']} {r['palette'].split(' and ')[0][:10]}"))
        hj5.sheet(tiles, f"{OUT}/sheet_{cat}_gap.png")
        json.dump([{"tile": n, **{k: r[k] for k in ("id", "cell", "room", "palette", "size", "qa")}} for n, r in enumerate(keep, 1)], open(f"{OUT}/sheet_{cat}_gap.json", "w"), indent=1)
        print(cat, "on sheet", len(keep), "dropped", [(r["id"], r["dropped"]) for r in done.values() if r["cat"] == cat and r.get("dropped")], flush=True)
    json.dump(done, open(path, "w"), indent=1)
    print("spent", await cont1_ai.spent())


if __name__ == "__main__":
    asyncio.run(main())
