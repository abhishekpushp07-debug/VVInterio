# HOME programme — 6 phases × 25 pockets (Owner, 29 Dec 2026: "Make it 6 phases 25 pockets each, start. You are my CTO.")

Master spec, the single home of every REQ, Q and JRN for the web: [hlink1/requirement.md](hlink1/requirement.md) · [hlink1/journeys.md](hlink1/journeys.md).
Each phase gets its own `home<N>/requirement.md` + `journeys.md` right before kickoff. Those files name the REQ/JRN ids they deliver and add only what is new.

Golden rules for every pocket:
- Small, isolated and reversible: one commit per pocket or per tight group.
- Never break InDesign, Patterns, Vibe Board, hearts, Confirm, versions, PDFs, shares, TV, Copy, Error log or Book health.
- Frozen versions and PDFs are never rewritten.
- Media goes to object storage only; no Base64 in Mongo.
- No paid AI. HJ5 stays OFF (`/tmp/hj5.stop`). Nothing is deployed by us.

## H1 · Foundation: hide InDesign, Home link, Home chapter (view) — REQ-3028–3049
1. Read-only audit: InDesign chapter render path, Live setup switches, walkthrough link storage, model page layout, pack resolver, TV sync → `home1/audit.md`
2. Owner switch "InDesign in meeting" (backend setting, default OFF)
3. Present hides InDesign while OFF (chapter list only; IND4 code untouched)
4. Live setup toggle UI
5. Proof: switch OFF→ON restores InDesign exactly; data counts unchanged
6. Home link store per VV model (url, origin, by, at, history)
7. Validation: https only, normalise, length cap, plain error copy
8. Roles: Owner/Designer write; others 403
9. Edit / Delete / Undo / 30-day History via EDIT1 ItemActions
10. Model page "Home link" box next to walkthrough links
11. "Copy instruction" (single source constant = requirement text)
12. Connected check: hidden frame handshake, 10 s, statuses
13. Save the check result (connected, spaces, checked_at)
14. Space matching: auto-match by name + dropdown override, saved per model
15. TEST-ONLY T-site (synthetic, VV Connect v1 exact) + fixtures A/B/C + no-flat
16. Pack resolver: model Home link → meeting payload (mod1 hook)
17. Home chapter placed where InDesign was; hidden with no link / no flat
18. Home stage: frame fills stage, sandbox rules, no double scroll, 1280/1024/390
19. Message listener: origin check + schema check + current state store
20. Header chrome: "Home · <space> · <look>" from state (our theme)
21. Loading + 15 s timeout + Retry
22. Full screen for Home
23. Backend tests (switch, link CRUD, roles, validation, resolver)
24. Browser checks (OLIVE real link frames; T-site connected; timeout; full screen; layouts)
25. Focused regression (IND4 data, Present chapters, Confirm, PDF smoke) + openapi + commit

## H2 · Heart the final design — REQ-3050–3061, 3067, 3068
1. Audit: heart model (card1/hrt1), notes (NOTE2), Heart page cards
2. Capture request/reply with reqId + 6 s timeout
3. Reply schema validation + tolerant parsing
4. Picture decode/re-encode (Pillow), type/size limits, Ref on refusal
5. Object storage: picture + swatches, sha dedupe
6. "Home design" heart record (space, title, story, link, colours, finishes, refs)
7. Site-space → flat-space mapping at heart time
8. "Which space is this for?" sheet, remembered per model
9. Many designs per space
10. Filled ♥ by link match ("Saved for <space>")
11. Second tap: Remove / Add note
12. Undo toast on remove
13. Idempotency: double tap never makes two
14. ♥ button design (big glass, label, states)
15. Heart page card: picture, name, colour chips, "Finishes (N)"
16. Finishes list sheet with swatches
17. Full-screen view of a hearted picture (shared viewer)
18. "Open in Home" from Heart page
19. Screenshot fallback sheet (JPG/PNG/WebP ≤25 MB, HEIC refused, space, name)
20. Error states with Ref (save fail, offline)
21. Forged-origin + bad-payload safety tests
22. Family share link / client room shows Home designs
23. Backend tests
24. Browser checks (T-site hearts, fallback on OLIVE)
25. Focused regression (other hearts, IND4 board hearts, notes) + commit

## H3 · Into Summary, Confirm, version and PDF — REQ-3062–3066
1. Audit: Summary sections, sel_sig, version builder (pre5), book builders
2. Summary "Home" items per space
3. Confirm fingerprint includes Home designs + their notes
4. Version freeze with own picture copies
5. CONF3 guard: Home part failures recorded as skipped, never block Confirm
6. Profile → Confirmed selections shows Home designs
7. Version-to-version changes list Home designs
8. Design book: room hero = latest Home design (priority rule vs boards/looks)
9. Room section: look name, story, colour chips, finishes with swatches
10. Colours & materials page entries
11. Notes printed
12. Missing picture → "Picture to follow"
13. Classic book listing
14. Plain summary listing
15. Book health includes a Home design sample
16. Deleting a Home link / site down never changes frozen versions/PDFs
17. Edit/Delete of a hearted design after confirm → only the next version changes
18. Version size guard
19. Share/print views consistent
20. Fixture: confirmed family with Home designs
21. Backend tests
22. PDF visual review (page renders) by builder
23. Browser checks
24. Focused regression (PDFX, CONF3, BOOK3)
25. Commit + docs

## H4 · TV + presenter polish — REQ-3069, 3070 + speed/polish
1. Audit: TV state channel
2. TV follows `state.link` (open message / src)
3. TV shows no ♥, note or staff chrome
4. ≤2 s latency + reconnect
5. Keep the frame alive across chapter switches (no reload, state kept)
6. Preload Home when the meeting opens (speed Q-3032)
7. Home step "Notes · N" (NOTE2, files under current space)
8. COPY1: copy Home link + space matches model→model
9. Model page preview thumbnail + "Open site" check
10. Owner insight: "Most hearted looks" per model
11. Tablet landscape / portrait polish
12. Keyboard + Esc + focus
13. Reduced motion
14. Accessibility labels
15. Error log refs for Home
16. Frame-blocked detection message (if a site refuses framing)
17. Offline / slow network message
18. Presenter hint for not-connected sites (staff only)
19. Performance budget check
20. Visual QA 390/768/1024/1280/1920
21. Backend tests
22. Browser checks incl. paired TV
23. Focused regression (TV, other chapters)
24. Docs
25. Commit

## H5 · Phone app parity (Expo, e1_expo_frontend_dev) — F-114
1. Audit Expo meeting chapters + InDesign hide
2. Hide InDesign on phone (same switch)
3. Home chapter WebView
4. Injected bridge: postMessage → app, origin check
5. ♥ capture over the bridge
6. Space mapping + "Which space?"
7. Filled ♥ / Remove / Note
8. Screenshot fallback (image picker)
9. Heart page Home cards
10. Summary items
11. Confirm fingerprint parity
12. Full screen
13. TV follow from phone
14. Open in Home
15. Error states + Refs
16. iOS nested-modal safety
17. Android back button
18. Layout phone/tablet
19. Performance
20. Staff Home link view on the phone (read; edit stays web) 
21. Expo tests
22. Browser/Expo web checks
23. Real-device checklist for the Owner
24. Regression of APP7 features
25. Commit

## H6 · Live readiness + rollout
1. "Test my site" diagnostics on the model page: each VV Connect rule pass/fail
2. Instruction versioning (v1) + tolerant parser for small variations
3. OLIVE connected verification (after the Owner adds VV Connect via ChatGPT)
4. Real OLIVE heart → Confirm → PDF end-to-end
5. Rollout guide for Pearl / Aqua / Marine / Aries / Orion models
6. Studio "How Home works" page (Owner guide)
7. Production pack notes (no new keys/env)
8. PKG1 package + docs update (Home + contract), private GitHub refresh
9. Error log / Book health final checks
10. Security review of the frame + messages
11. Data retention for screenshots
12. Performance check on the live-like build
13–22. Focused release regression by area (Present, Heart, Summary, Confirm, PDF, TV, Copy, EDIT1, IND4 kept, phone)
23. Owner acceptance checklist
24. Handoff notes
25. Final commit
