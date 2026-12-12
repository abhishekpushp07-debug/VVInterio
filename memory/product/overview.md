# Requirements: VV Interio — Interior Studio & ERP (V3)

Source of truth from the owner (read-only, never modify):
- `/opt/vv_source/VV_Interior_V3_Emergent_Master.pdf` (275 pages, 32 phases, 800 pocket IDs; pages 2–12 = rules & screen studies, 33–192 = pockets, 193–242 = topic index / 60 palettes / room guides / sample page, 243–249 = engineering, 251–266 = 96 room references R001–R096, 267–273 = 42 material swatches T001–T042, 274–275 = 16 CC0 3D models)
- `/opt/vv_source/VV_Interior_V3_Build_Data.json` (themes, 46 existing families, 72 proposed families, 18 room guides, 60 mood boards, 14-group / 50-question checklist, B-502 + office fixtures, 1,536-item index, source arrays)
- `/opt/vv_source/VV-Interio_Interactive-Whole-Flat-Catalogue.html` (161 MB legacy client catalogue, 3,605 embedded WebP images, 46 families) — the work already built; preserve it, migrate from it, never edit it
- `/opt/vv_source/VV-Interio_False-Ceiling-Catalogue.html` (16 MB legacy "Ceiling Studio", 331 embedded images)
- `/opt/vv_source/pocket_ledger_800.csv` (all 800 pocket IDs with title, pass condition, page)
- UI motion reference (owner video): Apple "Liquid Glass" style controls — frosted toggles, segmented controls, sliders, glowing primary button, glass search bar.

## Core Value
One beautiful studio platform where VV Interio's owner and staff show a family (or an office) real interior designs room-by-room, record what they chose, and carry that same record through visit booking, quotation, project booking, payment receipts and site delivery — with the owner able to add categories, designs and photos themselves, without a developer.

## The family visit flow (owner-defined, Dec 2026)
1. Arrive → Front desk / consultant taps "New family": family name, phone, Project → Tower → Flat picked from Masters (flat type auto-detected, e.g. Green Meadows C-1102 = 3 BHK Type C). Creates a Family selection (client project).
2. Present mode on the showroom TV (paired to the consultant's tablet by a 6-digit code): welcome film from the YouTube films library.
3. Your flat: plan, rooms, rooms in scope, things the family already owns (retained).
4. InDesign: pick a category (Minimal / Modern / Luxe) → see 5 ready-made, fully designed styles for their flat type → compare → choose one.
5. Customise your flat → World of Aesthetics, opened in the flat's context: room by room, the style's included products are shown; the family favourites products and taps "Use in my flat" to replace a style item (or add an extra).
6. Mood boards: 60 boards (5 colour roles + material direction + swatches + products in those tones), filtered by category and colour; one board for the whole flat or different boards for different rooms, each with a remark.
7. Review & confirm: everything on one page, a beautiful remarks box (5–7 lines), AI-based price analysis (style base − replaced items + chosen items + extras = total range, GST exclusive).
8. Confirm → frozen, versioned Selection PDF (flat details, InDesign style with pictures, favourites by room and category, mood boards per room with remarks, remarks box, price analysis) → share / print → next: site measurement → quotation → booking → payments.
World of Aesthetics is also directly reachable from the top menu with 4 options: Shop by room · Shop by category · Mood boards & colours · Inspiration & films. Direct favourites are saved to a chosen family (or a guest board that can later be attached).

## Personas & Roles
| Role | Can do |
|---|---|
| Owner | Everything; manage staff, roles, studio profile; approve/publish; reports |
| Consultant | Run client meetings, edit assigned briefs and design drafts, book visits |
| Designer | Author categories, designs, photos, layouts, theme packages |
| Publisher | Approve and release catalogue / package revisions |
| Estimator | Build quotations; sees scoped quantities and costs |
| Finance maker | Enter payments (pending) |
| Finance checker | Verify and post payments, issue receipts (never the same person as maker for one entry) |
| Front desk | Appointments, walk-ins, check-in |
| Client viewer | Named client: sees released material for their own project only (via private link) |
| Public visitor | Public website, inspiration, enquiry, book a visit |

## Features
| id | Feature | Persona | Phase |
|---|---|---|---|
| F-1 | Studio brand system (palette superseded by F-43), serif room names + legible sans controls, Liquid-Glass controls, phone/tablet/desktop | All | 1 |
| F-2 | Staff sign-in (email + password, JWT), roles from the table above, owner manages staff | Owner | 1 |
| F-3 | Studio profile: name, branches, India time (Asia/Kolkata), business hours, issuer details | Owner | 1 |
| F-4 | Legacy catalogue migration: 46 families, 1,536 items, 3,605 images from the whole-flat HTML into the database + private object storage, idempotent re-import, reconciliation report | Owner / Designer | 1 |
| F-5 | Ceiling catalogue migration from the Ceiling Studio HTML | Designer | 1 |
| F-6 | Interior Library: browse by theme (Minimal / Modern / Royal), room, family; photo-first grid; search; item detail with all views, source text and status | Staff | 1 |
| F-7 | Free starter library: 96 room references R001–R096 and 42 swatches T001–T042 from the PDF, labelled "Illustrative reference" with CC0 source chip | Staff | 1 |
| F-8 | 60 mood boards (5 colour roles) and 18 room guides visible in the library | Staff | 1 |
| F-9 | Pocket ledger: all 800 IDs with Pending / Active / Blocked / Verified / Reopened status, visible to owner | Owner | 1 |
| F-10 | Owner-managed categories & sub-categories under themes and rooms, choice type, custom fields, draft → publish, no cross-theme leakage | Owner / Designer | 2 |
| F-11 | Owner photo & design studio: single + batch upload from phone/camera, group angles into one design, hero/views/captions, variants, replace with version history and undo, impact list | Owner / Designer | 2 |
| F-12 | Per-theme review & release: approve an item for a theme, audience (private / showroom / public), rights status | Publisher | 2 |
| F-13 | Live Helper: AI assistant (Claude Sonnet 5.5 via Emergent Universal Key) that answers staff questions and suggests catalogue designs for a room/theme, citing real catalogue items only | Staff | 2 |
| F-33 | Price calculator — Kitchen: shape (Straight, L-shaped, U-shaped, Parallel, + optional island), wall lengths A/B/C with live plan diagram, loft, tall units, countertop, accessories, optional appliances & services | Public / Consultant | 3 |
| F-34 | Price calculator — Bedroom & wardrobe: room (master / guest / kids / parents), Swing / Sliding / Walk-in, width, height, loft, core material, finish, accessories, plus bed, side tables, dresser, study, ceiling, paint | Public / Consultant | 3 |
| F-35 | Price calculator — Living & dining: TV / media unit, crockery & display, foyer shoe unit, false ceiling (reusing Ceiling Studio rates), wall panelling, lighting, paint, optional loose furniture | Public / Consultant | 3 |
| F-36 | Price calculator — Full home: BHK 1–5+, carpet area, rooms to design (each bedroom separately), one level or per-room level, combined breakdown | Public / Consultant | 3 |
| F-37 | Calculator results: Minimal = Essentials, Modern = Premium, Royal = Luxury shown side by side with real VV catalogue photos per theme, low–high range, component breakdown, included / excluded, GST 18% toggle, contingency, save, share link, PDF, optional "Send me this estimate", "Book a free consultation" → enquiry inbox (no forced phone gate) | Public / Consultant | 3 |
| F-38 | Owner rate book: versioned per-level unit rates (₹ / sq ft shutter area, ₹ / running ft, ₹ / piece), city factor, GST, starter rates from 2026 Indian market research + existing Ceiling Studio ranges; every estimate stores the rate-book version it used | Owner / Estimator | 3 |
| F-39 | Staff calculator mode: consultant runs the calculator during a meeting and saves it to an enquiry; later becomes the starting point of a quotation (Phase 7) | Consultant | 3 |
| F-43 | Global look: no green; sky blue (actions), lightest teal (surfaces), baby-pink hint (selected tabs/cards), deep ink navy text; Royal shown as "Luxe" | All | 4B |
| F-44 | Masters: Project (society) → Tower (floor range, skipped/special floors, flats per floor, number pattern, stack → flat type map, top-floor rule, preview → generate) → Flat (status, exceptions, smart search, CSV import) | Designer / Owner | 4B |
| F-45 | InDesign: 5 ready-made fully designed styles per category (Minimal / Modern / Luxe) for every flat type, anchored on mood boards, built from room recipes | Designer / Consultant | 4B |
| F-46 | Family visit flow: New family → flat from Masters → chapters (Welcome film, Your flat, InDesign, Customise, Mood boards, Review, PDF) with resume | Consultant / Front desk | 5A |
| F-47 | Present mode: full-screen cinematic view on the showroom TV paired to the consultant tablet (6-digit code, live follow), prices hidden unless the consultant shows them | Consultant / Family | 5A |
| F-48 | World of Aesthetics: contextual "Customise your flat" (room by room, included vs alternatives, favourite, Use in my flat, extras) + top-menu direct access with 4 options | Consultant / Family | 5A |
| F-49 | Films library (YouTube): add by link (oEmbed title/thumbnail) and play inside the ERP (privacy-enhanced embed); tag to project / style / room; upload from the ERP to the studio's YouTube channel once the owner connects it (Google OAuth) | Owner / Consultant | 5A |
| F-50 | Mood-board selection: 60 boards with all components, filter by category + colour family, whole-flat or per-room assignment with remarks | Consultant / Family | 5B |
| F-51 | Review & confirm with remarks box (5–7 lines, Hindi + English) | Consultant | 5B |
| F-52 | AI price analysis: deterministic engine (style base − replaced + chosen + extras, range, GST exclusive) + AI price bands for catalogue products (Claude Sonnet 5.5, estimator-overridable, cached) + AI narrative explaining the drivers | Consultant / Estimator | 5B |
| F-53 | Selection PDF: flat details, InDesign style with pictures, favourites by room & category, mood boards per room with remarks, remarks box, price analysis; frozen + versioned + shareable | Consultant / Family | 5B |
| F-14 | Sites & layouts: developments, towers, units, layout revisions, rooms (seed fictional B-502 / L05, 15 rooms) | Designer | 4 |
| F-15 | Theme packages per layout: included default per room slot, compatible alternatives, readiness check, immutable release | Designer / Publisher | 4 |
| F-16 | Default resolution & safe changes: replace / omit / retain overrides, multi-room apply, undo, change log | Consultant | 4 |
| F-17 | Live client meeting (presenter): theme comparison, room rail, swap options, favourites, compare up to 3, paired TV screen | Consultant / Client | 5 |
| F-18 | Specialised decision helpers: sofa sets, false ceiling & lighting, whole-home (kitchen, wardrobe, puja, washrooms, balcony) | Consultant | 5 |
| F-19 | Colour studio: project board + per-room overrides (M01 with M22 / M42 exceptions), surfaces, sample requests | Consultant | 5 |
| F-20 | Review & selection PDF: every room's effective design, changes-only filter, Hindi + English remarks, frozen issue | Consultant | 5 |
| F-21 | Public website: Homes / Offices, Work, Process, Visit, portfolio, theme discovery, enquiry form | Public | 6 |
| F-22 | Consultation booking calendar: showroom / video / site visits, holds, reschedule, cancel, waitlist, walk-ins, front-desk agenda | Front desk / Public | 6 |
| F-23 | Estimate & four-day quotation: quote tasks, quantities, versioned rate book, proposal PDF, issue / accept / revise / decline | Estimator | 7 |
| F-24 | Interior order booking (the family books VV Interio for their flat's interior work; VV is an interior company, not a property builder): order from accepted quote, agreement, milestones, advance, readiness checklist, confirm, hold / variation / cancel | Owner / Consultant | 7 |
| F-25 | Payments: record (pending) → independent verify → post, allocation to milestones, credit, receipts with unique numbers, reprint identical, reconciliation, refunds — INR in integer paise | Finance | 8 |
| F-26 | Customer section: contacts, household, decision makers, interview & brief, room scope, retained furniture, brief confirmation | Consultant | 9 |
| F-27 | Private client room: scoped expiring link, mobile room index, anchored comments, revision comparison, approval | Client viewer | 9 |
| F-28 | Office & commercial interiors (24-seat fixture, brand palette override, finance contact) | Consultant | 10 |
| F-29 | Site delivery: execution handoff, procurement, installation & snags, aftercare | Owner | 10 |
| F-30 | Owner dashboard: enquiry → confirmed project funnel, delays, contract vs received, demand by room/theme | Owner | 10 |
| F-31 | Free photo & material finder (Openverse / Commons / Poly Haven / ambientCG discovery links, 16 glTF model registry), editorial review & duplicate merge | Designer | 11 |
| F-32 | Resilience & owner acceptance: backups, idempotency audit, isolation tests, 800-ID ledger reconciliation, owner rehearsal | Owner | 11 |

## Phases
Master plan v4 (owner-requested, Dec 2026): 32 phases × 25 pockets = 800 → [master_plan_v4.md](master_plan_v4.md) · ledger [plan_v4_ledger.csv](plan_v4_ledger.csv).
Build cycles (each has its own requirement.md + journeys.md, written right before kickoff):
- Cycle 1 → Plan phases 1–2 → [phase1/requirement](phase1/requirement.md) · [journeys](phase1/journeys.md) — DONE
- Cycle 2 → Plan phases 3–4 → [phase2/requirement](phase2/requirement.md) · [journeys](phase2/journeys.md) — DONE
- Cycle 3 → Plan phase 5 → [phase3/requirement](phase3/requirement.md) · [journeys](phase3/journeys.md) — DONE
- Cycle 4 → Plan phase 6 → [phase4/requirement](phase4/requirement.md) · [journeys](phase4/journeys.md) — DONE
- Cycle 4B → Plan phases 7–9 (new look, Masters, flat profile, InDesign 5 styles × 3) → [phase4b/requirement](phase4b/requirement.md) · [journeys](phase4b/journeys.md) — DONE
- Cycle 5 → Plan phases 10–12 (family arrival, Present mode + TV, Films / YouTube) → [phase5/requirement](phase5/requirement.md) · [journeys](phase5/journeys.md) — DONE
- Cycle 6 → Plan phases 13–15 (InDesign selection, World of Aesthetics in-flow + top menu) → [phase6/requirement](phase6/requirement.md) · [journeys](phase6/journeys.md) — DONE
- Cycle 7 → Plan phases 16–18 (mood boards per room, AI price analysis, Selection PDF) → [phase7/requirement](phase7/requirement.md) · [journeys](phase7/journeys.md) — DONE
- Cycle 8 → Plan phases 19–21 (public website + society showcase, leads, visit booking)
- Cycle 9 → Plan phases 22–24 (site measurement, quotation, interior order booking)
- Cycle 10 → Plan phases 25–26 (payments, receipts, reconciliation)
- Cycle 11 → Plan phases 27–28 (customer hub, private client room)
- Cycle 12 → Plan phases 29–30 (production, procurement, site execution, aftercare)
- Cycle 13 → Plan phases 31–32 (offices, dashboard, messaging, security, go-live)

Pocket mapping: each phase lists the PDF pocket IDs it covers; the builder updates the in-app ledger only for pockets that were actually tested.

## Price calculator research (Dec 2026)
- Livspace offers three calculators: Full home (4 steps: BHK type → house size → rooms → package), Kitchen (shape → measurements → package; Essentials / Premium / Luxe / Build your own), Wardrobe (length → Swing or Sliding → finish → core material → accessories). Packages are picked one at a time; the result is behind a contact form; inputs are generic (no real photos of the result).
- VV does better: all three levels compared side by side, real VV catalogue photos per level, live plan diagram while typing wall lengths, transparent line-item breakdown with included / excluded, result shown without forcing a phone number, saved + shareable + printable, owner-editable versioned rates, Hindi-ready copy, and staff mode that feeds the quotation.
- Level mapping: Minimal = Essentials, Modern = Premium, Royal = Luxury. Existing Ceiling Studio tiers map Premium → Minimal, Luxury → Modern, Platinum → Royal and keep their per-design ₹/sq ft ranges (median lo–hi ≈ 85–155, 405–525, 1,383–1,918).
- Starter market rates (2026, before GST, owner must review): kitchen shutter area laminate ₹1,350–2,200 / acrylic ₹2,000–3,500 / PU ₹2,700–3,600 per sq ft; wardrobe laminate ₹1,000–2,000 / acrylic ₹1,800–2,500 / veneer-PU ₹1,600–3,000 per sq ft, sliding +12 %, loft ₹900–1,400 per sq ft; TV unit ₹900–1,900 per sq ft; countertop granite ₹250–600 / quartz ₹450–1,000 per running ft; paint ₹14–58 per sq ft; gypsum ceiling ₹70–220 per sq ft; branded soft-close hardware +8–14 %; GST 18 %.
- Always state "Indicative estimate — not a quotation. Final price after site measurement."

## UI/UX Rules
- Palette (owner, Dec 2026): NO green. Sky blue ≈ #5AB4E5 (actions, links, focus; tint #CFEAF8), lightest teal ≈ #E6F6F5 (surfaces), baby-pink hint ≈ #FBE6EC / edge #E8A9BC (selected tabs, segments, cards), deep ink navy ≈ #1F2A37 text, warm white ≈ #FCFBF8 background. Refined serif for room/design names; highly legible sans for controls. Replaces the PDF's forest / brass palette.
- Liquid-Glass control style (owner video): frosted translucent segmented controls, toggles, sliders, glass search bar, one softly glowing primary action per screen. Subtle motion; respect reduced-motion.
- Customer presentation spacious; staff/private operations compact. Desktop presenter: ~2/3 selected room image, ~1/3 decisions. One room image dominates. No prices, staff tools or wall of badges in presentation views.
- Breakpoints to verify: 390, 768, 1024, 1440 px; tablet landscape keeps a filmstrip. Touch targets ≥ 44 px, visible focus, sticky Apply on phone.
- Photography truth: label "Completed installation", "Matched VV render", "Illustrative reference", "Physical sample" distinctly. Never imply a newly selected item is visible in an unchanged photograph.
- Images never stretched: object-fit cover/contain with known aspect ratios; thumbnail / card / large / print derivatives; lazy loading.
- Every screen answers: what are we choosing, what stays included, who can approve, what happens next.

## Integrations
| Need | Choice | Notes |
|---|---|---|
| LLM (Live Helper) | Claude Sonnet 5.5 via Emergent Universal Key (`EMERGENT_LLM_KEY`, emergentintegrations) | Owner named this model explicitly |
| File / image storage | Emergent Object Storage | All catalogue images, uploads, issued PDFs; private by default |
| Staff auth | JWT email + password (bcrypt), owner-created accounts | Decided by CTO (owner delegated) |
| PDFs | Server-side generation (free library, Hindi-capable font e.g. Noto Sans Devanagari) | Selection book, quote, receipt |
| Outbound email/SMS | Disabled — in-app test outbox only (PDF P01.09) | Real sending can be enabled later |
| Payments | Manual entry with maker/checker verification + receipts (PDF P29). No online gateway | Gateway can be added later on request |
| Free imagery | Only free / CC0 sources (PDF pack, legacy HTML, Openverse, Wikimedia Commons, Poly Haven, ambientCG) | No Pinterest, paid stock or paid image generator |
| Video | YouTube: privacy-enhanced embeds (youtube-nocookie) + oEmbed for title/thumbnail — free, no key; upload from the ERP via YouTube Data API v3 videos.insert with the owner's Google OAuth client (owner's Google Cloud OAuth credentials + channel consent; default Unlisted with embedding allowed) | Paste-link path works without keys; upload stays "Connect YouTube" until the owner provides credentials |
| AI price analysis | Claude Sonnet 5.5 via Emergent Universal Key for product price-band classification + narrative; all totals computed by the deterministic engine | Estimator can override any AI band |
| Database | MongoDB (platform stack) with unique indexes + idempotency keys replacing the PDF's PostgreSQL suggestion (PDF p.243 allows an existing sound stack) | Money in integer paise; business dates Asia/Kolkata |

## Edge Cases
- Re-importing the same legacy source creates zero duplicates; a changed source byte refuses automatic migration (sha256 mismatch).
- Legacy items arrive "unreviewed" with no theme; unknown rights stay private — never shown on the public site until approved.
- Identical room types (two bedrooms) keep separate IDs.
- An empty category/branch never appears in client menus.
- Approving an item in one theme never publishes it in another.
- Stale edit → 409 with changed fields; reused request ID → same result, no duplicate.
- Two checkers posting the same payment at once → exactly one posting, one receipt.
- Client link revoked → subsequent private requests fail.
- Hindi remarks render correctly in PDFs; long remarks continue onto extra pages without clipping.
- Offline/failed external search keeps the client's selection and offers included photos.

## Seed Data
- Real migrated content (not demo): 46 legacy families / 1,536 items / 3,605 images; ceiling catalogue; R001–R096 room references; T001–T042 swatches; 60 mood boards; 18 room guides; 14-group / 50-question checklist; 72 proposed families (state "proposed").
- Fictional test fixtures (marked test-only): studio "VV Interio Test Studio", owner + one account per role; flat B-502, layout L05 rev 2, 15 rooms (BR01–BR05, LIV, DRW, DIN, KIT, BA01, BA02, PUJ, UTL, BAL, FOY), board M01 with LIV→M22 and BR01→M42; office fixture (8 zones, 4×6 = 24 seats); quote Q3 INR 6,00,000 with INR 1,20,000 advance (later phases).
