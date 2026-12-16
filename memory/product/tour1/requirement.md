# TOUR1 — Marine hosted tour and Atelier film, playable inside VV

Version: tour1 (17 Dec 2026). Overview: [../overview.md](../overview.md) · Builds on FM1 Films & walkthroughs ([../fm1/requirement.md](../fm1/requirement.md)) and EXP1–EXP4 ([../exp4/requirement.md](../exp4/requirement.md)).

## Goal
The Owner can open the Marine tour (360°, guided Auto Walk, free walk, plan, furniture planner, 3D cutaway, gallery, film, downloads) and the new Atelier film from inside VV. Both sit in the media library, linked to no flat, so the Owner decides where they go.

## Owner's words
"The 360 views 3d models and films are uploaded via a link so click on link to see walkthrough and autowalk and other assets." Uploads (17 Dec): `Marine_Start_Here.pdf` (links to the hosted tour) and `Atelier_Mobile.mp4` (a 3-minute 3 BHK film, "JAHAN · Three Moods").

## Inputs (checked by root, 17 Dec)
- Marine host root: `https://vv-interio-marine.quick-hare-6379.chatgpt.site/`
  - Views: `?view=pano` (360°) · `?view=walk&auto=1` (Guided walk / Auto Walk) · `?view=walk` (Free walk) · `?view=plan` (Measured plan) · `?view=plan&edit=1` (Furniture planner) · `?view=model` (3D cutaway) · `?view=gallery` (Room gallery) · `?view=video` (Walkthrough film) · `download.html` (Downloads)
  - Guides: `VV_Interio_Marine_Interiors.pdf` (20 pages), `VV_Interio_Marine_Details.pdf` (10 pages)
  - Embedding: no X-Frame-Options, no frame-ancestors.
  - Media contract: fails. Range requests return 200 instead of 206, there are no CORS headers, and OPTIONS returns 405. Its paths (views/d0.jpg, gallery/0.jpg, film.mp4) also differ from media.json.
- Atelier film public URL: `https://customer-assets-lxgj4vgw.emergentagent.net/job_vv-interiors--7a7aqah4/artifacts/764dbcf0781194f4_Atelier_Mobile.mp4` (24.5 MB, video/mp4; Range 206 and CORS * verified). Local copy for cover extraction: `/opt/vv_uploads/Atelier_Mobile.mp4`.

## Decisions (root, as CTO)
- The ChatGPT site is used as an embedded walkthrough (the FM1 pattern already used for Pearl), never as the in-app viewer's mediaBase. mediaBase stays empty.
- Nothing is linked to any flat, flat type, tower or society automatically.
- No media is copied into Emergent object storage or the repo. No backend media proxy.
- No paid AI. No new packages.

## Functional requirements
- REQ-1100 [always] The system shall record the Marine host check (status, Range, CORS, preflight, embeddability) in `memory/product/tour1/host_check.md` from a re-runnable script.
- REQ-1101 [always] The system shall keep the Experience Centre mediaBase empty.
- REQ-1102 [always] The system shall hold one Walkthrough entry "Marine · 2 BHK · A home in soft tones" in the Films & walkthroughs library, with provider chatgpt.site.
- REQ-1103 [always] The system shall store 9 named view links on the Marine entry: 360° tour, Guided walk, Free walk, Measured plan, Furniture planner, 3D cutaway, Room gallery, Walkthrough film, Downloads.
- REQ-1104 [event] When staff open the Marine entry, the system shall play the chosen view inside the VV page, showing "Plays inside VV".
- REQ-1105 [unwanted] If the hosted tour fails to load in the frame, then the system shall offer "Open full screen" in a new tab.
- REQ-1106 [always] The system shall hold one Video entry "Atelier · Three Moods · 3 BHK film" in the library, using the public film URL and a cover frame from the film.
- REQ-1107 [event] When staff play the Atelier film, the system shall play it inside VV with working seek.
- REQ-1108 [always] The system shall link the two new entries to zero flats until the Owner links them ("Plays for 0 flats").
- REQ-1109 [event] When the Owner links an entry to a flat type or flat, the system shall play it in that flat's meeting by the existing most-specific-wins rule.
- REQ-1110 [always] The system shall add both entries to production through an add-only pack that keeps production edits.
- REQ-1111 [always] The system shall offer an optional "Hosted tour link" field in Studio → Website → Experience Centre (https only).
- REQ-1112 [state] While the Experience mode is Marine or All, mediaBase is empty and the Hosted tour link is set, the system shall show the hosted tour inside /experience/marine with view chips for the 9 views.
- REQ-1113 [state] While the Hosted tour link is empty, the system shall keep the existing calm pending state on /experience/marine.
- REQ-1114 [state] While the Experience mode is Off, the system shall return the normal public 404 for /experience/*.
- REQ-1115 [unwanted] If the Hosted tour link is not https or carries credentials, then the system shall refuse it with "Use a full https link".
- REQ-1116 [always] The system shall set the preview Hosted tour link to the Marine root, leaving the production default empty. (interpreted)
- REQ-1117 [always] The system shall leave Present, existing walkthroughs (Pearl), asset placements, Families, payments and frozen PDFs unchanged.

## Quality
```
Q-1100 Tag: Tour.Load
       Scale: seconds from tapping a view to its first frame visible inside VV (preview, desktop)
       Meter: browser check, 3 trials
       Must: 10
       Plan: 5 (estimate)
Q-1101 Tag: Film.Seek
       Scale: seconds from a seek to 2:00 until playback resumes
       Meter: browser check, 3 trials
       Must: 5
       Plan: 2 (estimate)
Q-1102 Tag: Placement.Safety
       Scale: flats whose meeting changes because of this phase without an Owner action
       Meter: before/after diff of resolved films/walkthroughs for all flats
       Must: 0
       Plan: 0
Q-1103 Tag: Device.Phone
       Scale: overlapping or off-screen controls on the embedded tour page at 360×740 and 390×844
       Meter: browser emulation
       Must: 0
       Plan: 0
```
Real-phone Auto Walk and joystick use is human-required (Owner device).
