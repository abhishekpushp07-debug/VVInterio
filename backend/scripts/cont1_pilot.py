"""CONT1 AI pilot: 6 False ceilings, 6 Bedside tables (styled premium bedrooms), 6 Beds (styled rooms). gpt-image-1 vs Nano Banana, alternating.
Drops text / watermark / person / distortion / short side < 1024 (REQ-2759). Saved to cont1/pilot only — hidden until the CEO approves."""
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

OUT = "/app/memory/product/cont1/pilot"
BASE = ("Photoreal interior photograph of a premium upper-middle-class Indian apartment, {room}. {hero} Soft natural daylight with warm accent lighting, "
        "high-end architectural interiors photography, realistic materials and proportions, sharp focus, magazine quality. No people, no text, no letters, no logos, no watermark.")
SETS = {
    "ceiling": ("The false ceiling is the hero: a wide shot angled slightly upward so the whole ceiling design is clearly visible.", [
        ("living room", "Gypsum false ceiling with a deep perimeter cove and hidden warm LED strip, recessed spotlights."),
        ("dining room", "Coffered false ceiling with a grid of square recesses, a slim brass trim and a statement pendant over the table."),
        ("master bedroom", "Wooden rafter false ceiling: walnut-finish beams over a white ceiling, warm cove light along the edges."),
        ("entrance foyer", "Curved, flowing false ceiling with soft organic layered curves and a hidden glow."),
        ("living room", "Back-lit stretch-fabric centre panel glowing evenly, framed by a gypsum border with a thin shadow gap."),
        ("master bedroom", "Panelled false ceiling: rectangular wood-veneer panels with fine grooves and a recessed cove border."),
    ]),
    "bedside": ("A styled premium bedroom; the bedside table is the hero in the foreground, sharply in focus, with a lamp and a few decor pieces; the bed is partly visible.", [
        ("master bedroom", "Fluted walnut bedside table with a rounded top and brass pull."),
        ("master bedroom", "Bedside table in dark wood with fine brass inlay lines, two drawers."),
        ("guest bedroom", "Natural cane-front bedside table in teak with a curved frame."),
        ("master bedroom", "Bedside table with a white Italian marble top on a slim bronze frame."),
        ("master bedroom", "Floating wall-hung bedside table in oak with a hidden drawer and an under-glow."),
        ("master bedroom", "Curved, pill-shaped bedside table in two-tone lacquer, beige and walnut."),
    ]),
    "bed": ("A styled premium bedroom; the bed is the hero, fully visible, with layered linen and cushions, a rug and a bedside lamp.", [
        ("master bedroom", "King bed with a tall channel-tufted upholstered headboard in sage velvet."),
        ("master bedroom", "Wingback upholstered bed in ivory boucle with a sculpted headboard."),
        ("guest bedroom", "Teak bed with a woven cane headboard and rounded corners."),
        ("master bedroom", "Slim brass-frame canopy bed with sheer linen drapes."),
        ("master bedroom", "Bed set against a full-height wall of walnut panelled headboard with integrated side lights."),
        ("master bedroom", "Low upholstered platform bed in taupe with a wide padded headboard."),
    ]),
}
MODELS = ["gpt-image-2", "gemini-3.1-flash-image-preview"]
QA = ('Check this AI interior render. JSON only: {"text_or_watermark": bool, "person": bool, "distorted_object": bool (warped / melted / impossible furniture), '
      '"hero_clear": bool, "photoreal": 1-10, "premium": 1-10}')
SEM = asyncio.Semaphore(3)


async def one(cat, i, room, hero, lead):
    model = MODELS[i % 2]
    prompt = BASE.format(room=room, hero=f"{hero} {lead}")
    async with SEM:
        try:
            data = await cont1_ai.gen(prompt, model)
        except Exception as e:
            return {"id": f"{cat}_{i + 1}", "cat": cat, "model": model, "prompt": prompt, "error": str(e)[:200]}
    im = Image.open(io.BytesIO(data)).convert("RGB")
    qa = await cont1_ai.look(data, QA, kind="cont1_qa")
    why = [k for k in ("text_or_watermark", "person", "distorted_object") if qa.get(k) is True] + (["short side < 1024"] if min(im.size) < 1024 else [])
    pid = f"{cat}_{i + 1}"
    im.save(f"{OUT}/{pid}.png")
    return {"id": pid, "cat": cat, "model": model, "prompt": prompt, "size": list(im.size), "qa": qa, "dropped": why, "label": cont1_ai.LABEL, "status": "hidden"}


async def main():
    os.makedirs(OUT, exist_ok=True)
    old = {r["id"]: r for r in json.load(open(f"{OUT}/pilot.json"))} if os.path.exists(f"{OUT}/pilot.json") else {}
    jobs = [one(cat, i, room, hero, lead) for cat, (lead, items) in SETS.items() for i, (room, hero) in enumerate(items) if not (old.get(f"{cat}_{i + 1}") or {}).get("size")]
    new = {r["id"]: r for r in await asyncio.gather(*jobs)}
    res = [new.get(k) or old[k] for k in [f"{c}_{i + 1}" for c, (_, items) in SETS.items() for i in range(len(items))] if k in new or k in old]
    json.dump(res, open(f"{OUT}/pilot.json", "w"), indent=1)
    tiles = [(n, open(f"{OUT}/{r['id']}.png", "rb").read(), f"{r['id']} {'GPT' if r['model'].startswith('gpt') else 'NB'}{' DROP<1024' if 'short side < 1024' in (r.get('dropped') or []) else ' DROP' if r.get('dropped') else ''} p{r['qa'].get('photoreal')}")
             for n, r in enumerate([r for r in res if not r.get("error")], 1)]
    hj5.sheet(tiles, f"{OUT}/pilot_sheet.png")
    print(json.dumps([{k: r.get(k) for k in ("id", "model", "size", "dropped", "error")} for r in res]), "spent", await cont1_ai.spent())


if __name__ == "__main__":
    asyncio.run(main())
