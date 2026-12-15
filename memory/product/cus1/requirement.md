# CUS1 — Families: simple flat linking + beautiful profile + measurement + documents

Version: cus1 (Dec 2026). Overview: [../overview.md](../overview.md) F-81–F-85. Builds on SIM1 / SIM2 (done, deployed). CUS2 (deal, payments, agreement) follows right after. Journeys: [journeys.md](journeys.md).

Owner's words: "I add a society, tower, flat — while making a 3 BHK I tap Bedroom, Master bedroom, Pooja and enter sizes. Flat list shows 3 BHK type 1, type 2 and I keep adding flats. Some flats have no project or tower. A flat is assigned to a customer: project (or not applicable) → tower only after project (or not applicable) → flat. That customer profile has everything: assets, sizes, payment, agreement. A beautiful customer section, presenting very easy from many places." Name stays "Families".

## Goal
Staff add a family, pick its flat in three plain choices (or add a home with no society), and open one beautiful profile that holds everything about that family and presents in one tap.

## Functional requirements
### Saved flat plans (F-81)
- REQ-992 [always] The system shall keep a list of saved flat plans (name like "3 BHK Type 1", BHK, rooms with sizes), reusing the MAS1 flat-type library as its store. (interpreted)
- REQ-993 [always] The system shall let staff add, edit, duplicate and delete (archive + Undo) a flat plan from a plain "Flat plans" screen with the same room tabs and ft / in sizes as the SIM1 flat form.
- REQ-994 [event] When staff add a flat in a tower, the system shall offer "Use a flat plan" (list of saved plans) beside "Same as flat …"; picking one fills the rooms and sizes, still editable.
- REQ-995 [event] When staff save a new flat with "Save as a flat plan" ticked, the system shall add its rooms and sizes as a new named plan.
- REQ-996 [unwanted] If a flat plan is edited after flats used it, then the system shall leave those flats unchanged and say "Flats already made from this plan keep their sizes".
- REQ-997 [always] The system shall show in a tower's flat list each flat's plan name when it came from a plan (e.g. "303 · 3 BHK Type 1").
### Beautiful personal homes (F-82)
- REQ-998 [always] The system shall have one built-in society "Beautiful personal homes" for homes with no society or tower; flats there need no tower (a hidden default) and the code can be a house name or number. (interpreted)
- REQ-999 [always] The system shall never allow "Beautiful personal homes" to be deleted or renamed.
### Linking a family to its flat (F-83)
- REQ-1000 [always] The system shall show on New family and on the profile a "Their home" picker: Society (list + "Not applicable") → Tower → Flat.
- REQ-1001 [state] While no society is chosen, the system shall hide the Tower and Flat choices.
- REQ-1002 [always] The system shall show the Tower choice only after a society is chosen, with "Not applicable" when the society has no towers.
- REQ-1003 [always] The system shall let staff pick the flat from a list of that tower's flats (code + plan name), with search, never by free typing only. (interpreted)
- REQ-1004 [event] When staff choose "Not applicable" for society, the system shall offer "+ Add their home" that creates a flat in "Beautiful personal homes" with room tabs + sizes (or a flat plan) inline.
- REQ-1005 [event] When the chosen tower has no matching flat, the system shall offer "+ Add flat here" inline (SIM1 form) and link it.
- REQ-1006 [always] The system shall never auto-select a society or tower for the user.
- REQ-1007 [always] The system shall let a family have more than one home ("Add another home") and mark one as main.
- REQ-1008 [unwanted] If a family is saved with no home, then the system shall save it and show "No home yet — add it any time".
### Beautiful profile (F-84)
- REQ-1009 [always] The system shall show the family profile as one page with a header (name, phone, home, status, big "Present" button) and plain sections: Overview · Home & rooms · Designs & choices · Measurement · Documents · Payments · Agreement · Timeline.
- REQ-1010 [always] The system shall show in "Home & rooms" the home's rooms and sizes, plans, videos and walkthrough (SIM1 inheritance) and the family's own edits from meetings.
- REQ-1011 [always] The system shall show in "Designs & choices" the chosen design, loved designs, hearted pictures and every Summary / Selection PDF with download.
- REQ-1012 [always] The system shall show "Payments" and "Agreement" sections as "Coming in the next step" placeholders in CUS1, visible only to Owner / Sales Manager / Consultant. (interpreted)
- REQ-1013 [always] The system shall let staff add a timeline note from the profile.
- REQ-1014 [event] When staff tap "Present" on the profile, the system shall open the SIM2 meeting for that family on its main home.
- REQ-1015 [unwanted] If the family has no home, then the system shall open a guest meeting and say "Add their home to see what fits".
- REQ-1016 [always] The system shall keep "Present" reachable from Home "Start meeting", the flat screen, the tower flat list, the families list (per row) and the profile.
- REQ-1017 [always] The system shall show the families list as cards with search, status filter, home summary and a "Present" action.
### Measurement (F-85)
- REQ-1018 [event] When staff add a site measurement, the system shall record date, measured by, and per room length × width (× height optional) in ft / in, notes and photos.
- REQ-1019 [event] When staff press "Use these sizes", the system shall update the family's own copy of the room sizes; the master flat stays unchanged.
- REQ-1020 [always] The system shall keep every measurement visit in history with who / when, and show the differences from the plan sizes per room.
- REQ-1021 [optional] Where the Owner or Designer presses "Also update the flat", the system shall update the master flat after the SIM1 shared-edit question.
### Documents (F-85)
- REQ-1022 [event] When staff upload a file to a family, the system shall store it in Emergent Object Storage (never base64 in the database) with a category: Plans · Photos · ID / KYC · Agreement · Invoices & receipts · Other.
- REQ-1023 [always] The system shall let staff view, download, rename, re-categorise and delete (archive + Undo) a document.
- REQ-1024 [unwanted] If a file is over 25 MB or not PDF / image / Office / video, then the system shall refuse it with "Too large (max 25 MB)" or "This file type isn't supported".
- REQ-1025 [always] The system shall serve documents only to signed-in staff with access to that family; never on public pages, share links, the TV or the Experience Centre.
### All
- REQ-1026 [always] The system shall build in the LG kit (light, no green chrome), plain English, ≥44 px touch targets, phone / tablet / desktop, no paid AI, keep SIM1 / SIM2 / PRES1–4 / FM1 / FM1b, existing families, links, chosen designs and frozen PDFs unchanged, and keep FM2b off.
- REQ-1027 [always] The system shall show every existing family in the new list and profile with its data unchanged; old free-typed flat links keep working.

## Quality
```
Q-978  Tag: Ease.Family     Scale: taps to add a family and link flat 303 in Tower T1     Meter: e2e   Must: ≤10   Plan: ≤7
Q-979  Tag: Ease.Plan       Scale: taps to add a flat from a saved flat plan             Meter: e2e   Must: ≤6    Plan: ≤4
Q-980  Tag: Present.Reach   Scale: places where "Present" is missing (REQ-1016 list)      Meter: e2e   Must: 0     Plan: 0
Q-981  Tag: Docs.Private    Scale: documents reachable signed-out / by a role without access / via public or share URLs   Meter: API probes   Must: 0   Plan: 0
Q-982  Tag: Data.Safe       Scale: existing families / flats / chosen designs / frozen PDFs changed   Meter: before/after diff   Must: 0   Plan: 0
Q-983  Tag: Measure.Truth   Scale: master flats changed by "Use these sizes"              Meter: diff   Must: 0   Plan: 0
Q-984  Tag: Speed.Profile   Scale: ms to show the profile (family with 1 home, 10 docs, 3 PDFs), p90 of 10   Meter: e2e   Must: ≤1500   Plan: ≤800
Q-985  Tag: Look            Scale: broken / stretched images, overflow at 390 / 1024 / 1440 px on list + profile   Meter: screenshots   Must: 0   Plan: 0
```
