# Phase 1 — Journeys (acceptance criteria)

Test accounts: see `/app/memory/test_credentials.md` (written by the builder). Fixture studio is fictional ("VV Interio Test Studio").

## Sign-in, people, session
- JRN-1 · steps: open the app, sign in as the owner · expected: Studio home shows "Welcome, <first name>" and the role "Owner"; brand colours forest/paper/brass visible; serif headings.
- JRN-2 · steps: sign in with the owner email and a wrong password · expected: "Email or password is incorrect"; still on sign-in.
- JRN-3 · steps: without signing in, call a private API (e.g. library items) and open a private image URL · expected: both return 401; the error JSON includes a correlation reference.
- JRN-4 · steps: as owner open People, add "Asha Rao", a new email, role Designer, branch Main showroom · expected: Asha appears in the list with role Designer and branch Main showroom.
- JRN-5 · steps: add another employee with Asha's email · expected: "This email is already in the studio"; no second row.
- JRN-6 · steps: sign in as a Consultant and open People · expected: "Only the owner can manage people".
- JRN-7 · steps: as owner revoke Asha; then use Asha's existing session to load the library · expected: 401; Asha cannot sign in again.
- JRN-8 · steps: tap "End session" · expected: back on sign-in; back button does not reopen studio data.

## Studio profile
- JRN-9 · steps: as owner edit studio name, add a branch "Gurugram showroom", set business hours 10:00–19:00, issuer GSTIN text, save, refresh · expected: all values persist; times shown in IST.
- JRN-10 · steps: clear the studio name and save · expected: "Studio name is required"; previous name kept.

## Catalogue migration
- JRN-11 · steps: as owner open Import, run a dry run of the whole-flat catalogue · expected: per-family table; totals 46 families, 1,536 items, 3,605 images; nothing written yet (library counts unchanged).
- JRN-12 · steps: commit the import and wait for completion · expected: progress visible; reconciliation report shows source = imported per family; any broken/orphaned image listed by item ID and IMGn (or "None").
- JRN-13 · steps: run the same import again · expected: report shows 0 new items and 0 new images; total counts unchanged.
- JRN-14 · steps: attempt an import with a source whose digest differs (tester may use a copied file with one byte changed) · expected: "Source file does not match the manifest"; no rows change.
- JRN-15 · steps: open item "sofas:1" · expected: title "Modern Bouclé Accent Armchair", source room "Reading Corner", form "Accent Chairs & Single Seats", finish text present, status "Unreviewed", theme "Unassigned", audience "Private".
- JRN-16 · steps: open the Planning checklist · expected: 14 groups, 50 questions; "What should happen at the front door?" shows options "A seat for shoes", "A surface for keys", "Both, with clear passage" and links to Benches and Console tables.
- JRN-17 · steps: import the Ceiling Studio file, then import it again · expected: a "False ceiling" family exists with designs and images; second run creates 0 new designs.

## Interior Library
- JRN-18 · steps: open the library · expected: family navigator lists every family with its item count (e.g. Sofas & Sectionals 50); counts sum to the imported total.
- JRN-19 · steps: open Sofas & Sectionals · expected: photo-first grid; first 12 cards visible within 4 s; images not stretched (object-fit) at 390, 768, 1024, 1440 px.
- JRN-20 · steps: search "bouclé" · expected: results include "Modern Bouclé Accent Armchair"; result count shown.
- JRN-21 · steps: filter theme "Unassigned", then "Modern" · expected: Unassigned shows imported items; Modern shows "No designs match these filters" with "Clear filters" (nothing approved yet).
- JRN-22 · steps: filter room "Drawing Room" · expected: only items whose source room is Drawing Room (e.g. "Classic Leather Club Chair").
- JRN-23 · steps: open any item with several views · expected: hero image plus every additional view; tap a view to enlarge; source chip visible.

## Free starter library, boards, guides
- JRN-24 · steps: open Free room references · expected: 96 cards R001–R096, each labelled "Illustrative reference" with "PxHere / Wikimedia Commons • CC0"; R002 = "Deep charcoal corner sectional".
- JRN-25 · steps: open R024, R007 and R033 · expected: three different rooms, each labelled "Inspiration"; R007 caption "Facing sofas on an open living and dining axis".
- JRN-26 · steps: open R012 · expected: shown as a ceiling detail — "Curved cove with integrated recessed lights".
- JRN-27 · steps: on R007 write "The facing sofas let us talk without turning toward the TV." and Save idea; refresh; open My ideas · expected: note listed with R007; with an empty note the Save idea button is disabled.
- JRN-28 · steps: open Swatches · expected: 42 swatches T001–T042; T001 "White Oak Veneer / Cabinetry"; caption "Base colour map — match a physical sample before specifying".
- JRN-29 · steps: open 3D models · expected: 16 rows MESH01–MESH16 (e.g. "Sofa 02"), each "File not supplied" with a Poly Haven link. (interpreted)
- JRN-30 · steps: open Mood boards · expected: 60 boards; M01 "Rice Paper" shows chips Base #FAF6EC, Secondary #E2D7C1, Joinery #B59472, Textile #D6C5AC, Accent #555B4A; filter by "Warm neutrals" narrows the list.
- JRN-31 · steps: open Room guides · expected: 18 guides; "Foyer and arrival" shows its question "What do you need to put down in the first thirty seconds after coming home?" and 4 proposed families (EXT001–EXT004).

## Pocket ledger
- JRN-32 · steps: as owner open Ledger · expected: 800 IDs under 32 phases; status counts shown; pockets tested in this phase are Verified with evidence, all others Pending or Blocked with reason.
- JRN-33 · steps: set a Pending pocket to Verified without an evidence note · expected: "Evidence is required to verify a pocket"; status unchanged.
- JRN-34 · steps: set a pocket to Blocked without a reason · expected: "Add the reason and missing input".
- JRN-35 · steps: as Consultant try to change a pocket (UI or API) · expected: refused (403).

## Platform
- JRN-36 · steps: GET /api/openapi.json · expected: 200 with the API contract.
- JRN-37 · steps: view sign-in, library grid and item detail at 390 px · expected: no horizontal scroll, controls ≥ 44 px, Liquid-Glass segmented theme control and glass search bar visible.
