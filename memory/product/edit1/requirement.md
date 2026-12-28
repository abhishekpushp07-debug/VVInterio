# EDIT1 · Edit + Delete on everything staff upload or link (Owner, 28 Dec 2026)

Version: edit1-v1. Context: [overview.md](../overview.md) F-108. IND4 boards today: name, reorder, replace, move, hide, archive/restore with Undo (inside a details sheet).

Owner: "Edit aur delete options sab jagah honi chahiye jahan mujhe koi asset ya link upload karna padta hai — especially InDesign (custom upload) — par baaki jagah bhi check karo."

## Goal
Wherever staff upload a picture, file or PDF or paste a link, every item shows a visible Edit and Delete, so mistakes are fixed in two taps.

## Functional requirements
- REQ-3020 [always] The system shall audit every staff upload / link place (custom InDesign boards, patterns, model / tower / project media, walkthrough links — 360°, HD gallery, walk, 2D plan, 3D model, film —, room/space photos, floor plans, flat-type and society pictures, documents & VV files, measurement attachments, agreement signed copies, receipts, quotation attachments, Home Jewels uploads, Vibe board sources, PDF jobs, brand logo and site imagery, dream uploads) and list each with today's edit/delete state in `edit1/audit.md`.
- REQ-3021 [always] The system shall show a visible Edit and Delete on every uploaded item and link card (not only inside a hidden menu) for roles allowed to change it.
- REQ-3022 [event] When Edit is tapped, the system shall let staff change that item's name / caption / link URL / space / tags and replace the file, as fits the item.
- REQ-3023 [event] When Delete is tapped, the system shall ask "Delete <name>?" and on yes remove it from every staff and customer screen at once, with Undo for 10 s and Restore from History for 30 days.
- REQ-3024 [always] The system shall keep pictures inside confirmed versions and made PDFs unchanged when the source item is edited or deleted.
- REQ-3025 [unwanted] If an item is in use (default in a package, in a vibe board, hearted by a family), then the system shall say where it is used before deleting and still allow it.
- REQ-3026 [state] While the role is not allowed to change an item, the system shall hide Edit and Delete for it.
- REQ-3027 [always] The system shall apply the same Edit / Delete to the phone app wherever the phone app shows those items. (interpreted)

## Quality requirements
Q-3020  Tag: Edit1.Coverage
        Scale: % of audited upload/link places with visible Edit + Delete
        Meter: audit.md + browser walk of every place
        Must: 100 %
        Plan: 100 %
Q-3021  Tag: Edit1.Speed
        Scale: taps from seeing an item to it being deleted (incl. confirm)
        Meter: browser
        Must: 2
        Plan: 2
Q-3022  Tag: Trust.NoLoss
        Scale: confirmed versions / PDFs changed by edits or deletes
        Meter: snapshot
        Must: 0
        Plan: 0
