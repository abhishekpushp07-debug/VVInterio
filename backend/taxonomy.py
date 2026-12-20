"""LIB1 — one product taxonomy. A read layer: every WoA aisle, Home Jewels category, VV category, board item and image caption maps onto
it through `of(text)`; nothing in the database is renamed. Extends the SEL1 / INSP5 normaliser (pre4.AISLES synonyms)."""
import re

# key: (group, label, phrases (singular, lower), rooms it fits)
T = {
    "sofa": ("Furniture", "Sofa", ["sofa", "sectional", "loveseat", "couch", "settee", "chesterfield", "divan", "diwan", "daybed sofa"], ["Living"]),
    "lounge_chair": ("Furniture", "Lounge chair", ["seating", "lounge chair", "armchair", "accent chair", "arm chair", "recliner", "wingback", "easy chair", "rocking chair", "club chair"], ["Living", "Master bedroom"]),
    "swing": ("Furniture", "Swings & jhoolas", ["swings", "oonjal", "jhoola", "jhula", "jhoolas", "hammock", "carved swing", "wooden swing", "swing chair", "swing bed", "porch swing", "swing seat"], ["Living", "Balcony", "Foyer"]),
    "coffee_table": ("Furniture", "Coffee table", ["tea table", "low table", "coffee table", "centre table", "center table", "cocktail table", "pouf coffee table"], ["Living"]),
    "side_table": ("Furniture", "Side table", ["pedestal table", "side table", "end table", "accent table", "nesting table", "c table"], ["Living"]),
    "tv_unit": ("Furniture", "TV unit", ["tv unit", "media unit", "media console", "tv console", "entertainment unit", "tv cabinet", "tv wall", "media wall", "tv"], ["Living"]),
    "dining_table": ("Furniture", "Dining table", ["dining table", "dining set", "dinner table", "breakfast table", "bistro table", "bistro set"], ["Dining"]),
    "dining_chair": ("Furniture", "Dining chair", ["dining chair", "bar stool", "counter stool"], ["Dining"]),
    "chair": ("Furniture", "Chairs", ["chair", "office chair", "desk chair", "study chair", "ergonomic chair"], ["Study", "Living", "Dining"]),
    "bed": ("Furniture", "Bed", ["bed frame", "bed", "bedstead", "headboard", "platform bed", "canopy bed", "bunk bed", "daybed", "cot"], ["Master bedroom", "Bedroom", "Kids room"]),
    "bedside_table": ("Furniture", "Bedside table", ["bedside table", "bedside", "nightstand", "night stand", "night table"], ["Master bedroom", "Bedroom"]),
    "wardrobe": ("Furniture", "Wardrobe", ["wardrobe", "closet", "almirah", "armoire", "walk in"], ["Master bedroom", "Bedroom"]),
    "dresser": ("Furniture", "Dresser", ["dresser", "dressing table", "dressing unit", "vanity table", "chest of drawers", "chest"], ["Master bedroom", "Bedroom"]),
    "study_table": ("Furniture", "Study table", ["study table", "desk", "writing table", "work table", "study unit", "study"], ["Study", "Kids room"]),
    "bookshelf": ("Furniture", "Bookshelf", ["bookshelf", "bookcase", "book shelf", "shelving", "shelf", "shelves", "etagere", "display unit", "wall shelf"], ["Living", "Study"]),
    "storage": ("Furniture", "Storage", ["storage", "sideboard", "credenza", "cabinet", "console", "buffet", "crockery unit", "crockery", "chest", "trunk", "cupboard"], ["Living", "Dining"]),
    "bar_unit": ("Furniture", "Bar unit", ["serving trolley", "trolley", "bar unit", "bar cabinet", "bar cart", "bar trolley", "bar"], ["Living", "Dining"]),
    "puja_unit": ("Furniture", "Puja unit", ["puja", "pooja", "mandir", "temple"], ["Puja"]),
    "shoe_rack": ("Furniture", "Shoe rack", ["shoe rack", "shoe cabinet", "shoe storage", "shoe"], ["Foyer"]),
    "bench": ("Furniture", "Bench", ["bench", "settee bench"], ["Dining", "Foyer"]),
    "ottoman": ("Furniture", "Stools & poufs", ["stool", "stools", "ottoman", "pouf", "pouffe", "footstool", "foot stool", "step stool"], ["Living", "Study", "Balcony"]),
    "pendant": ("Lighting", "Pendant", ["pendant", "hanging light", "hanging lamp", "pendant light", "lantern"], ["Living", "Dining", "Kitchen"]),
    "chandelier": ("Lighting", "Chandelier / Jhoomar", ["chandelier", "jhoomar", "jhumar"], ["Living", "Dining"]),
    "floor_lamp": ("Lighting", "Floor lamp", ["floor lamp", "standing lamp", "arc lamp", "tripod lamp"], ["Living", "Master bedroom"]),
    "table_lamp": ("Lighting", "Table lamp", ["table lamp", "desk lamp", "bedside lamp", "lamp"], ["Master bedroom", "Bedroom", "Living", "Study"]),
    "wall_sconce": ("Lighting", "Wall sconce", ["wall washer", "sconce", "wall light", "wall lamp", "picture light"], ["Living", "Master bedroom", "Bathroom"]),
    "ceiling_light": ("Lighting", "Ceiling light", ["ceiling light", "flush mount", "downlight", "spotlight", "track light", "cove light", "light line", "light strip", "profile light", "ceiling fan", "fan", "light", "lighting"], ["Living"]),
    "rug": ("Soft goods", "Rug", ["rug", "carpet", "dhurrie", "durrie", "kilim", "mat", "runner"], ["Living", "Master bedroom", "Dining"]),
    "curtains": ("Soft goods", "Curtains", ["curtain", "drape", "drapery", "sheer", "blind", "roman blind", "valance"], ["Living", "Master bedroom", "Bedroom"]),
    "cushions": ("Soft goods", "Cushions", ["upholstery fabric", "fabric", "cushion", "pillow", "bolster", "cushion cover"], ["Living", "Master bedroom"]),
    "bedding": ("Soft goods", "Bedding", ["bed runner", "scarf", "mattress", "bedding", "bedsheet", "bed sheet", "duvet", "quilt", "comforter", "bedspread", "bed linen", "coverlet", "bedcover", "bed cover"], ["Master bedroom", "Bedroom"]),
    "throws": ("Soft goods", "Throws", ["throw", "blanket", "shawl"], ["Living", "Master bedroom"]),
    "wall_art": ("Decor", "Wall art", ["embroidery", "motif", "warli", "wall art", "art", "artwork", "painting", "print", "canvas", "poster", "line art", "mural", "pichwai", "madhubani", "tapestry", "gallery wall"], ["Living", "Master bedroom", "Dining"]),
    "mirror": ("Decor", "Mirror", ["mirror"], ["Living", "Master bedroom", "Bathroom", "Foyer"]),
    "vases": ("Decor", "Vases & urli", ["porcelain", "kettle", "terracotta", "lota", "bottle", "gamcha", "vase", "urli", "urn", "jar", "vessel", "pot", "bowl", "ceramic"], ["Living", "Dining"]),
    "wall_plates": ("Decor", "Wall plates", ["thali", "wall plate", "decorative plate", "plate"], ["Dining", "Living"]),
    "baskets": ("Decor", "Baskets", ["basket", "hamper", "bin"], ["Living", "Bedroom"]),
    "planters": ("Decor", "Planters & plants", ["bougainvillea", "bonsai", "orchid", "peony", "tulip", "branch", "pampas", "grass", "lily", "rose", "leaf", "foliage", "botanical", "planter", "plant", "tree", "fern", "palm", "monstera", "succulent", "olive tree", "fiddle leaf", "greenery", "terrarium", "flower"], ["Living", "Balcony"]),
    "clocks": ("Decor", "Clocks", ["clock"], ["Living"]),
    "sculptures": ("Decor", "Sculptures", ["ganesha", "horse", "elephant", "buddha", "bead", "book", "globe", "tray", "box", "decorative box", "key holder", "hook", "sculpture", "figurine", "statue", "idol", "bust", "object", "bookend", "decor object"], ["Living"]),
    "candles": ("Decor", "Candles", ["deepa", "deep stand", "lamp stand", "candle", "candle holder", "candlestick", "diya", "lantern candle", "votive"], ["Living", "Dining"]),
    "frames": ("Decor", "Frames", ["frame", "photo frame", "picture frame"], ["Living", "Master bedroom"]),
    "wall_hangings": ("Decor", "Wall hangings", ["bell", "wall hanging", "macrame", "torana", "toran", "hanging", "wall decor", "wind chime"], ["Living", "Foyer"]),
    "wallpaper": ("Surfaces", "Wallpaper", ["wallpaper", "wall paper", "wallcovering"], ["Living", "Master bedroom"]),
    "paint": ("Surfaces", "Paint", ["paint", "limewash", "lime plaster", "texture paint", "microcement", "plaster", "venetian"], []),
    "panelling": ("Surfaces", "Panelling", ["niche", "arch", "panelling", "paneling", "panel", "slat", "fluted panel", "cladding", "wainscot", "louvre", "feature wall", "partition", "jaali", "jali"], ["Living"]),
    "flooring": ("Surfaces", "Flooring", ["flooring", "floor", "wood floor", "parquet", "laminate", "vinyl", "marble floor", "terrazzo"], []),
    "tiles": ("Surfaces", "Tiles", ["tile", "mosaic", "backsplash", "subway"], ["Kitchen", "Bathroom"]),
    "false_ceiling": ("Surfaces", "False ceiling", ["false ceiling", "ceiling", "cove"], []),
    "kitchen_cabinets": ("Kitchen & bath", "Kitchen cabinets", ["utensil rail", "rail", "kitchen cabinet", "kitchen", "modular kitchen", "shutter", "kitchen unit", "pantry", "appliance", "island"], ["Kitchen"]),
    "countertop": ("Kitchen & bath", "Countertop", ["countertop", "counter top", "worktop", "slab"], ["Kitchen"]),
    "vanity": ("Kitchen & bath", "Vanity", ["vanity", "wash basin", "basin", "sink", "washbasin"], ["Bathroom"]),
    "bath_fittings": ("Kitchen & bath", "Bath fittings", ["faucet", "tap", "shower", "bathtub", "tub", "wc", "toilet", "towel", "bath fitting", "mixer", "bath"], ["Bathroom"]),
    "other": ("Other", "Other", [], []),
}
GROUPS = ["Furniture", "Lighting", "Soft goods", "Decor", "Surfaces", "Kitchen & bath", "Other"]
STOP = {"and", "with", "the", "a", "an", "of", "in", "on", "for", "style", "piece", "x", "by", "set"}


def sing(w):
    if len(w) > 4 and w.endswith("ies"):
        return w[:-3] + "y"
    if len(w) > 4 and w.endswith(("sses", "xes", "zes", "ches", "shes")):
        return w[:-2]
    return w[:-1] if len(w) > 3 and w.endswith("s") and not w.endswith(("ss", "us", "is")) else w


def words(t):
    return [sing(w) for w in re.findall(r"[a-z0-9]+", (t or "").lower().replace("&", " ")) if w not in STOP]


_PH = sorted(((tuple(words(p)), k) for k, v in T.items() for p in v[2]), key=lambda x: -len(x[0]))


def of(text):
    """Any name → taxonomy key, or None. The phrase that ends last wins (the head noun: 'coffee table lamp' → Table lamp), longest first."""
    w = words(text)
    best = None
    for ph, k in _PH:
        n = len(ph)
        for i in range(len(w) - n, -1, -1):
            if tuple(w[i:i + n]) == ph:
                end = i + n
                if not best or end > best[0] or (end == best[0] and n > best[1]):
                    best = (end, n, k)
                break
    return best[2] if best else None


def label(key):
    return T.get(key, T["other"])[1]


def group(key):
    return T.get(key, T["other"])[0]


def rooms(key):
    return T.get(key, T["other"])[3]


def tree():
    return [{"group": g, "categories": [{"key": k, "label": v[1]} for k, v in T.items() if v[0] == g]} for g in GROUPS]


MATERIAL_WORDS = {"rope": "rope", "cane": "cane", "planter's": "cane", "planters": "cane", "wicker": "rattan", "rattan": "rattan", "jute": "jute", "seagrass": "jute",
                  "onyx": "onyx", "marble": "marble", "travertine": "travertine", "terrazzo": "terrazzo", "brass": "brass", "bronze": "brass", "velvet": "velvet",
                  "leather": "leather", "linen": "linen", "teak": "teak", "walnut": "walnut", "oak": "oak", "rosewood": "rosewood", "sheesham": "sheesham",
                  "bamboo": "bamboo", "boucle": "boucle", "bouclé": "boucle", "chrome": "chrome", "glass": "glass", "concrete": "concrete", "granite": "granite", "charpai": "rope", "macrame": "rope", "terracotta": "terracotta", "clay": "terracotta", "ceramic": "ceramic", "stone": "stone", "mohair": "mohair", "burl": "burl", "smoke-glass": "glass", "steel": "steel", "iron": "iron", "metal": "metal"}


def materials_in(text):
    """Material / finish words a board item name carries (normalised), e.g. 'Onyx side table' → {'onyx'}."""
    return {MATERIAL_WORDS[w] for w in (text or "").lower().replace(",", " ").split() if w in MATERIAL_WORDS}


def of_family(family, title):
    """Aisle families that are not one category. Balcony Furniture → by the item's head noun (tables are small outdoor side tables unless
    'dining'; chairs/stools → Chairs; swings/loungers → Lounge chairs), all with Balcony in rooms. Studio designs = VV's own made-to-order
    pieces (fluted walls, niches, panels) → whatever the title names, else Panelling only if it says wall/niche/panel; otherwise None (Need a look)."""
    w = set(words(title))
    if family == "Balcony Furniture":
        if w & {"swing", "hammock", "jhoola", "jhula", "oonjal"}:
            return "swing"
        if w & {"lounger", "lounge", "daybed", "recliner"}:
            return "lounge_chair"
        if w & {"stool", "pouf", "ottoman"}:
            return "ottoman"
        if w & {"chair", "armchair", "seat"}:
            return "chair"
        if w & {"sofa", "loveseat"}:
            return "sofa"
        if "bench" in w:
            return "bench"
        if "table" in w:
            return "dining_table" if "dining" in w else "side_table"
        return of(title) or "chair"
    if family == "Studio designs":
        return of(title) or ("panelling" if w & {"wall", "niche", "panel", "fluted", "cladding"} else None)
    return None
