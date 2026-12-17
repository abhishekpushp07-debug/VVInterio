"""MB1 poster templates (REQ-665): 8 layouts on a 1080 × 1350 CSS canvas, rendered at 2× → 2160 × 2700. A template is a function of a Ctx;
in "spec" mode the ctx records slot boxes, in "render"/"live" mode it returns the finished HTML. One source of truth for slots and layout."""
import html as H

W, HT = 1080, 1350
TEMPLATES = [
    ("arch_grid", "Arch Grid", "Japandi — title, arch palette chips top and bottom, six-photo grid"),
    ("scrapbook", "Scrapbook Script", "Neutral Minimalism — script title, offset bordered photos, swatch bars, fabric tile"),
    ("editorial", "Editorial Sheet", "Luxury New Deco — hero, palette, materials & finishes, furniture, lighting, TV wall, decor, footer mark"),
    ("concrete", "Concrete Pinboard", "Industrial — concrete ground, binder clips, labelled swatches, product cut-outs"),
    ("product", "Product Pinboard", "Modern Monochrome — light grey ground, clipped products, material strip"),
    ("washi", "Washi Paper", "Wabi-Sabi — paper ground, washi tape, polaroids"),
    ("flatlay", "Flat-lay", "Warm Neutral — top-down swatch stack + photos"),
    ("stack", "Material Stack", "Sage & Stone — layered material samples + room photo"),
]
TEMPLATE_IDS = [t[0] for t in TEMPLATES]
DEFAULT_FOR = {"Japandi": "arch_grid", "Neutral Minimalism": "scrapbook", "Luxury New Deco": "editorial", "Industrial": "concrete", "Modern Monochrome": "product",
               "Wabi-Sabi": "washi", "Warm Neutral": "flatlay", "Sage & Stone": "stack"}

CLIP = ('<svg class="clip" viewBox="0 0 60 44"><path d="M8 18 H52 V40 H8 Z" fill="#1d1d1d"/><path d="M8 18 H52 V22 H8 Z" fill="#3a3a3a"/>'
        '<path d="M16 20 C16 4 44 4 44 20" stroke="#9a9a9a" stroke-width="3.2" fill="none"/><path d="M21 20 C21 9 39 9 39 20" stroke="#c9c9c9" stroke-width="2" fill="none"/></svg>')
PIN = '<svg class="pin" viewBox="0 0 20 20"><circle cx="10" cy="10" r="7" fill="#b9a27c"/><circle cx="8" cy="8" r="2.4" fill="#e9dcc2"/></svg>'


class Ctx:
    def __init__(self, mode, data=None, assets=None):
        self.mode, self.d, self.a, self.slots, self.texts = mode, data or {}, assets or {}, [], []
        self.base = self.d.get("base", "")

    # photo slot: kind = room | product | tile | flatlay
    def ph(self, sid, kind, x, y, w, h, cls="", style="", label=None, rot=0):
        self.slots.append({"id": sid, "kind": kind, "x": x, "y": y, "w": w, "h": h, "rot": rot})
        if self.mode == "spec":
            return ""
        s = self.a.get(sid)
        tf = f"transform:rotate({rot}deg);" if rot else ""
        box = f'left:{x}px;top:{y}px;width:{w}px;height:{h}px;{tf}{style}'
        lab = f'<span class="lab" data-fit="9">{H.escape(label or (s or {}).get("caption") or "")}</span>' if label is not None else ""
        if not s:
            return f'<div class="ph empty {cls}" data-slot="{sid}" style="{box}"><i>{sid}</i>{lab}</div>'
        pos = f'object-position:{s["fx"] * 100:.1f}% {s["fy"] * 100:.1f}%' if s.get("fx") is not None else ""
        return f'<div class="ph {cls}" data-slot="{sid}" style="{box}"><img src="{H.escape(s["src"])}" style="{pos}" alt="">{lab}</div>'

    def tx(self, text, x, y, w, h, cls="", minpx=8, style=""):
        self.texts.append({"text": text, "x": x, "y": y, "w": w, "h": h})  # M5.7h: text boxes, so a retitle diff can mask exactly the title
        if self.mode == "spec":
            return ""
        return f'<div class="tx {cls}" data-fit="{minpx}" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px;{style}">{text}</div>'

    def e(self, s):
        return H.escape(str(s or ""))

    def pal(self):
        return (self.d.get("palette") or [])[:6]

    def words(self, key, n=4):
        return [self.e(v) for v in (self.d.get(key) or [])[:n]]

    def foot(self, dark=False, y=1302):
        if self.mode == "spec":
            return ""
        col = "#f3efe8" if dark else "#3b3833"
        return (self.tx(self.e(self.d.get("credit_line")), 56, y, 760, 26, "credit", 6, f"color:{col}")
                + f'<div class="mark" style="left:860px;top:{y - 4}px;color:{col}"><b>VV</b> INTERIO<span>{self.e(self.d.get("number"))}</span></div>')


def arch_grid(c):
    p = c.pal()
    top = "".join(f'<div class="arch" style="left:{1024 - (len(p) - i) * 104 + 8}px;top:44px;width:92px;height:100px;background:{x["hex"]}"></div>' for i, x in enumerate(p))
    tw = min(470, 1024 - len(p) * 104 + 8 - 56 - 24)  # title/subtitle stop 24px before the first top swatch (M5.7b)
    bot = "".join(f'<div class="arch" style="left:{56 + i * 108}px;top:1150px;width:96px;height:112px;background:{x["hex"]};filter:saturate(.75) brightness(1.06)"></div>'
                  f'{c.tx(x["name"], 56 + i * 108, 1266, 96, 18, "sw", 7, "text-align:center")}' for i, x in enumerate(p))
    return ('<div class="ground" style="background:#f6f3ee"></div>'
            + c.tx(c.e(c.d.get("title")).upper(), 56, 46, tw, 70, "serif caps", 22, "font-size:58px;letter-spacing:.12em;font-weight:500;color:#2f3b37")
            + c.tx(c.e(c.d.get("subtitle")).upper(), 58, 118, tw - 2, 24, "sans caps", 8, "font-size:13px;letter-spacing:.34em;color:#5d6460")
            + top
            + c.ph("hero", "room", 56, 172, 640, 520)
            + c.ph("r2", "room", 712, 172, 312, 254)
            + c.ph("r3", "room", 712, 438, 312, 254)
            + c.ph("b1", "room", 56, 708, 384, 422)
            + c.ph("b2", "room", 452, 708, 276, 422)
            + c.ph("b3", "flatlay", 740, 708, 284, 422)
            + bot
            + c.tx(" · ".join(c.words("mood_words")), 640, 1196, 384, 40, "serif ital", 10, "font-size:24px;text-align:right;color:#55605b")
            + c.foot())


def scrapbook(c):
    p = c.pal()
    bars = "".join(f'<div class="bar" style="left:{60 + i * 46}px;top:470px;width:34px;height:168px;background:{x["hex"]}"></div>' for i, x in enumerate(p[:4]))
    acc = p[-1]["hex"] if p else "#2f4a3a"
    return ('<div class="ground" style="background:#edecea"></div>'
            + c.tx(c.e(c.d.get("title")), 48, 34, 600, 120, "script", 40, f"font-size:96px;color:{acc};line-height:1.05")
            + f'<div class="block" style="left:668px;top:20px;width:26px;height:110px;background:{p[1]["hex"] if len(p) > 1 else "#7fb79a"}"></div>'
            + c.ph("fabric", "tile", 736, 58, 270, 240, "shadow")
            + c.ph("hero", "room", 268, 176, 420, 560, "border shadow")
            + c.ph("r2", "room", 704, 320, 300, 300, "border shadow")
            + c.ph("r3", "room", 712, 640, 300, 300, "border shadow")
            + c.ph("b1", "room", 340, 756, 356, 290, "border shadow")
            + bars
            + c.tx(c.e(c.d.get("subtitle")), 60, 760, 270, 70, "sans", 10, "font-size:26px;color:#2b2b2b;font-weight:400")
            + "".join(c.tx(x["name"], 60 + i * 46 - 6, 646, 46, 40, "sw", 6, "text-align:center;font-size:9px") for i, x in enumerate(p[:4]))
            + f'<div class="block" style="left:1010px;top:596px;width:36px;height:18px;background:{acc}"></div>'
            + c.tx(" · ".join(c.words("mood_words")), 60, 824, 270, 80, "serif ital", 10, "font-size:24px;color:#4a4a46")
            + c.ph("flat", "flatlay", 60, 1066, 250, 200, "border shadow")
            + c.ph("tile2", "tile", 760, 966, 250, 180, "shadow")
            + f'<div class="block" style="left:770px;top:1176px;width:180px;height:26px;background:{p[2]["hex"] if len(p) > 2 else "#e4f2dc"};opacity:.8"></div>'
            + c.tx(c.e(c.d.get("story")), 350, 1066, 380, 180, "sans", 8, "font-size:15px;line-height:1.55;color:#444")
            + c.foot())


def editorial(c):
    p = c.pal()
    gold = "#b08d57"
    swat = "".join(f'<div class="dot" style="left:{640 + i * 82}px;top:76px;width:62px;height:62px;background:{x["hex"]}"></div>'
                   + c.tx(x["name"], 630 + i * 82, 144, 82, 30, "sw", 6, "text-align:center;font-size:10px") for i, x in enumerate(p[:5]))
    mats = "".join(c.ph(f"m{i + 1}", "tile", 640 + (i % 4) * 99, 240 + (i // 4) * 222, 87, 168, "ml", label="") for i in range(8))
    furn = (c.ph("f1", "product", 56, 742, 300, 196, label="") + c.ph("f2", "product", 372, 742, 300, 196, label="")
            + c.tx("<br>".join(c.words("furniture", 5)), 692, 750, 332, 186, "serif", 9, "font-size:21px;line-height:1.45;color:#3a332b"))
    lights = c.tx("<br>".join(c.words("lighting", 3)), 56, 1172, 300, 70, "serif ital", 8, "font-size:16px;line-height:1.4")
    return ('<div class="ground" style="background:#f8f5ef"></div>'
            + c.ph("hero", "room", 0, 0, 600, 560)
            + c.tx(" · ".join(c.words("mood_words")), 40, 590, 540, 44, "serif ital", 10, "font-size:30px;color:#3a332b")
            + c.tx(c.e(c.d.get("feature_wall")), 40, 638, 540, 50, "sans", 7, "font-size:13px;line-height:1.5;color:#5b5348")
            + '<div class="veil" style="left:0;top:0;width:600px;height:300px"></div>'
            + c.tx(c.e(c.d.get("title")).upper(), 36, 34, 540, 130, "serif caps", 26, "font-size:56px;line-height:1.02;letter-spacing:.06em;color:#fff;font-weight:500;text-shadow:0 2px 14px rgba(0,0,0,.45)")
            + c.tx(c.e(c.d.get("subtitle")).upper(), 38, 172, 520, 26, "sans caps", 8, "font-size:13px;letter-spacing:.32em;color:#fff;font-weight:600;text-shadow:0 1px 3px rgba(0,0,0,.7),0 0 14px rgba(0,0,0,.5)")
            + c.tx("COLOR PALETTE", 640, 30, 380, 30, "sans caps head", 8, f"color:#2a2620;border-bottom:1px solid {gold}")
            + swat
            + c.tx("MATERIALS &amp; FINISHES", 640, 192, 380, 30, "sans caps head", 8, f"color:#2a2620;border-bottom:1px solid {gold}")
            + mats
            + f'<div class="rule" style="left:56px;top:704px;width:968px;background:{gold}"></div>'
            + c.tx("FURNITURE DIRECTION", 56, 712, 600, 26, "sans caps head", 8, "color:#2a2620")
            + furn
            + f'<div class="rule" style="left:56px;top:956px;width:968px;background:{gold}"></div>'
            + c.tx("LIGHTING", 56, 966, 300, 26, "sans caps head", 8)
            + c.ph("l1", "product", 56, 998, 300, 168)
            + lights
            + c.tx(c.e(((c.a.get("tv") or {}).get("caption") or "Room direction")).upper(), 382, 966, 320, 26, "sans caps head", 8)
            + c.ph("tv", "room", 382, 998, 320, 244)
            + c.tx("DECOR ACCENTS", 728, 966, 296, 26, "sans caps head", 8)
            + c.ph("decor", "flatlay", 728, 998, 296, 244)
            + f'<div class="rule" style="left:56px;top:1262px;width:968px;background:{gold}"></div>'
            + c.foot())


def concrete(c):
    p = c.pal()
    sw = "".join(f'<div class="chip" style="left:{620 + i * 84}px;top:1110px;width:72px;height:72px;background:{x["hex"]}"></div>'
                 + c.tx(x["name"], 620 + i * 84, 1188, 72, 22, "tag", 6, "text-align:center") for i, x in enumerate(p[:5]))
    return ('<div class="ground tex" style="background-image:url(%s)"></div>' % c.d.get("tex_concrete", "")
            + c.ph("hero", "room", 56, 92, 520, 380, "border clipd", label="")
            + CLIPS(c, [(300, 64)])
            + c.ph("t1", "tile", 616, 92, 196, 172, "tagged", label="") + c.ph("t2", "tile", 826, 92, 198, 172, "tagged", label="")
            + c.ph("t3", "tile", 616, 280, 408, 176, "tagged", label="")
            + c.tx(c.e(c.d.get("title")).upper(), 56, 500, 520, 64, "serif caps", 24, "font-size:50px;letter-spacing:.1em;color:#1f1f1f;font-weight:600")
            + c.tx(c.e(c.d.get("subtitle")), 58, 566, 520, 30, "sans", 9, "font-size:17px;color:#2f2f2f")
            + c.ph("f1", "product", 56, 620, 330, 260, "card clipd", label="") + CLIPS(c, [(196, 594)])
            + c.ph("r2", "room", 404, 620, 300, 400, "border clipd", label="") + CLIPS(c, [(530, 594)])
            + c.ph("f2", "product", 724, 500, 300, 250, "card clipd", label="") + CLIPS(c, [(850, 474)])
            + c.ph("t4", "tile", 724, 770, 300, 220, "tagged", label="")
            + c.ph("r3", "room", 56, 900, 330, 316, "border clipd", label="") + CLIPS(c, [(196, 874)])
            + c.ph("t5", "tile", 404, 1040, 200, 176, "tagged", label="")
            + sw
            + c.foot(y=1290))


def CLIPS(c, pts):
    return "" if c.mode == "spec" else "".join(f'<div class="clipw" style="left:{x}px;top:{y}px">{CLIP}</div>' for x, y in pts)


def product(c):
    p = c.pal()
    strip = "".join(c.ph(f"m{i + 1}", "tile", 56 + i * 163, 1080, 150, 140, "", label="") for i in range(6))
    return ('<div class="ground tex" style="background-image:url(%s);opacity:1"></div>' % c.d.get("tex_grey", "")
            + c.ph("hero", "room", 56, 56, 640, 400, "border")
            + c.tx(c.e(c.d.get("title")), 724, 64, 300, 120, "serif", 24, "font-size:48px;line-height:1.05;color:#1c1c1c;font-weight:500")
            + c.tx(c.e(c.d.get("subtitle")).upper(), 726, 196, 300, 40, "sans caps", 7, "font-size:12px;letter-spacing:.28em;color:#555")
            + "".join(f'<div class="chip" style="left:{726 + (i % 3) * 100}px;top:{262 + (i // 3) * 98}px;width:88px;height:62px;background:{x["hex"]}"></div>'
                      + c.tx(x["name"], 722 + (i % 3) * 100, 328 + (i // 3) * 98, 96, 26, "sw", 6, "text-align:center") for i, x in enumerate(p[:6]))
            + c.ph("f1", "product", 56, 492, 300, 250, "card clipd", label="") + CLIPS(c, [(176, 466)])
            + c.ph("f2", "product", 372, 492, 300, 250, "card clipd", label="") + CLIPS(c, [(492, 466)])
            + c.ph("l1", "product", 688, 492, 336, 250, "card clipd", label="") + CLIPS(c, [(826, 466)])
            + c.ph("r2", "room", 56, 776, 480, 268, "border")
            + c.ph("r3", "room", 552, 776, 472, 268, "border")
            + strip
            + c.foot(y=1290))


def washi(c):
    tape = lambda x, y, w, r: "" if c.mode == "spec" else f'<div class="tape" style="left:{x}px;top:{y}px;width:{w}px;transform:rotate({r}deg)"></div>'  # noqa: E731
    p = c.pal()
    return ('<div class="ground tex" style="background-image:url(%s)"></div>' % c.d.get("tex_paper", "")
            + c.tx(c.e(c.d.get("title")).upper().replace(" ", "<br>").replace("-", "<br>"), 70, 52, 400, 210, "serif", 40, "font-size:96px;line-height:.92;color:#2e2a24;font-weight:500")
            + c.tx("Mood Board", 90, 262, 320, 70, "script", 20, "font-size:52px;color:#3a352d")
            + c.ph("r1", "room", 540, 112, 410, 438, "shadow") + tape(566, 92, 190, -4)
            + c.ph("flat", "flatlay", 66, 372, 520, 600, "shadow") + tape(210, 352, 240, 3)
            + c.ph("f1", "product", 610, 560, 240, 150, "polaroid") + tape(800, 548, 150, 8)
            + c.ph("r2", "room", 618, 732, 314, 246, "polaroid")
            + c.ph("r3", "room", 150, 1000, 280, 300, "polaroid") + tape(70, 986, 150, -8)
            + c.ph("hero", "room", 460, 1000, 564, 300, "shadow")
            + "".join(f'<div class="dot" style="left:{610 + i * 46}px;top:34px;width:34px;height:34px;background:{x["hex"]}"></div>' for i, x in enumerate(p[:5]))
            + c.tx(" · ".join(c.words("mood_words")), 840, 36, 200, 30, "serif ital", 8, "font-size:18px;color:#5b544a;text-align:right")
            + c.foot(y=1312))


def flatlay(c):
    p = c.pal()
    tiles = (c.ph("t1", "tile", 78, 300, 230, 230, "shadow tagged", label="", rot=-6) + c.ph("t2", "tile", 774, 286, 230, 230, "shadow tagged", label="", rot=5)
             + c.ph("t3", "tile", 70, 640, 230, 230, "shadow tagged", label="", rot=4) + c.ph("t4", "tile", 782, 650, 230, 230, "shadow tagged", label="", rot=-4))
    ovals = "".join(f'<div class="oval" style="left:{258 + i * 116}px;top:940px;width:96px;height:96px;background:{x["hex"]}"></div>'
                    + c.tx(x["name"], 248 + i * 116, 1040, 116, 22, "sw", 6, "text-align:center") for i, x in enumerate(p[:5]))
    return ('<div class="ground tex" style="background-image:url(%s)"></div>' % c.d.get("tex_linen", "")
            + '<div class="ground" style="background:rgba(250,244,234,.55)"></div>'
            + c.tx(c.e(c.d.get("title")), 140, 54, 800, 84, "serif", 30, "font-size:72px;text-align:center;color:#3b2a1e;font-weight:500")
            + c.tx(c.e(c.d.get("subtitle")), 240, 142, 600, 60, "script", 16, "font-size:40px;text-align:center;color:#8a5a3b")
            + c.ph("flat", "flatlay", 345, 250, 390, 620, "shadow")
            + tiles
            + ovals
            + c.ph("r1", "room", 56, 1086, 310, 190, "border shadow") + c.ph("r2", "room", 385, 1086, 310, 190, "border shadow") + c.ph("hero", "room", 714, 1086, 310, 190, "border shadow")
            + c.foot(y=1300))


def stack(c):
    p = c.pal()
    labels = c.d.get("materials") or []
    layers = "".join(c.ph(f"s{i + 1}", "tile", 640 + i * 26, 262 + i * 128, 280, 210, "layer", label=labels[i] if i < len(labels) else "") for i in range(5))
    chips = "".join(f'<div class="chip" style="left:{56 + i * 104}px;top:1150px;width:88px;height:88px;background:{x["hex"]}"></div>'
                    + c.tx(x["name"], 48 + i * 104, 1244, 104, 30, "sw", 6, "text-align:center") for i, x in enumerate(p[:5]))
    return ('<div class="ground" style="background:#eef0ea"></div>'
            + '<div class="block" style="left:0;top:0;width:610px;height:1350px;background:#e3e7de"></div>'
            + c.ph("hero", "room", 0, 0, 590, 552)
            + c.ph("r3", "room", 0, 566, 590, 400)
            + c.tx(" · ".join(c.words("mood_words")), 56, 990, 520, 40, "serif ital", 10, "font-size:28px;color:#4d5a45")
            + c.tx(c.e(c.d.get("story")), 56, 1040, 520, 96, "sans", 8, "font-size:15px;line-height:1.55;color:#3c4237")
            + c.tx(c.e(c.d.get("title")), 640, 56, 400, 110, "serif", 28, "font-size:66px;line-height:1;color:#2f3a2c;font-weight:500")
            + c.tx(c.e(c.d.get("subtitle")), 642, 168, 400, 64, "script", 14, "font-size:38px;color:#5c6b52")
            + layers
            + c.ph("r2", "room", 660, 1010, 364, 230, "border shadow")
            + chips
            + c.foot(y=1300))


FN = {"arch_grid": arch_grid, "scrapbook": scrapbook, "editorial": editorial, "concrete": concrete, "product": product, "washi": washi, "flatlay": flatlay, "stack": stack}


EDGE = 56  # MBR2 R2.3: every photo / tile box keeps this much paper to the right poster edge (scrapbook's right column once ran to 1030 px)


def edge_ok(template):
    return [x["id"] for x in spec(template) if x["x"] + x["w"] > W - EDGE or x["x"] < 0 or x["y"] < 0 or x["y"] + x["h"] > HT]


def spec(template):
    c = Ctx("spec", {"palette": [{"hex": "#000", "name": ""}] * 6, "materials": [""] * 9})
    FN[template](c)
    return c.slots


CSS = """
@font-face{font-family:Corm;src:url(%(f)s/CormorantGaramond-VF.ttf);font-weight:300 700}
@font-face{font-family:Corm;font-style:italic;src:url(%(f)s/CormorantGaramond-Italic-VF.ttf);font-weight:300 700}
@font-face{font-family:Man;src:url(%(f)s/Manrope-VF.ttf);font-weight:200 800}
@font-face{font-family:Pin;src:url(%(f)s/PinyonScript-Regular.ttf)}
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:1080px;height:1350px;overflow:hidden;background:#fff}
#poster{position:relative;width:1080px;height:1350px;overflow:hidden;font-family:Man;color:#2b2b2b}
.ground{position:absolute;inset:0}.tex{background-size:1080px auto;background-repeat:repeat}
.ph{position:absolute;overflow:visible}.ph img{width:100%%;height:100%%;object-fit:cover;display:block}
.ph.empty{background:repeating-linear-gradient(45deg,#e8e2d8,#e8e2d8 10px,#f3eee6 10px,#f3eee6 20px);outline:3px dashed #c0392b}
.ph.empty i{position:absolute;left:8px;top:6px;font:600 12px Man;color:#c0392b}
.border{border:8px solid #fff}.border img{box-shadow:none}
.shadow{box-shadow:0 10px 24px rgba(40,30,20,.18),0 2px 6px rgba(40,30,20,.12)}
.card{background:#fff;padding:14px;box-shadow:0 8px 20px rgba(0,0,0,.18)}
.polaroid{background:#fff;padding:12px 12px 40px;box-shadow:0 10px 22px rgba(40,30,20,.2)}
.clipd{box-shadow:0 12px 26px rgba(0,0,0,.28)}
.tagged{border:6px solid #fff;box-shadow:0 8px 18px rgba(0,0,0,.22)}
.layer{box-shadow:0 18px 30px rgba(30,40,30,.28),0 3px 8px rgba(30,40,30,.18)}
.lab{position:absolute;left:0;bottom:0;max-width:100%%;white-space:nowrap;overflow:hidden;background:rgba(255,255,255,.94);padding:4px 9px;font:500 11px Man;color:#222;letter-spacing:.02em;line-height:1.3}
.tagged .lab{left:-6px;bottom:-6px}.layer .lab{left:10px;top:10px;bottom:auto}
.ml .lab{white-space:normal;height:38px;line-height:1.25;bottom:-42px;font-size:10px;background:none;padding:0}
.tx{position:absolute;overflow:hidden}.serif{font-family:Corm}.sans{font-family:Man}.ital{font-style:italic}.script{font-family:Pin;font-weight:400}
.caps{text-transform:uppercase}.head{font:600 12px Man;letter-spacing:.26em;padding-bottom:6px}
.sw{font:500 10px Man;color:#3d3a35;line-height:1.25}.tag{font:600 10px Man;color:#1f1f1f;background:rgba(255,255,255,.9);padding:3px 4px;line-height:1.2}
.credit{font:400 9.5px Man;letter-spacing:.02em;line-height:26px;white-space:nowrap}
.arch{position:absolute;border-radius:48px 48px 0 0}.dot{position:absolute;border-radius:50%%;box-shadow:inset 0 0 0 1px rgba(0,0,0,.06)}
.oval{position:absolute;border-radius:50%%;box-shadow:0 6px 14px rgba(60,40,20,.2)}
.chip{position:absolute;box-shadow:0 4px 10px rgba(0,0,0,.2)}.bar,.block{position:absolute}
.rule{position:absolute;height:1px}.veil{position:absolute;background:linear-gradient(180deg,rgba(20,16,10,.7) 0%%,rgba(20,16,10,.45) 62%%,rgba(20,16,10,0))}
.clipw{position:absolute;width:60px;height:44px;z-index:5}.clip{width:60px;height:44px;filter:drop-shadow(0 3px 3px rgba(0,0,0,.4))}
.tape{position:absolute;height:46px;z-index:5;background:rgba(236,230,218,.78);box-shadow:0 2px 4px rgba(0,0,0,.08);
 clip-path:polygon(0 8%%,4%% 0,10%% 9%%,16%% 1%%,23%% 8%%,31%% 0,40%% 7%%,50%% 1%%,60%% 8%%,70%% 0,80%% 7%%,90%% 1%%,100%% 8%%,98%% 92%%,90%% 100%%,80%% 92%%,70%% 100%%,60%% 93%%,50%% 100%%,40%% 92%%,30%% 100%%,20%% 93%%,10%% 100%%,2%% 92%%)}
.mark{position:absolute;width:164px;text-align:right;font:500 15px Corm;letter-spacing:.32em;white-space:nowrap}.mark b{font-weight:700}
.mark span{display:block;font:500 9px Man;letter-spacing:.22em;opacity:.75;margin-top:1px}
"""

FIT_JS = """() => {
  const out = {overflow: [], empty: [], broken: [], overlap: []};
  document.querySelectorAll('[data-fit]').forEach(el => {
    if (!el.textContent.trim()) return;
    let s = parseFloat(getComputedStyle(el).fontSize), min = parseFloat(el.dataset.fit);
    const over = () => el.scrollWidth > el.clientWidth + 1 || el.scrollHeight > el.clientHeight + 1;
    while (over() && s > min) { s -= 0.5; el.style.fontSize = s + 'px'; }
    if (over()) out.overflow.push((el.textContent || '').slice(0, 40));
  });
  const arches = [...document.querySelectorAll('.arch')].map(a => a.getBoundingClientRect());
  document.querySelectorAll('.tx').forEach(el => {
    if (!el.textContent.trim()) return;
    const rg = document.createRange(); rg.selectNodeContents(el); const r = rg.getBoundingClientRect();
    if (arches.some(a => r.left < a.right && r.right > a.left && r.top < a.bottom && r.bottom > a.top)) out.overlap.push((el.textContent || '').slice(0, 40));
  });
  document.querySelectorAll('.ph.empty').forEach(el => out.empty.push(el.dataset.slot));
  document.querySelectorAll('.ph img').forEach(im => { if (!im.complete || !im.naturalWidth) out.broken.push(im.closest('.ph').dataset.slot); });
  return out;
}"""


def page(template, data, assets, fonts_base, mode="render"):
    c = Ctx(mode, data, assets)
    body = FN[template](c)
    fit = "" if mode == "render" else f"<script>window.addEventListener('load',()=>document.fonts.ready.then(()=>({FIT_JS})()))</script>"
    return f'<!doctype html><html><head><meta charset="utf-8"><style>{CSS % {"f": fonts_base}}</style></head><body><div id="poster">{body}</div>{fit}</body></html>'
