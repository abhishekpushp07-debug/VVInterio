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
