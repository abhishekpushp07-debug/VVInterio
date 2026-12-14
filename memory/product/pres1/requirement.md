# PRES1 — Start meeting · Welcome · Your flat (films ×3 levels, guest / known, live edits, 2D / 3D)

Version: pres1 (Dec 14 2026). Overview: [../overview.md](../overview.md) · Owner feedback: [../owner_feedback_meeting.md](../owner_feedback_meeting.md) · UI kit: [../lg/requirement.md](../lg/requirement.md) (build every new screen in the LG kit).

## Goal
Anyone can start a meeting from the homepage in seconds — for a known flat or a guest with no details — and the Welcome and Your flat chapters look magnificent: the film plays in an obvious cinematic place, the right film for this flat at each level appears automatically from flexible links, flat details are editable live, and 2D / 3D plans appear only when uploaded.

## Functional requirements
### Start meeting
- REQ-738 [always] The system shall show a primary "Start meeting" button on the staff homepage.
- REQ-739 [event] When staff press "Start meeting", the system shall offer the toggle "Bring the flat from our records".
- REQ-740 [state] While the toggle is on, the system shall let staff find the family or flat by name, phone, or Project → Tower → Flat.
- REQ-741 [state] While the toggle is off, the system shall start a guest meeting with no required field and a "Home" / "Office" choice.
- REQ-742 [unwanted] If nothing about the customer is known, then the system shall still start the meeting titled "Guest meeting" with every chapter usable. (interpreted)
- REQ-743 [event] When staff turn on "Bring the flat from our records" inside a running guest meeting, the system shall link the flat and keep every choice already made. (interpreted)
### Welcome
- REQ-744 [always] The system shall play the welcome film in a large framed cinematic player with its title on the Welcome chapter.
- REQ-745 [always] The system shall mirror the playing film on the paired TV.
### Films linking (backend)
- REQ-746 [always] The system shall let the Owner / Designer link one YouTube film to many targets: whole projects, towers, flat types, single flats, across any number of projects.
- REQ-747 [always] The system shall give each link one level: Minimal, Modern, Luxe or General.
- REQ-748 [always] The system shall show on each film how many flats it plays for ("Plays for 214 flats").
- REQ-749 [event] When a link is edited or removed, the system shall update which flats get the film immediately.
- REQ-750 [always] The system shall pick, per level, the most specific link: single flat, then flat type, then tower, then project. (interpreted)
### Your flat
- REQ-751 [always] The system shall show "Your home films" on Your flat with a tab for each level that has a film for this flat.
- REQ-752 [unwanted] If only one level has a film, then the system shall show that film with no tabs.
- REQ-753 [unwanted] If no film matches, then the system shall hide the films section completely.
- REQ-754 [state] While a meeting is running, the system shall let staff edit inline: family name, phone, home / office type, BHK, carpet area, every room with its size, rooms in scope, items the family keeps.
- REQ-755 [always] The system shall save meeting edits to this family only, never to the Master flat or flat type. (interpreted)
- REQ-756 [unwanted] If an inline edit fails to save, then the system shall keep the typed value and show "Not saved — tap to retry".
### 2D / 3D plans
- REQ-757 [always] The system shall let staff upload a 2D plan (JPG, PNG, WebP or PDF) and 3D views (JPG, PNG, WebP) on a flat type, which every flat of that type then uses.
- REQ-758 [always] The system shall let staff upload a 2D plan and 3D views on a single flat or family, which override the flat type's.
- REQ-759 [always] The system shall show a "Plans" section with the 2D plan and 3D views on Your flat when any are uploaded.
- REQ-760 [unwanted] If no 2D plan and no 3D view exists, then the system shall render nothing for the Plans section — no heading, placeholder or "not available" text.
- REQ-761 [state] While the flat is a mirrored unit, the system shall show the flat type's 2D plan mirrored with the label "Mirror of <flat type>". (interpreted)
- REQ-762 [unwanted] If a file is not JPG, PNG, WebP or PDF, or is over 25 MB, then the system shall reject it with "Upload a JPG, PNG, WebP or PDF up to 25 MB".
- REQ-763 [always] The system shall store plan files in Emergent Object Storage as private files shown only to signed-in staff, the meeting and the paired TV.
### Look
- REQ-764 [always] The system shall build every new screen of this phase in the LG kit, light mode, with no green and no prices.

## Quality
```
Q-728  Tag: Ease.Start       Scale: taps from homepage to a running meeting   Meter: e2e   Must: ≤2 guest / ≤4 known flat   Plan: 1 guest / 3 known
Q-729  Tag: Films.Right      Scale: wrong or missing film per level across 20 sampled flats with mixed links   Meter: API + UI check   Must: 0   Plan: 0
Q-730  Tag: Look.NoEmpty     Scale: empty placeholders / "not available" texts for films or plans   Meter: visual audit of 5 flats with nothing uploaded   Must: 0   Plan: 0
Q-731  Tag: Data.MasterSafe  Scale: Master flats / flat types changed by meeting edits   Meter: before/after DB diff   Must: 0   Plan: 0
Q-732  Tag: Data.Lost        Scale: inline edits lost after reload or network blip   Meter: e2e with offline toggle, 10 edits   Must: 0   Plan: 0
Q-733  Tag: Speed.Chapter    Scale: s from chapter tap to Your flat fully shown (films + plans)   Meter: 5 runs   Must: ≤1.5   Plan: ≤0.8
Q-734  Tag: Privacy.TV       Scale: private fields on TV (phone, notes, prices, budget)   Meter: TV payload + screenshot   Must: 0   Plan: 0
Q-735  Tag: Look.Magnificent Scale: Owner-visible quality of Welcome + Your flat at 1440 / 1024 / 390 px and on TV   Meter: builder + tester screenshot review against LG kit   Must: no broken / cramped layout   Plan: cinematic, film obvious at first glance
```
