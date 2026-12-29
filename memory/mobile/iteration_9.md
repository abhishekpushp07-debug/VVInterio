# Iteration 9 — HOME H5
See /app/memory/product/home5/tester_facts.md (how it works, test ids, checks, real-device checklist).
- New module src/home/: connect.ts (readMsg/readHost, THEME, hostHtml, homeProblem), HomeFrame(.web).tsx (host-page WebView / srcdoc frame), HomeStage.tsx, HomeHeart.tsx, HomeExtras.tsx.
- Present route: CHAPTERS incl. home ("Staged" label for flat); chapters filtered by /home1/meetings (indesign switch, home link + flat); ScrollView hidden on the Home page; HomeStage mounted for the whole meeting.
- No new dependencies (react-native-webview, netinfo, image-picker, image-manipulator, file-system were already installed).
- Known gaps: real iPhone/Android not tried (WebView iframe postMessage, injectJavaScript, HEIC conversion, hardware back); the phone has no model page, so the read-only Home link sits in the meeting staff menu.
