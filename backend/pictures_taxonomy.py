"""ID1 picture taxonomy (REQ-646, REQ-648): picture room classes mapped from the 20 area types, curated style keyword lists and the no-AI search-plan generator."""

# id, label, area types, search terms, CLIP prompts
ROOM_CLASSES = [
    ("living", "Living room", ["living", "drawing"], ["living room"], ["a living room with a sofa", "a cosy family living room interior", "a living room corner with an armchair and a side table", "a living room sideboard with art on the wall"]),
    ("tv_wall", "TV wall", ["living", "drawing", "master_bedroom", "bedroom"], ["tv wall unit", "tv unit living room"], ["a living room wall with a large flat-screen television and a TV cabinet", "a TV unit wall with a mounted black television screen"]),
    ("dining", "Dining", ["dining"], ["dining room"], ["a dining room with a dining table surrounded by chairs"]),
    ("kitchen_straight", "Kitchen · straight", ["kitchen"], ["straight kitchen", "one wall kitchen"], ["a single-wall straight kitchen with all cabinets on one wall"]),
    ("kitchen_l", "Kitchen · L-shape", ["kitchen"], ["l shaped kitchen"], ["an L-shaped kitchen with counters on two adjoining walls"]),
    ("kitchen_u", "Kitchen · U-shape", ["kitchen"], ["u shaped kitchen"], ["a U-shaped kitchen with counters on three walls"]),
    ("kitchen_parallel", "Kitchen · parallel", ["kitchen"], ["galley kitchen", "parallel kitchen"], ["a parallel galley kitchen with two facing counters"]),
    ("kitchen_island", "Kitchen · island", ["kitchen"], ["kitchen island"], ["a kitchen with a central kitchen island", "a kitchen island counter with bar stools"]),
    ("master_bedroom", "Master bedroom", ["master_bedroom"], ["master bedroom"], ["a spacious master bedroom with a large double bed"]),
    ("bedroom", "Bedroom", ["bedroom", "guest_bedroom", "parents_bedroom", "servant_room"], ["bedroom"], ["a bedroom with a bed", "a simple guest bedroom"]),
    ("kids", "Kids room", ["kids_bedroom"], ["kids bedroom", "children room"], ["a children's bedroom with playful decor", "a kids room with bunk bed and toys"]),
    ("study", "Study / home office", ["study"], ["home office", "study room"], ["a home office with a work desk, a computer and an office chair", "a study room with a writing desk and bookshelves"]),
    ("wardrobe_wall", "Wardrobe wall", ["walk_in_wardrobe", "master_bedroom", "bedroom"], ["wardrobe", "walk in closet"], ["a built-in wardrobe wall with tall shutters", "a walk-in closet with open shelves"]),
    ("ceiling", "Ceiling", ["living", "drawing", "dining", "master_bedroom", "bedroom", "foyer"], ["false ceiling", "ceiling design"], ["a decorative false ceiling with cove lighting, looking up"]),
    ("pooja", "Pooja", ["puja"], ["pooja room", "puja mandir"], ["a Hindu pooja room with a small temple mandir"]),
    ("foyer", "Foyer / entrance", ["foyer"], ["entryway", "foyer"], ["an entrance foyer with a console table and a mirror", "a home entryway hallway", "a narrow console table with art in an entrance"]),
    ("balcony", "Balcony", ["balcony", "terrace"], ["balcony", "terrace garden"], ["an apartment balcony with plants and seating", "a terrace garden seating area"]),
    ("utility", "Utility", ["utility", "servant_room"], ["laundry room", "utility room"], ["a laundry utility room with a washing machine and drying rack, without a toilet"]),
    ("bath", "Bath", ["master_washroom", "common_washroom", "powder_room"], ["bathroom"], ["a bathroom with a washbasin and shower", "a powder room with a vanity"]),
]
ROOM_IDS = [r[0] for r in ROOM_CLASSES]
ROOM_LABEL = {r[0]: r[1] for r in ROOM_CLASSES}
# prompts that mean "not a usable home-interior picture"
NOT_ROOM = ["a photo of the outside of a building", "a product photo on a plain background", "an office workspace with many desks",
            "a restaurant or cafe interior", "a hotel lobby", "a shop or store interior", "a close-up portrait of a person", "a landscape photo of nature",
            "a museum or public building interior", "a cellar or basement vault", "a glass roof of a station or mall", "an empty corridor in an office building", "an illustration or graphic, not a photo", "the outside of a temple or monument"]

# id, label, level fit, search keywords, CLIP prompt, palette
STYLES = [
    ("minimal-1", "Rice Paper", ["minimal"], ["minimalist white"], "a minimalist white interior with linen and pale ash wood", None),
    ("minimal-2", "Pale Travertine", ["minimal"], ["travertine minimalist"], "a calm minimalist interior with beige travertine stone", None),
    ("minimal-3", "Limestone Air", ["minimal"], ["limestone minimal"], "an airy minimal interior with limestone and soft grey", None),
    ("minimal-4", "Cloud Blue", ["minimal"], ["soft blue minimalist"], "a minimal interior with soft powder blue accents", None),
    ("minimal-5", "Concrete Calm", ["minimal"], ["concrete minimalist"], "a minimal interior with microcement and concrete walls", None),
    ("modern-1", "Graphite Line", ["modern"], ["modern graphite"], "a modern interior in graphite grey with black metal lines", None),
    ("modern-2", "Cinnamon Oak", ["modern"], ["modern oak warm"], "a warm modern interior with oak wood and cinnamon tones", None),
    ("modern-3", "Blue Pottery", ["modern"], ["modern blue accent"], "a modern interior with cobalt blue pottery accents", None),
    ("modern-4", "Smoked Walnut", ["modern"], ["walnut modern"], "a modern interior with dark smoked walnut wood", None),
    ("modern-5", "Ink and Ivory", ["modern"], ["black and white modern"], "a modern interior in ink black and ivory", None),
    ("royal-1", "Champagne Mist", ["royal"], ["champagne luxury"], "a luxurious interior in champagne gold and cream", None),
    ("royal-2", "Sapphire Hall", ["royal"], ["navy blue luxury"], "a luxurious interior with sapphire blue velvet and brass", None),
    ("royal-3", "Ruby Court", ["royal"], ["burgundy luxury"], "a rich luxurious interior with ruby red and gold", None),
    ("royal-4", "Bronze Studio", ["royal"], ["bronze luxury"], "a luxury interior with bronze metal and dark stone", None),
    ("royal-5", "Plum Library", ["royal"], ["plum luxury"], "a luxurious library-like interior in deep plum", None),
    ("scandinavian", "Scandinavian", ["minimal", "modern"], ["scandinavian"], "a Scandinavian interior with light wood and white walls", ["#F4F1EA", "#D9CFC1", "#B7A58C", "#8A9A8C", "#3E3E3C"]),
    ("japandi", "Japandi", ["minimal", "modern"], ["japandi"], "a Japandi interior mixing Japanese and Scandinavian calm with low wood furniture", ["#EFE8DC", "#CDBBA1", "#8C6E4F", "#5B5A4E", "#2F2C28"]),
    ("wabi-sabi", "Wabi-Sabi", ["minimal"], ["wabi sabi"], "a wabi-sabi interior with lime plaster walls and raw textures", ["#E8E1D4", "#CBB89D", "#A28B6E", "#7C6F60", "#4A4238"]),
    ("neutral-minimal", "Neutral Minimalism", ["minimal"], ["neutral minimalist"], "a neutral minimalist interior in beige and greige", ["#F2EEE7", "#E0D6C8", "#C2B4A1", "#9A8C7B", "#5F574D"]),
    ("warm-neutral", "Warm Neutral", ["minimal", "modern"], ["warm neutral"], "a warm neutral interior with caramel leather and boucle", ["#F1E6D6", "#D9BFA0", "#B98B5E", "#8A5A3B", "#4D3A2C"]),
    ("new-deco", "Luxury New Deco", ["royal"], ["art deco luxury"], "a luxury art deco interior with fluted panels, brass and marble", ["#EDE4D3", "#C9A66B", "#1F3B4D", "#7A2E3A", "#1C1C1C"]),
    ("industrial", "Industrial", ["modern"], ["industrial loft"], "an industrial interior with exposed brick, metal and concrete", ["#D8D2C8", "#9B8F80", "#6E5A48", "#4A4A48", "#232323"]),
    ("monochrome", "Modern Monochrome", ["modern"], ["monochrome"], "a modern monochrome black and white interior", ["#FFFFFF", "#D9D9D9", "#8C8C8C", "#3D3D3D", "#111111"]),
    ("sage-stone", "Sage & Stone", ["minimal", "modern"], ["sage green"], "an interior with sage green walls and natural stone", ["#E9E7DD", "#BFC6B0", "#8E9C7E", "#6B6F5E", "#3F4237"]),
    ("indian-contemporary", "Indian Contemporary", ["modern", "royal"], ["indian contemporary", "indian home"], "a contemporary Indian home interior with teak wood, brass and handloom textiles", ["#F3E9D8", "#D8B07A", "#A0522D", "#2E5E4E", "#3B2A20"]),
    ("indian-traditional", "Traditional Indian", ["royal"], ["traditional indian"], "a traditional Indian interior with carved wood, brass lamps and jharokha", ["#F2E3C6", "#C98B3C", "#8B2E1F", "#5A3A22", "#2B1D14"]),
    ("chettinad", "Chettinad Heritage", ["royal"], ["chettinad", "south indian heritage"], "a Chettinad heritage interior with athangudi tiles and teak pillars", ["#EFE3CF", "#C8553D", "#E1A140", "#2D6A6A", "#3A2618"]),
    ("kerala", "Kerala Wooden", ["modern", "royal"], ["kerala home", "kerala traditional"], "a Kerala traditional home interior with dark wood and red oxide floors", ["#EDE2CC", "#B5651D", "#7B3F22", "#3E5C3A", "#24180F"]),
    ("rajasthani", "Rajasthani Royal", ["royal"], ["rajasthani", "jaipur interior"], "a Rajasthani royal interior with jaali screens, block prints and pink stone", ["#F4E1D2", "#E28B71", "#C2185B", "#1F5F8B", "#5D3A1A"]),
    ("indo-boho", "Indo Boho", ["minimal", "modern"], ["boho indian", "bohemian"], "a bohemian Indian interior with cane, jute rugs and indoor plants", ["#F1E7D7", "#D4A373", "#A3B18A", "#BC6C25", "#3D3B30"]),
]
STYLE_IDS = [s[0] for s in STYLES]
STYLE_LABEL = {s[0]: s[1] for s in STYLES}
LEVELS = {"minimal": "Minimal", "modern": "Modern", "royal": "Royal"}
MATERIALS = ["light oak wood", "dark walnut wood", "teak wood", "white marble", "terrazzo", "concrete", "rattan and cane", "brass", "black metal",
             "linen fabric", "velvet", "leather", "jute rug", "lime plaster", "glass", "stone tiles", "patterned tiles", "wallpaper"]
INDIAN_FIT = (["an interior of a compact Indian city apartment", "a modern flat interior in Mumbai, Pune or Bangalore", "an Indian home with a balcony and marble floor"],
              ["a large American suburban house interior", "a European country villa interior", "a luxury hotel suite", "a log cabin interior"])
ANGLES = {"wide": "a wide-angle photo showing the whole room", "detail": "a close-up detail photo of decor or furniture", "evening": "a room at night lit by warm lamps"}
ROOM_PHOTO = ["a photo of a room interior with furniture", "an interior design photo of a home"]
CHECKS = {"people": (["a photo of a person", "a portrait of people", "people sitting and talking", "a woman posing for the camera"], ROOM_PHOTO),
          "text": (["a photo covered with a large watermark", "a poster with big text and typography", "a screenshot with text", "an advertisement with a logo and words"], ROOM_PHOTO)}
CORE_ROOMS = ["living", "tv_wall", "dining", "kitchen_l", "kitchen_parallel", "master_bedroom", "bedroom", "kids", "wardrobe_wall", "foyer", "bath", "pooja"]


def search_plan(style=None, room=None):
    """Deterministic style × room queries (no AI). Core rooms first so coverage fills where InDesign needs it."""
    rooms = [r for r in ROOM_CLASSES if not room or r[0] == room]
    rooms.sort(key=lambda r: (r[0] not in CORE_ROOMS, CORE_ROOMS.index(r[0]) if r[0] in CORE_ROOMS else 0))
    styles = [s for s in STYLES if not style or s[0] == style]
    per_room = [[{"style": s[0], "room": r[0], "q": f"{kw} {term} interior", "short": f"{kw.split()[0]} {term}"} for s in styles for kw in s[3] for term in r[3]] for r in rooms]
    out = []
    for k in range(max(len(x) for x in per_room)):
        out += [x[k] for x in per_room if k < len(x)]
    return out


def area_to_classes(area_type):
    return [r[0] for r in ROOM_CLASSES if area_type in r[2]]
