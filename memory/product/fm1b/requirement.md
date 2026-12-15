# FM1b — Tour files download inside the meeting · Plan upload while creating or editing flats

Version: fm1b (Dec 15 2026). Builds on [../fm1/requirement.md](../fm1/requirement.md) (tested 13/13, iteration_25) and PRES1 plans.

## Owner's words
"Plan PDF link ye download hone do na background me without going out of presentation. Also plan update karne ka jagah bana do na flat banate samay ya baad me edit karke. Start karlo kaam."

## Facts
The Owner's tour links its plan as `VV_Interio_Pearl_Plan.pdf` with target="_blank"; our sandbox blocks pop-ups so that link does nothing inside VV. Today plans upload on the flat-type page and per family in the meeting; per-flat plan upload is API-only.

## Functional requirements
### Tour files
- REQ-904 [event] When a walkthrough is saved or re-checked, the system shall find the downloadable files it links (PDF, JPG, PNG) and keep a copy in Object Storage with their names.
- REQ-905 [state] While a walkthrough with files plays, the system shall show a VV "Download plan" button (one per file) in the VV frame that downloads the file in the background, without leaving the meeting or opening a tab.
- REQ-906 [always] The system shall add allow-downloads to the tour frame so a tour link marked as a download works in place, still with no pop-ups or top navigation.
- REQ-907 [event] When staff press "Use as 2D plan" on a tour file, the system shall set it as the flat type's 2D plan.
### Plan upload everywhere
- REQ-908 [always] The system shall let staff upload a 2D plan and 3D views while creating a flat type (library or project).
- REQ-909 [always] The system shall let staff upload a 2D plan per flat in the add-flats step and on the flat's own page (override).
- REQ-910 [event] When staff replace a plan later, the system shall keep the previous one in a plan history with date and who changed it, and allow restore.
- REQ-911 [always] The system shall let staff remove a plan; the Plans section and PDF cover then follow PRES1 rules (hidden / today's cover).
- REQ-912 [always] The system shall show newly uploaded or replaced plans in new meetings and NEW Selection PDFs only; frozen PDFs stay byte-identical.
- REQ-913 [always] The system shall keep the PRES1 file rules (JPG, PNG, WebP or PDF up to 25 MB), LG kit, no green, no paid AI.

## Quality
```
Q-798  Tag: Stay.In       Scale: tabs opened or page left when downloading a tour file   Meter: e2e 1440 / 390   Must: 0   Plan: 0
Q-799  Tag: Ease.Plan     Scale: taps to add a 2D plan while creating a flat type / to replace it later   Meter: e2e   Must: ≤3 / ≤3   Plan: 2 / 2
Q-800  Tag: History       Scale: replaced plans not restorable   Meter: e2e 3 replacements   Must: 0   Plan: 0
Q-801  Tag: Safety        Scale: frozen PDF changes; FM1 / PRES1 regressions; paid AI calls   Meter: hash diff + tests + AI log   Must: 0   Plan: 0
```

## Journeys
- id: JRN-609
  steps: Meeting P-101 → Your flat → tour plays → press "Download plan".
  expected: VV_Interio_Pearl_Plan.pdf downloads in the background; no tab opens; the meeting stays on Your flat.
- id: JRN-610
  steps: On the walkthrough's library entry press "Use as 2D plan" on its PDF.
  expected: The PDF becomes OWNER-3BHK's 2D plan; Plans section and new PDF cover use it.
- id: JRN-611
  steps: Create a new flat type in the library and upload a 2D plan + 2 3D views in the same form.
  expected: Saved together in ≤3 taps for the plan; Plans section shows them for its flats.
- id: JRN-612
  steps: Add flats with a per-flat plan for one; later open that flat's page and replace the plan; then restore the old one from history.
  expected: Override works; history lists both with date + who; restore brings the old one back.
- id: JRN-613
  steps: Remove a flat type's plan; open a meeting and make a new Selection PDF; download an older frozen PDF.
  expected: Plans section hidden; new PDF uses today's cover; frozen PDF byte-identical.
