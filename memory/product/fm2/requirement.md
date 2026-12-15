# FM2 — Flat-specific options curation (choose, approve, pin the best pictures per flat type)

Version: fm2 (Dec 15 2026). Plan: [../plan_next10.md](../plan_next10.md) · Builds on FIT1 (`/studio/fit` fitted options, picture cards, rooms like yours ±4″) and ENG0 render kit.

## Owner's words
"Aisi jagah ban gayi kya jahan main ek particular flat se related InDesign daal sakun, unke options ke andar?… how are we going to show the customer ki ye cheezein aapke particular flat ke liye, aapke particular room ke liye available hain?" Real pictures fill only ~14% of fitted options today; dropped ChatGPT pictures wait for a paid judge (off).

## Functional requirements
### Choose and approve
- REQ-914 [event] When a Designer / Owner presses "Choose from library" on a fitted option, the system shall search picture cards (room, furniture type, level, size band, colours) and set the chosen picture on that option.
- REQ-915 [always] The system shall warn, without blocking, when a chosen picture's card disagrees with the option (other room, larger size band, other furniture type).
- REQ-916 [always] The system shall let Owner / Designer Approve or Reject a dropped VV picture by hand, with no paid judge.
- REQ-917 [event] When a picture is approved or chosen, the system shall show it in meetings for that option at once, labelled "VV visualisation" for VV originals.
- REQ-918 [always] The system shall reuse a chosen or approved picture for the same option in every room within ±4 inches, showing "Also used in N rooms like this".
### Guide the Owner's ChatGPT work
- REQ-919 [always] The system shall show a "Most needed pictures" list: empty options ranked by how many real flats (and meetings) they serve.
- REQ-920 [event] When staff press "Download render kit", the system shall give a ZIP per flat type with each empty option's prompt, sketch, grey-box view and a short kit code.
- REQ-921 [event] When staff drop many pictures at once whose file names carry kit codes, the system shall place each on its option automatically and list the ones it could not place.
### Shape what the family sees
- REQ-922 [always] The system shall let Owner / Designer pin, hide and reorder options per flat type.
- REQ-923 [always] The system shall let Owner / Designer change the "Made for your flat" designs and set each one's cover picture per flat type.
- REQ-924 [always] The system shall let Owner / Designer edit an option's fit caption and add private staff notes.
- REQ-925 [always] The system shall keep a history per option with undo.
- REQ-926 [always] The system shall let Owner / Designer fix a wrong tag on a picture card, and use fixed tags in future matching.
### Coverage
- REQ-927 [always] The system shall show per flat type and per project the % of options with a real picture.
- REQ-928 [always] The system shall ship approved VV originals and choices to production in the add-only pack.
- REQ-929 [always] The system shall build in the LG kit (light, no green), make no paid AI call, and keep FIT1 meeting toggles, chosen designs, active looks and frozen PDFs unchanged.

## Quality
```
Q-802  Tag: Ease.Choose    Scale: taps to choose a library picture for an option   Meter: e2e   Must: ≤4   Plan: 3
Q-803  Tag: Ease.Bulk      Scale: % of 20 kit-coded dropped files placed on the right option   Meter: e2e   Must: 100   Plan: 100
Q-804  Tag: Live           Scale: s from approve / choose to visible in an open meeting after refresh   Meter: e2e   Must: ≤5   Plan: ≤2
Q-805  Tag: Reuse          Scale: rooms within ±4″ not showing a chosen picture; rooms outside showing it   Meter: script   Must: 0 / 0   Plan: 0 / 0
Q-806  Tag: Coverage       Scale: % options with a real picture for OWNER-3BHK after the Owner's 22 VV pictures are approved + library choices   Meter: dashboard   Must: reported   Plan: ≥40
Q-807  Tag: Safety         Scale: paid AI calls; frozen PDF / chosen design / active look changes; FIT1 regressions   Meter: AI log + diff + tests   Must: 0   Plan: 0
```

## Journeys
- id: JRN-614
  steps: Designer opens /studio/fit → OWNER-3BHK → Bedroom1 → Beds → an empty option → "Choose from library" → filter Bedroom + Modern → pick.
  expected: Picture set in ≤4 taps; a warning shows if its card disagrees; the meeting shows it after refresh.
- id: JRN-615
  steps: Approve 3 dropped VV pictures and reject 1.
  expected: Approved ones show in the meeting labelled "VV visualisation"; rejected one does not; no AI call.
- id: JRN-616
  steps: Open a room within ±4″ of Bedroom1 in another flat type; and one 6″ off.
  expected: The first shows the chosen picture with "Also used in N rooms like this"; the second does not.
- id: JRN-617
  steps: Open "Most needed pictures"; download the render kit ZIP for OWNER-3BHK; drop 20 files named with kit codes.
  expected: List ranked by flats served; ZIP has prompt + sketch + grey-box + code per empty option; all 20 land on the right options.
- id: JRN-618
  steps: Pin one bed option, hide another, drag a third to first; change a "Made for your flat" design and its cover; edit a caption and add a staff note; undo the caption edit.
  expected: Meeting order and picks follow; staff note never shows in the meeting or TV; undo restores the caption.
- id: JRN-619
  steps: Fix a picture card tagged "coffered ceiling" to "slat wall".
  expected: It stops filling ceiling options.
- id: JRN-620
  steps: Open coverage for OWNER-3BHK and its project; check AI log, frozen PDFs, chosen designs, active looks; re-run FIT1 meeting checks.
  expected: Coverage % shown; 0 paid AI; no other changes; FIT1 checks pass.
