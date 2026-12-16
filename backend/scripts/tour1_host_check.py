"""TOUR1 T1.1 (REQ-1100): re-runnable check of the Marine hosted tour and the Atelier film.
python scripts/tour1_host_check.py → memory/product/tour1/host_check.md + host_check.json. Read-only; no AI; changes nothing in the app."""
import json
import os
import sys
from datetime import datetime, timezone

import httpx

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tour1 import ATELIER_URL, MARINE_ROOT, VIEWS  # noqa: E402

OUT = "/app/memory/product/tour1"
ORIGIN = "https://vv-interiors--7a7aqah4.preview.emergentagent.com"
MEDIA_JSON = "/app/frontend/src/experience/media.json"
UA = {"User-Agent": "Mozilla/5.0 (VV Interio host check)"}


def media_probe(c, url):
    r = c.get(url, headers={**UA, "Range": "bytes=0-99", "Origin": ORIGIN})
    o = c.request("OPTIONS", url, headers={**UA, "Origin": ORIGIN, "Access-Control-Request-Method": "GET", "Access-Control-Request-Headers": "range"})
    h = r.headers
    ok = r.status_code == 206 and h.get("access-control-allow-origin") in ("*", ORIGIN) and o.status_code in (200, 204) and "range" in (o.headers.get("access-control-allow-headers") or "").lower()
    return {"url": url, "range_status": r.status_code, "content_range": h.get("content-range"), "accept_ranges": h.get("accept-ranges"), "type": h.get("content-type"),
            "cors": h.get("access-control-allow-origin"), "expose": h.get("access-control-expose-headers"),
            "preflight_status": o.status_code, "preflight_allow_headers": o.headers.get("access-control-allow-headers"), "contract_ok": ok}


def run():
    files = json.load(open(MEDIA_JSON))["files"]
    with httpx.Client(timeout=30, follow_redirects=True) as c:
        root = c.get(MARINE_ROOT, headers=UA)
        csp = root.headers.get("content-security-policy") or ""
        res = {"checked_at": datetime.now(timezone.utc).isoformat(), "root": MARINE_ROOT,
               "root_status": root.status_code, "x_frame_options": root.headers.get("x-frame-options"),
               "frame_ancestors": next((p.strip() for p in csp.split(";") if p.strip().startswith("frame-ancestors")), None)}
        res["embeddable"] = res["root_status"] == 200 and not res["x_frame_options"] and not res["frame_ancestors"]
        res["views"] = [{"name": n, "url": MARINE_ROOT + s, "status": c.get(MARINE_ROOT + s, headers=UA).status_code} for n, s in VIEWS]
        res["host_files"] = [media_probe(c, MARINE_ROOT + p) for p in ("views/d0.jpg", "gallery/0.jpg", "film.mp4")]
        k, f = next(iter(files.items()))
        res["media_json_path"] = {"key": k, "url": f"{MARINE_ROOT}marine/{f}", "status": c.get(f"{MARINE_ROOT}marine/{f}", headers=UA).status_code}
        res["atelier"] = media_probe(c, ATELIER_URL)
    res["media_contract_ok"] = all(x["contract_ok"] for x in res["host_files"]) and res["media_json_path"]["status"] == 200
    res["decision"] = ("embedded walkthrough (FM1 pattern); mediaBase stays empty" if res["embeddable"] and not res["media_contract_ok"]
                       else "re-decide: the host state changed — see the table")
    return res


def md(r):
    y = lambda b: "yes" if b else "no"  # noqa: E731
    rows = "\n".join(f"| {x['url'].replace(MARINE_ROOT, '')} | {x['range_status']} | {x['content_range'] or '—'} | {x['cors'] or 'none'} | {x['preflight_status']} | {x['preflight_allow_headers'] or '—'} | {y(x['contract_ok'])} |"
                     for x in r["host_files"])
    views = "\n".join(f"| {v['name']} | `{v['url'].replace(MARINE_ROOT, '') or '/'}` | {v['status']} |" for v in r["views"])
    a = r["atelier"]
    return f"""# TOUR1 host check (T1.1, REQ-1100)

Re-run: `cd /app/backend && python scripts/tour1_host_check.py`. Last run: {r['checked_at']}.

## Marine host `{r['root']}`
- Root: HTTP {r['root_status']} · X-Frame-Options: {r['x_frame_options'] or 'none'} · frame-ancestors: {r['frame_ancestors'] or 'none'} → **embeddable: {y(r['embeddable'])}**
- Media contract (Range 206 + CORS incl. Range + OPTIONS 200 + media.json paths): **{'pass' if r['media_contract_ok'] else 'FAIL'}**
- **Decision: {r['decision']}**

| File | Range (bytes=0-99) | Content-Range | CORS | OPTIONS | Allow-Headers | Contract |
|---|---|---|---|---|---|---|
{rows}

media.json path `marine/{r['media_json_path']['url'].rsplit('/', 1)[-1]}` (key `{r['media_json_path']['key']}`): HTTP {r['media_json_path']['status']}

### View links
| View | Link | HTTP |
|---|---|---|
{views}

## Atelier film
`{a['url']}` · Range {a['range_status']} ({a['content_range']}) · {a['type']} · CORS {a['cors'] or 'none'} · OPTIONS {a['preflight_status']} → plays and seeks in a VV `<video>`: **{y(a['range_status'] == 206 and a['cors'] in ('*', ORIGIN))}**
"""


if __name__ == "__main__":
    r = run()
    os.makedirs(OUT, exist_ok=True)
    json.dump(r, open(f"{OUT}/host_check.json", "w"), indent=1)
    open(f"{OUT}/host_check.md", "w").write(md(r))
    print(json.dumps({k: r[k] for k in ("root_status", "embeddable", "media_contract_ok", "decision")}), [v["status"] for v in r["views"]], r["atelier"]["range_status"], r["atelier"]["cors"])
