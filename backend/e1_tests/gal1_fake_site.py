"""GAL1 local fake walkthrough sites (no external calls): tour.js `const rooms=[…]`, gallery/{i}.jpg, thumbs/d{i}.jpg, <Name>_Plan.pdf, <Name>_360_Plan.pdf.
  /olive/    9 rooms like Olive (Ensuite + Common bath have no space)      /olive-b/  Olive with 1 photo added (Study) and 1 changed (Dining)
  /marine/   8 rooms like Marine                                             /broken/   tour.js without `const rooms`
  cd /app/backend && python e1_tests/gal1_fake_site.py 8765   → serves http://127.0.0.1:8765/olive/ … until stopped"""
import io
import json
import sys
import threading
from functools import lru_cache
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from PIL import Image, ImageDraw

OLIVE = [("Living room", "Living", "8′10″ × 9′11″"), ("Dining room", "Dining", "8′10″ × 13′5″ max"), ("Kids’ bedroom", "Kids", "8′5″ × 8′10″"),
         ("Guest bedroom", "Guest", "10′0″ × 9′6″"), ("Balcony", "Balcony", "4′0″ × 9′11″"), ("Master bedroom", "Master", "11′0″ × 12′0″"),
         ("Ensuite", "Ensuite", "5′0″ × 7′6″"), ("Kitchen", "Kitchen", "7′6″ × 9′0″"), ("Common bath", "Common", "5′0″ × 7′0″")]
MARINE = [("Living room", "Living", "11′0″ × 14′0″"), ("Dining area", "Dining", "9′0″ × 10′0″"), ("Kitchen", "Kitchen", "8′0″ × 9′0″"), ("Guest bedroom", "Guest", "10′0″ × 11′0″"),
          ("Balcony", "Balcony", "4′6″ × 12′0″"), ("Master bedroom", "Master", "12′0″ × 13′0″"), ("Ensuite", "Ensuite", "5′0″ × 8′0″"), ("Common bath", "Common", "5′0″ × 7′0″")]
# answer key for the fixture models (spaces = MOD1 suggestions): room → space name, None = Not mapped
KEY_OLIVE = {"Living room": "Living room", "Dining room": "Dining", "Kids’ bedroom": "Bedroom 2", "Guest bedroom": "Guest/Child room", "Balcony": "Balconies",
             "Master bedroom": "Master bedroom", "Ensuite": None, "Kitchen": "Kitchen", "Common bath": None}
KEY_MARINE = {"Living room": "Living room", "Dining area": "Dining", "Kitchen": "Kitchen", "Guest bedroom": "Guest/Child room", "Balcony": "Balconies",
              "Master bedroom": "Master bedroom", "Ensuite": None, "Common bath": None}
COLOURS = ["#8a5a44", "#3f6e5a", "#c9a227", "#4b6584", "#a33d4c", "#6d4c8a", "#2d7d8c", "#b5651d", "#556b2f", "#7a7a7a"]


def rooms_of(site):
    base = MARINE if site == "marine" else OLIVE
    return base + ([("Study", "Study", "8′0″ × 8′0″")] if site == "olive-b" else [])


def tour_js(site):
    if site == "broken":
        return "const spaces=window.__x||[];\nfunction go(){}\n"
    rows = [{"name": n, "short": s, "area": "120.5", "shared": i < 2, "dims": d, "detail": "Fixture room", "xy": [1, 2, 3], "pos": [0.1, 0.2, 0.3], "yaw": 1.0, "lat": 0.0}
            for i, (n, s, d) in enumerate(rooms_of(site))]
    name = site.split("-")[0].title()
    return (f"// {name} fake tour\nconst rooms={json.dumps(rows, ensure_ascii=False)};\nconst moods=[];\n"
            f"for(const link of document.querySelectorAll(\"a[href$='.pdf']\"))if(link.getAttribute(\"href\").includes(\"Plan.pdf\")){{link.href=x?\"{name}_360_Plan.pdf\":\"{name}_Plan.pdf\"}}\n"
            "photo.src='gallery/'+k+'.jpg';\n")


@lru_cache(maxsize=64)
def photo(site, i, thumb=False):
    rooms = rooms_of(site)
    changed = site == "olive-b" and i == 1
    w, h = (900, 1200) if i == 4 else (1600, 1000)  # the balcony is portrait: never stretched
    im = Image.new("RGB", (w, h), COLOURS[(i + (5 if changed else 0)) % len(COLOURS)])
    d = ImageDraw.Draw(im)
    d.rectangle([40, 40, w - 40, h - 40], outline="white", width=12)
    d.ellipse([w // 2 - 120, h // 2 - 120, w // 2 + 120, h // 2 + 120], fill="white")
    d.text((70, 70), f"{site.split('-')[0]} · {rooms[i][0]}{' · new look' if changed else ''}", fill="white")
    if thumb:
        im.thumbnail((240, 240))
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=82)
    return buf.getvalue()


@lru_cache(maxsize=8)
def plan_pdf(site, three60=False):
    import pymupdf
    doc = pymupdf.open()
    for n in range(2):
        p = doc.new_page(width=842, height=595)
        p.draw_rect(pymupdf.Rect(60, 60, 780, 535), color=(0.2, 0.2, 0.2), width=3)
        for k, (room, _, dims) in enumerate(rooms_of(site)[:6]):
            x, y = 70 + (k % 3) * 236, 70 + (k // 3) * 230
            p.draw_rect(pymupdf.Rect(x, y, x + 226, y + 220), color=(0.3, 0.3, 0.5), width=1.5)
            p.insert_text((x + 12, y + 30), f"{room} {dims}".encode("ascii", "ignore").decode(), fontsize=11)
        p.insert_text((70, 560), f"{site.title()} plan · page {n + 1}{' · 360 links' if three60 else ''}", fontsize=14)
    return doc.tobytes()


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):  # noqa: N802
        parts = self.path.split("?")[0].strip("/").split("/")
        site, rest = parts[0], "/".join(parts[1:])
        if site not in ("olive", "olive-b", "marine", "broken"):
            return self.send_error(404)
        name = site.split("-")[0].title()
        n = len(rooms_of(site))
        body, ct = None, None
        if rest in ("", "index.html"):
            body, ct = f'<html><head><script src="tour.js?v=1"></script></head><body><a href="{name}_Plan.pdf">Plan</a></body></html>'.encode(), "text/html"
        elif rest == "tour.js":
            body, ct = tour_js(site).encode("utf-8"), "application/javascript"
        elif rest.startswith("gallery/") and rest[8:-4].isdigit() and int(rest[8:-4]) < n and site != "broken":
            body, ct = photo(site, int(rest[8:-4])), "image/jpeg"
        elif rest.startswith("thumbs/d") and rest[8:-4].isdigit() and int(rest[8:-4]) < n:
            body, ct = photo(site, int(rest[8:-4]), True), "image/jpeg"
        elif rest in (f"{name}_Plan.pdf", f"{name}_360_Plan.pdf") and site != "broken":
            body, ct = plan_pdf(site.split("-")[0], "_360_" in rest), "application/pdf"
        if body is None:
            return self.send_error(404)
        self.send_response(200)
        self.send_header("Content-Type", ct)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def serve(port=0):
    """Start in a thread → (server, base_url)."""
    srv = ThreadingHTTPServer(("127.0.0.1", port), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}"


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
    print(f"serving http://127.0.0.1:{port}/olive/ /olive-b/ /marine/ /broken/", flush=True)
    ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()
