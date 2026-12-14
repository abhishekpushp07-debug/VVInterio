"""ID1 provider connectors (REQ-647): official APIs only. Unsplash = hotlink + attribution + download ping; Pixabay = stored copy + credit; Openverse / Wikimedia Commons = CC0, PDM, CC-BY, CC-BY-SA only, stored with credit + licence link; Pexels only when PEXELS_API_KEY exists. Keys are read from the environment and never logged."""
import html
import os
import re

import requests

UA = {"User-Agent": "VVInterio/1.0 (interior studio picture curation; https://decor-suite-1.emergent.host)"}
UTM = "utm_source=vv_interio&utm_medium=referral"
ALLOWED = {"cc0", "pdm", "by", "by-sa"}
LICENCE_LABEL = {"cc0": "CC0", "pdm": "Public domain", "by": "CC BY", "by-sa": "CC BY-SA", "unsplash": "Unsplash License", "pixabay": "Pixabay Content License", "pexels": "Pexels License",
                 "vv-own": "VV Interio own work", "permission": "Written permission"}
LIMITS = {"unsplash": {"per": "hour", "limit": 50, "reserve": 8}, "pixabay": {"per": "minute", "limit": 100, "reserve": 5},
          "openverse": {"per": "minute", "limit": 60, "reserve": 5}, "wikimedia": {"per": "minute", "limit": 60, "reserve": 5}, "pexels": {"per": "hour", "limit": 200, "reserve": 10}}
STORED = {"pixabay", "openverse", "wikimedia", "vault", "vv_upload"}  # Unsplash / Pexels are hotlinked, never stored


def enabled():
    return {"unsplash": bool(os.environ.get("UNSPLASH_ACCESS_KEY")), "pixabay": bool(os.environ.get("PIXABAY_API_KEY")), "openverse": True, "wikimedia": True,
            "pexels": bool(os.environ.get("PEXELS_API_KEY"))}


def _rate(r, rem, lim):
    try:
        return {"remaining": int(r.headers.get(rem)), "limit": int(r.headers.get(lim))}
    except (TypeError, ValueError):
        return {}


def unsplash(q, page=1, per_page=30):
    r = requests.get("https://api.unsplash.com/search/photos", params={"query": q, "page": page, "per_page": per_page, "content_filter": "high"},
                     headers={**UA, "Authorization": f"Client-ID {os.environ['UNSPLASH_ACCESS_KEY']}", "Accept-Version": "v1"}, timeout=30)
    rate = _rate(r, "X-Ratelimit-Remaining", "X-Ratelimit-Limit")
    r.raise_for_status()
    out = []
    for x in r.json().get("results", []):
        u = x["user"]
        raw = x["urls"]["raw"]
        out.append({"source": "unsplash", "source_id": x["id"], "title": (x.get("alt_description") or x.get("description") or "")[:200], "width": x["width"], "height": x["height"],
                    "preview_url": x["urls"]["small"], "display": {"src": f"{raw}&w=2000&fit=max&q=80&fm=jpg", "thumb": x["urls"]["small"], "card": x["urls"]["regular"]},
                    "credit": {"name": u["name"], "url": f"{u['links']['html']}?{UTM}", "site_url": f"https://unsplash.com/?{UTM}", "text": f"Photo by {u['name']} on Unsplash"},
                    "licence": {"code": "unsplash", "label": LICENCE_LABEL["unsplash"], "url": "https://unsplash.com/license"},
                    "landing_url": f"{x['links']['html']}?{UTM}", "download_location": x["links"]["download_location"], "tags": [t.get("title") for t in x.get("tags", [])][:8]})
    return out, rate


def unsplash_ping(download_location):
    """Unsplash API guideline: trigger the download endpoint when a photo is used (approved)."""
    r = requests.get(download_location, headers={**UA, "Authorization": f"Client-ID {os.environ['UNSPLASH_ACCESS_KEY']}", "Accept-Version": "v1"}, timeout=20)
    return r.status_code, _rate(r, "X-Ratelimit-Remaining", "X-Ratelimit-Limit")


def pixabay(q, page=1, per_page=100):
    r = requests.get("https://pixabay.com/api/", params={"key": os.environ["PIXABAY_API_KEY"], "q": q[:100], "image_type": "photo", "safesearch": "true",
                                                         "page": page, "per_page": per_page, "min_width": 1600}, headers=UA, timeout=30)
    rate = _rate(r, "X-RateLimit-Remaining", "X-RateLimit-Limit")
    r.raise_for_status()
    out = []
    for x in r.json().get("hits", []):
        out.append({"source": "pixabay", "source_id": str(x["id"]), "title": x.get("tags", "")[:200], "width": x["imageWidth"], "height": x["imageHeight"],
                    "preview_url": x["webformatURL"], "store_url": x["largeImageURL"],
                    "credit": {"name": x["user"], "url": f"https://pixabay.com/users/{x['user']}-{x['user_id']}/", "site_url": "https://pixabay.com/", "text": f"Image by {x['user']} from Pixabay"},
                    "licence": {"code": "pixabay", "label": LICENCE_LABEL["pixabay"], "url": "https://pixabay.com/service/license-summary/"},
                    "landing_url": x["pageURL"], "tags": [t.strip() for t in x.get("tags", "").split(",")][:8]})
    return out, rate


def openverse_row(x):
    lic = (x.get("license") or "").lower()
    return {"source": "openverse", "source_id": x["id"], "title": (x.get("title") or "")[:200], "width": x.get("width") or 0, "height": x.get("height") or 0,
            "preview_url": x.get("thumbnail") or x.get("url"), "store_url": x.get("url"), "provider": x.get("provider"),
            "credit": {"name": x.get("creator") or "Unknown creator", "url": x.get("creator_url"), "site_url": x.get("foreign_landing_url"), "text": x.get("attribution") or f"{x.get('title')} by {x.get('creator')}"},
            "licence": {"code": lic, "label": f"{LICENCE_LABEL.get(lic, lic.upper())} {x.get('license_version') or ''}".strip(), "url": x.get("license_url")},
            "landing_url": x.get("foreign_landing_url"), "tags": [t.get("name") for t in (x.get("tags") or [])][:8]}


def openverse(q, page=1, per_page=20, licence="cc0,pdm,by,by-sa"):
    r = requests.get("https://api.openverse.org/v1/images/", params={"q": q, "license": licence, "size": "large", "category": "photograph", "mature": "false", "page": page, "page_size": per_page},
                     headers=UA, timeout=40)
    rate = _rate(r, "X-RateLimit-Available-anon_burst", "X-RateLimit-Limit-anon_burst")
    r.raise_for_status()
    return [openverse_row(x) for x in r.json().get("results", [])], rate


def _wm_licence(short):
    s = (short or "").lower().replace("cc-", "cc ").strip()
    if not s or "nc" in s.split() or "-nc" in s or "nd" in s.split() or "-nd" in s:
        return None
    if s.startswith("cc0") or "cc zero" in s:
        return "cc0"
    if s.startswith("public domain") or s in ("pd", "pdm") or s.startswith("pd-"):
        return "pdm"
    if re.match(r"^cc by[- ]sa", s):
        return "by-sa"
    if re.match(r"^cc by( |$)", s):
        return "by"
    return None


def _strip(h):
    return html.unescape(re.sub(r"<[^>]+>", "", h or "")).strip()[:160]


def wikimedia(q, page=1, per_page=40):
    return _wm({"generator": "search", "gsrsearch": f"{q} filetype:bitmap", "gsrnamespace": 6, "gsrlimit": per_page, "gsroffset": (page - 1) * per_page})


def wikimedia_pageid(pid):
    return _wm({"pageids": pid})


def _wm(params):
    r = requests.get("https://commons.wikimedia.org/w/api.php", params={"action": "query", "format": "json", **params, "prop": "imageinfo",
                                                                        "iiprop": "url|size|extmetadata|mime", "iiurlwidth": 2000}, headers=UA, timeout=40)
    r.raise_for_status()
    out = []
    for p in (r.json().get("query") or {}).get("pages", {}).values():
        ii = (p.get("imageinfo") or [{}])[0]
        if ii.get("mime") not in ("image/jpeg", "image/png", "image/webp"):
            continue
        md = ii.get("extmetadata") or {}
        short = (md.get("LicenseShortName") or {}).get("value", "")
        code = _wm_licence(short) or short.lower() or "unknown"
        artist = _strip((md.get("Artist") or {}).get("value")) or "Unknown author"
        out.append({"source": "wikimedia", "source_id": str(p["pageid"]), "title": p.get("title", "")[5:205], "width": ii.get("width") or 0, "height": ii.get("height") or 0,
                    "preview_url": ii.get("thumburl"), "store_url": ii.get("thumburl") or ii.get("url"),
                    "credit": {"name": artist, "url": ii.get("descriptionurl"), "site_url": "https://commons.wikimedia.org/", "text": f"{artist} · {short} · via Wikimedia Commons"},
                    "licence": {"code": code, "label": short or "Unknown", "url": (md.get("LicenseUrl") or {}).get("value")}, "landing_url": ii.get("descriptionurl"), "tags": []})
    return out, {}


def pexels(q, page=1, per_page=40):
    r = requests.get("https://api.pexels.com/v1/search", params={"query": q, "page": page, "per_page": per_page}, headers={**UA, "Authorization": os.environ["PEXELS_API_KEY"]}, timeout=30)
    rate = _rate(r, "X-Ratelimit-Remaining", "X-Ratelimit-Limit")
    r.raise_for_status()
    out = []
    for x in r.json().get("photos", []):
        out.append({"source": "pexels", "source_id": str(x["id"]), "title": (x.get("alt") or "")[:200], "width": x["width"], "height": x["height"], "preview_url": x["src"]["medium"],
                    "display": {"src": x["src"]["original"] + "?auto=compress&w=2000", "thumb": x["src"]["medium"], "card": x["src"]["large"]},
                    "credit": {"name": x["photographer"], "url": x["photographer_url"], "site_url": "https://www.pexels.com/", "text": f"Photo by {x['photographer']} on Pexels"},
                    "licence": {"code": "pexels", "label": LICENCE_LABEL["pexels"], "url": "https://www.pexels.com/license/"}, "landing_url": x["url"], "tags": []})
    return out, rate


def pixabay_by_id(pid):
    r = requests.get("https://pixabay.com/api/", params={"key": os.environ["PIXABAY_API_KEY"], "id": pid}, headers=UA, timeout=30)
    rate = _rate(r, "X-RateLimit-Remaining", "X-RateLimit-Limit")
    r.raise_for_status()
    hits = r.json().get("hits", [])
    if not hits:
        return None, rate
    x = hits[0]
    return {"source": "pixabay", "source_id": str(x["id"]), "title": x.get("tags", "")[:200], "width": x["imageWidth"], "height": x["imageHeight"], "preview_url": x["webformatURL"], "store_url": x["largeImageURL"],
            "credit": {"name": x["user"], "url": f"https://pixabay.com/users/{x['user']}-{x['user_id']}/", "site_url": "https://pixabay.com/", "text": f"Image by {x['user']} from Pixabay"},
            "licence": {"code": "pixabay", "label": LICENCE_LABEL["pixabay"], "url": "https://pixabay.com/service/license-summary/"}, "landing_url": x["pageURL"],
            "tags": [t.strip() for t in x.get("tags", "").split(",")][:8]}, rate


def openverse_by_id(oid):
    r = requests.get(f"https://api.openverse.org/v1/images/{oid}/", headers=UA, timeout=30)
    r.raise_for_status()
    return openverse_row(r.json()), {}


FETCH = {"unsplash": unsplash, "pixabay": pixabay, "openverse": openverse, "wikimedia": wikimedia, "pexels": pexels}


def licence_ok(row):
    code = row["licence"]["code"]
    if row["source"] in ("openverse", "wikimedia", "vault"):
        return code in ALLOWED or (row["source"] == "vault" and code == "permission")
    return code in ("unsplash", "pixabay", "pexels", "vv-own")


def fetch_bytes(url, timeout=40):
    r = requests.get(url, headers=UA, timeout=timeout)
    r.raise_for_status()
    if len(r.content) > 25_000_000:
        raise ValueError("file too large")
    return r.content, (r.headers.get("Content-Type") or "image/jpeg").split(";")[0]
