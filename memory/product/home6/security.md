# HOME H6 — Security review (preview, 29 Dec)

Short answer: a Home link can only show a published outside site, the live app never shows or serves the test pages, and Home saves nothing it hasn't checked.

## 1. What the frame is allowed to do (REQ-3150)
- Sandbox: `allow-scripts allow-same-origin allow-forms allow-popups`.
- Removed since H4: `allow-popups-to-escape-sandbox`, `allow-pointer-lock` and `allow-downloads`.
- Also not allowed: `allow-top-navigation` (the site can never move our page away) and `allow-modals`.
- `allow` (permissions): only `fullscreen; clipboard-write`. Autoplay was removed.
- Why `allow-same-origin` is safe here: with `allow-scripts` it gives the site its own origin, not ours. A different origin can never read our page, cookies or storage.
  - The only risk would be a frame on our own origin. Section 2 makes that impossible on the live app.
- Messages we accept:
  - only from the saved Home-link origin, only from our own frame window, and only in schema-checked form (`readMsg`);
  - we only ever post to that same origin.

## 2. Which links can be saved (REQ-3148) — `home6.guard_link`, run on every Home-link save (model and tower)
- **Refused: our own app.** That means the request host, the asking page's Origin/Referer host, and APP_URL / REACT_APP_BACKEND_URL / PUBLIC_URL when set.
  - This closes the builder's earlier note: a same-origin T-site could reach the app.
  - In preview, only the TEST-ONLY T-site path `/api/home1/tsite…` is allowed. On the live app, nothing on our own domain is allowed.
- **Refused: preview hosts** (`*.preview.emergentagent.com`, from `EXPERIENCE_PREVIEW_HOST_SUFFIX`).
  - On the live app, always.
  - In preview, everything except the T-site path.
- **Refused: private and local addresses.** The server resolves DNS itself, and any loopback, private, link-local, reserved, multicast or unspecified address is refused. Tested with `127.0.0.1.nip.io`, `169.254.169.254.nip.io` and `10.0.0.8.nip.io`.
  - A name that does not resolve is not refused; the browser simply can't open it.
- **https only:** this was already enforced since H1 (`clean_link`).
- **The server's own fetch:** the frame-refusal check (`home4.framable`) is the only place the server fetches a Home site.
  - It follows redirects by hand, up to 4 hops, and re-checks every hop: https only, never a private or local address.
  - So it cannot be used to reach internal services.

## 3. Test pages on the live app (REQ-3149)
- `/api/home1/tsite`, `/api/home1/tsite/deny` and `/api/home1/tsite/hang` return **404 on production**.
- Production is detected with the app's existing rule, `gal1.production` (IND2 REQ-2152), which is also used by the gallery reader:
  - production = `APP_URL` is set and has no "preview" in it;
  - **or** the request host is neither a preview host (`EXPERIENCE_PREVIEW_HOST_SUFFIX`) nor a local host.
- Tested with a real request carrying a production `Host` header: all three routes return 404.

## 4. Abuse limits (REQ-3151)
- Home heart saves (capture) and screenshot uploads: at most **30 per meeting per minute**. The 31st gets 429 "Too many saves in a minute — wait a moment and try again", with a Ref in the Studio Error log.
- Existing limits stay:
  - capture picture 8 MB, screenshot 25 MB;
  - JPEG / PNG / WebP only, decoded and re-encoded by Pillow;
  - meta 400 KB;
  - 40 colours and 40 finishes at most;
  - Zoom picture 8 MB.

## 5. Zoom picture (REQ-3152)
- It lives only in the backend's memory (`home4.ZOOM`) for at most 15 minutes, and is dropped when the presenter closes Zoom.
- No database record, no storage file, no heart. The test counts collections before and after.
- The TV reads it with its own TV token. Revoked or ended TV links get 410 or 404.

## 6. Keeping and deleting (REQ-3153)
- Un-hearting a Home design marks it `removed_at`. It stays 30 days for Undo / History, then the existing cleanup removes it:
  - `python tidy_orphans.py --apply`; without `--apply` it is a dry run.
  - Its `home2` pictures then go with the existing unreferenced-picture sweep, unless a heart, a design or a confirmed version still holds them.
- Confirmed versions hold their own frozen copies (H3, `home3` assets), so they are never touched.

## 7. Bad data (REQ-3147)
- The server accepts these small variations: `[name, hex]` pairs, hex without `#`, a plain space name, no story, no swatches.
- Anything else is dropped, never saved: bad hex, non-string fields, data URLs in fields, unknown types.
- Pictures are always re-encoded, and nothing is stored as Base64.

## Tests
- `e1_tests/test_tscheck_home6.py`: own, preview and private links refused; production refusals and 404s; rate limit and tolerant parser; capture with variations saves clean data; Zoom memory only; retention.
- No new keys or environment variables.
