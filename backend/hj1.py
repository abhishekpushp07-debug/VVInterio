"""HJ1 — collect 500 Home Jewels (decor pictures): sources → staging → size → sha/pHash dedupe → free pre-filter → AI check (switch `hj`, ₹1,000 cap shared with HJ2) → fit → quota → variants."""
import asyncio
import contextlib
import hashlib
import io
import json
import os
import re
import threading
import time
import uuid
from typing import List, Literal, Optional

from fastapi import APIRouter, Depends
from PIL import Image, ImageStat
from pydantic import BaseModel
from starlette.concurrency import run_in_threadpool

import paid_ai
from core import AppError, db, now_iso
from routes_studio import roles_only

router = APIRouter(prefix="/api/hj", tags=["Home Jewels (HJ1)"])
owner = roles_only(["Owner"], "Only the Owner can run Home Jewels")
reviewer = roles_only(["Owner", "Designer"], "Only the Owner or a Designer can review Home Jewels")

CAP_INR = 1000.0  # shared HJ1 + HJ2
AIM_INR = 850.0  # HJ2: collection stops at ₹850 cumulative, keeping ≥ ₹100 for tagging
MODEL = "gemini-2.5-flash"
PRICE_USD = (0.30, 2.50)  # per 1M tokens in / out (estimate)
USD_INR = 88.0
TARGET, MIN_READY, KEEP = 25, 20, 30
MIN_LONG, MIN_SHORT = 1200, 800

CATS = [  # (key, name, search terms) — decor only; nothing from PROD1 furniture categories or WoA boards
    ("jhoomar", "Jhoomar / Chandelier", ["chandelier", "ceiling chandelier", "chandelier lighting", "chandelier interior design", "elegant chandelier", "chandelier dining table", "chandelier hallway", "chandelier light", "crystal chandelier interior", "brass chandelier living room", "jhoomar chandelier", "modern chandelier dining room", "chandelier apartment ceiling", "gold chandelier bright room", "chandelier white ceiling", "chandelier living room home", "crystal pendant chandelier", "chandelier bedroom"]),
    ("pendant", "Pendant lights", ["pendant lights dining table", "hanging lamp living room", "hanging light bulb interior", "rattan pendant", "industrial pendant", "modern hanging lamp", "lamp hanging from ceiling", "pendant light interior design", "pendant light dining", "rattan pendant lamp interior", "brass pendant lamp", "pendant lamp kitchen island", "glass pendant light", "woven pendant lamp", "pendant light bedroom", "pendant lamps over table", "ceramic pendant light", "pendant light white ceiling"]),
    ("lamps", "Table & floor lamps", ["table lamp interior", "lamp living room", "lamp bedroom", "lamp light home", "floor lamp living room", "ceramic lamp", "desk lamp home", "cozy lamp", "table lamp interior", "floor lamp living room", "ceramic table lamp", "bedside lamp", "linen lamp shade", "arc floor lamp", "lamp on side table", "lamp on nightstand", "table lamp sofa", "lamp reading corner"]),
    ("sconces", "Wall sconces", ["wall sconce light", "brass wall lamp", "wall light interior", "bedroom wall lamp", "modern wall sconce", "plug in wall light", "wall lamp living room", "sconce bedside", "wall mounted lamp", "rattan wall lamp", "wall light bedroom", "gold wall sconce", "sconce mirror", "wall lamp hallway"]),
    ("vases", "Vases", ["ceramic vase flowers interior", "brass vase decor", "vase on shelf", "flower vase table", "minimal vase dried flowers", "terracotta vase interior", "vase of flowers on table", "glass vase flowers", "vase sideboard", "white vase flowers"]),
    ("mirrors", "Mirrors", ["wall mirror interior", "mirror decor", "mirror hallway", "round mirror bathroom", "mirror reflection living room", "decorative mirror", "mirror on wall", "bedroom mirror decor", "decorative wall mirror", "round mirror interior", "arch mirror console", "mirror bedroom wall", "rattan mirror", "full length mirror home", "mirror above console", "mirror living room", "gold mirror wall", "oval mirror"]),
    ("clocks", "Wall clocks", ["wall clock", "clock interior", "clock on shelf", "vintage clock wall", "wooden wall clock", "kitchen wall clock", "clock decor", "round wall clock", "wall clock interior", "wooden wall clock", "vintage wall clock", "modern wall clock living room", "round clock wall", "minimal clock wall", "clock on wall home", "decorative clock", "clock living room", "clock above sofa"]),
    ("wall_art", "Wall art", ["framed wall art living room", "canvas painting wall interior", "gallery wall frames", "abstract art living room wall", "framed print bedroom", "art above sofa", "painting on wall home", "art print wall", "framed art interior", "poster frame wall living room"]),
    ("wall_plates", "Wall plates", ["decorative plates on wall", "plates hanging on wall", "wall plate decor", "ceramic wall decor", "porcelain plate wall", "plate wall kitchen", "handpainted ceramic plate", "decorative plate", "decorative wall plates", "plates on wall decor", "ceramic plates wall", "blue white plates wall", "hanging plates decor", "decorative plate collection", "ceramic plate decor", "painted plate", "decorative plates display", "plate art"]),
    ("wall_shelves", "Wall shelves & niches", ["wall shelf", "floating shelf", "shelf decor plants", "shelving living room", "bookshelf wall", "shelves styling", "kitchen shelf", "wooden shelves wall", "floating wall shelf decor", "wall niche decor", "wall shelf books plants", "wall shelf decor living room", "open shelves styling", "wooden shelf vase", "shelf with plants", "floating shelves bedroom", "shelf decor vase books", "kitchen open shelf decor"]),
    ("brass_urli", "Brass & urli decor", ["brass decor", "brass bowl flowers", "floating flowers bowl", "brass candle holder", "brass statue decor", "copper pot decor", "brass vessel", "indian brass decor", "brass urli flowers", "brass decor home", "brass bowl flowers floating", "brass lamp decor", "brass pot decor", "copper brass vessel home", "brass bowl", "brass decor table", "brass vase", "brass ornament home"]),
    ("diyas", "Diyas & Candle Stands", ["diya", "diwali lamps", "candles table decor", "candle holder", "tealight candles", "festival lights home", "candles living room", "lantern candle", "diya lamp", "candle holder decor", "brass candle stand", "clay diya", "tea light holder", "candles home decor", "diwali diya", "oil lamp decor", "candle holder table", "candle lantern home"]),
    ("planters", "Planters & indoor plants", ["indoor plant pot interior", "monstera pot living room", "ceramic planter indoor", "houseplant pot shelf", "snake plant pot", "plant stand indoor", "potted plant living room", "plant pot table", "fiddle leaf fig pot", "succulent pot"]),
    ("trays", "Trays & bowls", ["decorative tray coffee table", "decorative bowl table", "wooden tray decor", "serving tray decor", "marble tray", "brass tray decor", "tray with candles", "coffee table tray styling", "tray with vase and candles", "ceramic bowl decor"]),
    ("frames", "Photo frames", ["picture frames wall", "gallery wall frames", "photo wall living room", "frame on shelf", "family pictures wall", "framed photograph table", "picture frame home", "photo frames on wall", "photo frames on shelf", "picture frame table", "photo frame wall", "family photo frame", "framed photos sideboard", "photo frame decor", "photo frame on desk", "framed family photo", "frames on dresser", "wooden photo frame"]),
    ("candles", "Candles & Candle Holders", ["candle holder interior", "pillar candles table", "brass candle stand", "candles coffee table styling"]),  # HJ5 (Pinterest boards)
    ("sculptures", "Sculptures & Showpieces", ["sculpture living room", "brass sculpture decor", "stone sculpture shelf", "showpiece console table"]),  # HJ5
    ("bookends", "Bookends & Showpieces", ["bookshelf decor", "books and vase", "shelf decor", "decorative objects", "sculpture decor home", "ornament shelf", "figurine", "coffee table books decor", "bookends shelf", "decorative objects shelf", "sculpture object shelf decor", "books shelf decor objects", "ceramic sculpture decor", "shelf styling objects", "shelf ornaments", "decor objects table", "ceramic figurine decor", "bookshelf styling"]),
    ("boxes", "Decorative boxes", ["wooden box", "jewelry box", "decorative box", "trinket box", "box decor", "keepsake box", "storage boxes shelf", "carved wooden box", "decorative box wooden", "jewellery box decor", "trinket box table", "storage box decor", "wooden box table", "decorative boxes shelf", "wooden jewelry box", "decorative storage box", "box on table decor", "vintage box decor"]),
    ("rugs", "Rugs & dhurries", ["living room carpet", "bedroom carpet", "rug and sofa", "beige rug", "wool rug", "rug coffee table living room", "floor rug home", "cozy living room rug", "dhurrie rug living room", "jute rug interior", "handwoven rug bedroom", "kilim rug home", "cotton rug floor", "rug under coffee table", "rug living room", "area rug interior", "woven rug", "rug bedroom floor", "persian rug living room", "round rug"]),
    ("baskets", "Baskets", ["basket", "woven baskets shelf", "basket storage", "basket decor", "wicker basket", "baskets interior", "straw basket", "basket with plants", "woven basket interior", "rattan basket storage home", "seagrass basket decor", "wicker basket home", "basket with blanket", "laundry basket woven", "basket plant", "basket living room", "rattan basket", "picnic basket home"]),
    ("wall_hangings", "Wall hangings & macramé", ["boho bedroom wall decor", "woven wall art", "macrame plant hanger", "rope wall decor", "fabric wall hanging", "wall tapestry living room", "bamboo wall decor", "rattan wall decor", "macrame wall hanging", "woven wall hanging", "textile wall hanging interior", "boho wall hanging", "tapestry wall bedroom", "fiber art wall", "wall hanging bedroom", "woven tapestry", "macrame decor home", "jute wall decor", "wall hanging decor", "woven wall decor", "hanging decor bedroom wall", "dreamcatcher wall"]),
]
EXCLUDED = [  # proposed, but they clash with PROD1 categories (Specific) — shown as "Excluded", never collected
    ("cushions_throws", "Cushions & throws", "PROD1: Pillows & Cushions, Blankets & Throws"),
    ("shoe_racks", "Shoe racks", "PROD1: Shoe Cabinets"),
    ("mandir", "Pooja mandir", "PROD1: Pooja & Mandir Designs"),
    ("console", "Console tables", "PROD1: Console Tables"),
    ("entryway", "Key holders & hooks", "Too few licensed pictures (11 after 10 pages) — replaced by Rugs & dhurries"),
]
BAD_WORDS = re.compile(r"\b(people|person|woman|man|girl|boy|child|baby|bride|wedding|model|portrait|selfie|hotel|restaurant|cafe|bar|office|shop|store|showroom|mall|villa|resort|pool|"
                       r"garden|street|outdoor|beach|mountain|church|temple|mosque|god|goddess|buddha|ganesh|statue|idol|logo|text|sign|sale|christmas|halloween|render|3d|texture|pattern|abstract|bokeh|macro|close-?up|mock-?up|template|night|dark|black-background|low-key|moody|silhouette|beach|forest|landscape|mountains?|street|sky|sea|ocean|park|road|field|meadow|snow|sunset|lake|river|desert|autumn)\b", re.I)
FOOD = re.compile(r"\b(fruits?|apples?|bananas?|oranges|breakfast|brunch|cakes?|cupcakes?|bread|loaf|snacks?|food|meals?|soup(?! plate)|desserts?|pastr(y|ies)|cookies?|biscuits?|croissants?|lemons|limes|grapes|pears?|peaches|mangoes|pomegranates?|vegetables?|veggies|salad|pizza|eating|lunch|dinner|chocolates?|sweets|candy|donuts?|pancakes?|eggs|cheese|nuts|citrus|tomatoes)\b", re.I)
FOOD_SOFT = re.compile(r"\b(tea(?![- ]?lights?)|teapot|teacups?|coffee(?! table)|cups?|mugs?|beverage|drinks?|juice|wine|honey|kitchenware|tableware|dishware|cooking|harvest|berry|orange|lemon|kitchen|serving|berries|plates? of)\b", re.I)
REASONS = {"food": "Food is the subject", "small": "Too small", "duplicate": "Duplicate (same file or look)", "prefilter": "Free pre-filter", "people": "People", "deity": "Deity / statue",
           "text": "Text, logo or watermark", "commercial": "Hotel / showroom / office / villa", "outdoor": "Outdoor", "cgi": "Warped / CGI", "no_item": "No clear decor item",
           "wrong_category": "Not this category", "fit": "Low Indian-home fit", "beauty": "Not beautiful or sharp enough", "look": "Dark or cluttered", "abstract": "Abstract / macro close-up", "mockup": "Mockup or template", "licence": "Licence not commercial", "fetch": "Could not download"}

PROMPT = """You check a photo for an Indian apartment decor catalogue, category "{cat}".
Answer ONLY JSON: {{"decor_item": bool, "category_match": bool, "people": bool, "deity_or_statue": bool, "text_logo_watermark": bool,
"commercial_space": bool, "food_subject": bool, "room_overview": bool, "outdoor": bool, "cgi_or_warped": bool, "sharp": bool, "dark_or_cluttered": bool, "hero_fully_visible": bool, "abstract_or_macro": bool, "mockup": bool, "fit": 0-10, "beauty": 0-10, "reason": "≤12 words"}}
food_subject: food or drink (fruit, bread, cake, breakfast, snacks, a meal, tea or coffee) is the main subject or fills the bowl / tray / basket.
room_overview: a wide view of a room where the {cat} item is small (under about a fifth of the frame) — reject those.
{hint}decor_item: one clear {cat} item is the hero of the photo. commercial_space: hotel, showroom, office, villa, restaurant, shop.
dark_or_cluttered: mostly dark / black background, night shot, harsh colour cast, or a busy cluttered frame.
hero_fully_visible: the whole {cat} item is in frame, in focus and clearly the subject (not a tiny part of a room).
abstract_or_macro: texture or macro close-up, abstract crop, bokeh, or an artsy angle where the item is hard to read.
mockup: blank frame / poster / screen mockup or a staged advertising template.
fit: how well it suits a modern 2-3 BHK Indian apartment: home-scale, warm, practical. Score low for palace / ballroom / church / museum pieces, antique-shop clutter, western-holiday scenes.
beauty: magazine quality, sharp, bright natural light, clean background."""


async def spent():
    # HJ5 keeps its own ledger (kind hj5_judge, own ₹1,000 cap); this one stays HJ1 + HJ2 only
    r = await db.ai_calls.aggregate([{"$match": {"kind": {"$regex": "^hj(?!5)"}}}, {"$group": {"_id": None, "inr": {"$sum": "$cost_inr"}}}]).to_list(1)
    return round(r[0]["inr"], 2) if r else 0.0


async def ensure():
    if (await db.hj_runs.update_many({"state": "running", "pid": {"$exists": False}}, {"$set": {"state": "interrupted"}})).modified_count:  # in-process run died with a restart
        await db.paid_ai_switch.update_one({"id": "owner", "hj": True}, {"$set": {"hj": False}})
    await db.hj_items.create_index("id", unique=True)
    for k in (["category", "status"], ["sha256"], ["phash"], ["source", "source_id"]):
        await db.hj_items.create_index([(x, 1) for x in k])
    for i, (k, n, terms) in enumerate(CATS):
        await db.hj_categories.update_one({"key": k}, {"$set": {"name": n, "terms": terms, "order": i, "excluded": None}, "$setOnInsert": {"created_at": now_iso()}}, upsert=True)
    for i, (k, n, why) in enumerate(EXCLUDED):
        await db.hj_categories.update_one({"key": k}, {"$set": {"name": n, "terms": [], "order": 100 + i, "excluded": why}, "$setOnInsert": {"created_at": now_iso()}}, upsert=True)


WM_AI_CAP = 15
WM_WORDS = re.compile(r"\b(museum|palace|church|cathedral|mosque|temple|basilica|monastery|castle|exhibit\w*|archaeolog\w*|ancient|century|antique|collection|gallery|hall|interior of|ceiling of|tomb|fort|haveli|ship|train|station|airport|cemetery|fragment|findid|medieval|geograph|inn|mansion|kirche|church|chapel|library|escalier|burg|schloss|museo|musée|\d{3,4}s?)\b", re.I)


# ---------- pipeline steps (pure functions are tested with tiny local images) ----------
def prefilter(img: Image.Image, title: str = "", sizes=(MIN_LONG, MIN_SHORT)) -> Optional[str]:
    w, h = img.size
    if max(w, h) < sizes[0] or min(w, h) < sizes[1]:
        return "small"
    if not 0.5 <= w / h <= 2.0 or BAD_WORDS.search(title or ""):
        return "prefilter"
    st = ImageStat.Stat(img.convert("L").resize((64, 64)))
    return "prefilter" if st.mean[0] < 70 or st.mean[0] > 235 or st.stddev[0] < 18 else None


def verdict(j: dict) -> Optional[str]:
    for k, why in (("food_subject", "food"), ("room_overview", "no_item"), ("people", "people"), ("deity_or_statue", "deity"), ("text_logo_watermark", "text"), ("commercial_space", "commercial"), ("outdoor", "outdoor"), ("cgi_or_warped", "cgi"), ("dark_or_cluttered", "look"), ("abstract_or_macro", "abstract"), ("mockup", "mockup")):
        if j.get(k):
            return why
    if not j.get("decor_item") or j.get("hero_fully_visible") is False:
        return "no_item"
    if not j.get("category_match"):
        return "wrong_category"
    if (j.get("fit") or 0) < 7:
        return "fit"
    return "beauty" if (j.get("beauty") or 0) < 8 or not j.get("sharp") else None


async def judge(data: bytes, cat: str) -> dict:
    from emergentintegrations.llm.chat import ImageContent, LlmChat, UserMessage
    import base64
    if not await paid_ai.is_on("hj"):
        raise AppError(423, paid_ai.paused_message("hj"))
    if await spent() >= CAP_INR - 1:
        raise AppError(423, "Home Jewels AI cap reached (₹1,000)")
    small, im = io.BytesIO(), Image.open(io.BytesIO(data)).convert("RGB")
    im.thumbnail((640, 640), Image.LANCZOS)  # small image = cheap call
    im.save(small, "JPEG", quality=80)
    t = time.time()
    chat = LlmChat(api_key=os.environ["EMERGENT_LLM_KEY"], session_id=uuid.uuid4().hex, system_message="You are a strict photo editor. JSON only.").with_model("gemini", MODEL).with_params(max_tokens=400)
    hint = next((h for k, n, _ in CATS if n == cat for h in [HINTS.get(k)] if h), "")
    out = await chat.send_message(UserMessage(text=PROMPT.format(cat=cat, hint=hint and hint + "\n"), file_contents=[ImageContent(base64.b64encode(small.getvalue()).decode())]))
    inr = (700 * PRICE_USD[0] + 120 * PRICE_USD[1]) / 1e6 * USD_INR
    await db.ai_calls.insert_one({"id": uuid.uuid4().hex, "kind": "hj1_judge", "model": MODEL, "ok": bool(out), "cost_inr": round(inr, 4), "ms": int(1000 * (time.time() - t)), "detail": cat, "at": now_iso()})
    m = re.search(r"\{.*\}", out or "", re.S)
    return json.loads(m.group(0)) if m else {}


def _download(row) -> Optional[bytes]:
    import pictures_sources as ps
    try:
        if row["source"] == "unsplash" and row.get("download_location"):
            ps.unsplash_ping(row["download_location"])  # Unsplash API guideline: count the download
        return ps.fetch_bytes(row.get("store_url") or (row.get("display") or {}).get("src"))[0]
    except Exception:  # noqa: BLE001 — a dead link is a 'fetch' reject
        return None


def _hash(data):
    from pdf1_filters import phash
    img = Image.open(io.BytesIO(data))
    img.load()
    return hashlib.sha256(data).hexdigest(), phash(img), img


HINTS = {  # HJ2: what the CTO contact-sheet review rejected, said to the judge per category
    "candles": "category_match: candles or a candle holder / stand as the hero; NOT a diya festival scene, a lamp or a restaurant table.",
    "sculptures": "category_match: a sculpture or showpiece (brass, stone, wood, ceramic) as the hero; NOT a vase of flowers, a lamp or a museum hall.",
    "brass_urli": "category_match: an Indian brass urli (wide shallow bowl, often with floating flowers or petals) or a brass decor vessel; NOT a Tibetan singing bowl with a mallet.",
    "boxes": "category_match: a decorative keepsake, jewellery or carved box; NOT gift-wrapped presents, porcelain eggs or a box of flowers.",
    "bookends": "category_match: bookends or a decorative sculpture / object on a shelf; NOT a vase of flowers, a clock or a bottle.",
    "pendant": "category_match: a pendant light is clearly the subject; NOT a kitchen or dining overview with small lights.",
    "jhoomar": "category_match: a home-scale chandelier is clearly the subject; NOT a palace, restaurant, double-height hall or outdoor pergola.",
    "frames": "category_match: photo frames are the subject; no readable words, quotes or posters.",
    "rugs": "category_match: the rug or dhurrie is clearly the subject and fills a large part of the frame.",
    "sconces": "category_match: the wall sconce is clearly the subject; NOT a bedroom or sofa overview.",
    "wall_plates": "category_match: decorative plates meant for a wall; NOT a bowl, dinner plate or tableware.",
    "baskets": "category_match: a woven basket (cane, seagrass, jute, wicker) is the subject; nothing edible inside.",
    "wall_hangings": "category_match: a macramé, woven or textile wall hanging is the subject; NOT a bedroom overview.",
}
HJ2_TERMS = {  # thin categories first, with Indian terms (Unsplash first, then one anonymous Openverse search each)
    "brass_urli": ["urli bowl flowers", "brass urli", "floating flowers brass bowl", "urli with flowers and candles", "brass bowl with marigold", "indian brass bowl decor"],
    "wall_plates": ["decorative wall plates", "blue pottery plates wall", "ceramic plates hung on wall", "wall plates dining room", "painted plates wall decor", "plate wall arrangement"],
    "pendant": ["brass pendant light", "pendant lamp over dining table", "cane pendant light", "rattan pendant light dining", "pendant lights kitchen", "bamboo pendant lamp"],
    "jhoomar": ["jhoomar chandelier living room", "brass chandelier home", "chandelier dining room home", "glass chandelier living room", "chandelier above dining table", "modern chandelier home"],
    "wall_hangings": ["macrame wall hanging", "woven wall hanging bedroom", "textile wall hanging", "boho wall hanging living room", "kantha wall hanging", "wall tapestry bedroom"],
    "boxes": ["carved wooden box", "brass box decor", "wooden jewellery box on dresser", "trinket box on shelf", "marble box decor", "inlay wooden box"],
    "bookends": ["bookends on shelf", "brass bookends", "marble bookends", "ceramic sculpture shelf", "decorative object on bookshelf", "wooden sculpture decor"],
    "frames": ["photo frame on side table", "wooden photo frame", "brass photo frame", "frames on console table", "picture frames on shelf", "silver photo frame"],
    "sconces": ["brass wall sconce", "wall sconce closeup", "wall lamp beside mirror", "rattan wall sconce", "glass wall sconce", "sconce on white wall"],
    "rugs": ["dhurrie rug", "jute rug living room", "handwoven rug living room", "cotton dhurrie bedroom", "rug in living room", "kilim rug living room"],
}
HJ2_FRESH = {  # root decision: fresh, specific (colour + material + room) queries for the thin categories — Unsplash first, then Openverse CC0/BY/BY-SA
    "brass_urli": ["brass urli floating flowers", "brass bowl rose petals water", "marigold petals brass bowl", "urli entrance flowers", "brass bowl candles water lilies", "copper bowl floating candles",
                   "flowers floating in bowl living room", "brass vessel pooja room", "rangoli urli diya", "brass decor coffee table"],
    "jhoomar": ["crystal chandelier dining room", "brass chandelier living room", "gold chandelier bedroom", "candle chandelier home", "black iron chandelier dining", "chandelier high ceiling living room",
                "beaded chandelier bedroom", "glass globe chandelier", "vintage chandelier apartment", "chandelier close up crystals"],
    "wall_plates": ["blue and white plates on wall", "decorative plates hanging kitchen wall", "ceramic plate wall display", "hand painted plate wall", "plates arranged on dining wall", "pottery plates wall",
                    "rattan wall plates", "gold plates wall decor", "moroccan plates wall", "plate collection wall"],
    "rugs": ["kilim rug living room", "persian rug living room floor", "jute rug bedroom", "striped dhurrie floor", "wool rug under coffee table", "patterned rug wooden floor", "round jute rug",
             "beige rug living room", "rug bedroom floor closeup", "handmade rug texture"],
    "sconces": ["brass wall sconce bedroom", "black wall sconce white wall", "wall lamp bedside", "plug in wall sconce", "swing arm wall lamp", "candle wall sconce", "ceramic wall sconce",
                "wall light hallway", "wall lamp reading nook", "gold wall sconce"],
    "baskets": ["cane basket shelf", "seagrass basket plant", "wicker basket blanket living room", "woven basket bathroom towels", "rattan basket storage", "jute basket floor", "basket with throw blanket",
                "woven baskets on shelf", "bamboo basket decor", "storage basket bedroom"],
    "frames": ["gallery wall photo frames", "black frames on white wall", "wooden frames shelf", "frames above sofa", "family photo frames wall", "gold frame on wall", "picture frames hallway",
               "framed photos console", "frames leaning on shelf", "photo frame bedside table"],
}
_PACE = threading.Lock()
_UNSPLASH = {"until": 0}
READY = {}  # category → ready count in this run
BULK = True  # Pixabay; scripts/hj1_run.py --no-bulk skips it once its results are exhausted


def _unsplash(q, page):
    import pictures_sources as ps
    try:
        return ps.unsplash(q, page=page, per_page=30)
    except Exception:
        _UNSPLASH["until"] = time.time() // 3600 * 3600 + 3630  # its window resets on the hour
        raise


def _search(cat_terms, page=1, key=""):
    """Pixabay: every term, first 5 pages. Wikimedia Commons (Quality images): one term per page, first 5 pages. Unsplash (best yield, 50 calls an hour):
    the category's next term/page whenever its hourly window is open; once the others run dry the category waits for it."""
    import pictures_sources as ps
    rows = []
    q0 = cat_terms[(page - 1) % len(cat_terms)]
    calls = [(ps.pixabay, q, {"per_page": 100, "page": page}) for q in cat_terms] * (page <= 5 and BULK)
    calls += [(ps.wikimedia, f"{q0} incategory:Quality_images", {"per_page": 40, "page": 1 + (page - 1) // len(cat_terms)})] * (page <= 5)
    t2 = HJ2_TERMS.get(key, [])
    if not BULK and page <= len(t2) and READY.get(key, 0) < MIN_READY:  # HJ2: fresh Indian terms get one Pixabay page each while the category is thin
        calls.append((ps.pixabay, t2[page - 1], {"per_page": 100, "page": 1}))
    while not calls and time.time() < _UNSPLASH["until"]:
        time.sleep(20)
    fr = HJ2_FRESH.get(key, [])
    if fr and page <= 2 * len(fr) and READY.get(key, 0) < MIN_READY:  # Openverse anonymous: CC0 / CC-BY / CC-BY-SA only, one call per page step
        calls.append((ps.openverse, fr[(page - 1) % len(fr)], {"page": 1 + (page - 1) // len(fr), "licence": "cc0,by,by-sa"}))
    if ps.enabled()["pexels"]:
        calls.append((ps.pexels, q0, {"page": 1 + (page - 1) // len(cat_terms)}))
    short = [k for k, v in READY.items() if v < MIN_READY]
    if time.time() > _UNSPLASH["until"] and (not short or key in short):  # categories below the minimum get Unsplash first
        n2 = _UNSPLASH.setdefault(f"{key}:2", 0)
        n3 = _UNSPLASH.setdefault(f"{key}:3", 0)
        if n3 < 2 * len(fr):  # fresh specific queries first, 2 pages each
            _UNSPLASH[f"{key}:3"] = n3 + 1
            calls.append((_unsplash, fr[n3 % len(fr)], {"page": 1 + n3 // len(fr)}))
        elif n2 < 3 * len(t2):  # HJ2 terms, 3 pages each, before the HJ1 bank
            _UNSPLASH[f"{key}:2"] = n2 + 1
            calls.append((_unsplash, t2[n2 % len(t2)], {"page": 1 + n2 // len(t2)}))
        else:
            n = _UNSPLASH.setdefault(key, 0)
            _UNSPLASH[key] = n + 1
            calls.append((_unsplash, cat_terms[n % len(cat_terms)], {"page": 1 + n // len(cat_terms)}))
    for fn, q, kw in calls:
        with _PACE if fn is not _unsplash else contextlib.nullcontext():  # every category searches in parallel, so source calls go one at a time (Pixabay: 100 a minute)
            try:
                rows += fn(q, **kw)[0]
            except Exception:  # noqa: BLE001 — one source down never stops the run
                pass
            time.sleep(0.7)
    return rows


async def run_category(key, name, terms, known_sha, known_ph, rep):
    c = await db.hj_categories.find_one({"key": key}, {"us_n": 1, "us2_n": 1, "us3_n": 1})
    _UNSPLASH[key], _UNSPLASH[f"{key}:2"], _UNSPLASH[f"{key}:3"] = c.get("us_n", 0), c.get("us2_n", 0), c.get("us3_n", 0)  # next Unsplash term/page survives restarts
    ready = await db.hj_items.count_documents({"category": key, "status": {"$in": ["ready", "approved"]}, "uitest": {"$exists": False}})  # HJ3 fixture jewels never count
    READY[key] = ready
    for page in range(1, 61):
        if ready < (KEEP if page <= 5 else TARGET) and await spent() < AIM_INR:  # Unsplash-only pages stop at the target
            ready = await _page(key, name, terms, page, ready, known_sha, known_ph, rep)
            READY[key] = ready
            await db.hj_categories.update_one({"key": key}, {"$set": {"us_n": _UNSPLASH.get(key, 0), "us2_n": _UNSPLASH.get(f"{key}:2", 0), "us3_n": _UNSPLASH.get(f"{key}:3", 0)}})
    rep["ready"][key] = ready


async def _page(key, name, terms, page, ready, known_sha, known_ph, rep):
    from pdf1_filters import dist
    import media
    import supa1
    import pictures_sources as ps
    rows = await run_in_threadpool(_search, terms, page, key)
    rep["candidates"] += len(rows)
    for row in rows:
        rep["by_source"][row["source"]] = rep["by_source"].get(row["source"], 0) + 1
        if ready >= KEEP or await spent() >= AIM_INR:
            break
        if await db.hj_items.find_one({"source": row["source"], "source_id": str(row["source_id"])}, {"_id": 1}):
            continue
        base = {"id": uuid.uuid4().hex, "category": key, "source": row["source"], "source_id": str(row["source_id"]), "source_url": row.get("landing_url"), "title": row.get("title", ""),
                "author": (row.get("credit") or {}).get("name"), "credit": row.get("credit"), "licence": row.get("licence"), "created_at": now_iso()}

        async def reject(why, **extra):
            rep["rejects"][why] = rep["rejects"].get(why, 0) + 1
            await db.hj_items.insert_one({**base, **extra, "status": "rejected", "reason": why, "reason_label": REASONS[why]})

        if not ps.licence_ok(row):
            await reject("licence")
            continue
        if max(row.get("width") or 0, row.get("height") or 0) < MIN_LONG:
            await reject("small")
            continue
        words = f"{row.get('title', '')} {' '.join(row.get('tags') or [])}"
        if FOOD.search(words):
            await reject("food")
            continue
        if BAD_WORDS.search(words) or (row["source"] == "wikimedia" and WM_WORDS.search(words)):  # free metadata check before any download
            await reject("prefilter")
            continue
        data = await run_in_threadpool(_download, row)
        if not data:
            await reject("fetch")
            continue
        sha, ph, img = await run_in_threadpool(_hash, data)
        if sha in known_sha or any(dist(ph, x) <= 6 for x in known_ph):
            await reject("duplicate", sha256=sha, phash=ph)
            continue
        known_sha.add(sha)
        known_ph.append(ph)
        why = prefilter(img, f"{row.get('title', '')} {' '.join(row.get('tags') or [])}")
        if why:
            await reject(why, sha256=sha, phash=ph, width=img.size[0], height=img.size[1])
            continue
        if row["source"] == "wikimedia":  # Commons is mostly documentary photos: few AI checks per category per run
            rep.setdefault("wm_ai", {})[key] = rep.get("wm_ai", {}).get(key, 0) + 1
            if rep["wm_ai"][key] > WM_AI_CAP:
                continue
        try:
            j = await judge(data, name)
        except AppError:
            rep["stopped"] = "AI switch off or cap reached"
            break
        why = verdict(j)
        if why:
            await reject(why, sha256=sha, phash=ph, ai=j)
            continue
        mime = "image/jpeg" if data[:3] == b"\xff\xd8\xff" else "image/png"
        import diskguard
        await diskguard.wait("HJ collect")  # pause while the shared disk is nearly full
        asset = await run_in_threadpool(media.make_asset, "hj", f"hj:{row['source']}:{row['source_id']}", data, mime, {"title": base["title"], "credit": row.get("credit")}, supa1.asset_put("hj"), 1600)
        if not await db.assets.find_one({"id": asset["id"]}, {"_id": 1}):
            await db.assets.insert_one(asset)
        await db.hj_items.insert_one({**base, "status": "ready", "sha256": sha, "phash": ph, "asset_id": asset["id"], "width": img.size[0], "height": img.size[1], "ai": j,
                                      "fit": j.get("fit"), "fit_score": round((j.get("fit") or 0) / 10, 2), "beauty": j.get("beauty"), "score": (j.get("fit") or 0) + (j.get("beauty") or 0),
                                      "food_checked": "collect"})
        ready += 1
    return ready


async def recheck(rep):
    """Ready items judged by an older prompt are judged again from their stored large variant."""
    import media
    gate = asyncio.Semaphore(6)

    async def one(i):
        async with gate:
            if rep.get("stopped"):
                return
            name = (await db.hj_categories.find_one({"key": i["category"]}, {"name": 1}))["name"]
            data, _ = await media._serve(i["asset_id"], "large")
            try:
                j = await judge(data, name)
            except AppError:
                rep["stopped"] = "AI switch off or cap reached"
                return
            dark = ImageStat.Stat(Image.open(io.BytesIO(data)).convert("L").resize((64, 64))).mean[0] < 70
            await _rechecked(i, j, "look" if dark else verdict(j), rep)
    await asyncio.gather(*(one(i) for i in await db.hj_items.find({"status": "ready", "ai.abstract_or_macro": {"$exists": False}}, {"_id": 0, "id": 1, "asset_id": 1, "category": 1}).to_list(2000)))


def food_words(i) -> Optional[str]:
    """Free food re-check on stored metadata: "food" = reject, "soft" = borderline (AI decides), None = clean."""
    words = i.get("title") or ""
    return "food" if FOOD.search(words) else "soft" if FOOD_SOFT.search(words) or i.get("category") in ("trays", "baskets") else None


async def food_recheck(rep, ids=None):
    """HJ2: every ready item gets the free word check once; only borderline ones are judged again (with the food flag)."""
    import media
    rows = await db.hj_items.find({"status": "ready", "food_checked": {"$exists": False}, **({"id": {"$in": ids}} if ids is not None else {})}, {"_id": 0, "id": 1, "asset_id": 1, "category": 1, "title": 1}).to_list(3000)
    rep["food"] = {"checked": len(rows), "words": 0, "borderline": 0, "ai_rejected": 0}
    for i in rows:
        w = food_words(i)
        if w == "food":
            rep["food"]["words"] += 1
            await _rechecked(i, i.get("ai") or {}, "food", rep, keep_ai=True)
        elif w == "soft":
            rep["food"]["borderline"] += 1
            name = (await db.hj_categories.find_one({"key": i["category"]}, {"name": 1}))["name"]
            try:
                j = await judge((await media._serve(i["asset_id"], "large"))[0], name)
            except AppError:
                rep["stopped"] = "AI switch off or cap reached"
                return
            why = verdict(j)
            rep["food"]["ai_rejected"] += bool(why)
            await _rechecked(i, j, why, rep)
        await db.hj_items.update_one({"id": i["id"]}, {"$set": {"food_checked": w or "clean"}})


async def _rechecked(i, j, why, rep, keep_ai=False):
    if keep_ai:
        rep["rechecked"] = rep.get("rechecked", 0) + 1
        rep["rejects"][why] = rep["rejects"].get(why, 0) + 1
        await db.hj_items.update_one({"id": i["id"]}, {"$set": {"status": "rejected", "reason": why, "reason_label": REASONS[why]}})
        return
    rep["rechecked"] = rep.get("rechecked", 0) + 1
    if why:
        rep["rejects"][why] = rep["rejects"].get(why, 0) + 1
    await db.hj_items.update_one({"id": i["id"]}, {"$set": {"ai": j, "fit": j.get("fit"), "fit_score": round((j.get("fit") or 0) / 10, 2), "beauty": j.get("beauty"), "score": (j.get("fit") or 0) + (j.get("beauty") or 0),
                                                             **({"status": "rejected", "reason": why, "reason_label": REASONS[why]} if why else {})}})


async def run_all(run_id):
    rep = {"candidates": 0, "by_source": {}, "rejects": {}, "ready": {}, "stopped": None}
    await db.paid_ai_switch.update_one({"id": "owner"}, {"$set": {"hj": True}}, upsert=True)
    async def tick():
        while True:
            await asyncio.sleep(30)
            await db.hj_runs.update_one({"id": run_id}, {"$set": {"report": {**rep, "spent_inr": await spent()}}})
    ticker = asyncio.create_task(tick())
    try:
        await recheck(rep)
        await food_recheck(rep)
        known_sha = set(await db.hj_items.distinct("sha256")) | set(await db.assets.distinct("sha256"))
        known_ph = [p for p in await db.hj_items.distinct("phash") if p] + [p for p in await db.pictures.distinct("phash") if p and p.strip("0")]
        cats = [(c["key"], c["name"], c["terms"]) for c in await db.hj_categories.find({"excluded": None}, {"_id": 0}).sort("order", 1).to_list(50)]
        await asyncio.gather(*(run_category(k, n, t, known_sha, known_ph, rep) for k, n, t in cats))  # all categories at once; searches are paced
    finally:
        ticker.cancel()
        await db.paid_ai_switch.update_one({"id": "owner"}, {"$set": {"hj": False}})  # switch OFF after every run
        await db.hj_runs.update_one({"id": run_id}, {"$set": {"state": "done", "ended_at": now_iso(), "report": {**rep, "spent_inr": await spent()}}})


# ---------- API ----------
class Review(BaseModel):
    ids: List[str]
    action: Literal["approve", "hold", "reject"]
    reason: Optional[str] = None


def out(i):
    a = i.get("asset_id")
    return {k: i.get(k) for k in ("id", "category", "status", "reason_label", "title", "source", "source_url", "author", "licence", "width", "height", "fit", "fit_score", "beauty", "credit", "ai")} | {
        "thumb": a and f"/api/media/{a}/thumb", "card": a and f"/api/media/{a}/card", "large": a and f"/api/media/{a}/large"}


@router.get("/categories", summary="HJ1: the Home Jewels categories with counts by status")
async def categories(user=Depends(reviewer)):
    rows = await db.hj_categories.find({}, {"_id": 0}).sort("order", 1).to_list(50)
    agg = {(r["_id"]["c"], r["_id"]["s"]): r["n"] for r in await db.hj_items.aggregate([{"$match": {"uitest": {"$exists": False}}}, {"$group": {"_id": {"c": "$category", "s": "$status"}, "n": {"$sum": 1}}}]).to_list(500)}  # REL2: test jewels never count
    return {"categories": [{"key": c["key"], "name": c["name"], "excluded": c.get("excluded"), **{s: agg.get((c["key"], s), 0) for s in ("ready", "approved", "held", "rejected")}} for c in rows]}


@router.get("/items", summary="HJ1: review queue (ready / approved / held / rejected) by category")
async def items(category: Optional[str] = None, status: str = "ready", page: int = 1, user=Depends(reviewer)):
    q = {"status": status, **({"category": category} if category else {})}
    rows = await db.hj_items.find(q, {"_id": 0}).sort([("score", -1), ("id", 1)]).skip((page - 1) * 60).limit(60).to_list(60)
    return {"total": await db.hj_items.count_documents(q), "items": [out(i) for i in rows]}


@router.post("/items/review", summary="HJ1: Owner approves; Owner or Designer holds or rejects (bulk, with Undo)")
async def review(body: Review, user=Depends(reviewer)):
    if body.action == "approve" and user["role"] != "Owner":
        raise AppError(403, "Only the Owner can approve Home Jewels")
    before = await db.hj_items.find({"id": {"$in": body.ids}}, {"_id": 0, "id": 1, "status": 1}).to_list(len(body.ids))
    status = {"approve": "approved", "hold": "held", "reject": "rejected"}[body.action]
    await db.hj_items.update_many({"id": {"$in": [b["id"] for b in before]}}, {"$set": {"status": status, "reviewed_by": user["name"], "reviewed_at": now_iso(), **({"reason_label": body.reason} if body.reason else {})}})
    uid = uuid.uuid4().hex
    await db.hj_undo.insert_one({"id": uid, "before": before, "by": user["id"], "at": now_iso()})
    return {"updated": len(before), "undo": uid, "message": f"{len(before)} {'picture' if len(before) == 1 else 'pictures'} {status} · Undo"}


@router.post("/undo/{uid}", summary="HJ1: undo one review action")
async def undo(uid: str, user=Depends(reviewer)):
    u = await db.hj_undo.find_one_and_delete({"id": uid})
    if not u:
        raise AppError(404, "Nothing to undo")
    for b in u["before"]:
        await db.hj_items.update_one({"id": b["id"]}, {"$set": {"status": b["status"]}})
    return {"restored": len(u["before"])}


@router.post("/run", summary="HJ1 (Owner): collect Home Jewels — turns the `hj` AI switch on for the run and OFF after")
async def start(user=Depends(owner)):
    if await db.hj_runs.find_one({"state": "running"}):
        raise AppError(409, "A Home Jewels run is already going")
    rid = uuid.uuid4().hex
    await db.hj_runs.insert_one({"id": rid, "state": "running", "by": user["name"], "started_at": now_iso()})
    asyncio.create_task(run_all(rid))
    return {"id": rid}


@router.get("/run", summary="HJ1: the latest run report (candidates, rejects by reason, ready per category, spend)")
async def report(user=Depends(reviewer)):
    r = await db.hj_runs.find_one({}, {"_id": 0}, sort=[("started_at", -1)])
    grp = lambda f: db.hj_items.aggregate([{"$group": {"_id": f, "n": {"$sum": 1}}}]).to_list(200)  # noqa: E731
    ready = {x["_id"]: x["n"] for x in await db.hj_items.aggregate([{"$match": {"status": {"$in": ["ready", "approved"]}, "uitest": {"$exists": False}}}, {"$group": {"_id": "$category", "n": {"$sum": 1}}}]).to_list(100)}
    totals = {"candidates": await db.hj_items.count_documents({}), "runs": await db.hj_runs.count_documents({}),
              "by_source": {x["_id"]: x["n"] for x in await grp("$source")}, "rejects": {x["_id"]: x["n"] for x in await grp("$reason") if x["_id"]}, "ready": ready,
              "tagged": await db.hj_items.count_documents({"status": {"$in": ["ready", "approved"]}, "tag_conf": {"$exists": True}}),
              "check_tags": await db.hj_items.count_documents({"status": {"$in": ["ready", "approved"]}, "check_tags": True})}
    return {"run": r, "totals": totals, "spent_inr": await spent(), "cap_inr": CAP_INR, "reasons": REASONS}
