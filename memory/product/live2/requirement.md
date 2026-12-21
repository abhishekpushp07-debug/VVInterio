# LIVE2: Login on vvinterio.com, presentation Back, VV Interio logo everywhere (Phase 41)

Phase version: phase-41 (live2). Plan: plan_vibe.md → 41. Product: overview.md F-94.
Source: Owner, after production moved to **https://vvinterio.com**, with full CTO authority:
- "The site that moved keeps logging out; when I click, login gives trouble and doesn't stay."
- "In the presentation, when I go into a category's sub-category, the top Pattern / Specific / Inspirational / World of Aesthetics doesn't show, so how does a person get back?"
- "Put this logo everywhere on the website where needed, and in the PDF and presentation too."
Logo file (public): https://customer-assets-lxgj4vgw.emergentagent.net/job_vv-interiors--7a7aqah4/artifacts/4f5b6c7cac27cc82_IMG-20261220-WA0214.jpg (1599×1066 JPG, black background, red/blue glow, "VV INTERIO", tagline "INTERIORS | FURNITURE | MODULAR SOLUTIONS").

## Goal
- Staff and families stay signed in on vvinterio.com.
- In the presentation, nobody gets lost: the section tabs and a Back are always there.
- The new VV Interio logo appears consistently across the product and every document.

## (a) Login that stays signed in (CTO decisions)
- **Likely cause** (read from the code):
  - The frontend bakes `REACT_APP_BACKEND_URL` in at build time (`lib/api.js:3`, plus ~10 other files that read it directly).
  - The `vv_session` cookie is host-only, `SameSite=Lax` (`routes_staff.py:41`).
  - On a new domain, the API calls can go to another origin, so the cookie is not sent. `/auth/me` then returns 401 and the user is "logged out".
- **API at runtime:** every frontend API and media call uses the page's own origin (`window.location.origin + "/api"`), except on localhost in dev. One shared helper is used; no other file reads `REACT_APP_BACKEND_URL` directly. This works on vvinterio.com, on b2bpe.com (if still pointed) and in preview.
- **Logout only on a real 401** from `/auth/me` or a staff API. Network errors, 5xx and timeouts never sign the user out; the user sees "Connection lost · Retry".
- **Sliding session:**
  - Active staff stay signed in. The session renews when less than half its time remains.
  - Idle limit: 12 h, as today.
  - Absolute limit: 7 days, then sign in again. (interpreted)
  - Logout and revoke work as today.
- **Login page:** one tap of "Sign in" signs in. A double tap never leaves a half state. Errors show a clear reason with a Ref.
- **Backend:** CORS stays same-origin-safe. No domain is hard-coded. Share, microsite and email links keep using the request host. The `PUBLIC_BASE_URL` fallback is left as is.
- **Health line:** `GET /api/health` reports `origin_ok` (the request host matches the page host) so the Owner can check it. (interpreted)
- **If production routing itself is wrong** (vvinterio.com/api not reaching the backend), that is a platform domain setting. The fix is with Emergent Support, and the Live setup page says so with a clear message.

## (b) Presentation navigation (CTO decisions)
- **The section tabs** (Pattern / Specific / Inspirational / World of Aesthetics) are **sticky** under the meeting header and always visible in the Inspiration chapter.
  - This applies to VV families and older (legacy chapter) families, and to every drill-down: a category picked in the chip bar, "Show all", a room filter, the Specific space chips and the legacy SpecViewer.
- **A Back button and breadcrumb** on every drill-down in the presentation, for example: "‹ Back · Inspiration › World of Aesthetics › Sofas".
  - Inspiration: category, Show all, room.
  - InDesign: Vibe Board Show All and board detail.
  - Home Jewels: category and grid.
  - Your home: room and plan.
  - Heart: room plan.
  - Tapping Back goes one level up. Tapping a crumb jumps to that level.
- **Full-screen viewers** (product viewer, details sheet, heart sheet, board detail) keep a visible "‹ Back" / ✕ in the top-left. They never hide the way out.
- **Phone and browser back** inside the meeting closes the open drill-down or viewer first, one level per press. It leaves the meeting only from the top level of a chapter, and then it shows "Leave the meeting?" with Stay / Leave. (interpreted)
- The chapter bar stays as it is. TV follows the meeting as today.

## (c) VV Interio logo everywhere (CTO decisions)
- **Store once.** The backend fetches the logo from the public URL once, keeps it in object storage (Supabase-first) as brand assets, and derives:
  - **Full logo:** the original; used on dark backgrounds and covers.
  - **Mark:** the house + "VV" crop, square, for small places (header, favicon, PDF page header).
  - **Favicon set:** 32/180/512 PNG, made from the mark.
- **Default brand.** It becomes the default brand logo (`backend/brand.py`). The Owner can still change it in Studio → Brand.
  - On preview it is set now.
  - On live, Live setup gets a step "Brand logo · Use the VV Interio logo" (one tap; it ticks when set). If live already has the same logo, the step is ticked.
- **The black background stays.** The logo is shown on dark surfaces or inside a dark rounded badge on light surfaces. It is never stretched or recoloured; a minimum size keeps the tagline readable, or the mark is used instead.
- **Where:**
  - **Web:** public site header and footer; the login page (large); the staff app header/nav (mark); the staff home; the browser tab favicon and title.
  - **Presentation:** Welcome chapter (large), the meeting header (mark), TV (corner mark plus the full logo on idle), and share, microsite, favourites, estimate and walkthrough pages.
  - **PDFs:** selection book (cover = full logo, page header or footer = mark), quotation, estimate, receipt, deal agreement, the Home Jewels page and the editorial/poster cards that already use the brand logo.
  - Old frozen PDFs are NOT rebuilt; only new PDFs use the new logo.
- **Emails** are not in scope unless they already use the brand logo, in which case they follow it.

## Golden rules
- No change to sessions' security model: httponly, secure, lax.
- No data changes except the brand logo row and assets on preview.
- Old PDFs stay byte-identical.
- Snapshot before, diff after.
- Tests use exact-ID fixtures or throwaway DBs. 0 paid AI calls.
- MEET3, VBL1, INSP6, VVC3, LIVE1, APP5 and the HJ4 work-in-progress stay intact; the HJ4 switch stays OFF.
- Every commit stays deployable.

## Functional requirements
- REQ-2640 [always] The frontend shall send every API and media request to the page's own origin.
- REQ-2641 [unwanted] If a request fails with a network error, timeout or 5xx, then the app shall keep the user signed in and show "Connection lost · Retry".
- REQ-2642 [state] While a signed-in user is active, the system shall renew the session before it expires, up to 7 days.
- REQ-2643 [event] When a user signs in once on any of the app's domains, the system shall keep them signed in across page reloads and new tabs on that domain.
- REQ-2644 [always] The Inspiration chapter shall keep its section tabs visible in every drill-down.
- REQ-2645 [always] Every drill-down and viewer in the presentation shall show a Back control and a breadcrumb or title.
- REQ-2646 [event] When staff press phone or browser back inside the meeting, the system shall close the open drill-down or viewer one level.
- REQ-2647 [event] When back is pressed at a chapter's top level, the system shall ask "Leave the meeting?" before leaving.
- REQ-2648 [always] The site, staff app, presentation, TV, share pages and new PDFs shall show the VV Interio logo; the mark is used in small places.
- REQ-2649 [event] When the Owner taps "Use the VV Interio logo" in Live setup, the system shall set it as the brand logo and tick the step.
- REQ-2650 [always] Frozen PDFs made before this phase shall stay unchanged.

## Quality
```
Q-2640  Tag: LIVE2.StaySignedIn
        Scale: unexpected sign-outs in a 30-minute scripted staff session with reloads, new tabs and a simulated 5xx/network drop
        Meter: browser script on preview + a second hostname alias if available
        Must: 0
        Plan: 0
Q-2641  Tag: LIVE2.OneOrigin
        Scale: frontend requests to an origin other than the page's
        Meter: browser network log across login, staff home, meeting, TV, share page
        Must: 0
        Plan: 0
Q-2642  Tag: LIVE2.WayBack
        Scale: drill-downs in the presentation without a visible Back or tabs
        Meter: browser walk of every drill-down at 1280/1024/390
        Must: 0
        Plan: 0
Q-2643  Tag: LIVE2.Logo
        Scale: listed places missing the logo, or showing it stretched/recoloured/unreadable
        Meter: screenshots of every place + a PDF page check
        Must: 0
        Plan: 0
Q-2644  Tag: LIVE2.Kept
        Scale: changed frozen PDFs, sessions, families, hearts, versions
        Meter: snapshot diff
        Must: 0
        Plan: 0
```
