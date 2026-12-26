# IND3 · Upload InDesigns for each flat (max 20), copy them like other assets (Owner, 24 Dec 2026)

Version: ind3-v1. Context: [overview.md](../overview.md) F-103. Reuses PAT1 (`backend/pat1.py`, `db.vv_items` kind="pattern", per model space or shared tower/project, only_units/hidden_units, order/default/hide/replace/archive, `pages/vv/patterns.jsx` on `VvModel.jsx` + `VvTower.jsx`) and COPY1 (`backend/copy1.py`, link/copy modes, preview/apply/undo 30 days, history). InDesign chapter today: `selection.py:90-140`, `ind2.py`, `looks.py style_columns`, `designs.py design_pictures`.

Owner: "Presentation me InDesign me mujhe har flat ke liye alag InDesign upload karne ka option bhi do. Maximum 20 InDesign. Jaise Pattern sab upload hone ka option hai na waise. And same copy hone par dusre flat par bhi copy ho jaye baaki asset ki tarah."

"Flat" here = the VV model page (`/vv/models/:mid`, "from flat {ref_code}"), the same place Patterns are uploaded.

## Goal
Staff upload up to 20 flat-specific InDesigns on a VV flat (model), the family sees them first in the meeting's InDesign chapter, and Copy to another flat carries them along like patterns and products.

## Functional requirements
Upload and manage
- REQ-2870 [always] The system shall add an "InDesigns for this flat" section on the VV model page (and shared on the tower and project pages, like Patterns).
- REQ-2871 [event] When an Owner or Designer adds an InDesign, the system shall take a name, an optional category (Minimal / Modern / Luxe), an optional short story, one hero picture and optional room pictures, each room picture tagged to one of the flat's spaces.
- REQ-2872 [unwanted] If adding an InDesign would make more than 20 for that flat (own + shared), then the system shall refuse it with "20 InDesigns is the limit for a flat — hide or archive one first".
- REQ-2873 [always] The system shall accept JPG, PNG and WebP up to 25 MB each, several at once, stored in object storage (no Base64 in the database), with exact duplicates skipped.
- REQ-2874 [always] The system shall let staff rename, re-order, replace a picture, hide for chosen flats (only_units / hidden_units), archive and restore an InDesign, each with Undo, as Patterns do.
- REQ-2875 [state] While the signed-in role is Front desk or Estimator, the system shall show the section read-only.

In the meeting
- REQ-2876 [state] While the family's flat has uploaded InDesigns, the system shall show them first in the InDesign chapter as "Made for your flat", before the standard Minimal / Modern / Luxe styles.
- REQ-2877 [always] The system shall show each uploaded InDesign like a standard style: hero, story, and a tour of the family's rooms using its room pictures.
- REQ-2878 [always] The system shall let the family heart an uploaded InDesign and its room pictures, with NOTE2 item notes, and carry those hearts into Heart, Summary, Confirm (frozen version), the version PDF and the TV exactly like standard InDesign hearts.
- REQ-2879 [state] While the flat has no uploaded InDesigns, the system shall show the InDesign chapter exactly as today.

Copy to another flat
- REQ-2880 [always] The system shall include InDesigns in Copy to another flat (preview, apply, link or copy mode reusing the same files, conflict by name: skip / replace / alongside, Undo for 30 days, history).
- REQ-2881 [unwanted] If copying would push a target flat over 20 InDesigns, then the system shall skip the extras for that target and list them in the copy result.
- REQ-2882 [always] The system shall never change family selections, versions, books or shares when copying.

## Quality requirements
Q-2870  Tag: IND3.Speed
        Scale: s from opening the InDesign chapter to the first "Made for your flat" hero shown (flat with 20 InDesigns)
        Meter: browser timing at 1280, 3 trials
        Must: 2.5 (estimate)
        Plan: 1.2
Q-2871  Tag: IND3.Images
        Scale: broken, stretched or blank cards in the chapter and on the model page
        Meter: browser crawl
        Must: 0
        Plan: 0
Q-2872  Tag: IND3.Copy
        Scale: % of InDesigns (and their pictures) present on the target after a copy, within the 20 limit
        Meter: API + browser on fixture flats
        Must: 100 %
        Plan: 100 %
Q-2873  Tag: Trust.NoLoss
        Scale: existing InDesign styles, packages, patterns, hearts, versions changed
        Meter: before/after snapshot
        Must: 0
        Plan: 0
