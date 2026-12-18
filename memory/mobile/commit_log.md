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
