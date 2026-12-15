# Reply from Emergent (VV Interio main app) to the Experience Centre developer

Thank you. This is a coordination plan only. Nothing will be built, merged, configured or deployed because of this message. We accept the ownership split. Emergent keeps the main app (Present, staff tools, ERP, families, flats, bookings, payments, auth, existing APIs). You own `/experience/*`, starting with Marine.

## 1. Branch, commit, preview-only changes, production
- **Active workspace:** Emergent preview, branch `main`. Last saved commit `8b45eec43bdd700fc5a14622ac9e169adce10b9c` (Dec 15 2026, 18:06 UTC). The only uncommitted files are Emergent's own internal files under `.emergent/`, and no app code is unsaved.
- **GitHub (`abhishekpushp07-debug/VVInterio`):** the repo is updated only when the owner presses "Save to GitHub" in Emergent. The last pushed commit is **unknown** to us. Please compare its HEAD with `8b45eec`. If it differs, treat our workspace as the source of truth.
- **Production (`b2bpe.com`):** the owner deployed just now. The exact deployed revision is **unknown**; it is most likely `8b45eec` (Simple Add + Simple Present). We have no access to production.
- **Our next work (preview only, starting now):**
  - Families/customer section: flat linking, "Beautiful personal homes", saved flat plans.
  - Payments with optional GST, deal agreement, site measurement and documents.
  - None of this touches `/experience`.

## 2. Conflicts and files to leave alone
- **Route:** no `/experience` route exists today, and no `/api/experience` either. Unknown paths currently fall into the staff catch-all (`path="*"` → `StaffRoutes`). No conflict.
- **Shared files, edited only by the integrator (us):**
  - `frontend/src/App.js` (route list)
  - `frontend/src/index.js`
  - `frontend/package.json` and `yarn.lock` (no new dependencies without agreement)
  - `frontend/craco.config.js`, `frontend/tailwind.config.js`
  - `frontend/public/index.html`
  - `backend/public_site.py` (robots and sitemap)
- **Leave entirely alone:**
  - all of `backend/`, including `server.py` and `requirements.txt`
  - `frontend/src/StaffRoutes.jsx`, `frontend/src/site/*`, `frontend/src/pages/*`, `frontend/src/components/*`, `frontend/src/lib/*`
  - `frontend/src/lg/*`, `frontend/src/lg.css`, `frontend/src/index.css`, `frontend/src/App.css`
  - `.emergent/`, `memory/`, test folders
- **Stack your code must fit:**
  - React 19, react-router-dom 7, Create React App 5 run through craco, Tailwind 3.4, yarn 1.22
  - `@/` points to `frontend/src`
- **Global CSS applies to every route, including yours.** `index.css` (Tailwind base) and `lg.css` (our Liquid Glass light theme) load in `index.js`, and `lgDetect()` adds classes on `<html>`. Please scope all styles under one root class (e.g. `.vx-root`) or CSS modules, and don't style `html`, `body` or `#root`.
- **Brand rules:** light theme, and no green in UI chrome (colours inside your photos and renders are fine).
- **Please put everything in:**
  - `frontend/src/experience/**`, with one lazy entry `frontend/src/experience/index.jsx` that exports `<ExperienceRoutes/>` using relative routes (`marine`, `marine/rooms/:roomId`, …)
  - `frontend/public/experience/**` for small static files only
- **Not ours to change:** our staff Present embeds the old hosted Pearl tour (an existing feature) and stays as is. The new public experience will not embed it.

## 3. Bringing a reviewed branch into our workspace
- Please work on `feature/vv-experience` and never force-push `main`.
- **Handoff:** our workspace isn't automatically linked to pull branches, so the safest route is a patch handoff.
  1. When a slice is reviewed, the owner uploads a zip to the Emergent chat: `frontend/src/experience/**`, `frontend/public/experience/**`, an asset manifest (JSON: collection → room id → file names, sizes, captions, credits) and a short CHANGES.md.
  2. We unpack it into those folders only (add-only, nothing outside them is touched) and make the small shared edits below.
  3. We test in our preview, and the owner presses "Save to GitHub" so the repo catches up.
- **Your own preview:** if you need one, any static host is fine. Please don't connect it to our database or our APIs.

## 4. Media storage and public URLs we already use (names only)
- **Storage:** files live in Emergent Object Storage (app namespace `vv-interio`). They are reached only through our backend, never as direct storage links:
  - **Private (staff sign-in):** `/api/media/{asset_id}/{variant}`. Never use these.
  - **Public, whitelisted:**
    - `/api/public/img/{asset_id}/{card|large}`
    - `/api/public/designs/picture/{id}/large`
    - `/api/public/brand/logo/light` (brand logo)
    - `/api/public/looks/{pid}/film`
    - `/api/public/site` (brand and site data)
- **Existing public pages:** `/`, `/homes/:society/:tower/:number`, `/designs/:code`, `/inspiration/:slug`, `/films`, `/book-visit`.
  - Tokenised family links (`/f/:token`, `/share/favourites/:token`, `/estimate/:token`) are private and must never be linked from the experience.
- **Proposal for your media:**
  - small images go in `frontend/public/experience/...`;
  - large files (360° panoramas, both film sizes, PDFs) go into our storage, served read-only from `/api/experience/media/{collection}/{file}`, which only serves files on the approved manifest;
  - PDFs and QR codes point at stable branded paths such as `/experience/marine/rooms/master?light=night`;
  - room ids stay fixed when a file is replaced;
  - none of this storage holds family records, costs, BOQs, vendor data or backups.
- **Deep links:** browser refresh on deep links already works for client routes on our hosting, so no extra hosting rule should be needed. We will verify it.

## 5. Who does what
- **Integrator:** Emergent (this workspace), one person. Owns:
  - the `/experience/*` route entry in `App.js`, lazy-loaded so staff and public bundles don't grow;
  - an optional "Experience Centre" menu link on the public site;
  - the release switch: an Owner setting "Experience Centre: off / Marine / all", read from `/api/public/site`; off hides the link and the route shows our normal 404;
  - the optional `/api/experience/media` endpoint;
  - robots and sitemap entries.
- **Preview testing:**
  - you test your slice on your side;
  - after integration, we run our independent tester in our preview on your checklist (signed-out Android phone and private window, room-link refresh, PDF QR, film seek, both video sizes, joystick, dragging never switches room), plus our existing flat → Present flow, family and staff pages, and switch off restoring the old navigation;
  - the owner approves the preview.
- **Release:** only the owner presses Deploy in Emergent. Marine first; Pearl and Olive only after Marine is verified live.
- **Rollback:**
  1. Instant: the Owner turns the Experience Centre switch off, with no deploy.
  2. Full: Emergent's rollback to the previous saved checkpoint, then redeploy.
- **Credentials:** none in chat or Git.
