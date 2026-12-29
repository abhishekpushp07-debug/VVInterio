# Mobile commit log (VV Studio staff app, /app/mobile)

## Iteration 1 — APP1 staff app MVP (JRN-790..801)
- **Commit**: 8f8a7966668e03009eb715af72a2c3316ac7e734 (HEAD when the work started; mobile changes are uncommitted on top of it until the platform auto-commit)
- **Date**: 2026-12-16T23:33Z
- **Changes**:
  - Email/password sign-in (Bearer session JWT in SecureStore, /auth/me on start), fixed "Email or password is not right" message
  - Families list (search name/phone/flat, status segments, archived toggle, paid label for Owner/Consultant only, Present per card)
  - Family profile with tabs: Home & rooms, Measurements, Documents, Designs, Quotation (Owner/Consultant/Estimator), Deal & payments (Owner/Consultant), Timeline + meeting note
  - Site measurement form (ft-in L×W×H per room, camera/gallery photos → /cus/families/{fid}/docs, offline message keeps values)
  - Light Present: six chapters, Designs + Room by room with Product sizes / Spacing (SPACE1), Colours, Choose items, Summary; staff menu (Share, Meeting note); End meeting summary. No prices requested or rendered
  - Films & walkthroughs per family flat (/your-flat), FM1 library (Owner/Designer), player: native expo-video for film files (seek ±10 s), in-app WebView for walkthroughs + YouTube embeds
  - FM5 share sheet: create link, wa.me/?text= hand-off, copy, revoke
- **Files modified**: mobile/app/_layout.tsx, app/index.tsx, app/signin.tsx, app/(staff)/_layout.tsx, app/(staff)/families/index.tsx, app/(staff)/families/[id]/{index,measure,films}.tsx, app/(staff)/present/[sid].tsx, app/(staff)/library.tsx, app/(staff)/player.tsx, src/{api,auth,format,ui,toast,screen,sheets,files,family,AuthImage,MediaList,FilmPlayer,WebFrame,WebFrame.web,Splash,theme}.ts(x), src/profile/*, src/present/*, app.json (camera/photo permissions + expo-image-picker/expo-video plugins), package.json/yarn.lock (yarn add)
- **Web files referenced**: frontend/src/lib/{api,auth}.js(x), pages/SignIn.jsx, StaffRoutes.jsx, pages/p5/{Families,Present,Stage,YourFlat}.jsx, components/cus/{ProfileSections,Money,Quotation}.jsx, components/meeting/{ShareNote,StaffMenu,Cinema}.jsx, components/space/Space.jsx, components/fm1/Walkthrough.jsx, components/fit.jsx, pages/p6/{InDesignChapter,FitViews,common}.jsx, pages/p7/{ColoursChapter,ReviewChapter}.jsx, pages/fm1/MediaHub.jsx, components/sim/RoomsEditor.jsx

## Iteration 2 — APP2a catch-up (Inspiration, book, Home vibe, site photos)
- **Commit**: 4d528f33d54b823d328775b4e9a1cd30c5ad599a (HEAD at the end of the work; mobile changes sit on top until the platform auto-commit)
- **Date**: 2026-12-18T05:55Z
- **Changes**:
  - Present chapters now Welcome · Your home · Designs · Inspiration · Colours · Choose items · Summary (REQ-1500)
  - A1 Inspiration chapter: Specific (grouped room → category, provenance), Inspirational (pool, All/Boards/Pictures, Category/Room/Style/Level chips, search, Show more), World of Aesthetics (boards by room); full-screen ZoomViewer (swipe, pinch, double-tap, ± buttons); hearts with the exact web payloads; "Couldn't save — try again" on failure
  - A2 Summary = BOOK1 reader (paging list, dots, prev/next, List view toggle → old Summary), failure state with Try again / See the list, Share the book (POST /families/{fid}/shares → wa.me), Download PDF (Bearer download → share sheet / blob tab)
  - A3 Home vibe card on each design (GET /vibe/best-all by style_id), tall poster viewer with vertical scroll, zoom, credits (/vibe/boards/{id}); "See the whole home" in board viewers via /vibe/codes + /vibe/by-board/{code}
  - A4 Site photos: Projects → Towers → Flats (/meetings/...), Specific pictures per project/tower/flat (/spec/{kind}/{pid}), uploader for Owner/Designer (JPEG ≤3000 px via expo-image-manipulator, multipart `files` + category_id/room_id/level/caption, unique names, retry de-dupes by name), read-only note for other roles
- **Files modified/added**: app/(staff)/present/[sid].tsx, app/(staff)/families/index.tsx (Site photos menu), app/(staff)/sites/{index,[id],tower/[id]}.tsx, app/(staff)/spec/[kind]/[pid].tsx, src/insp/{hearts.ts,TileGrid,SpecificTab,Pool,Inspiration}.tsx, src/book/Book.tsx, src/vibe.tsx, src/ZoomViewer.tsx, src/spec/{Uploader,Sites}.tsx, src/present/Designs.tsx, src/files.ts (pickAssets), src/api.ts (upload field name), package.json (expo-image-manipulator)
- **Web files referenced**: pages/p5/Stage.jsx, pages/insp2/{InspirationChapter,SpecificTab,SpecViewer,WoaInMeeting,specGroups}.js(x), pages/pool1/PoolTab.jsx, pages/insp1/{BoardGallery,PresentInspiration}.jsx, pages/book1/{BookChapter,BookReader,BookPage}.jsx, pages/vibe1/HomeVibe.jsx, pages/p6/InDesignChapter.jsx, components/spec1/{SpecUploader,SpecificPanel,TagSelects}.jsx

## Iteration 3 — APP2a follow-up (REQ-1523 / JRN-1118, chapter chip tap)
- **Commit**: 3ab7905f5f6705f85d905498956226137585defa (HEAD at the end of the work)
- **Date**: 2026-12-18T06:17:59Z
- **Changes**:
  - src/auth.tsx: SITE_READ_ROLES (Owner, Consultant, Front desk, Designer — the backend's families.py `front` roles) / SITE_EDIT_ROLES (Owner, Designer); canReadSites / canEditSites
  - Families menu hides "Site photos" unless canReadSites(role); /sites, /sites/*, /spec/* show a calm "Not available for your role" card (no API call, no 403 banner) for Estimator, Publisher, finance roles
  - Spec place screen uses canEditSites for the uploader (unchanged behaviour for Owner/Designer, read-only for Consultant/Front desk)
  - Seg chips (chapter bar and every chip row): tap selects on onPress, plus a release fallback when a few px of drift made the horizontal scroller cancel the press (no double fire, a real drag still scrolls); aria-selected exposed
  - Present go(): latest tap wins (late PATCH answers can't revert the chapter)
- **Files modified**: src/auth.tsx, src/ui.tsx, src/spec/Sites.tsx, app/(staff)/families/index.tsx, app/(staff)/spec/[kind]/[pid].tsx, app/(staff)/present/[sid].tsx

## Iteration 3 — APP3 Present 2.0 parity + Site camera
- **Commit**: ef0702a
- **Date**: 2026-12-18T23:29Z
- **Changes**: New Present chapter set (Welcome/Your home/InDesign/Inspiration/Choose items/Summary); InDesign sub-tabs with universal cards, viewer, CARD1 heart sheet + Replaced·Undo; Inspiration Pattern/Specific/Inspirational/WoA; Choose items hub with Options deep-link, Confirm sheet, version badge, PDF book; Summary picks + book; Site camera (Owner/Designer) to PAT1/PROD1 multipart with JPEG conversion and Retry; WebFrame onError.
- **Files modified**: app/(staff)/present/[sid].tsx, app/(staff)/camera.tsx, app/(staff)/families/index.tsx, src/p2/{cards,views,meeting}.tsx, src/WebFrame(.web).tsx, src/spec/Sites.tsx, src/toast.tsx, yarn.lock
- **Web files referenced**: frontend/src/present2/{Welcome,HomeDetails,InDesignShell,InspirationShell,InspoBrowse,PicksStrip,VvSummary}.jsx, present2/cards/{Card,CardGrid,HeartSheet}.jsx, pages/p5/{Present,Stage}.jsx

## Iteration 3.1 — APP3 fix round 1 (iteration_112 report)
- **Commit**: 313316c
- **Date**: 2026-12-18T23:39Z
- **Changes**: Options saves origin space/category; Back to Choose items scrolls the hub so that space is at the top (onLayout of hub + space, scrollTo once). Hub and Summary cards use fixed column widths (1 col <700, 2 cols ≥700, 3 cols ≥1100), so a lone card keeps the column width.
- **Files modified**: app/(staff)/present/[sid].tsx, src/p2/meeting.tsx
- **Web files referenced**: none new

## Iteration 4 — TST1 REQ-2016 image burst fix
- **Commit**: 6559079
- **Date**: 2026-12-19T08:11Z
- **Changes**: AuthImage gains a lazy mode for grid images. It loads only within 600 px of the scroll view (IntersectionObserver on web) and goes through a shared queue (6 in flight, 80 ms between starts, 3 s pause after any failure). It retries once after 1.5 s and then shows a calm placeholder icon. On web, fetched media stays as blob URLs for the session (LRU 800), so reopening a tab sends no media requests. Used by the p2 CardTile, the insp TileGrid and Home Vibe cards; viewers and heroes stay eager.
- **Root cause found**: the preview ingress answers bursts with 429 on the CORS preflight (no ACAO header), which shows up as CORS / ERR_FAILED. Concurrency alone was not enough; total volume and pace mattered.
- **Files modified**: src/AuthImage.tsx, src/p2/cards.tsx, src/insp/TileGrid.tsx, src/vibe.tsx

## Iteration 5 — APP4a (Phase 23a): parity with web phases 13–21
- **Commits**: 7650bcc, a2a92b3
- **Date**: 2026-12-20T04:19Z
- **Changes**: Families | Customers tabs. VV Customers list (search, tower/stage filters, Add customer with the duplicate-phone notice + Open) and profile (Present with flat chooser, phone, stage, next step, members, flats connect/unlink with Move here? + Undo, meetings, hearts, book versions PDF share, notes & contact log, attachments; view-only + masked for Designer/Estimator). VV meeting bar (56 pt) and End/Profile back to the profile via dismissTo. GAL1 Your home gallery player (swipe/arrows/thumbs, ±3 prefetch, tap → CARD1 heart sheet with the room), 2D plan pages (zoom, full-screen pinch, pages) and 3D GLB (lazy model-viewer web view, Reset, fallback). IND2 classic InDesign with one ♥ → room picker sheet + Undo, last room remembered, earlier Love/Maybe. INSP5 columns (Pattern 1/2, others 2/3–4), card copies ?w=480|960, viewer ±3 prefetch, WoA sticky aisle chips. HRT1 Heart chapter (counts, Default/Not chosen, remove/move with Undo, Replace prompt, Choose/Change deep links + Back to Heart scroll, older-family note, VV tools). BOOK2 Summary (Your choices, Preview book with Draft mark, Download draft PDF, Book options, confirmed book + PDF), ConfirmSheet with "leave out".
- **Files**: app/(staff)/customers/{index,[id]}.tsx, app/(staff)/present/[sid].tsx, app/(staff)/families/index.tsx, src/vv/parts.tsx, src/p2/{home,heart,OrbitFrame,OrbitFrame.web,orbitHtml}.tsx/ts, src/p2/{cards,views,meeting}.tsx, src/AuthImage.tsx (prefetch + shared blob cache), src/ZoomViewer.tsx (±3), src/book/Book.tsx (Reader export, selections page, Draft mark), src/files.ts (sharePdf)
- **Web files referenced**: pages/vv/{VvCustomers,VvCustomer,custParts,custMeet,VvMeet}.jsx, pages/p5/{Present,Stage}.jsx, present2/{GalleryHome,PlansInline,RoomHeart,HomeDetails,InDesignShell,HeartHub,VvSummary,BookDraft,ChooseHub,InspoBrowse}.jsx, pages/p6/InDesignChapter.jsx, pages/book1/{BookPage,BookReader}.jsx, lib/imageCache.js

## Iteration 6 — APP4b (Phase 23b): Home Jewels + Room complete
- **Commit**: b48be9e
- **Date**: 2026-12-20T05:34Z
- **Changes**:
  - New "Home Jewels" chapter (label "Jewels" under 600 pt), between Inspiration and Heart. It shows only when `/hj3/settings` show_chapter is on, or when the meeting is already on that chapter.
  - JewelStore reads `/hj3/{sid}/store?room=`: room chips + Whole home, hero line, aisles ("Goes with your pattern" first) as horizontal rows (phone ≥180 pt, tablet 290 pt), and a Grid toggle.
  - Filters (style, material, colour, placement, size) open as bottom sheets, with Clear and "Nothing matches — Clear filters".
  - The viewer shows the title, description and credit, with ±3 prefetch.
  - ♥ uses the CARD1 HeartSheet (room on screen preselected, kind `jewel`, several per room) with a 10 s Undo, plus the "Your jewels" tray.
  - Heart: a Home Jewels slot per room and the link "See Home Jewels for <Room>".
  - The api() wrapper exposes `setCompleteListener`; Present shows "<Room> is complete — see Home Jewels for <Room>" once per room per meeting.
  - Customers with no ?project= finds the VV projects that have customers (/meetings/projects, then /vv/customers per project): it opens the only one, or shows "Which project?" (Estimator keeps the server default).
- **Files modified**: src/p2/jewels.tsx (new), src/p2/heart.tsx, src/api.ts, src/ZoomViewer.tsx, app/(staff)/present/[sid].tsx, app/(staff)/customers/index.tsx
- **Web files referenced**: present2/JewelStore.jsx, present2/HeartHub.jsx, pages/p5/Present.jsx, backend hj3.py / book2.py (read only)

## Iteration 6 — APP5 (VVC3 · MEET3 · Vibe Board · INSP6 · GAL2/SEL1/LIVE1 · NOTE1/DRM1)
- **Commit**: 2168d83 (pockets: f54d5cc VVC3 confirmed toast, 23221df MEET3, c18b143 Vibe Board, d256e89 INSP6, 93f4f71 GAL2/SEL1/LIVE1/NOTE1/DRM1, 2168d83 TopBar)
- **Date**: 2026-12-21T17:44Z
- **Changes**: "Families of Veena Vatika"; profile folds in web order with Confirmed selections (Create PDF / Download / Share / Make again, PDF ready toast), payments with GST + receipts, Front desk sees no money/agreement; meeting Confirm with no selection, no PDF in meeting while switch OFF, Summary room plan + Products-from-the-vibe Keep switches + Final confirmation; Vibe Board (N vibes, chips/search, grouped rows N looks, Show All every look, detail + look switcher, Use this vibe + Undo); INSP6 category bar on Specific/Inspirational/WoA, WoA synonym search; GAL2 full-screen gallery + importing wait; SEL1 plan strip in Heart; NOTE1 notes/remarks; DRM1 Upload your dream (pictures); LIVE1 missing-picture tiles + staff Re-upload with Undo.
- **Files modified**: mobile/src/vv/confirmed.tsx, mobile/src/profile/Money.tsx, mobile/app/(staff)/customers/[id].tsx, mobile/app/(staff)/customers/index.tsx, mobile/src/p2/{heart,views,vibe,home,notes,dream}.tsx, mobile/src/catsearch.ts, mobile/src/AuthImage.tsx, mobile/src/screen.tsx, mobile/app/(staff)/present/[sid].tsx
- **Web files referenced**: pages/vv/VvCustomer.jsx, components/cus/{ConfirmedSelections,Money}.jsx, present2/{ChooseHub,HeartHub,BookDraft,RoomPlan,InDesignShell,InspoBrowse,HomeDetails,GalleryHome}.jsx, present2/vibe/*, present2/notes/*, present2/dream/*, lib/catsearch.js, components/SafeImg.jsx

## Iteration 7 — APP6 (LIVE2 logo/session/navigation + HJ4 upload)
- **Commit**: 8994ee8 (8994ee8 main APP6 commit)
- **Date**: 2026-12-21T22:07Z
- **Changes**: BrandLogo/BrandMark from /api/public/brand (sign-in, staff home, meeting Welcome; mark in TopBar + meeting header); icon/adaptive-icon/splash/favicon regenerated from the mark; api.ts lost-handler (network/5xx → "Connection lost · Retry", only 401 signs out, startup keeps cached session on 5xx), errWithRef + ApiError.reference; double-tap-safe login; src/backstack.tsx (useBackLevel / popLevel / Crumbs) + usePreventRemove in Present → one level per back, "Leave the meeting?" Stay/Leave → profile; sticky Inspiration tabs (+ category bar) via nested ScrollCtx; crumbs on WoA/Inspirational room/category (row title opens a category), Vibe Show All/detail, Home Jewels filter/grid; ZoomViewer + gallery full screen top-left "‹ Back"; Studio → Home Jewels route with HJ4 switch, Upload (camera / library multi / PDF via expo-document-picker), picture cards, PDF review grid, My uploads edit/undo/restore.
- **Files modified**: mobile/src/{brand,backstack,hj4,api,auth,screen,ZoomViewer}.tsx/.ts, mobile/src/p2/{views,vibe,jewels,home,meeting}.tsx, mobile/app/signin.tsx, mobile/app/(staff)/families/index.tsx, mobile/app/(staff)/present/[sid].tsx, mobile/app/(staff)/studio/home-jewels.tsx, mobile/assets/images/{icon,adaptive-icon,splash-image,favicon}.png, package.json (expo-document-picker ~58.0.5)
- **Web files referenced**: lib/api.js, lib/auth.jsx, components/BrandLogo.jsx, present2/backstack.jsx, present2/InspoBrowse.jsx, present2/JewelStore.jsx, present2/vibe/{ShowAll,BoardDetail}.jsx, pages/p5/Present.jsx, pages/hj1/HomeJewels.jsx, pages/hj4/*

## Iteration 8 — MEAS1 feet + inches parity
- **Commit**: 2427419
- **Date**: 2026-12-23T10:18Z
- **Changes**: src/components/FtIn.tsx shared (keyboardType decimal-pad, decimal inches, inches ≥12 roll into feet on blur); src/format.ts gains decimal() + rollIn() next to split/join/ftin; measure.tsx uses it (local FtIn + num removed, stored value still join() decimal ft); chapters.tsx / Designs.tsx show ftin() (15′ 6″, 14′) instead of "L × W ft". Quotation.tsx shows no lengths (qty in sq ft / rft / nos) — unchanged.
- **Files modified**: mobile/src/components/FtIn.tsx, mobile/src/format.ts, mobile/app/(staff)/families/[id]/measure.tsx, mobile/src/present/chapters.tsx, mobile/src/present/Designs.tsx
- **Web files referenced**: frontend/src/lib/ftin.js, frontend/src/components/FtIn.jsx

## Iteration 8 — APP7 (CONF2/CONF3 Confirm, NOTE2 notes, IND4 Home ♥, LIVE3 Home Jewels)
- **Commit**: b9ed57d, c9e3a14
- **Date**: 2026-12-27T21:52:19Z
- **Changes**: shared ConfirmControl on Heart + Summary (all 5 states, Heart → Summary after confirm); NOTE2 shared meeting store, Notes · N sheet with room chips/30×500/Undo/Retry, item notes + Keep/Delete, Summary "What the family said"; InDesign Home ♥ rows + board viewer (direct heart, notes, prev/next, zoom, TV) and World of Vibes tab; Home Jewels category rows + Show all grid + crumbs, walkthrough bar (logo · project · tower · Not loading?)
- **Files modified**: mobile/src/p2/notes2.tsx (new), mobile/src/p2/homeboards.tsx (new), mobile/src/p2/heart.tsx, views.tsx, jewels.tsx, meeting.tsx, mobile/app/(staff)/present/[sid].tsx
- **Web files referenced**: present2/ChooseHub.jsx, HeartHub.jsx, VibeBoard.jsx, vibe/HomeBoards.jsx, RoomHeart.jsx, Welcome.jsx, notes/*, pages/p5/Present.jsx

## Iteration 9 — HOME H5 (Home chapter on the phone)
- **Commits**: c7f33b9, ed21e08, 27d2a6d, 45696c2, 8528836, 267707f, 2587a8f
- **Date**: 2026-12-29T20:07:57Z
- **Changes**: chapters Welcome · Staged · Home · … with InDesign behind the Owner switch; host-page WebView bridge (site framed in an iframe; origin + schema checked twice; capture/open/theme in); Home stage inside our chrome (room tabs row, action row Notes/Zoom/♥/Full screen, theme, kept alive, 15 s/offline covers); ♥ capture via /home2 (6 s + Ref, Which space, Saved for, Remove/Undo, note, one save in flight, screenshot fallback with HEIC→JPG); Zoom → ZoomViewer + TV zoom; TV tv-state queue; Heart/Summary Home designs + Open in Home; staff read-only Home link; back closes newest layer
- **Files**: mobile/src/home/{connect.ts,HomeFrame.tsx,HomeFrame.web.tsx,HomeHeart.tsx,HomeStage.tsx,HomeExtras.tsx}, mobile/src/p2/{heart.tsx,notes2.tsx}, mobile/app/(staff)/present/[sid].tsx
- **Web files referenced**: frontend/src/home/vvConnect.js, present2/home/{HomeStage,HomeHeart,HomeZoom,HomeExtras,problem}.jsx, pages/p5/{Present,Stage}.jsx, present2/{HeartHub,BookDraft}.jsx
