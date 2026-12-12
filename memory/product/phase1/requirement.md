# Phase 1 — Studio foundation + Interior Library

Version: phase-1
Overall product: see `/app/memory/product/overview.md` (personas, integrations, UI rules, edge cases are defined there — not repeated here).

## Goal
Staff sign in to a beautiful private VV Interio studio and browse the complete migrated interior catalogue (all 46 legacy families, 1,536 items, 3,605 images, plus the ceiling catalogue), the 96 free room references, 42 swatches, 60 mood boards and 18 room guides — every image real, sharp and correctly labelled — while the owner manages staff, the studio profile and sees the 800-pocket ledger.

## PDF pockets covered (ledger targets)
P01.01–P01.05, P01.08, P01.09, P01.11, P01.13, P01.14, P01.21–P01.23 · P02.01–P02.05, P02.06, P02.07, P02.10, P02.11, P02.25 (session end) · P03.01–P03.25 · P06.01–P06.10, P06.14 · P08.01, P08.02, P08.06 (model registry listing only).
Only pockets actually tested get "Verified" with evidence; the rest stay Pending/Blocked with reason.

## Source files (read-only)
`/opt/vv_source/` — whole-flat HTML (3,605 WebP data URIs), ceiling HTML (331 images), build data JSON, master PDF (room references pp. 251–266, swatches pp. 267–273, 3D list pp. 274–275), `pocket_ledger_800.csv`.
Join rule (from build data): `IMGn` = 1-based occurrence of an embedded WebP data URI in the whole-flat HTML in source order; keep the fragment after `#` as the original hint; never use IMGn as a URL; verify `source.sha256` (09d8ca05…7ab1) and byte count (161,157,297) before joining.

## Functional requirements

### Brand & shell
- REQ-1 [always] The system shall render every screen with the tokens forest #163C33, warm paper #FBFAF6 and brass #8B5628.
- REQ-2 [always] The system shall show design and room names in a refined serif typeface.
- REQ-3 [always] The system shall show controls, labels and data in a legible sans-serif typeface.
- REQ-4 [always] The system shall style segmented controls, toggles, search fields and the single primary action in a frosted translucent "Liquid Glass" treatment based on the owner's reference video. (interpreted)
- REQ-5 [always] The system shall keep every touch target at 44 px or larger.
- REQ-6 [state] While the device reports reduced motion, the system shall disable decorative animation.

### Sign-in, people, session
- REQ-7 [event] When a staff member submits a correct email and password, the system shall open Studio home showing "Welcome, <first name>" and their role.
- REQ-8 [unwanted] If the email or password is wrong, then the system shall show "Email or password is incorrect".
- REQ-9 [unwanted] If an unauthenticated request reaches any private API route, then the system shall return 401 with a correlation reference.
- REQ-10 [event] When the owner adds an employee with name, email, role and branch, the system shall list that employee with the chosen role and branch.
- REQ-11 [unwanted] If the email already belongs to a staff member, then the system shall show "This email is already in the studio".
- REQ-12 [unwanted] If a non-owner opens People, then the system shall show "Only the owner can manage people".
- REQ-13 [event] When the owner revokes an employee, the system shall reject that employee's next request with 401.
- REQ-14 [event] When a staff member taps "End session", the system shall return to the sign-in screen.
- REQ-15 [always] The system shall support the roles Owner, Consultant, Designer, Publisher, Estimator, Finance maker, Finance checker and Front desk.

### Studio profile
- REQ-16 [event] When the owner saves studio name, branches, business hours and issuer details, the system shall show the saved values after a page refresh.
- REQ-17 [unwanted] If the studio name is empty, then the system shall show "Studio name is required".
- REQ-18 [always] The system shall display business dates and times in Asia/Kolkata.

### Legacy catalogue migration (whole-flat HTML)
- REQ-19 [event] When the owner starts a dry run, the system shall show per-family source counts totalling 46 families, 1,536 items and 3,605 images before writing anything.
- REQ-20 [unwanted] If the source file's sha256 or byte count differs from the build data, then the system shall refuse the import with "Source file does not match the manifest".
- REQ-21 [event] When the owner commits the import, the system shall store every original image in private object storage.
- REQ-22 [event] When an image is imported, the system shall create thumbnail, card and large derivatives with known dimensions.
- REQ-23 [always] The system shall keep each item's original string ID (for example "sofas:1") unique within its family.
- REQ-24 [always] The system shall keep each item's title, source room, form, finish, raw source text and dimension text.
- REQ-25 [always] The system shall mark every imported item "Unreviewed", theme "Unassigned" and audience "Private".
- REQ-26 [event] When the same source is imported again, the system shall create 0 new items and 0 new images.
- REQ-27 [unwanted] If an import is interrupted, then the system shall resume from the last completed image without deleting completed rows.
- REQ-28 [event] When the import finishes, the system shall show a reconciliation report comparing source and imported totals per family.
- REQ-29 [unwanted] If an image reference is broken or orphaned, then the system shall list it by item ID and IMGn in the reconciliation report.
- REQ-30 [event] When the checklist is imported, the system shall store 14 groups and 50 questions with their answer options and linked families.
- REQ-31 [always] The system shall keep legacy family labels as searchable aliases.
- REQ-32 [event] When the import completes, the system shall store the 72 proposed families with state "Proposed".

### Ceiling catalogue migration
- REQ-33 [event] When the owner imports the Ceiling Studio file, the system shall create a "False ceiling" family whose designs keep their titles, collections and images.
- REQ-34 [event] When the ceiling file is imported again, the system shall create 0 new designs.

### Interior Library
- REQ-35 [always] The system shall show a family navigator listing every family with its item count.
- REQ-36 [event] When staff open a family, the system shall show a photo-first grid of its items.
- REQ-37 [event] When staff choose a theme filter (All, Minimal, Modern, Royal, Unassigned), the system shall show only items matching that theme state.
- REQ-38 [event] When staff choose a room filter, the system shall show only items whose source room matches.
- REQ-39 [event] When staff type a search term, the system shall match title, finish, form, source room and aliases.
- REQ-40 [unwanted] If filters return nothing, then the system shall show "No designs match these filters" with a "Clear filters" action.
- REQ-41 [event] When staff open an item, the system shall show its hero image, every additional view, title, form, finish, source room, dimension text, status and a source chip.
- REQ-42 [always] The system shall load grid images lazily in pages.
- REQ-43 [unwanted] If a private image is requested without a valid session, then the system shall return 401.

### Free starter library
- REQ-44 [always] The system shall show 96 room references R001–R096 with code, family, suggested theme and caption from PDF pages 251–266.
- REQ-45 [always] The system shall label every room reference "Illustrative reference" with the source chip "PxHere / Wikimedia Commons • CC0".
- REQ-46 [always] The system shall show 42 swatches T001–T042 with code, category and name from PDF pages 267–273.
- REQ-47 [always] The system shall caption every swatch "Base colour map — match a physical sample before specifying".
- REQ-48 [always] The system shall show R024, R007 and R033 as three separate rooms labelled "Inspiration".
- REQ-49 [always] The system shall show R012 as a ceiling detail.
- REQ-50 [event] When staff save a note on a room reference, the system shall show it in "My ideas" after refresh.
- REQ-51 [unwanted] If the note is empty, then the system shall disable "Save idea".
- REQ-52 [always] The system shall list the 16 3D models MESH01–MESH16 with name and path, each marked "File not supplied" with its Poly Haven link. (interpreted)
- REQ-53 [event] When the free library is imported again, the system shall create 0 new asset IDs.

### Mood boards & room guides
- REQ-54 [always] The system shall show 60 mood boards, each with code, name, collection, material direction and five colour chips labelled Base, Secondary, Joinery, Textile and Accent.
- REQ-55 [event] When staff filter boards by collection, the system shall show only boards of that collection.
- REQ-56 [always] The system shall show 18 room guides, each with its area, guiding question, instructions and linked proposed families.

### Pocket ledger
- REQ-57 [always] The system shall list all 800 pocket IDs grouped under their 32 phases with title, pass condition, PDF page and status.
- REQ-58 [always] The system shall show counts per status: Pending, Active, Blocked, Verified, Reopened.
- REQ-59 [unwanted] If anyone sets a pocket to Verified without an evidence note, then the system shall show "Evidence is required to verify a pocket".
- REQ-60 [unwanted] If a non-owner edits a pocket, then the system shall return 403.
- REQ-61 [unwanted] If a pocket is set Blocked without a reason, then the system shall show "Add the reason and missing input".

### Platform
- REQ-62 [always] The system shall publish its API contract at /api/openapi.json.
- REQ-63 [unwanted] If any API request fails, then the system shall return a JSON error containing a correlation reference and no private fields.
- REQ-64 [always] The system shall keep outbound email and SMS disabled, writing any message to an in-app test outbox.

## Quality requirements
```
Q-1  Tag: Library.Speed
     Scale: seconds from opening a family to first 12 card images visible
     Meter: browser test, 3 runs, desktop + 390 px
     Must: 4
     Plan: 2.5
Q-2  Tag: Library.ImageFidelity
     Scale: count of stretched / distorted / pixelated card or hero images
     Meter: visual check at 390, 768, 1024, 1440 px across 5 families
     Must: 0
     Plan: 0
Q-3  Tag: Import.Completeness
     Scale: % of 3,605 legacy images stored, or listed with a reason
     Meter: reconciliation report vs build data
     Must: 100
     Plan: 100
Q-4  Tag: Import.Idempotency
     Scale: new items + new images created by a second identical import
     Meter: run import twice, compare counts
     Must: 0
     Plan: 0
Q-5  Tag: Media.Privacy
     Scale: % of private image URLs refused without a session
     Meter: curl 10 random image URLs without cookie
     Must: 100
     Plan: 100
Q-6  Tag: Media.Weight
     Scale: average KB per grid card image
     Meter: measure 50 card derivatives
     Must: 80
     Plan: 40 (estimate)
Q-7  Tag: Search.Latency
     Scale: p95 ms for a library search API call
     Meter: 20 calls via curl
     Must: 700
     Plan: 400
Q-8  Tag: Library.Findability
     Scale: seconds for a first-time staff user to open "Modern Bouclé Accent Armchair"
     Meter: human
     Must: 60
     Plan: 20 (estimate)
Q-9  Tag: Access.Exposure
     Scale: private API routes answering without a session
     Meter: tester sweep of openapi routes
     Must: 0
     Plan: 0
```
