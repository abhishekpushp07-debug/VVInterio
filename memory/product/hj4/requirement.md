# HJ4: Home Jewels upload (pictures + PDFs) for the Owner (Phase 40)

Phase version: phase-40 (hj4). Plan: plan_vibe.md → 40. Product: overview.md F-93. Builds on HJ1/HJ2/HJ3 (`hj_items`, `hj_categories`, the meeting chapter) and the shared PDF processor (pdf1/pdf2/pdf3_free, as used by DRM1 "Upload your dream").
Source: Owner request: "Home Jewels has one place where the Owner can also upload pictures with a category and tags. If a PDF is added, it gets processed by the PDF processor used everywhere." The Owner gave full CTO authority.

## Goal
In Studio → Home Jewels, the Owner (and Designers) upload their own jewels in a few taps:
- **Pictures:** each with a category and tags.
- **PDFs** (catalogues, vendor sheets): the same PDF reader used everywhere finds the product pictures and suggests a category and tags; the Owner ticks the ones to add.

Approved uploads appear in the meeting's Home Jewels chapter straight away.

## Owner intent (CTO decisions)
- **Where:** an "Upload" tab in Studio → Home Jewels (`studio/home-jewels`). Owner and Designer can use it; others don't see it.
- **Pictures:**
  - Upload one or many at a time: JPEG, PNG, WebP or HEIC, up to 25 MB each.
  - For each picture:
    - **Category** (required): the HJ categories with their display names. It is pre-guessed for free from the file name (`taxonomy.of` mapped to HJ keys); the Owner can change it, and one category can be set for all pictures at once.
    - **Tags:** the HJ vocabulary chips. Room (up to 3), style, material (up to 3), placement and size. The palette is computed automatically (free).
    - **Optional:** title (auto from the file name), source/brand.
    - **Credit:** "VV Interio" by default, licence "Own".
- **Status:**
  - The Owner's uploads are **approved** straight away and show in the meeting chapter.
  - A Designer's uploads are **ready** and wait for the Owner's approval in the existing review. (interpreted)
- **Quality and duplicates:**
  - A short side below 600 px is refused with a reason.
  - 600–799 px is accepted with a "small picture" note.
  - An exact duplicate (sha256) is skipped with "Already in Home Jewels · Open". A near-duplicate (phash) shows a warning, with "Keep anyway".
- **PDFs:**
  - Upload one or more PDFs.
  - The shared PDF processor runs as a background job with progress. It extracts the product pictures with the free path first (crop + OCR, including scanned PDFs through rapidocr) and guesses the category with the keyword guess mapped to HJ keys.
  - The review grid shows each found picture with its suggested category and tags, and a tick (default ON when the guess is confident).
  - The Owner edits what's needed and taps "Add N to Home Jewels".
  - An optional "Read with AI" button follows the existing pdf2 switch and the $0.50-per-PDF cap. It runs only when tapped; tests never use it.
- **Storage:** Supabase-first through `supa1.asset_put("hj")`, with derived copies like the other jewels.
- **After adding:**
  - The items are normal `hj_items` with `source:"upload"` and the uploader + time. They are never marked test or fixture.
  - They join the meeting chapter (approved only) and later HJ bundles automatically.
  - On live, the Owner uploads directly on live, so no import is needed.
- **Undo and edit:**
  - Each upload batch has "Undo this upload": the items are hidden as rejected with the reason "undone", and the files are kept.
  - Uploaded jewels can have their category and tags edited later in the same tab ("My uploads" list, with search).
- **No prices** are ever shown.
- The phone app comes later (interpreted); this phase is web.
- The whole tab sits behind the Owner switch "Home Jewels upload". It stays OFF until this phase passes testing, then turns ON. This keeps every commit deployable.

## Golden rules
- No change to the existing 372 approved jewels, their reviews, hearts or bundles.
- Snapshot before (id, name, status per record), diff after.
- Tests use throwaway DBs or exact-ID fixtures and a fake store. 0 paid AI calls.
- Small reversible pockets. MEET3, VBL1, INSP6, VVC3, LIVE1 and APP5 stay intact.

## Functional requirements
- REQ-2620 [event] When the Owner uploads pictures in Studio → Home Jewels → Upload, the system shall show each with a pre-guessed category, tag chips and an auto palette.
- REQ-2621 [unwanted] If a picture has no category, then the system shall not save it and shall show "Choose a category".
- REQ-2622 [event] When the Owner saves uploaded pictures, the system shall add them as approved Home Jewels that appear in the meeting chapter.
- REQ-2623 [event] When a Designer saves uploaded pictures, the system shall add them as ready for Owner approval. (interpreted)
- REQ-2624 [unwanted] If a picture's short side is below 600 px or the file is not a supported image, then the system shall refuse it with the reason.
- REQ-2625 [unwanted] If a picture is an exact duplicate of an existing jewel, then the system shall skip it and show "Already in Home Jewels".
- REQ-2626 [event] When the Owner uploads a PDF, the system shall process it with the shared PDF processor and show its found pictures with suggested categories and tags.
- REQ-2627 [event] When the Owner taps "Add N to Home Jewels" in a PDF review, the system shall add the ticked pictures with their chosen category and tags.
- REQ-2628 [unwanted] If the PDF cannot be read, then the system shall show "Couldn't read this PDF · Ref …" with Retry.
- REQ-2629 [event] When the Owner taps "Undo this upload", the system shall hide that batch's jewels from the meeting without deleting files.
- REQ-2630 [event] When the Owner edits an uploaded jewel's category or tags, the system shall update it and the meeting chapter.
- REQ-2631 [state] While the "Home Jewels upload" switch is OFF, the Upload tab shall be hidden and its API shall refuse writes.

## Quality
```
Q-2620  Tag: HJ4.Taps
        Scale: taps to upload 1 picture with category + 2 tags and save
        Meter: browser walk-through
        Must: ≤7
        Plan: ≤5
Q-2621  Tag: HJ4.PdfTime
        Scale: seconds from PDF upload to review grid for a 10-page catalogue (free path)
        Meter: API timing on a fixture PDF
        Must: ≤120 s
        Plan: ≤45 s (estimate)
Q-2622  Tag: HJ4.Kept
        Scale: changed or gone existing jewels / reviews / hearts
        Meter: snapshot diff
        Must: 0
        Plan: 0
Q-2623  Tag: HJ4.Paid
        Scale: paid AI calls in tests
        Meter: paid_ai ledger
        Must: 0
        Plan: 0
Q-2624  Tag: HJ4.Fit
        Scale: overflow on the Upload tab at 390/1024/1280
        Meter: browser
        Must: 0
        Plan: 0
```
