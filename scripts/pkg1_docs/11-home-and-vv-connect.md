# 11 · Home ("Staged") and VV Connect

Home shows the Owner's published design site for a flat **inside** the presentation. In the meeting the chapter is called **Staged** (its key is still `home`). The site is never copied or proxied: it runs in an iframe, and the presentation talks to it with VV Connect, a small `postMessage` contract.

## What the family and staff see
- The meeting's own chrome stays (red bar, chapter tabs). Below it is a slim Home bar with ♥ · Zoom · Notes · Full screen, and the site fills the rest edge to edge.
- If the site says it supports `open-space`, the presentation draws the room tabs itself from `ready.spaces`, and tapping one sends `open {space}`. On phones these tabs get their own scrolling row.
- **♥** asks the site for a `capture`, then saves the picture, colours, finishes (with swatches) and the link against the room of the flat (via the space matches on the model / tower). **Zoom** asks for the same capture but saves nothing: the picture opens in the shared picture viewer (pinch, ±, up to 4×) and lives in memory only.
- **TV** follows the presenter's site link and room in under 2 s, shows read-only room tabs, and opens or closes Zoom with the presenter. It has no hearts, notes or staff hints.
- Hearted designs show in the Summary. On **Confirm** each one is frozen into the version with its own copies of the picture and swatches, and the design book uses the latest one as that room's main picture. Deleting the link later never changes a confirmed version or its PDF.

## Code map
| Area | Frontend | Backend |
|---|---|---|
| Link on tower / model, space matches, Copy instruction / update, Test my site | `pages/vv/homeLink.jsx`, `pages/vv/homeTest.jsx` | `home1.py` (links, matches, test pages), `home6.py` (guard, frame check) |
| Meeting Home stage, ♥, Zoom | `present2/home/HomeStage.jsx`, `HomeHeart.jsx` | `home2.py` (capture → `home_designs`, Zoom memory store) |
| Summary / Confirm / books | — | `home3.py` (frozen `home` block, book pages) |
| TV, look counts, frame check, fonts.css, problems | `present2/home/TvHomeSite.jsx`, `pages/p5/Tv.jsx` | `home4.py` |
| Studio guide + rollout board, Live setup line | `pages/studio/HomeSites.jsx` | `home6.py` |
| Contract helpers (message reader, sandbox, texts) | `home/vvConnect.js` | — |

## VV Connect v1 — the contract
Every message is `{vv:'home', v:1, type, …}`. The site sends to `window.parent` with target `'*'`. The presentation accepts messages only from the saved link's exact origin, and only from the iframe it opened, and it replies only to that origin.

| Direction | Message |
|---|---|
| site → app, on load | `ready {spaces:[{id,name}], features?:['open-space','theme','no-chrome']}` |
| site → app, on every change | `state {space:{id,name}, title, link}`, where `link` is the full address including `#…` |
| app → site | `capture {reqId}` → site replies `design {reqId, space, title, story, link, colours:[{part,name,hex}], finishes:[{where,finish,hex?,swatch?}], picture}` |
| app → site | `open {link}` · `open {space}` (with `open-space`) · `theme {theme:{paper,surface,ink,muted,line,accent,accentText,radius,fontText,fontHeading,fontCss}}` |

- `picture` is a JPEG data URL of the room as shown, ≤1600 px wide. `swatch` is a JPEG data URL ≤240 px wide.
- When framed, a site hides its own heart, Saved and Copy link buttons. With `no-chrome` it also hides its own top bar and room tabs.
- The theme is applied to the site's chrome only, never to pictures, palette colours or swatches. `fontCss` points at `GET /api/home4/fonts.css` (CORS `*`).
- The reader is tolerant: a space may be a plain string, colours may be `[name, hex]` pairs, hex may omit `#`, and `story` and swatches are optional. Anything it can't read is dropped, so bad data is never saved.
- Iframe: `sandbox="allow-scripts allow-same-origin allow-forms allow-popups"` and `allow="fullscreen; clipboard-write"`.

## The Owner's ChatGPT texts
The exact texts are copied from `home/vvConnect.js` when the package is built, and appended at the end of this chapter. Use **Copy instruction** for a new site and **Copy update** for a site connected before the `features` / `theme` / `no-chrome` additions. Then press **Test my site**: each ✗ has a one-line fix to ask ChatGPT for.

## Phones (Expo app): the host-page rule
In a WebView the site would be the top page, so `window.self !== window.top` is false and the framed behaviour would not start. The app therefore loads a tiny **host page** in the WebView, and that page frames the site in an iframe. The host page:
- listens for VV Connect messages from the site's origin only;
- forwards them to the app with `window.ReactNativeWebView.postMessage`;
- passes the app's `capture`, `open` and `theme` messages into the iframe.

The phone app's own code is not in this package.

## Production safety
- Links to our own domain, preview hosts, localhost or private / link-local addresses are refused on production (DNS is resolved on the server). The server's frame check follows at most 3 redirects and re-checks each host.
- The test site (`/api/home1/tsite`, `/deny`, `/hang`) answers 404 on production.
- Captures and screenshot uploads are limited to 30 a minute per meeting.
- Un-hearted designs are cleaned after 30 days by the normal orphan tidy, unless a confirmed version holds them.
- No new keys or environment values.
