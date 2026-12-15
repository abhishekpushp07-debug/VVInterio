# FM1 — Films & walkthroughs hub: paste a link, it plays as ours

Version: fm1 (Dec 15 2026). Plan: [../plan_next10.md](../plan_next10.md) · Builds on PRES1 film links ([../pres1/requirement.md](../pres1/requirement.md)) and MAS1 flat-type library.

## Owner's words
"2D se 3D walkthrough — ye tum mat banao. Mujhe bas jagah do, link dunga, tum play kar dena. Presentation me ye link play ho lekin lage ki mere website / app par ho raha. Fir mai bas flat banate samay link add kar diya karunga." Example: `https://vv-interio-pearl.quick-hare-6379.chatgpt.site/?room=2` (a ChatGPT-made tour with 360°, walk, plan, model, video, day / dusk, HD gallery; Dec 15 check: HTTP 200, no X-Frame-Options / frame-ancestors, no frame-busting code found → embeddable). Earlier ask: "jab main koi flat banaun to mujhe saare video list dikh jayein, saare walkthrough dikh jayein; main select kar sakun ki ye wala isme jayega."

## Functional requirements
### Media library
- REQ-886 [always] The system shall keep one media library of Videos and Walkthroughs (3D / 360 tours) with title, link, cover, provider, levels and rooms.
- REQ-887 [event] When staff paste any https link, the system shall detect its provider (YouTube, Vimeo, chatgpt.site, Matterport, Kuula, Google Drive, other) and fill the title and cover where possible.
- REQ-888 [event] When a walkthrough link is saved, the system shall check whether it can play inside our app and show "Plays inside VV" or "This site blocks playing inside other apps — it will open full screen".
- REQ-889 [always] The system shall let staff add per-room links for a walkthrough (e.g. Living → ?room=1, Bedroom1 → ?room=2), optional. (interpreted)
### Linking (pick from lists while creating flats)
- REQ-890 [always] The system shall show on every flat-type page a "Films & walkthroughs" panel listing all library videos and walkthroughs, where staff tick which ones play, per level (Minimal, Modern, Luxe, General).
- REQ-891 [always] The system shall show the same panel on a single flat (override) and in the add-flats step.
- REQ-892 [event] When staff paste a new link inside that panel, the system shall add it to the library and link it in one step.
- REQ-893 [always] The system shall apply the PRES1 most-specific-wins rule (flat → flat type → tower → project) to walkthroughs as well as videos, and show "Plays for N flats" on each.
### Playing in the meeting
- REQ-894 [state] While a flat has a walkthrough, the system shall show "Walk through your home" on Your flat as a full-width, VV-framed player inside the page: no external address, no new tab, VV glass frame and title.
- REQ-895 [event] When staff tap a room chip under the player, the system shall open that room's link in the same player.
- REQ-896 [event] When staff press full screen, the system shall fill the screen with the walkthrough and show a VV "Back to meeting" control.
- REQ-897 [event] When staff press "Show on TV", the system shall open the same walkthrough full screen on the paired TV, labelled for staff as "TV shows its own copy — move it there".
- REQ-898 [unwanted] If a walkthrough does not load within 12 s or blocks embedding, then the system shall show a glass card "Open full screen" that opens it in a full-screen VV view.
- REQ-899 [unwanted] If a flat has no walkthrough, then the system shall render nothing for it.
- REQ-900 [always] The system shall play walkthroughs in a sandboxed frame allowing only scripts, same-origin of that site, full screen, gyroscope / XR and autoplay, and never pass family data in the link.
### Care
- REQ-901 [always] The system shall check every library link daily and show staff a "Broken links" list.
- REQ-902 [always] The system shall count opens and minutes watched per walkthrough and video.
- REQ-903 [always] The system shall keep PRES1 films, levels and tabs working unchanged, build in the LG kit (light, no green) and make no paid AI call.

## Quality
```
Q-791  Tag: Ease.Link      Scale: taps to link a new walkthrough to a flat type while creating it   Meter: e2e   Must: ≤4   Plan: 3
Q-792  Tag: Feels.Ours     Scale: external addresses, new tabs or third-party chrome outside the tour itself visible in the meeting   Meter: screenshot audit 1440 / 1024 / 390 + TV   Must: 0   Plan: 0
Q-793  Tag: Load           Scale: s from Your flat open to the walkthrough first frame (Owner's link)   Meter: 5 runs   Must: ≤6   Plan: ≤3
Q-794  Tag: Right.Flat     Scale: flats showing a wrong or missing walkthrough across 20 flats with mixed links   Meter: script + UI   Must: 0   Plan: 0
Q-795  Tag: Fallback       Scale: blocked / dead links leaving a blank box   Meter: 3 test links (blocked, 404, slow)   Must: 0   Plan: 0
Q-796  Tag: Privacy        Scale: family data in any media URL or frame request   Meter: network capture   Must: 0   Plan: 0
Q-797  Tag: Safety         Scale: PRES1 film regressions; paid AI calls   Meter: PRES1 tests + AI log   Must: 0   Plan: 0
```
