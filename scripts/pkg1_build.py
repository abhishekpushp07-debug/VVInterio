"""PKG1 — build `vv-presentation-module` (concept + code, no assets) as a zip. Re-runnable: python scripts/pkg1_build.py [--store]
Computes the frontend (JS import graph) and backend (Python AST imports) closures from the presentation entry points, copies them with a dependency
subset, adds the hand-written docs (scripts/pkg1_docs/), the OpenAPI subset, README / MANIFEST / CHANGELOG / LICENSE, then scans everything:
any asset, secret, contact detail or customer / fixture name stops the build and lists the matches."""
import ast
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import zipfile
from datetime import datetime, timezone

ROOT, FE, BE = "/app", "/app/frontend/src", "/app/backend"
DOCS = "/app/scripts/pkg1_docs"
NAME = "vv-presentation-module"
FE_ENTRIES = ["pages/p5/Present.jsx", "pages/p5/Tv.jsx", "pages/vv/VvModel.jsx", "pages/vv/VvTower.jsx", "pages/vv/VeenaVatika.jsx", "pages/vv/VvPdf.jsx",
              "pages/vv/VvCustomer.jsx", "pages/hj1/HomeJewels.jsx", "pages/studio/VibeSources.jsx"]
BE_ENTRIES = ["selection", "families", "card1", "hrt1", "pre5", "book1", "book1_pdf", "book2", "design3", "design3_pdf", "meet3", "note1", "note2", "pat1", "ind4",
              "pdf1", "pdf2", "copy1", "mod1", "vb1", "vb2", "hj1", "hj3", "present2", "vv1", "vvc1", "ind2", "conf2", "sel1"]
CODE_EXT = (".js", ".jsx", ".ts", ".tsx", ".css", ".py", ".json", ".md", ".txt", ".toml", ".cfg", ".ini")
BANNED_EXT = (".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg", ".ico", ".ttf", ".otf", ".woff", ".woff2", ".pdf", ".heic", ".mp4", ".mov", ".zip", ".env", ".log", ".db")
IMP = re.compile(r"""(?:import\s[^'"]*?from\s*|import\s*\(\s*|import\s+|require\(\s*|export\s[^'"]*?from\s*)['"]([^'"]+)['"]""")


def sh(*a):
    return subprocess.run(a, capture_output=True, text=True, cwd=ROOT).stdout.strip()


def fe_resolve(src, spec):
    base = os.path.normpath(os.path.join(os.path.dirname(src), spec))
    for c in (base, *[base + e for e in (".js", ".jsx", ".ts", ".tsx")], *[os.path.join(base, "index" + e) for e in (".js", ".jsx", ".ts", ".tsx")]):
        if os.path.isfile(c):
            return c
    return None


def fe_closure():
    seen, bare, assets, unresolved, todo = set(), set(), set(), [], [os.path.join(FE, e) for e in FE_ENTRIES] + [os.path.join(FE, "index.css")]
    while todo:
        f = todo.pop()
        if f in seen:
            continue
        seen.add(f)
        if f.endswith(".css"):
            continue
        for spec in IMP.findall(open(f, encoding="utf-8").read()):
            if spec.startswith("."):
                if spec.lower().endswith(BANNED_EXT):
                    assets.add(os.path.relpath(fe_resolve(f, spec) or spec, FE))
                    continue
                r = fe_resolve(f, spec)
                (todo.append(r) if r else unresolved.append(f"{os.path.relpath(f, FE)} → {spec}"))
            else:
                bare.add(spec.split("/")[0] if not spec.startswith("@") else "/".join(spec.split("/")[:2]))
    return sorted(seen), sorted(bare), sorted(assets), unresolved


def be_path(mod):
    base = os.path.join(BE, *mod.split("."))
    return next((c for c in (base + ".py", os.path.join(base, "__init__.py")) if os.path.isfile(c)), None)


def be_closure():
    """Module-level imports make the closure (what the code needs to import and run); imports inside functions are optional feature paths — listed, not copied.
    → (dotted modules, third-party tops, soft-only local modules)"""
    seen, third, soft, todo = set(), set(), set(), list(BE_ENTRIES)
    while todo:
        m = todo.pop()
        if m in seen or not be_path(m):
            continue
        seen.add(m)
        parts = m.split(".")
        if len(parts) > 1:
            todo.append(".".join(parts[:-1]))
        f = be_path(m)
        pkg = parts if f.endswith("__init__.py") else parts[:-1]
        tree = ast.parse(open(f, encoding="utf-8").read())
        top = set(map(id, tree.body))
        for n in ast.walk(tree):
            if isinstance(n, ast.Import):
                names = [a.name for a in n.names]
            elif isinstance(n, ast.ImportFrom):
                b = ".".join((pkg[:len(pkg) - n.level + 1] if n.level else []) + ([n.module] if n.module else []))
                names = [b] + [f"{b}.{a.name}" for a in n.names if be_path(f"{b}.{a.name}")]
            else:
                continue
            for x in names:
                if not be_path(x) and not be_path(x.split(".")[0]):
                    third.add(x.split(".")[0])
                elif id(n) in top:
                    todo.append(x if be_path(x) else x.split(".")[0])
                else:
                    soft.add(x)
    return sorted(seen), sorted(third - set(sys.stdlib_module_names)), sorted(x for x in soft if x not in seen)


REDACT = []  # (pattern, replacement) filled by scan_terms(); applied to every copied code file before the scan


def redact(t):
    for rx, rep in REDACT:
        t = rx.sub(rep, t)
    return t


def py_requirements(third):
    alias = {"PIL": "pillow", "fitz": "pymupdf", "dotenv": "python-dotenv", "jwt": "pyjwt", "motor": "motor", "pymongo": "pymongo", "bson": "pymongo", "yaml": "pyyaml",
             "multipart": "python-multipart", "pydantic": "pydantic", "starlette": "starlette", "fastapi": "fastapi", "reportlab": "reportlab", "fontTools": "fonttools",
             "pytesseract": "pytesseract", "cv2": "opencv-python-headless", "numpy": "numpy", "httpx": "httpx", "requests": "requests", "emergentintegrations": "emergentintegrations",
             "supabase": "supabase", "boto3": "boto3", "passlib": "passlib", "bcrypt": "bcrypt", "dateutil": "python-dateutil", "pdfplumber": "pdfplumber", "pypdf": "pypdf"}
    want = {alias.get(t, t).lower().replace("_", "-") for t in third}
    lines = [ln for ln in open(os.path.join(BE, "requirements.txt")).read().splitlines() if ln and ln.split("==")[0].lower().replace("_", "-") in want]
    return "\n".join(lines) + "\n", sorted(want - {ln.split("==")[0].lower().replace("_", "-") for ln in lines})


def openapi_subset(mods):
    sys.path.insert(0, BE)
    from dotenv import load_dotenv
    load_dotenv(os.path.join(BE, ".env"))
    import server
    import importlib
    from fastapi.routing import APIRoute
    keep, routed = set(), set()
    for m in sorted(mods):
        rt = getattr(importlib.import_module(m), "router", None)
        for r in getattr(rt, "routes", []):
            if isinstance(r, APIRoute):
                routed.add(m)
                keep |= {(pre + r.path, x) for x in r.methods for pre in ("", "/api")}
    spec = server.app.openapi()
    paths = {p: {m: op for m, op in ops.items() if (p, m.upper()) in keep} for p, ops in spec["paths"].items()}
    spec["paths"] = {p: ops for p, ops in paths.items() if ops}
    spec["info"] = {"title": f"{NAME} API", "version": spec["info"].get("version", "1")}
    spec.pop("servers", None)
    spec["components"]["schemas"] = {k: v for k, v in spec.get("components", {}).get("schemas", {}).items() if f'"#/components/schemas/{k}"' in json.dumps(spec)}
    return json.loads(redact(json.dumps(spec))), sorted(routed)


def api_readme(spec):
    rows = []
    for p, ops in sorted(spec["paths"].items()):
        for m, op in ops.items():
            rows.append(f"| `{m.upper()}` | `{p}` | {(op.get('summary') or '').replace('|', '/')} |")
    return ("# API contract\n\n`openapi.json` is the subset of the platform API this module serves (FastAPI, JSON, every path under `/api`). Auth is a bearer session token; "
            "the role each endpoint needs is named in its summary or enforced by its dependency (Owner, Designer, Consultant, Front desk, Estimator). Meeting / TV "
            "endpoints never return amounts.\n\n| Method | Path | What it does |\n|---|---|---|\n" + "\n".join(rows) + "\n")


TERMS = {}


def terms(_):
    """Every secret-ish env value, real person / family name in the database; also fills REDACT."""
    env = []
    for p in ("/app/backend/.env", "/app/frontend/.env"):
        for ln in open(p).read().splitlines():
            if "=" in ln:
                v = ln.split("=", 1)[1].strip().strip('"\'')
                if len(v) >= 8 and not re.fullmatch(r"(true|false|\d+)", v, re.I):
                    env.append(v)
    sys.path.insert(0, BE)
    from pymongo import MongoClient
    from dotenv import dotenv_values
    cfg = dotenv_values("/app/backend/.env")
    db = MongoClient(cfg["MONGO_URL"])[cfg["DB_NAME"]]
    people = set()
    for f in db.projects.find({"kind": "family"}, {"_id": 0, "family.name": 1, "name": 1}):
        for n in re.findall(r"[A-Z][a-z]{3,}", ((f.get("family") or {}).get("name") or "") + " " + (f.get("name") or "")):
            people.add(n)
    for u in db.users.find({}, {"_id": 0, "name": 1}):
        people |= set(re.findall(r"[A-Z][a-z]{3,}", u.get("name") or ""))
    common = {"Family", "Test", "Owner", "Designer", "Consultant", "Front", "Desk", "Estimator", "Living", "Room", "Home", "Flat", "Tower", "Studio", "Kitchen", "Master",
              "Bedroom", "Guest", "Study", "Balcony", "Dining", "Kids", "Older", "Smoke", "Demo", "Mehta", "Card", "Book", "Model", "Version", "Calm", "Warm", "Teak"}
    people = {p for p in people - common if p.lower() not in {"uitest", "tscheck"}}
    rules = [("secret", re.compile(r"sk-[A-Za-z0-9_-]{20,}|AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY|eyJ[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{10,}")),
             ("email", re.compile(r"[A-Za-z0-9._%+-]+@(?!example\.(?:com|org))[A-Za-z0-9.-]+\.[A-Za-z]{2,}")),
             ("phone", re.compile(r"(?<![\d.])(?:\+91[\s-]?)?[6-9]\d{4}[\s-]?\d{5}(?![\d.])")),
             ("fixture", re.compile(r"\buitest\b|\btscheck\b", re.I))]
    name_re = re.compile(r"\b(" + "|".join(sorted(map(re.escape, people))) + r")\b") if people else None
    TERMS.update(env=env, rules=rules, name_re=name_re)
    REDACT[:] = [(re.compile("|".join(map(re.escape, sorted(env, key=len, reverse=True)))), "<env>")] if env else []
    REDACT.extend([(rules[1][1], "user@example.com"), (rules[3][1], "fixture")] + ([(name_re, "Family")] if name_re else []))


def scan(files):
    """→ list of (file, rule, match). Any hit stops the build."""
    env, rules, name_re = TERMS["env"], TERMS["rules"], TERMS["name_re"]
    hits = []
    for rel, data in files.items():
        if rel.lower().endswith(BANNED_EXT):
            hits.append((rel, "asset", rel))
            continue
        t = data.decode("utf-8", "replace")
        hits += [(rel, "env-value", v[:6] + "…") for v in env if v in t]
        for r, rx in rules:
            hits += [(rel, r, m.group()) for m in rx.finditer(t)]
        if name_re:
            hits += [(rel, "name", m.group()) for m in name_re.finditer(t)]
    return hits


def main():
    commit = sh("git", "rev-parse", "--short", "HEAD")
    date = datetime.now(timezone.utc).strftime("%Y%m%d")
    version = f"pkg1-{date}-{commit}"
    fe, bare, fe_assets, unresolved = fe_closure()
    be, third, soft = be_closure()
    terms(set())
    files, src = {}, {}

    def put(rel, data, source=None):
        files[f"{NAME}/{rel}"] = data if isinstance(data, bytes) else data.encode()
        src[f"{NAME}/{rel}"] = source

    for f in fe:
        put(f"code/frontend/src/{os.path.relpath(f, FE)}", redact(open(f, encoding="utf-8").read()), os.path.relpath(f, ROOT))
    pkg = json.load(open("/app/frontend/package.json"))
    deps = {k: v for k, v in {**pkg.get("dependencies", {}), **pkg.get("devDependencies", {})}.items() if k in bare}
    put("code/frontend/package.json", json.dumps({"name": f"{NAME}-frontend", "private": True, "dependencies": deps,
                                                   "notes": "subset of the platform's package.json: only packages the module imports (React 18 + CRA/craco build, Tailwind)"}, indent=2))
    for f in ("tailwind.config.js", "postcss.config.js", "jsconfig.json"):
        if os.path.exists(f"/app/frontend/{f}"):
            put(f"code/frontend/{f}", open(f"/app/frontend/{f}", "rb").read(), f"frontend/{f}")
    for m in be:
        rel = os.path.relpath(be_path(m), BE)
        put(f"code/backend/{rel}", redact(open(be_path(m), encoding="utf-8").read()), f"backend/{rel}")
    spec, routed = openapi_subset(set(be))
    req, unknown = py_requirements(third)
    put("code/backend/requirements.txt", req)
    put("code/backend/main.py", "\"\"\"Mount the module's routers on one FastAPI app (the platform's server.py does the same for every module).\"\"\"\nfrom fastapi import FastAPI\n\n"
        + "\n".join(f"import {m}  # noqa: E402" for m in routed) + "\n\napp = FastAPI(title=\"" + NAME + "\")\n"
        + "\n".join(f"app.include_router({m}.router)" for m in routed if "router" in open(be_path(m)).read()) + "\n", None)
    put("api/openapi.json", json.dumps(spec, indent=1))
    put("api/README.md", api_readme(spec))
    for f in sorted(os.listdir(DOCS)):
        rel = "README.md" if f == "README.md" else f"docs/{f}"
        put(rel, open(os.path.join(DOCS, f), "rb").read(), f"scripts/pkg1_docs/{f}")
    put("LICENSE", "Proprietary — VV Interio; all rights reserved.\n\nNo licence is granted to use, copy, modify or distribute this code or documentation without written permission.\n")
    put("CHANGELOG.md", f"# Changelog\n\n## {version}\n- Source commit: `{commit}`\n- Built: {datetime.now(timezone.utc).isoformat(timespec='seconds')}\n"
        f"- Contents: concept book, {len(fe)} frontend files, {len(be)} backend modules, API subset ({len(spec['paths'])} paths). No assets, no data, no secrets.\n")
    put("docs/closure.md", "# Code closure (computed, not hand-picked)\n\nFrontend entry points: " + ", ".join(f"`{e}`" for e in FE_ENTRIES)
        + f"\n\nFrontend files: {len(fe)} · npm packages: {', '.join(bare)}\n\nAsset imports left out (supply your own): " + (", ".join(f"`{a}`" for a in fe_assets) or "none")
        + "\n\nBackend entry modules: " + ", ".join(f"`{e}`" for e in BE_ENTRIES) + f"\n\nBackend modules: {len(be)} · third-party: {', '.join(third)}"
        + "\n\nOptional platform modules imported inside functions only (not copied; those feature paths need your own implementation or stay off): " + ", ".join(f"`{x}`" for x in soft)
        + "\n\nRedaction: demo / seed person names, e-mail addresses, test-fixture markers and environment-specific values in the copied code are replaced by neutral placeholders (Family, user@example.com, fixture, <env>)."
        + (f"\n\nThird-party imports with no pinned line in the platform's requirements (install as needed): {', '.join(unknown)}" if unknown else "") + "\n")
    refs = sorted({m.group(1) for p, d in files.items() if p.endswith((".py", ".js", ".jsx")) for m in re.finditer(rb"[\"']([\w./-]+\.(?:ttf|otf|png|jpe?g|webp|svg|pdf|csv))[\"']", d)
                   for _ in [0]} - {b""})
    files[f"{NAME}/docs/closure.md"] += ("\n\nAsset / data files the code refers to by name but which are not shipped (supply your own or leave the feature off):\n"
                                         + "".join(f"- `{r.decode()}`\n" for r in refs)).encode()
    hits = scan(files)
    manifest = {"name": NAME, "version": version, "commit": commit, "files": [{"path": p, "sha256": hashlib.sha256(d).hexdigest(), "bytes": len(d), "source": src.get(p)}
                                                                             for p, d in sorted(files.items())]}
    files[f"{NAME}/MANIFEST.json"] = json.dumps(manifest, indent=1).encode()
    report = {"version": version, "frontend_files": len(fe), "backend_modules": len(be), "api_paths": len(spec["paths"]), "unresolved": unresolved, "asset_imports": fe_assets,
              "scan_hits": len(hits), "files": len(files)}
    if hits or unresolved:
        print(json.dumps({**report, "matches": hits[:200]}, indent=1))
        sys.exit(1)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for p, d in sorted(files.items()):
            z.writestr(p, d)
    data = buf.getvalue()
    out = f"/tmp/{NAME}-{version}.zip"
    open(out, "wb").write(data)
    report.update({"zip": out, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()})
    if "--store" in sys.argv:
        import pkg1
        report["stored"] = pkg1.store(version, commit, data, report)
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
