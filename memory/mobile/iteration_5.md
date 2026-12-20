# Mobile iteration 5 — APP4a (Phase 23a)

See the commit_log entry "Iteration 5" for the file list. This file covers decisions and status.

## Web → mobile mapping
- `/vv/customers`, `/vv/customers/:id` → `app/(staff)/customers/index.tsx`, `[id].tsx`. The project comes from `?project=`; the default is the server's main project.
- The VvMeet wrapper → the Present screen detects `family.project_scope` and calls `/vv/meet/{sid}`. It then shows the red VV bar and uses `router.dismissTo(profile)` for End and Profile.
- "Choose items" (ChooseHub) → replaced by the HRT1 Heart (`src/p2/heart.tsx` HeartHub). Chapter key `customise`, label "Heart". The Confirm sheet now shows "leave out".
- Summary → `Summary3`: HRT1 "Your choices", the BOOK2 draft (`/book2/{sid}/book`, `draft.pdf`, options) and the confirmed book (`/card1/{sid}/versions/{n}` + pdf).
- Your home → `Home3`: `/present2/{sid}/gallery` player. If the model has no imported photos, it falls back to the APP3 Home2 with the walkthrough gallery. Plans come from `/present2/{sid}/plans` (2D pages, 3D GLB).
- Classic vs card InDesign follows `/studio/settings/indesign-view`. Classic keeps the card1 card grids, but ♥ opens the IND2 room picker. Earlier Love/Maybe comes from `/families/{fid}/indesign` styles (current theme only).

## Verified in the Expo web preview (390×844, 1024×768)
- Front desk: phone search and flat search, tower and stage filters, duplicate-phone notice → Open.
- Two-flat Present opens Olive and Pearl correctly (0.8 s). End returns to a single profile with the meeting listed.
- Designer: view-only, phone masked, no edit buttons.
- Gallery swap ≤82 ms warm, `contain`. Heart sheet room prefilled; save + chip; that gallery heart was removed afterwards.
- 2D pages and zoom, full-screen viewer; 3D model loads in about 2 s, Reset works.
- IND2 picker preselects the card's room; ♥ Master bedroom + Undo on the HRT1 Older family; Love/Maybe shown.
- INSP5 widths: phone Pattern 356 / others 172; tablet Pattern 489 / others 322. All `?w=480`. Viewer ±3: phone ≤68 ms, tablet ≤135 ms.
- Heart: counts, chips, Change → Inspiration → Back to Heart scrolls to the room; remove and move + Undo.
- Summary: Draft mark on 11 pages, draft PDF 12.5 MB downloaded, Book options. Confirm sheet missing list + "leave out: Closing" (option restored; **no version confirmed**). No ₹.

## Known / not verified
- Replace prompt (409) is built but was not triggered: the HRT1 fixture had no conflicting pick.
- The Confirm-anyway path and "Download book shares the confirmed PDF" were not run, to avoid freezing a new version on BOOK2 C.
- Old fixture sessions R (985f82a71102), d78e368963b1 and a07f2fd7ccff now return 404, and project COPY1 is gone (reseeded by another builder). The Marine walkthrough was checked on HRT1 VV A instead. Site camera only listed projects.
- Native-only items are listed in app3/real_phone_checklist.md, items 16–25.

## Dependencies
- None added. react-native-webview, expo-image, expo-sharing and expo-file-system were already present.
- The 3D viewer loads model-viewer 3.5.0 from ajax.googleapis.com inside the web view.
