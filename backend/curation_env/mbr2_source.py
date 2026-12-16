"""MBR2 R2.4: free-licence sourcing for the held boards' open needs (curation env; local CLIP stays here, never in requirements.txt).
Pixabay, Openverse, Wikimedia only: their copies may be stored and composed into posters. Unsplash is not used for posters — its licence/API terms forbid
keeping copies (hotlink only), and a rendered board needs a stored copy. Never Pinterest or Google Images (no reuse licence).
Same automatic gates as pictures_job (licence, resolution, aspect, blur, watermark/text, people, not-a-room, duplicate) → new Candidates, then
visual contact sheets (mbr2_review.py). /root/vv-curation-venv/bin/python curation_env/mbr2_source.py [target_new]"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dotenv import load_dotenv  # noqa: E402

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
import pictures_job as J  # noqa: E402

JOB = "mbr2_src"
PROVIDERS = ["pixabay", "openverse", "wikimedia"]
# room class → queries, weighted by the Held tab's open needs (Bath 41 boards … Pooja 7); colour / material words reach the held styles' palettes
ROOMS = {
    "bath": ["modern bathroom interior", "luxury bathroom marble", "wooden bathroom vanity", "terracotta bathroom", "dark green bathroom", "japandi bathroom",
             "beige bathroom design", "pink bathroom interior"],
    "dining": ["dining room interior", "wooden dining table room", "luxury dining room", "rustic dining room", "scandinavian dining room", "dark dining room"],
    "master_bedroom": ["bedroom interior design", "cozy bedroom wood", "luxury bedroom interior", "beige bedroom", "bedroom terracotta", "bedroom plum"],
    "study": ["home office interior", "home library room", "study room bookshelf", "wooden desk home office", "reading room interior"],
    "living": ["living room interior", "living room sofa wood", "luxury living room", "boho living room rattan", "art deco living room"],
    "kids": ["kids bedroom interior", "children room design", "nursery room interior", "kids room pastel"],
    "balcony": ["balcony plants chair", "terrace garden seating", "balcony interior design", "veranda chairs plants"],
    "kitchen_l": ["kitchen interior wood", "modern kitchen interior", "kitchen cabinets green", "white kitchen interior"],
    "foyer": ["entryway interior", "hallway interior design", "entrance hall home", "foyer console table"],
    "pooja": ["pooja room", "home temple mandir", "puja room design"],
}


def plan():
    return [{"style": None, "room": r, "q": q, "short": q} for r, qs in ROOMS.items() for q in qs]


if __name__ == "__main__":
    orig = J.settings
    J.settings = lambda: {**orig(), "pre_approval": False}
    print(J.run(JOB, plan(), target_new=int(sys.argv[1]) if len(sys.argv) > 1 else 400, providers=PROVIDERS))
