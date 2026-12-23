"""CONT1 scale (CEO-approved prompts, gpt-image-2 only): 35 bedside tables, 30 false ceilings, 25 beds; hard stop at ₹1,400 CONT1 total.
QA drops as the pilot. One numbered contact sheet + JSON per category; nothing is published until the CEO picks."""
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
from cont1_pilot import BASE, QA  # noqa: E402

OUT = "/app/memory/product/cont1/scale"
STOP = 1400.0
PAL = ["sage green and ivory", "navy and brass", "terracotta and cream", "ivory and gold", "walnut and black", "emerald and brass", "dusty rose and walnut", "charcoal and warm grey"]
VIEW = ["a window view of green treetops", "a window view of city towers", "sheer curtains and soft daylight", "a balcony door with plants"]
BEDSIDE = ["fluted walnut", "natural cane-front teak", "dark wood with fine brass inlay", "bone and mother-of-pearl inlay", "white marble top on a bronze frame", "honed travertine",
           "high-gloss lacquer", "boucle-wrapped", "floating wall-hung oak", "curved pill-shaped", "two-tone walnut and beige lacquer", "sculpted solid-wood legs"]
CEIL = [("cove", "a gypsum false ceiling with a deep perimeter cove and hidden warm LED"), ("coffered", "a coffered false ceiling with a grid of recesses and slim brass trim"),
        ("wooden rafter", "a wooden rafter false ceiling with walnut beams"), ("curved", "a curved, organic layered false ceiling with a hidden glow"),
        ("back-lit", "a back-lit stretch-fabric centre panel framed by a gypsum border"), ("panelled", "a panelled wood-veneer false ceiling with fine grooves"),
        ("POP brass", "a POP false ceiling with fine brass inlay lines"), ("layered tray", "a layered tray false ceiling with two stepped levels and cove light")]
CROOM = ["living room", "master bedroom", "dining room", "entrance foyer", "puja / mandir corner with a carved wooden mandir", "premium kids bedroom (elegant, not cartoonish)"]
BEDS = ["a tall channel-tufted upholstered headboard", "a wingback upholstered headboard", "a woven cane headboard", "a slim metal-frame canopy with sheer drapes",
        "a full-height panelled wall headboard with integrated lights", "a low upholstered platform base and wide padded headboard", "a curved arched headboard",
        "a stitched leather headboard", "a boucle-wrapped rounded headboard", "a carved Indian-contemporary solid-wood headboard"]


def plans():
    out = []
    for i in range(35):
        m, p = BEDSIDE[i % len(BEDSIDE)], PAL[(i * 3) % len(PAL)]
        out.append(("bedside", i, "master bedroom" if i % 3 else "guest bedroom",
                    f"Close, hero-forward framing: a {m} bedside table fills the foreground, sharply in focus, with a lamp and two or three decor pieces; the bed is partly visible. "
                    f"Palette: {p}; {VIEW[i % len(VIEW)]}."))
    for i in range(30):
        s, d = CEIL[i % len(CEIL)]
        out.append(("ceiling", i, CROOM[i % len(CROOM)], f"The false ceiling is the hero: {d}. A wide shot angled slightly upward so the whole ceiling is clearly visible. "
                    f"Palette: {PAL[(i * 5) % len(PAL)]}; {VIEW[i % len(VIEW)]}."))
    for i in range(25):
        out.append(("bed", i, "master bedroom" if i % 4 else "guest bedroom", f"The bed is the hero, fully visible: a king bed with {BEDS[i % len(BEDS)]}, layered linen and cushions, "
                    f"a rug and a bedside lamp. Palette: {PAL[(i * 7 + 1) % len(PAL)]}; {VIEW[i % len(VIEW)]}."))
    return out


SEM = asyncio.Semaphore(3)


async def one(cat, i, room, hero, done):
    pid = f"{cat}_{i + 1}"
    if pid in done:
        return done[pid]
    async with SEM:
        if await cont1_ai.spent() + 14 > STOP:
            return {"id": pid, "cat": cat, "skipped": "₹1,400 stop"}
        prompt = BASE.format(room=room, hero=hero)
        try:
            data = await cont1_ai.gen(prompt, "gpt-image-2")
        except Exception as e:
            return {"id": pid, "cat": cat, "prompt": prompt, "error": str(e)[:200]}
    im = Image.open(io.BytesIO(data)).convert("RGB")
    qa = await cont1_ai.look(data, QA, kind="cont1_qa")
    why = [k for k in ("text_or_watermark", "person", "distorted_object") if qa.get(k) is True] + (["short side < 1024"] if min(im.size) < 1024 else [])
    im.save(f"{OUT}/{pid}.png")
    r = {"id": pid, "cat": cat, "model": "gpt-image-2", "prompt": prompt, "size": list(im.size), "qa": qa, "dropped": why, "label": cont1_ai.LABEL, "status": "hidden"}
    done[pid] = r
    json.dump(done, open(f"{OUT}/scale.json", "w"), indent=1)
    return r


async def main():
    os.makedirs(OUT, exist_ok=True)
    done = json.load(open(f"{OUT}/scale.json")) if os.path.exists(f"{OUT}/scale.json") else {}
    res = await asyncio.gather(*[one(*p, done) for p in plans()])
    for cat in ("bedside", "ceiling", "bed"):
        rows = [r for r in res if r["cat"] == cat and r.get("size")]
        ok = [r for r in rows if not r["dropped"]]
        hj5.sheet([(n, open(f"{OUT}/{r['id']}.png", "rb").read(), f"{r['id']} p{r['qa'].get('photoreal')} pr{r['qa'].get('premium')}") for n, r in enumerate(ok, 1)], f"{OUT}/sheet_{cat}.png")
        json.dump([{"tile": n, **{k: r[k] for k in ("id", "prompt", "size", "qa")}} for n, r in enumerate(ok, 1)], open(f"{OUT}/sheet_{cat}.json", "w"), indent=1)
        print(cat, "made", len(rows), "passed", len(ok), "dropped", [(r["id"], r["dropped"]) for r in rows if r["dropped"]], "errors", sum(1 for r in res if r["cat"] == cat and r.get("error")),
              "skipped", sum(1 for r in res if r["cat"] == cat and r.get("skipped")), flush=True)
    print("spent", await cont1_ai.spent())


if __name__ == "__main__":
    asyncio.run(main())
