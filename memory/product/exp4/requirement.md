# EXP4 — Marine 004 + 005: viewer readability, camera and short-screen fixes (preview only, after QA1)

## Source
Staged at `/tmp/marine/m005/` and SHA-checked:
- `m005.txt`: the 005 PDF text
- `s/x004/`: 004 archive with START_HERE.txt, readability.css, camera.diff and the PDF
- `s/x005/`: short.css, observations.json, READ_FIRST.txt
- `s/CHECKPOINT.md`: the Studio 007 owner checkpoint

Do not copy `s/review/` or `s/original/` over the integrated build; they are only a baseline. `k/` (Website Kit 01) is for a future separate website and is not integrated.

## Requirements
- REQ-1092 [always] The system shall start EXP4 only after QA1 is green and a preview checkpoint is saved.
- REQ-1093 [always] The system shall review the 004 changes first (doorway/camera.diff and plan-text readability.css), skip anything already present, and merge by inspection, one change at a time.
- REQ-1094 [always] The system shall append `short.css` once to `experience/centre.css`, after the scoped viewer rules, with these effects:
  - the zoom buttons move away from Plan and Enter;
  - long room labels wrap;
  - when the 3D stage is ≤630 × 330 px, the picker shows the room name alone;
  - dimensions stay on the plan.
- REQ-1095 [unwanted] If no PDF exists, then the system shall render a disabled button. If no Furnished image exists, then the system shall keep the pending panel and omit its SVG image. In both cases there is no empty href or src, no self-navigation and no request. Inspect the React stack for both warnings; if they are already clean, leave the code alone.
- REQ-1096 [always] The system shall keep mediaBase empty and live Off, with no uploads, Present changes, assignment changes or shared-settings edits. Roll back only the specific change that fails.

## Verify (emulated, labelled as such)
- **Screen sizes:** 568×285 and 568×320, each with bottom insets of 0, 20 and 34 px.
- **Rotation:** between 390×844 and 844×390.
- **Rooms:** every room, especially the longest names.
- **Text size:** 100%, 150% and 200%.
- **Controls:** joystick, zoom, reset, Plan, Enter, Pause and Resume. Use a local fixture for the model and walk, or mark them pending the host.
- **Report:** the preview revision, changed files, warnings, skips and rollback point. Keep the six groups separate (147 + 1 + 9 + 85 + 8 + 125 = 375). Report B stays held.
- **Reply file:** write `/app/memory/product/exp4/reply_005.md` in the reply_003 format.
