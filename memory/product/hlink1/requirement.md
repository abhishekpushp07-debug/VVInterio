# HLINK1 — "Home": the Owner's design sites inside the presentation (web)

Phase version: hlink1-v1 · Overview: [../overview.md](../overview.md) (F-109 … F-113)

## Goal
Hide InDesign and put a new **Home** chapter in its place. Home shows the Owner's own ChatGPT-made design site for the flat's model (pasted once on the model page, like the walkthrough link) exactly as it is, in its own theme. The family plays with all its flexibility, and our ♥ hearts the final customised design straight into the family's Heart page → Summary → Confirm → version → PDF book.

## Owner decisions (confirmed 29 Dec 2026)
- Show the site as it is inside a frame. Do NOT rebuild it, re-create its pictures or ask the Owner to upload pictures. Assets come only from his sites.
- Hide both InDesign tabs (Home ♥ boards + World of Vibes); Home takes the whole place. Keep all InDesign data; it is reversible.
- One site per model. Owner pastes its link on each VV model page.
- The site's own heart / Saved / Copy link are hidden inside the presentation, so there is only one heart (ours).
- A heart stores: picture, look name, the 4 colours and the full finishes list.
- What is hearted is the family's FINAL customised design: ready look, Lock view or Customise (their own colours on each part).
- Owner's fallback idea (a button that screenshots the final design) is covered two ways: (1) the connected site sends the exact picture, and (2) for a site that is not connected yet, ♥ asks for a tablet screenshot.

## Reference site (read it before building)
`https://vv-interio-olive-colour-studio.groovyvole65536.chatgpt.site/#living/5` is a static site with no X-Frame-Options or CSP, so it can be framed.
- Files: `index.html`, `studio.js`, `looks.js` (`rooms`: 6 spaces × 20 looks; `colours`: 100), `surfaces.js` (4 paintable parts per space) and `images/`.
- The URL hash holds the whole design: `#<space>/<look 1-20>[/fixed | /c<a>-<b>-<c>-<d>]`.
- Spaces: Living & Dining, Child Room, Kitchen, Master Bedroom, Bedroom 2, Balcony.
- The room is drawn on `canvas#view`. `#title`, `#story` and `#chosen` hold the name, story and colours.
- Its own buttons are `#save`, `#openSaved` and `#copy`.
- Copies already pulled for reading: `/tmp/olive/`.

## VV Connect v1 — the contract between a Home site and the presentation
A site "talks" with `window.parent.postMessage(msg, '*')`. Every message has `vv:'home', v:1`.
- Site → app on load: `{type:'ready', spaces:[{id,name}]}`
- Site → app whenever the room, look or any colour changes: `{type:'state', space:{id,name}, title, link}`. `link` is the full address including the `#…` part.
- App → site: `{type:'capture', reqId}`
- Site → app reply: `{type:'design', reqId, space:{id,name}, title, story, link, colours:[{part,name,hex}], finishes:[{where,finish,hex?,swatch?}], picture}`
  - `picture`: JPEG data URL of the room exactly as shown, ≤1600 px wide, quality 0.9.
  - `swatch`: JPEG data URL ≤240 px wide, for texture finishes.
- App → site: `{type:'open', link}` shows that design.
- While framed (`window.self !== window.top`), the site hides its own heart, Saved and Copy link buttons.
- v1 additions (29 Dec, Owner: "Home must look and work like our other tabs, in our theme"):
  - `ready` also carries `features:['open-space','theme','no-chrome']` for the parts the site supports.
  - App → site: `{type:'open', space:<id>}` switches room.
  - App → site: `{type:'theme', theme:{paper, surface, ink, muted, line, accent, accentText, radius, fontText, fontHeading, fontCss}}`. The site applies it to its own page chrome, never to pictures, palette colours or swatches.
  - With `no-chrome`, a framed site hides its own top bar (logo, brand, project name) and its own room tabs / "Room" dropdown. The presentation draws the room tabs itself.

The app shows this Owner instruction with one-tap **Copy instruction**, exact text:

> Please add "VV Connect" to this website so it works inside the VV Interio presentation. Keep everything else exactly the same, and keep it working normally when opened on its own.
> 1. When the page is shown inside another page (window.self !== window.top), hide the site's own heart/save button, the Saved list button and the Copy link button.
> 2. When the page has loaded, run window.parent.postMessage({vv:'home', v:1, type:'ready', spaces:[{id, name} for every room], features:['open-space','theme','no-chrome']}, '*').
> 3. Every time the room, the look or any colour changes, send {vv:'home', v:1, type:'state', space:{id, name}, title: the look name (or 'My colours' when customised), link: the full page address including the # part}.
> 4. Listen for window 'message' events with data.vv==='home' and data.type==='capture'. Reply to event.source with {vv:'home', v:1, type:'design', reqId: data.reqId, space:{id, name}, title, story, link, colours: [{part, name, hex}] for every colour on screen, finishes: [{where, finish, hex if it is a plain colour, swatch: a small JPEG data URL (max 240 px wide) if it is a texture}] for the full "Colours & finishes" list of what is on screen, picture: the room picture exactly as shown, as a JPEG data URL, max 1600 px wide, quality 0.9}.
> 5. Listen for {vv:'home', type:'open', link} and show that design, the same as opening that link.
> 6. When the page is shown inside another page, also hide the site's own top bar (logo, brand name, project name) and its own room tabs and "Room" dropdown — the presentation shows its own room tabs.
> 7. Listen for {vv:'home', type:'open', space: a room id} and switch to that room, the same as tapping its tab.
> 8. Listen for {vv:'home', type:'theme', theme:{paper, surface, ink, muted, line, accent, accentText, radius, fontText, fontHeading, fontCss}} and apply it to the page itself: page and panel backgrounds (paper, surface), text (ink, muted), borders (line), buttons, tabs and selected states (accent with accentText), corner radius (radius in px) and fonts (fontText, fontHeading; if fontCss is given, load that stylesheet first). Never change room pictures, palette colours or material swatches.
> Send nothing else. Do not change any picture or palette colour.

For a site that is already connected, the app also offers **Copy update**, exact text:

> Please update "VV Connect" on this website. Keep everything else exactly the same, and keep it working normally when opened on its own.
> - In the 'ready' message, add features:['open-space','theme','no-chrome'].
> - Replace any earlier point about room tabs or the "Room" dropdown with this: when the page is shown inside another page, hide the site's own top bar (logo, brand name, project name) and its own room tabs and "Room" dropdown — the presentation shows its own room tabs.
> - Listen for {vv:'home', type:'open', space: a room id} and switch to that room, the same as tapping its tab.
> - Listen for {vv:'home', type:'theme', theme:{paper, surface, ink, muted, line, accent, accentText, radius, fontText, fontHeading, fontCss}} and apply it to the page itself: page and panel backgrounds (paper, surface), text (ink, muted), borders (line), buttons, tabs and selected states (accent with accentText), corner radius (radius in px) and fonts (fontText, fontHeading; if fontCss is given, load that stylesheet first). Never change room pictures, palette colours or material swatches.
> Publish the update on the same link.

## Functional requirements

### Hide InDesign (F-109)
- REQ-3028 [always] The system shall hide the InDesign chapter (Home ♥ boards and World of Vibes) from the presentation while the Owner switch "InDesign in meeting" is OFF.
- REQ-3029 [always] The system shall default "InDesign in meeting" to OFF once this phase lands. (interpreted)
- REQ-3030 [always] The system shall keep every InDesign board, vibe, heart, version and PDF untouched while InDesign is hidden.
- REQ-3031 [optional] Where the Owner turns "InDesign in meeting" ON, the system shall show the InDesign chapter again next to Home. (interpreted)
- REQ-3032 [always] The system shall place the Home chapter where InDesign was in the presentation order.

### Home link on the model page (F-110)
- REQ-3033 [always] The system shall show a "Home link" box on every VV model page, next to the walkthrough links.
- REQ-3034 [event] When an Owner or Designer saves an https link in the Home link box, the system shall store it for that model.
- REQ-3035 [unwanted] If the pasted text is not an https address, then the system shall refuse it with "Paste the full https:// link of the Home site".
- REQ-3036 [event] When a Home link is saved, the system shall run a Connected check that shows "Connected · N spaces" after a `ready` message within 10 s.
- REQ-3037 [unwanted] If no `ready` message arrives within 10 s, then the system shall show "Shows in the meeting, not connected yet — hearts will ask for a screenshot" with a "Copy instruction" button.
- REQ-3038 [always] The system shall show "Copy instruction", which copies the exact VV Connect instruction text above.
- REQ-3039 [always] The system shall list the site's spaces from `ready`, each auto-matched by name to one of the model's spaces, with a dropdown to change the match.
- REQ-3040 [always] The system shall give the Home link Edit and Delete in the EDIT1 style: "Delete Home link?", toast Undo for 10 s, and History restore for 30 days.
- REQ-3041 [unwanted] If a Front desk, Estimator or Consultant user saves or deletes a Home link, then the system shall refuse with 403.

### Home chapter (F-111)
- REQ-3042 [state] While the presentation's flat belongs to a model with a Home link, the system shall show the Home chapter with that site filling the stage.
- REQ-3043 [state] While the flat's model has no Home link, the system shall hide the Home chapter. (interpreted)
- REQ-3044 [state] While no flat is linked to the meeting, the system shall hide the Home chapter. (interpreted)
- REQ-3045 [always] The system shall show the site exactly as published, with no re-drawing, re-styling or copying of its pictures.
- REQ-3046 [always] The system shall frame the site with scripts allowed and top-page navigation blocked. (interpreted)
- REQ-3047 [always] The system shall accept VV Connect messages only from the origin of the saved Home link.
- REQ-3048 [always] The system shall give the Home chapter a full-screen control.
- REQ-3049 [unwanted] If the site does not load within 15 s, then the system shall show "Home is taking long to open" with Retry, while other chapters keep working.

### Heart the final design (F-112)
- REQ-3050 [state] While a connected site is on screen, the system shall show one large ♥ "Heart this design" with the current space and look name from the latest `state`.
- REQ-3051 [event] When ♥ is tapped on a connected site, the system shall request `capture` and save the reply's picture, look name, story, link, 4 colours and full finishes as one hearted Home design.
- REQ-3052 [unwanted] If no `design` reply arrives within 6 s, then the system shall show "Couldn't take this design — try again" with Retry, and save nothing.
- REQ-3053 [always] The system shall store the hearted picture and swatches in object storage, never as Base64 in MongoDB.
- REQ-3054 [unwanted] If the reply picture is not a JPEG, PNG or WebP image of at most 8 MB, then the system shall refuse it with a Ref.
- REQ-3055 [always] The system shall file each hearted Home design under the flat space matched to the site space.
- REQ-3056 [unwanted] If a site space has no matched flat space, then the system shall ask "Which space is this for?" once, and remember the answer for that model.
- REQ-3057 [always] The system shall allow more than one hearted Home design per space.
- REQ-3058 [state] While the design on screen has the same link as a hearted design of this family, the system shall show ♥ filled with "Saved for <space>".
- REQ-3059 [event] When a filled ♥ is tapped, the system shall offer "Remove" and "Add note".
- REQ-3060 [state] While a site is not connected, the system shall make ♥ open "Add screenshot of the final design", which takes one JPG/PNG/WebP up to 25 MB plus a space and an optional name.
- REQ-3061 [always] The system shall show hearted Home designs on the Heart page under their space, with picture, look name, colour chips and a "Finishes (N)" list.
- REQ-3062 [always] The system shall include hearted Home designs in the Summary.
- REQ-3063 [always] The system shall include hearted Home designs in the Confirm fingerprint, so a new heart, removal or note enables "Confirm · version N+1".
- REQ-3064 [always] The system shall freeze hearted Home designs, with their own picture copies, into the confirmed version.
- REQ-3065 [always] The system shall put the latest hearted Home design of a space as that room's hero in the design book, with its colours and finishes in the room section and on the Colours & materials page.
- REQ-3066 [always] The system shall list hearted Home designs by name in the classic book and in the plain summary fallback.
- REQ-3067 [event] When "Open in Home" is tapped on a hearted design, the system shall open the Home chapter on that design's link.
- REQ-3068 [always] The system shall never show prices on Home.

### TV (F-113)
- REQ-3069 [event] When the presenter's site sends `state`, the system shall show the same design on the paired TV within 2 s. (interpreted)
- REQ-3070 [always] The system shall show no ♥, note or staff controls on the TV.

## Quality requirements
```
Q-3028  Tag: Home.Speed.Heart
        Scale: seconds from tapping ♥ to "Saved for <space>"
        Meter: browser check, connected test site, 10 trials, median
        Must: 6   Plan: 2.5
Q-3029  Tag: Home.Look.Picture
        Scale: width in px of the stored hearted picture compared with what was on screen
        Meter: browser check, compare stored image size and content with the frame's canvas
        Must: ≥1000 px and the same design   Plan: = site's full picture (≤1600 px)
Q-3030  Tag: Home.Trust.Frozen
        Scale: changed bytes in earlier confirmed versions/PDFs after a Home link is edited or deleted
        Meter: backend test snapshot before/after
        Must: 0   Plan: 0
Q-3031  Tag: Home.Safety.Origin
        Scale: hearts created by messages from any origin other than the saved link's origin
        Meter: browser check, forged message from another origin
        Must: 0   Plan: 0
Q-3032  Tag: Home.Speed.Open
        Scale: seconds from opening the Home chapter to the site visible (preview, tablet 1024)
        Meter: browser check, 5 trials, median
        Must: 6   Plan: 3
Q-3033  Tag: Home.Look.Fit
        Scale: double scrollbars, cut-off site edges or stretched frame at 1280 / 1024 / 390
        Meter: browser screenshots
        Must: 0   Plan: 0
Q-3034  Tag: Home.Trust.InDesignKept
        Scale: InDesign boards / vibes / hearts lost after hide → show
        Meter: backend count before/after the switch
        Must: 0   Plan: 0
Q-3035  Tag: Home.Device.RealOLIVE
        Scale: the real OLIVE link opens and plays (palettes, Customise, Lock view) inside Home
        Meter: human (Owner, on the tablet) + browser smoke in preview
        Must: works   Plan: works with no visible difference from the site opened on its own
```

## Testing notes
- The real OLIVE site is NOT connected yet (the Owner adds VV Connect via ChatGPT after this phase). Use it for frame/view-only and screenshot-fallback checks.
- Build a small TEST-ONLY connected sample site that follows VV Connect v1 exactly, with synthetic pictures. Never copy the Owner's OLIVE pictures. Keep it out of customer screens; use it for heart, capture, origin, TV and Confirm checks.
- Zero paid AI. HJ5 stays OFF (`/tmp/hj5.stop`). Serve /api/openapi.json.
