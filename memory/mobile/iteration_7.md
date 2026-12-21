# Mobile iteration 7 — APP6
- New: src/brand.tsx, src/backstack.tsx, src/hj4.tsx, app/(staff)/studio/home-jewels.tsx. Dependency: expo-document-picker ~58.0.5.
- Back model: every drill-down / viewer calls useBackLevel(open, close); Present uses usePreventRemove(!leaving, …) → popLevel() or "Leave the meeting?". Explicit Profile / End / Done buttons call leave(home) (no prompt). Browser back works in the preview only after in-app navigation into the meeting.
- Inspiration: the Present sticky slot holds the section tabs + the section's category bar (Inspiration provides an inner ScrollCtx whose setSticky feeds the bar).
- HJ4 pickers keep originals (quality 1, preferredAssetRepresentationMode Current) so sha/phash duplicate checks work; PDFs via DocumentPicker.
- Known gaps: iOS swipe-back and Android hardware back not tried on a device (web preview browser back used); uitest jewels never show in the meeting chapter by server design; fake-store pictures don't render (test-only); PDF review took ~148 s on preview (server-side reader); app icon/splash only take effect on the next native build. Web curation tabs (Categories, Review queue …) are not mirrored — only Upload.
