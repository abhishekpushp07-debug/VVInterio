"""LIB1 free gates that need no CLIP (preview curation and the live reader share them): colour words vs a crop's dominant colours."""
import colorsys  # noqa: F401
import taxonomy as tx

COLOUR = {"sage": {"green"}, "olive": {"green"}, "emerald": {"green"}, "green": {"green"}, "teal": {"green", "blue"}, "navy": {"blue"}, "blue": {"blue"},
          "indigo": {"blue"}, "sapphire": {"blue"}, "cobalt": {"blue"}, "azure": {"blue"}, "jade": {"green"}, "forest": {"green"}, "coral": {"pink", "orange"}, "peach": {"orange", "pink"}, "wine": {"red", "purple"}, "burgundy": {"red", "purple"}, "blush": {"pink"}, "pink": {"pink"}, "rose": {"pink"}, "terracotta": {"orange", "brown", "red"}, "rust": {"orange", "brown", "red"},
          "red": {"red"}, "maroon": {"red", "brown"}, "mustard": {"yellow", "orange"}, "yellow": {"yellow"}, "ochre": {"yellow", "orange", "brown"},
          "ivory": {"white"}, "cream": {"white"}, "white": {"white"}, "pearl": {"white"}, "beige": {"white", "brown"}, "sand": {"white", "brown"},
          "charcoal": {"black", "grey"}, "black": {"black"}, "grey": {"grey"}, "gray": {"grey"}, "walnut": {"brown"}, "brown": {"brown"}, "tan": {"brown", "orange"},
          "purple": {"purple"}, "plum": {"purple"}, "lilac": {"purple"}}


DEEP = {"sapphire", "navy", "cobalt", "forest", "emerald", "wine", "burgundy", "charcoal"}
PALE = {"blush", "powder", "pastel", "ivory", "cream", "sage"}


def family(rgb):
    r, g, b = [x / 255 for x in rgb]
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    if v < 0.18:
        return "black"
    if s < 0.15:
        return "white" if v > 0.8 else "grey"
    if 0.03 < h <= 0.11 and v < 0.6:
        return "brown"
    return ["red", "orange", "yellow", "green", "green", "blue", "blue", "purple", "pink", "red"][min(9, int(((h + 0.03) % 1) * 10))]


def tones(im):  # dominant colours (≥10%) as (family, HLS lightness)
    import colorsys
    q = im.convert("RGB").resize((64, 64)).quantize(6)
    pal, counts = q.getpalette(), sorted(q.getcolors(), reverse=True)
    return [(family(pal[3 * i:3 * i + 3]), colorsys.rgb_to_hls(*[c / 255 for c in pal[3 * i:3 * i + 3]])[1]) for n, i in counts if n / 4096 >= 0.10]


def colour_ok(name, crop):  # hue family, plus deep words need a dark dominant colour and pale words a light one
    ws = [w_ for w_ in norm(name).split() if w_ in COLOUR or w_ in DEEP or w_ in PALE]
    if not ws:
        return True
    t = tones(crop)
    for w_ in ws:
        fam = COLOUR.get(w_)
        ok = [L for f, L in t if not fam or f in fam]
        if w_ in DEEP:
            ok = [L for L in ok if L < 0.40]
        elif w_ in PALE:
            ok = [L for L in ok if L >= 0.65]
        if ok:
            return True
    return False


def norm(t):
    return " ".join(tx.words(t))
