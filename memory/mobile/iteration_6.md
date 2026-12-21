# Mobile iteration 6 — APP5
- Screens/components: src/vv/confirmed.tsx (Confirmed selections), profile folds; src/p2/vibe.tsx (Vibe Board + ShowAll + BoardDetail + UsePicker); src/p2/notes.tsx (NOTE1); src/p2/dream.tsx (DRM1); src/catsearch.ts (INSP6 search); CatBar in views.tsx; GAL2 full screen in home.tsx; PlanStrip/VibeKeep/FinalConfirm in heart.tsx; LIVE1 Missing tile in AuthImage.tsx.
- Mapping decisions: Vibe Board overlays are full-screen Modals; after "Use this vibe" saves, overlays close so the Undo toast (rendered under Modals) is reachable. Specific/WoA category bars live in the Present sticky slot. Meeting PDF switch read from /api/meet3/settings (no book/PDF/versions in meeting when false). Re-upload button has no button role on web to avoid nested <button>.
- Known gaps: DRM1 PDF upload/review is web-only on mobile (pictures only); TV mirror of vibe focus sent via present patch but not checked on a TV; Re-upload not exercised against a real asset (would replace a live picture); no physical-device run.
- Dependencies: none added.
- Evidence: /app/memory/product/app5/shots/ (39 shots, 390 + 820), /app/memory/product/app5/tester_facts.md.
