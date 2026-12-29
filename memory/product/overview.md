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
**Startup vision (Owner, Dec 14 2026):** start as VV Interio's own website + sales pitch, then grow into a full interior-management startup (website + one role-based mobile app) with an open design database for all customers, a Pinterest-style system, customer video/image tools (≈1 month+), a 5D planner, scale goal 1 lakh concurrent users → [vision_startup.md](vision_startup.md). Memory only until the Owner approves each stage.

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
| F-54 | Brand kit: VV Interio logo (owner upload; interim vector monogram wordmark until supplied), light + dark versions, studio details, signatory names; used on PDFs, Present mode, TV, share pages | Owner | 8 |
| F-55 | Editorial mood boards: magazine-style collage boards (hero room, secondary rooms, material flat-lay, named palette, materials & finishes, furniture direction, lighting, feature wall, decor accents, mood words) inspired by owner references (Scandinavian, Japandi, Wabi-Sabi, Neutral Minimalism, Warm Neutral, Luxury New Deco, Industrial, Modern Monochrome, Sage & Stone) + Indian-home styles; each InDesign style gets one | Designer / Family | 8 |
| F-56 | Premium Selection PDF (template v2): dark maroon + champagne-gold cover, ivory pages, themed by the family's chosen mood board (palette, materials, collage), brand logo; older frozen versions stay byte-identical | Consultant / Family | 8 |
| F-57 | Source-data completeness: every section of the owner's build data used or explicitly parked with reason (250-topic design research queue with 10X targets, 72 proposed families, 132 subcategories, 120 free discovery links, rugs / curtains / blinds / window hardware / room joinery routes, bench & bed sizing, 80 unmatched images) + in-app "Source data usage" report | Owner | 9 |
| F-58 | 10X design growth engine: per-family targets (1,536 → 15,360 unique designs, stretch 30,720), AI concept designs (spec + images) and CC0 API imports into a review queue, duplicate guard (count-once rule), designer approval per level, progress dashboard, budget-capped waves | Owner / Designer | 9 |
| F-59 | Look films: a cinematic film for every InDesign look (auto-built from the look's rooms, palette and board), AI hero clip per style, optional YouTube film per look; plays in Present mode + TV before choosing | Consultant / Family | 10 |
| F-60 | Style quiz: 6 quick picture swipes in Present mode → recommended InDesign category + style with "why" | Family | 10B |
| F-61 | "Your room in this style": AI visualisation of the family's own room (builder photo or empty-room photo) in the chosen look, labelled "AI visualisation", day / evening light | Consultant / Family | 10B |
| F-62 | Society proof: privacy-safe counts ("14 families in Green Meadows chose VV · 3 in Tower C") + completed work in the same society / flat type (owner-approved photos) | Family | 10B |
| F-63 | "Why VV" chapter: materials (BWP ply, hardware brands, edge banding), warranty cards, process, factory vs local carpentry comparison, physical sample kit — owner-editable | Family | 10B |
| F-64 | Move-in plan: visual timeline from today to the family's move-in month (design → measurement → production → installation → handover), flags if too tight | Family | 10B |
| F-65 | Payment comfort view: milestone split and indicative EMI table (no financing integration), shown only when the consultant enables it | Family | 10B |
| F-66 | Offers: owner-managed offers with expiry ("Book by 31 Jan: free false ceiling in Living"), shown in Present Review + PDF, countdown, audit | Owner / Family | 10B |
| F-67 | Family microsite: private expiring link with their films, boards, look, favourites and PDF + gentle follow-up reminders to the consultant (outbox) and "seen" signal | Family / Consultant | 10B |
| F-68 | 3D & AR preview: CC0 glTF models viewable in 3D, "View in your room" AR on phones | Family | 10B |
| F-69 | Pitch coach (staff only): Claude Sonnet 5.5 suggests talking points, objections and answers from the family brief and selection; never shown to the family | Consultant | 10B |
| F-70 | Testimonials & referrals: video / text testimonials by society, referral code per family with reward tracking | Owner / Family | 10B |
| F-71 | Inspiration vault (staff only, private): save any image/link from Livspace, Pinterest, Google or anywhere as internal reference with source URL; never shown to families, TV, PDF or public | Designer / Consultant | 10.4 |
| F-72 | "Make a VV original": from a vault item, Claude Sonnet 5.5 + image AI create an original VV design / board with the same feel (no copying of identifiable designs); goes through the count-once guard and review | Designer | 10.4 |
| F-73 | World free-source importers with licence + credit recorded: Unsplash, Pexels, Pixabay (free keys; activate when keys are added), Openverse + Wikimedia (CC0 / PDM / CC-BY with credit), museum open access art (The Met, Art Institute of Chicago, Smithsonian, Rijksmuseum) for wall art, Poly Haven + ambientCG textures, Sketchfab CC0 3D | Designer | 10.4 |
| F-74 | Supplier media library: official images, textures and drawings from suppliers (Hettich, Häfele, Blum, Merino, Greenlam, Century, Asian Paints, Jaquar, Kajaria…) uploaded with dealer-permission evidence | Designer / Owner | 10.4 |
| F-75 | Own-project photo shoots: upload finished-project photos by society / flat / room, client consent flag, become Public portfolio + society proof | Owner / Site | 10.4 |
| F-76 | Clear navigation: workflow-grouped sidebar (Today · Sell · Design · Societies & flats · Studio setup · Data & growth), "+ New" menu, Ctrl/⌘-K quick finder, breadcrumbs, "Start here" panel + guided demo tour | All staff | 10.5 |
| F-77 | DEMO dataset: 4 more societies with towers, flats, flat types, looks; 12 families across stages with confirmed PDFs; 20 leads; visits; offers; testimonials — labelled DEMO, one-click remove / reload, excluded from reports by default | Owner | 10.5 |
| F-78 | Every image opens something: shared full-screen viewer (zoom, swipe, set navigation, credits, AI labels, context actions), public inspiration board pages with "Get this look", TV mirroring | All | 10.5 |
| F-79 | Mood Board Studio: every mood board is a finished poster image (8 templates inspired by owner references — Arch Grid, Scrapbook Script, Editorial Sheet, Concrete Pinboard, Product Pinboard, Washi Paper, Flat-lay, Material Stack), ≥300 boards (~40 styles × room focus), poster-first gallery, share / download / A4, used in Present, TV, PDF, public Inspiration; zero AI spend (VV-owned AI images + catalogue + Pixabay + CC0 textures) | Designer / Consultant / Family | 10.6 |
| F-80 | Liquid Lucidity: one thick, refractive, liquid-glass material with satin-silk light across every page of the staff app, Present/TV and the public website; each area its own silk tint; light-only; photos never blurred (owner screenshots, Dec 13 2026) | All | LG |
| F-81 | Saved flat plans ("3 BHK Type 1") picked when adding a flat, plus "Same as flat" (Owner: both) | Owner / Designer | CUS1 |
| F-82 | "Beautiful personal homes": one built-in society for flats with no society / tower (independent house, bungalow, own flat) | Owner / Consultant | CUS1 |
| F-83 | Families: link a flat by Society (or Not applicable) → Tower (only after society; or Not applicable) → pick flat from list | Consultant / Front desk | CUS1 |
| F-84 | Beautiful family profile: one place for flat, rooms, sizes, designs, hearts, PDFs, measurement, documents, payments, agreement, timeline; Present from it | Consultant / Owner | CUS1–CUS2 |
| F-85 | Site measurement + documents on the family (sizes, photos, files in object storage, private) | Consultant / Designer | CUS1 |
| F-86 | Deal, payments (GST optional — percentage and/or amount, both optional), receipts, deal agreement PDF + signed copy | Owner / Sales Manager / Consultant | CUS2 |
| F-87 | Meeting Confirm always works: Heart Confirm and a Summary "Final confirmation" freeze a version with no selection needed, and never build a PDF | Consultant / Family | MEET3 |
| F-88 | Summary "Products from the vibe": one section per room, each vibe product with a Keep toggle (default ON = accept; OFF = rejected) | Consultant / Family | MEET3 |
| F-89 | PDF out of the presentation: the family profile (Families + Families of Veena Vatika) lists confirmed versions with Create PDF → Download (staff make it 24–72 h later) | Owner / Consultant / Designer | MEET3 |
| F-90 | Vibe boards on live: Home Vibe + Designs boards travel to production through "Import library from preview"; Vibe Board finish (book/TV for new kinds, every look in Show All) | Owner / Consultant | VBL1 |
| F-91 | Inspiration polish: Specific section categories as the same horizontal chip bar + rows as World of Aesthetics; False ceiling sources swapped (WoA's good set first in Inspirational); WoA category search with main items first | Consultant / Family | INSP6 |
| F-94 | Live fixes after the vvinterio.com move: login that stays signed in, Back + breadcrumb + sticky section tabs in the presentation, the VV Interio logo everywhere (web, presentation, TV, share, PDFs, favicon) | Everyone | LIVE2 |
| F-93 | Home Jewels upload: Owner/Designer upload pictures with category + tags, and PDFs processed by the shared PDF processor into Home Jewels | Owner / Designer | HJ4 |
| F-92 | Families of Veena Vatika: rename "Customers", and the VV family profile gets the full family profile (measurement, documents, quotation, payments, receipts, agreement, timeline, confirmed selections) | Owner / Consultant | VVC3 |
| F-95 | Walkthrough logo: no top-right logo (it covered the 2D mini-plan); left logo stays with the project name beside it, never on top | Consultant / Family | LIVE3 |
| F-96 | Home Jewels as horizontal rows per category, each with "Show all (N)", best-first | Consultant / Family | LIVE3 |
| F-97 | Premium content: False ceiling (Inspirational + WoA), Bedside tables, Beds — hide weak pictures reversibly, add CEO-reviewed AI designs (₹1,500 cap) | Consultant / Family | CONT1 |
| F-98 | Home Jewels quality: CEO review of free-source jewels, weak ones hidden reversibly | Consultant / Family | CONT1 |
| F-99 | Confirm (Heart + Summary) always works or explains why in plain words — never a dead/missing button | Consultant | CONF2 |
| F-100 | Notes at every presentation step (InDesign, Pattern, Spaces, Products/WoA, Inspirational, Home Jewels, Vibe board) + per-item note when selecting; frozen into the version, PDF and profile; never on TV | Consultant / Family | NOTE2 |
| F-101 | Public website: beautiful vibrant home page with VV Interio contact details and every calculator one tap away; designs, products, flats, societies, inspiration and portfolio closed to the public (family share links keep working) | Public visitor | WEB2 |
| F-102 | Veena Vatika "Design books": every family listed with "Make PDF book" / View / Download / Share next to the name; a more beautiful, detailed final-design book (room sections, items, palettes, notes, no prices) | Consultant / Family | BOOK3 |
| F-103 | Upload up to 20 flat-specific InDesigns on each VV flat (like Patterns), shown first in the meeting as "Made for your flat", copied with Copy to another flat | Owner / Designer / Family | IND3 (superseded by F-104) |
| F-104 | InDesign chapter = "Home ♥" (custom boards uploaded per space, ≤20 per space, spaces vertical / boards horizontal like Pattern, PDF cutter upload) + "World of Vibes" (today's Vibe Board); boards open in the Vibe Board viewer with ♥ and its tools | Owner / Designer / Family | IND4 |
| F-105 | Presentation module package for the Private Limited: concept book + code + API + integration guide, no assets/secrets/customer data; Owner-only Studio Downloads page + private GitHub repo | Owner | PKG1 |
| F-106 | Phone app parity: Confirm control, Notes everywhere, InDesign Home ♥ / World of Vibes, Home Jewels rows + Show all, walkthrough bar | Consultant (phone) | APP7 |
| F-107 | Book PDF must build on live (self-contained fonts/engine, fallback chain new → classic → plain summary, Book health check) | Consultant | PDFX |
| F-108 | Visible Edit + Delete on every staff upload / link (InDesign boards first), Undo + 30-day restore, versions/PDFs keep frozen copies | Owner / Designer | EDIT1 |
| F-109 | InDesign chapter (Home ♥ + World of Vibes) hidden from the presentation behind an Owner switch; all its data kept; "Home" takes its place | Owner | HLINK1 |
| F-110 | Home link per VV model (like the walkthrough link): paste the Owner's own ChatGPT-made design site (e.g. OLIVE Colour Studio); Connected check; Copy ChatGPT instruction; Edit / Delete / Undo | Owner / Designer | HLINK1 |
| F-111 | Home chapter shows the model's site exactly as it is, in its own theme, inside the presentation (no assets re-created or uploaded); the site's own heart / Saved / Copy link hidden | Consultant / Family | HLINK1 |
| F-112 | One ♥ on Home hearts the exact design the family made (custom colours / mixes included): picture, look name, 4 colours, full finishes → that space's Heart page, Summary, Confirm, version, PDF book; screenshot fallback when a site is not connected | Consultant / Family | HLINK1 |
| F-113 | TV follows the Home design on screen | Family | HLINK1 |
| F-114 | Phone app parity for Home | Consultant (phone) | HLINK2 |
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
- Cycle 8 → Brand kit, editorial mood boards, premium Selection PDF (owner request, Dec 2026; extends plan phases 16 & 18) → [phase8/requirement](phase8/requirement.md) · [journeys](phase8/journeys.md) — DONE
- Cycle 9 → Source-data completeness + 10X design growth engine (extends plan phases 2–3, 31) → [phase9/requirement](phase9/requirement.md) · [journeys](phase9/journeys.md) — DONE except Wave 1 (paused at Universal Key daily spend limit; resumes later)
- Cycle 10 → Look films + public website & society showcase (plan phase 19 + F-59) → [phase10/requirement](phase10/requirement.md) · [journeys](phase10/journeys.md) — DONE (enquiry society/flat display fixed in 10.2)
- Cycle 10.2 → Leads inbox + visit booking & front desk (plan phases 20–21) → [phase10_2/requirement](phase10_2/requirement.md) · [journeys](phase10_2/journeys.md) — DONE
- Cycle 10.3 → Sales pitch boosters (CTO addition, owner-approved direction Dec 2026): F-60–F-70 → [phase10_3/requirement](phase10_3/requirement.md) · [journeys](phase10_3/journeys.md) — BUILDING
- Cycle 10.5 → Clear navigation, guided demo data, every image opens something (F-76–F-78; owner feedback Dec 2026) → [phase10_5/requirement](phase10_5/requirement.md) · [journeys](phase10_5/journeys.md) — NEXT (after 10.3 slice 2)
- PICTURE-FIRST PLAN (owner, Dec 2026): InDesign ID1–ID6 + Mood boards MB1–MB6, 12 phases × 25 pockets → [plan_pictures.md](plan_pictures.md). Free repositories + libraries first, Pinterest via official embeds / Owner's boards, Google links via vault; AI optional. Supersedes cycle 10.6 docs.
- Cycle 10.6 (superseded by MB1–MB4) → Mood Board Studio — poster boards ×300 (F-79; owner feedback Dec 2026) → [phase10_6/requirement](phase10_6/requirement.md) · [journeys](phase10_6/journeys.md) — NEXT (after 10.5)
- OPS1 → Deploy safety: picture-model stack moved out of the main env, `.env` ignored in git (Dec 14 2026, CTO) → [ops1/requirement](ops1/requirement.md) · [journeys](ops1/journeys.md) — runs first, then ID3 finish (ID3.09/.12/.13/.14/.16/.18/.19/.21/.22 + Luxe Draft refill + 26 stale posters) → [id3/requirement](id3/requirement.md) · [journeys](id3/journeys.md)
- OPS1 status: DONE Dec 14 2026 (JRN-476..480 pass; JRN-481 pass for the closing session — earlier paid test calls found, paid-AI test gating follow-up sent). Pictures pack re-exported (910 pictures, 323 posters, 57 designs).
- SIMPLE (Owner, Dec 15 — TOP PRIORITY, before FM2b / FM3): "add and present must be very simple" → [plan_simple.md](plan_simple.md): SIM1 simple Add society → tower → flat (room tabs, sizes, inherited uploads) → SIM2 simple Present (auto-sorted by fit, plain chapters). Old Masters / matrix / flat-type library move under "Advanced".
- SIM1 + SIM2 DONE (e2e iteration_29 12/12, iteration_31 17/17); Owner deployed to b2bpe.com.
- CUSTOMER SECTION (Owner, Dec 2026 — "everything in one go"; keep the name "Families"): CUS1 flat plans + Beautiful personal homes + family flat linking + beautiful profile + measurement + documents → [cus1/requirement](cus1/requirement.md) · [journeys](cus1/journeys.md); CUS2 deal + payments (GST optional % / amount) + receipts + agreement — runs right after CUS1 without pause. Simplified first cut of F-24 / F-25 / F-26.
- EXPERIENCE CENTRE (second developer — ChatGPT, owns /experience/*): coordination reply in [coordination_experience.md](coordination_experience.md). Emergent = integrator; no build until a reviewed zip arrives.
- FM2b (Owner, Dec 15): Minimum alternatives guarantee — 10 main categories (Beds/Wardrobes/Kitchen/Sofa ≥15; False ceiling/TV unit/Dining/Crockery/Study/Pooja ≥10), "Similar look" tier at ±12% size, automatic generation via Universal Key capped ₹10,000/month (production) → [fm2b/requirement.md](fm2b/requirement.md). Runs after the Dec 15 deploy, before FM3.
- NEXT 10 PHASES (Owner, Dec 15 2026 — "plan 10 phases × 25 pockets, build next"; NO 2D→3D build — Owner pastes his own walkthrough links) → [plan_next10.md](plan_next10.md): FM1 Films & walkthroughs hub → FM2 flat-specific options curation → FM3 MB23 finish (300 boards) → FM4 library depth → FM5 meeting polish 2 → FM6 mobile staff → FM7 mobile clients → FM8 measurement + quotation → FM9 booking + payments → FM10 VV Engine (Cloud Run, needs Owner approval). Dec 15: Owner deployed PRES1–4, FIT1, MAS1, LG to b2bpe.com.
- FIT TRACK (Owner, Dec 14 eve — Suman Uncle feedback: show only designs that really fit the family's rooms): ENG0 proof on one 3BHK FIRST ([eng0/requirement.md](eng0/requirement.md), ₹1,500 hard cap approved) → then picture cards (20 tags) → fit engine + 3 toggles (Fits my rooms default / World of Aesthetics / Show all; rooms like yours ±4″) → 9 designs per flat type (3 per level) + 10 options per applicable category (Beds, Storage, Sofa, Kitchen, False ceiling) → render kit (Way 1 Owner's ChatGPT Images 2.6; Way 2 automatic later) → PRES1. Fable 5.2 / Opus 5.5 = prompt writer + judge (text models; they don't draw).
- MEETING POLISH (Owner, Dec 14 19:20 — top priority, before everything else) → [owner_feedback_meeting.md](owner_feedback_meeting.md): PRES1 Start + Welcome + Your flat → PRES2 InDesign + Mood boards → PRES3 Customise + Review → PRES4 Prices out of meeting + PDF → MAS1 flat-type master + Add/Edit/Delete → then resume LG-B (paused mid-rollout) / LG-C → APP1 → MB2/MB3 → BIZ1–3 → ID4–6.
- BUILD ORDER (CTO, Dec 14 2026, Owner: "start building, you decide"): CUR1 picture review → ID3 finish → LG Liquid Lucidity → MB2 + MB3 (300 boards) → BIZ1 measurement → BIZ2 quotation → BIZ3 booking + payments + receipts → ID4–ID6 + MB4–MB6. APP1 mobile app after LG (so it is born in the LG kit). ENG1 when Owner says "Go Google Cloud".
- CUR1 → CTO review of 1,947 Candidate pictures (local models + builder visual, no paid AI, never "pass all") + weak rooms / Indian styles → [cur1/requirement](cur1/requirement.md) · [journeys](cur1/journeys.md)
- ENG1 → VV Engine: separate heavy-work service (picture sorting → posters → look films) for live site + app; Owner prefers Google Cloud Run; FINAL APPROVAL PENDING → [vision_startup.md](vision_startup.md)
- APP1 → One mobile app (staff + clients, role-based screens) mirrored from the website by the Expo specialist, pointing at live b2bpe.com — approved, start Dec 15 2026
- LG → Liquid Lucidity — whole website + app beautification (F-80; owner, Dec 13 2026) → [plan_liquid_glass.md](plan_liquid_glass.md) — runs right after ID3 is tested, before MB2; every later phase builds its screens in the LG kit.
- PART 2 (PARKED, memory only — do not plan or build until the Owner discusses it): multi-company sign-up with company codes (e.g. KKFF24), phone + 4-digit PIN logins, staff join by code with owner approval, shared VV database for all companies, plus a mobile app; Part 2 phases P2-01…P2-30 → [part2_memory.md](part2_memory.md). Part 1 (this website + ERP) finishes first.
- PAUSED by Owner (Dec 2026, Universal Key spend): growth Wave 1 + auto-resume, F-61 room visualisation, F-69 pitch coach, F-72 "Make a VV original". Owner wants the reason explained later; resume only on Owner instruction.
- Cycle 10.4 → World inspiration engine (F-71–F-75; owner request Dec 2026: use the world's best imagery legally)
- Cycle 11 → Plan phases 22–24 (site measurement, quotation, interior order booking)
- Cycle 12 → Plan phases 25–26 (payments, receipts, reconciliation)
- Cycle 13 → Plan phases 27–28 (customer hub, private client room)
- Cycle 14 → Plan phases 29–30 (production, procurement, site execution, aftercare)
- Cycle 15 → Plan phases 31–32 (offices, dashboard, messaging, security, go-live)
- INSPIRATION PROGRAMME (Owner, 18 Dec 2026): Present gets an Inspiration chapter after Designs, with Specific / Inspirational / World of Aesthetics tabs. Specific = Owner category uploads (photos + PDFs) at project, tower and flat, inherited, with multi-flat hide. Inspirational = every other approved asset, so no data is wasted. Easy dataset copying flat↔flat, project↔project and for independent homes. Home vibe boards for every board inside InDesign. 10 phases, ~152 pockets → [plan_inspiration.md](plan_inspiration.md)
- Progress (19 Dec 2026): CAT1, SPEC1, PDF1, INSP2, POOL1, BOOK1 (iteration_73), VIBE1 (iteration_74; 43 approved vibe boards) DONE. Owner (19 Dec): "AI-made photos with a bigger limit" for the vibe photo gap; next order "Mobile app catch-up first, then Tidy-up tools, Copy a home's setup, fix room-board swatches"; full CTO authority, no questions. Owner-approved order now: **APP2a mobile catch-up** ([app2/requirement](app2/requirement.md)) ∥ **VIBE2 AI photo fill** ([vibe2/requirement](vibe2/requirement.md), new ₹1,500 cap set by CTO) → MOVE2 tidy-up → COPY1 + HOME1 → SWATCH1 room-board swatches → release regression.
- 20 Dec 2026: APP2a DONE (iteration_76). Production redeployed. Owner (20 Dec, Hindi): "Pehle vibe board aur kisi tarah ka board image sorting, tagging ya generation complete karo" → **all board content work comes first**. MOVE2 (docs in [move2/](move2/requirement.md)) paused before any commit. New order: **BC1 VIBE2 finish** (V2.10 whole-poster checks of the hidden 37 + remaining ₹600.64 vibe2 AI for Needs-more-rooms + check each new poster) → **BC2 MBR6** held 11 room boards + over-used pictures on room boards (new cap ₹400, CTO) → **BC3 SWATCH1** room-board material swatches (free texture sources first, AI cap ₹300, CTO) → **BC4 TAG2** tagging completeness of pictures and boards → **BC5 polish** (book: share link + TV refresh the moment hearts change instead of up to 2 min / 20 s; Inspiration + book re-run after board content changes) → then MOVE2 → COPY1 + HOME1 → release regression.
- 20 Dec 2026 (later): BC1 closed (53 visible vibe boards). BC2 MBR6 R1–BC2b done; BC2c cancelled mid-step when the owner paused for features (mbr6b ₹677.60 of ₹800, OFF; uncommitted changes to stabilise). Owner's 18 Dec messages define **Presentation 2.0 + Veena Vatika** → [plan_present2.md](plan_present2.md) (v2, 12 phases × 25 pockets; owner corrections 20 Dec: name "Veena Vatika", towers Aqua 48 · Marine 144 · Olive 144 · Pearl 72 · Aries 72 · Orion 48 added manually; spaces → patterns 3–10 → product categories → products 10–100; universal card ⓘ + ♥ = select; PDF AI button Opus 5.5 ≤ $0.50/PDF on click). 20 Dec: owner added **Phases 13–17 NEON** (portable module + asset registry + Sales mode with Amenities/Facilities/Life + sales book + kit/guide for The Elite; nothing may break; world-fastest speed budget). VV1 DONE (iteration_93). This programme now comes FIRST; BC2c/BC3/BC4 content work resumes between or after its phases.
- 20 Dec 2026: Phase 1 VV1 builder-done — red Veena Vatika module at /vv (project + 6 towers on the existing sites/towers/floors/units; flats typed or pasted by hand; walkthrough links via tours/tour_links; Focus project ON by default). The real Veena Vatika is NOT created yet — the Owner taps "Create Veena Vatika". BC2c committed and paused (resume steps in mbr6/handoff.md).
- 20 Dec 2026 (later): VV1 passed independent E2E. Phase 2 MOD1 builder-done — model flats + spaces (/vv/models/:id), Model dropdown + bulk apply on the tower page, one pack resolver (flat → model → tower → project). Programme code stays self-contained: backend vv1.py + mod1.py, frontend src/pages/vv/.
- 20 Dec 2026 (later): MOD1 passed independent E2E. Phase 3 PAT1 builder-done — patterns per space (3–10, shared from tower / project, one In walkthrough, hide per flat, Needs attention on confirmed models); backend pat1.py plugs into mod1 hooks.
- Dec 2026 (Present 2.0 programme closeout): PAT1 (it95/retest), PROD1 (it97), PDF2 (it98), SYNC1 (it99), PRE1 (it100), SUPA1 (it101; new Supabase project us-east-1, 50 MB/file, Mirror OFF, no existing asset copied), SUPA2 7-day trial (it102; preview only, ends 25 Dec 23:03 IST), CARD1 (it103), PRE3 (it104→105), PRE4 (it106), PRE5 (it107), COPY1 (it108→109), REL1 web release readiness (it110→111; production_pack.md + signoff.md in rel1/), APP3 phone parity (it112→113) — all passed independent E2E. Nothing deployed; Owner publishes. Region decision: keep us-east-1 (media streams through our US server). Next: Owner sign-off + real-phone checklist, then NEON phases 13–17.

- OWNER LIVE FEEDBACK (after the 21 Dec evening deploy; full CTO authority, no questions): MEET3 → [meet3/requirement](meet3/requirement.md) · [journeys](meet3/journeys.md) (Confirm always works, vibe Keep toggle, PDF moved to the family profile) → VBL1 (Vibe boards to live + VB2 finish) → INSP6 (Specific horizontal, False ceiling swap, WoA category search main-first) → VVC3 (Families of Veena Vatika + full profile) → LIVE1 UI finish + HJ book page → APP5 phone/tablet parity → REL3. Plan: [plan_vibe.md](plan_vibe.md).

- 23 Dec 2026: HJ5 Pinterest Sheet 2 DONE (832 jewels; ₹39.85 AI). MEAS1 feet+inches DONE web (it163→164) + mobile (2427419). Not deployed.
- OWNER LIVE FEEDBACK 23 Dec (screenshot from the VV · Olive walkthrough): LIVE3 → [live3/requirement](live3/requirement.md) · [journeys](live3/journeys.md) (walkthrough logo, Home Jewels rows + Show all) → CONT1 → [cont1/requirement](cont1/requirement.md) · [journeys](cont1/journeys.md) (False ceiling, Bedside tables, Beds, Home Jewels quality; ₹1,500 AI cap, CTO).
- 24 Dec 2026: LIVE3 DONE (it165→166, commits 6affb45, cc0ab95). CONT1 DONE (it167→168, 8b3b77f): hides FC Insp 448→245, FC WoA 137→21, Bedside 50→20, Beds 647→304, free HJ 372→296 (all Undo-able); 62 AI concepts published (FC 27, Bedside 28, Bed 7) AI-first in those categories; Owner steer: upper-middle-class, buildable, no repeats. AI spend ₹1,942 (cap raised to ₹2,100 by CTO). Phone app: LIVE3 rows/walkthrough bar not mirrored yet. Not deployed.
- 24 Dec 2026 · DEPLOYED by Owner. OWNER LIVE FEEDBACK: CONF2 → [conf2/requirement](conf2/requirement.md) · [journeys](conf2/journeys.md) (confirm broken on Heart + Summary) → NOTE2 (notes everywhere) → WEB2 (public home page + lock designs/products/flats).
- 24 Dec 2026 · CONF2 DONE (it169→170; 04940ed, 1ebc8c1). NOTE2 DONE (it171→172; cafc743, 3ab556c, 94d4738). WEB2 DONE (it173 7/8 + builder fixture check for favourites/quote; 60a2605, 952da1c). Brand kit contact fields empty in preview — Owner fills live. Quote-link 409 in pod = test write guard (server.py:133), not a live issue. Not deployed. Expo parity pending for LIVE3/CONF2/NOTE2.
- 26 Dec 2026 · BOOK3 DONE (book3-v2: existing profile book redesigned, "New design book" switch ON, classic fallback; 4d98da0, 6336017, 1f9322c; it174). IND3 DONE (flat InDesigns max 20 + COPY1; 6984809; it174 + it175 browser). Not deployed. Pocket1 Design-books list parked in git stash "BOOK3-pocket1-WIP-dropped".
- 28 Dec 2026 · PKG1 DONE (zip pkg1-20261227-b5d396e on Studio → Downloads; private GitHub repo abhishekpushp07-debug/vv-presentation-module). CONF3 DONE (live confirm Refs 415F1A50/6E22AFD4 not reproducible — real VV models absent in preview; confirm hardened to save with skipped parts; Owner-only Studio → Error log; "pattern: null" removed; 0dccfbb; it178 9/9). Not deployed.
- 28 Dec 2026 · APP7 DONE (Expo parity: Confirm control, Notes, InDesign Home ♥/World of Vibes, Home Jewels rows, walkthrough bar; b9ed57d, c9e3a14, 8e6a16d; it179 + it180 — one check failed only because it used a fixture with no rooms; ft-in verified in a separate passing check). Not deployed.
- 29 Dec 2026 · PDFX + FS1 DONE (it181), EDIT1 DONE (it182 + it183). Deployed by Owner.
- 29 Dec 2026 · OWNER: replace InDesign with **Home** — the Owner's own ChatGPT-made design sites (one per model, e.g. OLIVE Colour Studio: 6 spaces × 20 looks, Customise 100 colours × 4 parts, Lock view, finishes) shown inside the presentation as they are, via a pasted link like the walkthrough; our ♥ hearts the final customised design into Heart → Summary → Confirm → PDF. Owner will NOT make or upload pictures; assets come only from his sites. HLINK1 (web) → [hlink1/requirement](hlink1/requirement.md) · [journeys](hlink1/journeys.md) → HLINK2 phone app.
- 29 Dec 2026 · Owner: "Make it 6 phases × 25 pockets, start — you are my CTO, take all decisions." → [plan_home.md](plan_home.md): H1 Foundation → H2 Heart → H3 Summary/Confirm/PDF → H4 TV + polish → H5 Phone app → H6 Live readiness + rollout. hlink1 docs = master spec. H1 → [home1/requirement](home1/requirement.md) · [journeys](home1/journeys.md) — DONE (it184; 7a0934d, 1747757, 846ce2e, 9e9939c, 2e088ce). H2 → [home2/requirement](home2/requirement.md) · [journeys](home2/journeys.md) — DONE (it185; OLIVE live-connected by Owner; tower Home link added). H3 → [home3/requirement](home3/requirement.md) · [journeys](home3/journeys.md) — DONE (iteration_100 report 9 passed; JRN-2277 + real-OLIVE book review carried to H4). H4 → [home4/requirement](home4/requirement.md) · [journeys](home4/journeys.md) — DONE (it186 15/0; incl. Owner feedback: whole page → inside our chrome, Staged rename, Zoom, our room tabs + theme via VV Connect update). H5 phone app → [home5/requirement](home5/requirement.md) · [journeys](home5/journeys.md) — DONE (it187 9/0; real iPhone/Android check pending, Owner). H6 → [home6/requirement](home6/requirement.md) · [journeys](home6/journeys.md) — DONE (it100-home6 10/0 + polish 8ede0c6). GitHub push HELD: repo now public, awaiting Owner. Package pkg1-20261229-8ede0c6 ready.
- 26 Dec 2026 · IND4 DONE (InDesign = Home ♥ per-space boards ≤20 via existing pdf2/pdf1 cutter + World of Vibes; IND3 switched off; eefc02f, db89402, d2a7097; it176 5/5 → it177 8/8). Not deployed.

Pocket mapping: each phase lists the PDF pocket IDs it covers; the builder updates the in-app ledger only for pockets that were actually tested.

## Price calculator research (Dec 2026)
- Livspace offers three calculators: Full home (4 steps: BHK type → house size → rooms → package), Kitchen (shape → measurements → package; Essentials / Premium / Luxe / Build your own), Wardrobe (length → Swing or Sliding → finish → core material → accessories). Packages are picked one at a time; the result is behind a contact form; inputs are generic (no real photos of the result).
- VV does better: all three levels compared side by side, real VV catalogue photos per level, live plan diagram while typing wall lengths, transparent line-item breakdown with included / excluded, result shown without forcing a phone number, saved + shareable + printable, owner-editable versioned rates, Hindi-ready copy, and staff mode that feeds the quotation.
- Level mapping: Minimal = Essentials, Modern = Premium, Royal = Luxury. Existing Ceiling Studio tiers map Premium → Minimal, Luxury → Modern, Platinum → Royal and keep their per-design ₹/sq ft ranges (median lo–hi ≈ 85–155, 405–525, 1,383–1,918).
- Starter market rates (2026, before GST, owner must review): kitchen shutter area laminate ₹1,350–2,200 / acrylic ₹2,000–3,500 / PU ₹2,700–3,600 per sq ft; wardrobe laminate ₹1,000–2,000 / acrylic ₹1,800–2,500 / veneer-PU ₹1,600–3,000 per sq ft, sliding +12 %, loft ₹900–1,400 per sq ft; TV unit ₹900–1,900 per sq ft; countertop granite ₹250–600 / quartz ₹450–1,000 per running ft; paint ₹14–58 per sq ft; gypsum ceiling ₹70–220 per sq ft; branded soft-close hardware +8–14 %; GST 18 %.
- Always state "Indicative estimate — not a quotation. Final price after site measurement."

## UI/UX Rules
- Palette (owner, Dec 2026): NO green. Sky blue ≈ #5AB4E5 (actions, links, focus; tint #CFEAF8), lightest teal ≈ #E6F6F5 (surfaces), baby-pink hint ≈ #FBE6EC / edge #E8A9BC (selected tabs, segments, cards), deep ink navy ≈ #1F2A37 text, warm white ≈ #FCFBF8 background. Refined serif for room/design names; highly legible sans for controls. Replaces the PDF's forest / brass palette.
- Liquid Lucidity v3 (owner, Dec 13 2026) governs all surfaces — see design_system.md v3 + plan_liquid_glass.md.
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
| AI imagery (owner request, Dec 2026) | Generated via Emergent Universal Key (OpenAI GPT Image 1 / Gemini Nano Banana) for editorial boards and 10X concept designs; labelled "AI concept — VV Interio", private until a Designer approves; budget-capped waves | Supersedes the earlier "no paid image generator" note |
| Imagery rule update (owner, Dec 2026) | Livspace / Pinterest / Google images are inspiration only (private vault, never shown to clients) because Indian Copyright Act 1957 s.51/63 forbids commercial reuse; free-licence commercial sources (Unsplash, Pexels, Pixabay, CC-BY with credit, CC0, museum public domain) are allowed with licence + credit recorded | Replaces the CC0-only restriction |
| Free imagery | Only free / CC0 sources (PDF pack, legacy HTML, Openverse, Wikimedia Commons, Poly Haven, ambientCG) | No Pinterest, paid stock or paid image generator |
| Video | YouTube: privacy-enhanced embeds (youtube-nocookie) + oEmbed for title/thumbnail — free, no key; upload from the ERP via YouTube Data API v3 videos.insert with the owner's Google OAuth client (owner's Google Cloud OAuth credentials + channel consent; default Unlisted with embedding allowed) | Paste-link path works without keys; upload stays "Connect YouTube" until the owner provides credentials |
| AI price analysis | Claude Sonnet 5.5 via Emergent Universal Key for product price-band classification + narrative; all totals computed by the deterministic engine | Estimator can override any AI band |
| Heavy work engine (Dec 14 2026) | "VV Engine" outside the website server; Owner prefers Google Cloud Run (Owner's own Google Cloud account + billing) | Approval pending; see vision_startup.md |
| Pinterest (future, S3) | Own pin/board/feed system on the VV database + official Pinterest API import of a user's own boards | Not started |
| Database | MongoDB (platform stack) with unique indexes + idempotency keys replacing the PDF's PostgreSQL suggestion (PDF p.243 allows an existing sound stack) | Money in integer paise; business dates Asia/Kolkata |

- Selection PDF look (owner, Dec 2026): premium and lavish — deep maroon/oxblood + champagne gold on ivory paper, themed by the family's chosen mood board. This dark palette is for the PDF only; the app UI stays light (sky blue / teal / baby pink).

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
