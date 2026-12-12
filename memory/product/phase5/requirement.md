# Cycle 5 — Plan phases 10–12: Family arrival · Present mode & showroom TV · Films library (YouTube)

Version: cycle-5
Overall product: `/app/memory/product/overview.md` (see "The family visit flow"). Plan pockets: `/app/memory/product/master_plan_v4.md` phases 10, 11, 12 (V10.xx–V12.xx). Design: `/app/memory/product/design_system.md` (light mode only; Lucid · Pearl · Droplet). Builds on cycles 1–4B; every earlier journey keeps passing.

## Goal
A family walks in → the consultant opens "New family", types Project → Tower → flat number, and the flat profile attaches. The consultant then taps "Present": the showroom TV (paired by a 6-digit code) follows the tablet live through calm, cinematic chapters, starting with the studio's welcome film from YouTube. Films are added by pasting a YouTube link and play inside the ERP; uploading straight to the studio's YouTube channel is ready once the owner connects the channel.

## Names
Family selection = the family's record for one flat (ref FS-2026-xxxxx). It reuses the existing "Family selections" model (formerly projects) — extend it, do not create a parallel model.

## Functional requirements

### Family arrival & profile (plan phase 10)
- REQ-320 [event] When a Consultant or Front desk taps "New family", the system shall ask for family name, 10-digit mobile, city and the flat via the quick flat entry (Project → Tower → flat number).
- REQ-321 [unwanted] If the mobile is not a valid 10-digit Indian number, then the system shall show "Enter a valid 10-digit mobile number".
- REQ-322 [unwanted] If a family with the same mobile exists, then the system shall offer "Open existing family" before creating another.
- REQ-323 [event] When the family is saved, the system shall create a family selection with a reference like "FS-2026-00012", attach the flat profile and pin its flat type.
- REQ-324 [always] The system shall let a family hold members with name, relation and decision-maker flag, and map members to rooms ("who uses which room").
- REQ-325 [always] The system shall let staff record per room: in scope / deferred, and retained furniture.
- REQ-326 [always] The system shall store budget comfort band (private to staff), move-in month, likes / dislikes brief, language preference (English / Hindi) and source (Walk-in / Booked / Calculator / Referral).
- REQ-327 [event] When a calculator estimate reference is entered, the system shall link that estimate to the family.
- REQ-328 [always] The system shall let one family hold more than one flat, each with its own selection.
- REQ-329 [always] The system shall list families with search (name, mobile last 4, flat), status chips New / In meeting / Selected / Confirmed, consultant filter and masked phones (last 4 digits).
- REQ-330 [always] The system shall keep a family timeline recording every step with actor and IST time.
- REQ-331 [event] When staff archive a family, the system shall hide it from the default list and keep it searchable under Archived.
- REQ-332 [always] The system shall show a consent note for photos and data on the family form and record when it was accepted.

### Present mode & showroom TV (plan phase 11, light mode)
- REQ-333 [event] When the consultant taps "Present" on a family selection, the system shall open a full-screen presentation with chapters Welcome · Your flat · InDesign · Customise · Mood boards · Review.
- REQ-334 [always] The system shall show chapters not yet built (InDesign selection, Customise, Mood boards, Review) as "Coming next" placeholders that never break the flow. (interpreted)
- REQ-335 [always] The system shall lay out presentation screens with about two-thirds image and one-third decisions on wide screens.
- REQ-336 [always] The system shall hide prices and staff tools in the presentation until the consultant switches "Show prices" on.
- REQ-337 [event] When the consultant taps "Show on TV", the system shall display a 6-digit pairing code valid for 10 minutes.
- REQ-338 [event] When the TV opens /tv and enters the code, the system shall show the same chapter and room as the tablet.
- REQ-339 [event] When the consultant changes chapter or room on the tablet, the system shall update the TV within 1 second.
- REQ-340 [unwanted] If the code is wrong or expired, then the system shall show "This code has expired — ask your designer for a new one".
- REQ-341 [event] When the consultant taps "End TV session", the system shall return the TV to the pairing screen.
- REQ-342 [unwanted] If the TV loses network, then the system shall keep the last screen and resume following within 5 seconds of reconnecting.
- REQ-343 [always] The system shall keep consultant controls and presenter notes on the tablet only.
- REQ-344 [always] The system shall support swipe and arrow-key navigation and a room rail with thumbnails.
- REQ-345 [always] The system shall show the Welcome chapter with the family name, flat (e.g. "Green Meadows · C-1102 · 3 BHK Type C") and the welcome film.
- REQ-346 [always] The system shall show the Your flat chapter with the flat's areas (type, size), rooms in scope, deferred rooms and retained items.
- REQ-347 [event] When the presentation is reopened, the system shall resume at the last chapter.
- REQ-348 [always] The system shall preload the next chapter's images and render images sharp at 1080p and 4K without stretching.
- REQ-349 [always] The system shall use text-reveal chapter titles, toast-with-undo for reversible actions, skeleton loaders and soft loaders from the design system, all disabled under reduced motion.
- REQ-350 [always] The system shall offer the presentation on a single phone or tablet without a TV.
- REQ-351 [event] When the meeting ends, the system shall show a summary screen and record duration and chapters seen on the timeline.

### Films library — YouTube (plan phase 12)
- REQ-352 [event] When staff paste a YouTube link (watch, youtu.be, shorts, embed), the system shall fetch its title and thumbnail and add the film.
- REQ-353 [unwanted] If the link is not a YouTube video or the video cannot be embedded (private, removed, embedding off), then the system shall show "This video can't be played here — set it to Unlisted or Public with embedding allowed".
- REQ-354 [event] When staff play a film, the system shall play it inside the ERP with the privacy-enhanced YouTube player (youtube-nocookie.com), loading the player only on click.
- REQ-355 [always] The system shall let a film carry title, description, tags (project, InDesign style, area type, category) and a featured flag.
- REQ-356 [event] When the owner sets a film as the welcome film, the system shall play it in the Welcome chapter.
- REQ-357 [always] The system shall show a film's where-used list and let staff archive it.
- REQ-358 [always] The system shall show films tagged to a style on that style's page.
- REQ-359 [event] When the Owner taps "Connect YouTube channel", the system shall start Google sign-in for the studio's channel using the owner's Google OAuth credentials.
- REQ-360 [state] While no YouTube credentials are configured, the system shall show "Connect YouTube — needs the owner's Google login setup" and keep link-paste fully working.
- REQ-361 [event] When a connected Owner or Designer uploads a video file, the system shall upload it to the channel as Unlisted with embedding allowed, show progress, and add it to the library when YouTube finishes processing.
- REQ-362 [unwanted] If YouTube rejects an upload (quota, size, auth), then the system shall show the reason and keep the file for retry.
- REQ-363 [unwanted] If anyone other than Owner or Designer adds, uploads or archives films, then the system shall return 403.
- REQ-364 [event] When a film is played in the ERP, the system shall count the play.

## Quality requirements
```
Q-40 Tag: Family.StartSpeed
     Scale: seconds from "New family" to an open family selection with flat attached
     Meter: browser, 3 runs (typing realistic data)
     Must: 60
     Plan: 25
Q-41 Tag: TV.Sync
     Scale: ms from tablet change to TV update
     Meter: two browser contexts, 10 changes
     Must: 1000
     Plan: 400
Q-42 Tag: TV.Recovery
     Scale: seconds to resume following after network restored
     Meter: simulate offline/online
     Must: 5
     Plan: 2
Q-43 Tag: Present.Leakage
     Scale: prices / staff-only fields visible on TV or presentation with prices off
     Meter: DOM + API sweep of TV routes
     Must: 0
     Plan: 0
Q-44 Tag: Films.PageWeight
     Scale: KB of YouTube player loaded before a film is clicked
     Meter: network log on films page
     Must: 0
     Plan: 0
Q-45 Tag: Present.Beauty
     Scale: stretched, pixelated or cropped-subject images at 1920×1080
     Meter: visual check of every chapter
     Must: 0
     Plan: 0
```
