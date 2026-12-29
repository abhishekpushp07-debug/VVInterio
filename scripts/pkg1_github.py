"""PKG1 — push one stored package version to a NEW private GitHub repo as ONE commit on main.
python scripts/pkg1_github.py <version> <connection_id> [--update]
--update (HOME H6): the repo already exists (private, our description) → ONE new commit on top of main (fast-forward, never force), tree = the package.
Token: connectors access-token (EMERGENT_LLM_KEY) — kept in memory, handed to git via GIT_CONFIG_* env only (never argv, files or git config).
Stops if the repo name already exists. Re-scans exactly the pushed tree (must be 0), then verifies privacy + every blob against MANIFEST."""
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import zipfile
from datetime import datetime, timezone

import httpx
from dotenv import load_dotenv

sys.path.insert(0, "/app/backend")
sys.path.insert(0, "/app/scripts")
load_dotenv("/app/backend/.env")
import pkg1_build  # noqa: E402

REPO = "vv-presentation-module"
GH = "https://api.github.com"
H = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}


def token(cid):
    base = (os.environ.get("INTEGRATION_PROXY_URL") or "").strip() or "https://integrations.emergentagent.com"
    r = httpx.post(base.rstrip("/") + "/connectors/v2/access-token", headers={"Authorization": f"Bearer {os.environ['EMERGENT_LLM_KEY']}"},
                   json={"connection_id": cid}, timeout=20)
    if r.status_code != 200:
        sys.exit(f"access-token failed: {r.status_code} {r.json().get('code')}")
    return r.json()["access_token"]


def gh(tok, method, path, **kw):
    return httpx.request(method, GH + path, headers={**H, "Authorization": f"Bearer {tok}"}, timeout=60, **kw)


def main(version, cid):
    from pymongo import MongoClient
    db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    rec = db.pkg1_builds.find_one({"version": version})
    if not rec:
        sys.exit("unknown version")
    from storage import get_object
    data, _ = get_object(rec["path"])
    assert hashlib.sha256(data).hexdigest() == rec["sha256"], "stored zip sha mismatch"
    files = {}
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        for n in z.namelist():
            if not n.endswith("/"):
                files[n.split("/", 1)[1]] = z.read(n)  # strip the top folder: repo root = package root
    pkg1_build.terms(set())
    hits = pkg1_build.scan(files)
    print(json.dumps({"files": len(files), "scan_hits": len(hits), "matches": hits[:50]}))
    if hits:
        sys.exit("scan not 0 — nothing pushed")
    manifest = json.loads(files["MANIFEST.json"])
    for f in manifest["files"]:
        rel = f["path"].split("/", 1)[1]
        assert hashlib.sha256(files[rel]).hexdigest() == f["sha256"], f"MANIFEST mismatch {rel}"

    tok = token(cid)
    me = gh(tok, "GET", "/user").json()
    login = me["login"]
    desc = "VV presentation module — concept + code, no assets. Proprietary — VV Interio."
    ex = gh(tok, "GET", f"/repos/{login}/{REPO}")
    update = "--update" in sys.argv
    parent = None
    if update:
        e = ex.json() if ex.status_code == 200 else {}
        if not (e.get("private") and e.get("description") == desc):
            sys.exit(f"STOP: --update needs our existing private repo {login}/{REPO} (got {ex.status_code})")
        parent = gh(tok, "GET", f"/repos/{login}/{REPO}/commits/main").json()["sha"]
    elif ex.status_code != 404:
        # resume only our own just-created, still EMPTY private repo (a failed push); anything else is never touched
        e = ex.json()
        empty = gh(tok, "GET", f"/repos/{login}/{REPO}/commits").status_code == 409
        if not ("--resume-empty" in sys.argv and e.get("private") and e.get("description") == desc and empty):
            sys.exit(f"STOP: {login}/{REPO} already exists — not overwriting")
    else:
        r = gh(tok, "POST", "/user/repos", json={"name": REPO, "private": True, "auto_init": False, "has_wiki": False, "description": desc})
        if r.status_code != 201:
            sys.exit(f"create failed {r.status_code}: {r.json().get('message')}")

    work = f"/tmp/pkg1_push_{version}"
    shutil.rmtree(work, ignore_errors=True)
    for rel, d in files.items():
        p = os.path.join(work, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, "wb").write(d)
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "GIT_CONFIG_NOSYSTEM": "1", "HOME": work + "_home",
           "GIT_AUTHOR_NAME": "VV Interio", "GIT_COMMITTER_NAME": "VV Interio",
           "GIT_AUTHOR_EMAIL": f"{me['id']}+{login}@users.noreply.github.com", "GIT_COMMITTER_EMAIL": f"{me['id']}+{login}@users.noreply.github.com"}
    os.makedirs(env["HOME"], exist_ok=True)

    def git(*a, extra=None):
        out = subprocess.run(["git", *a], cwd=work, env={**env, **(extra or {})}, capture_output=True, text=True)
        if out.returncode:
            sys.exit(f"git {a[0]} failed: {out.stderr.replace(tok, '***')[-400:]}")
        return out.stdout.strip()

    askpass = os.path.join(env["HOME"], "askpass.sh")  # no secret inside: it echoes the token from this process's env
    open(askpass, "w").write('#!/bin/sh\ncase "$1" in Username*) echo x-access-token;; *) printf "%s" "$PKG1_GH_TOKEN";; esac\n')
    os.chmod(askpass, 0o700)
    auth = {"GIT_ASKPASS": askpass, "PKG1_GH_TOKEN": tok}
    git("init", "-q", "-b", "main")
    if update:  # the previous history stays; this commit replaces the whole tree with the package
        git("fetch", "-q", "--depth=1", f"https://github.com/{login}/{REPO}.git", "main", extra=auth)
        git("reset", "-q", "--soft", "FETCH_HEAD")
        assert git("rev-parse", "HEAD") == parent, "fetched main is not the remote head"
    git("add", "-A")
    git("commit", "-q", "-m", f"{version} · VV presentation module · concept + code, no assets" + (" · adds Home (Staged) + VV Connect" if update else ""))
    sha = git("rev-parse", "HEAD")
    git("push", "-q", f"https://github.com/{login}/{REPO}.git", "main:main", extra=auth)

    # verify
    info = gh(tok, "GET", f"/repos/{login}/{REPO}").json()
    tree = gh(tok, "GET", f"/repos/{login}/{REPO}/git/trees/main?recursive=1").json()
    blobs = {t["path"]: t["sha"] for t in tree["tree"] if t["type"] == "blob"}
    local = {rel: hashlib.sha1(b"blob %d\0" % len(d) + d).hexdigest() for rel, d in files.items()}
    commits = gh(tok, "GET", f"/repos/{login}/{REPO}/commits?sha=main&per_page=5").json()
    check = {"private": info["private"], "default_branch": info["default_branch"], "remote_files": len(blobs), "local_files": len(files),
             "manifest_files": len(manifest["files"]) + 1, "blob_sha_match": blobs == local, "truncated": tree.get("truncated"),
             "commits_on_main": len(commits), "head": commits[0]["sha"] == sha, "parent": parent,
             "parent_ok": (commits[0]["parents"][0]["sha"] == parent) if update else None}
    print(json.dumps(check))
    shutil.rmtree(work, ignore_errors=True)
    shutil.rmtree(env["HOME"], ignore_errors=True)
    if not (check["private"] and check["blob_sha_match"] and check["head"] and (check["parent_ok"] if update else check["commits_on_main"] == 1)):
        sys.exit("verification failed")
    db.pkg1_builds.update_one({"version": version}, {"$set": {"github": {"url": info["html_url"], "repo": info["full_name"], "commit": sha,
                                                                         "private": True, "pushed_at": datetime.now(timezone.utc).isoformat()}}})
    print(json.dumps({"url": info["html_url"], "commit": sha}))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])  # optional --resume-empty
