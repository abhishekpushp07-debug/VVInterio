# EXP6 journeys

- id: JRN-1270
  steps: Open the preview Experience walk view at 390 × 740, hold the joystick, rotate to 740 × 390.
  expected: Movement stops; an old pointer move does nothing; a new drag moves.
- id: JRN-1271
  steps: Open Help while walking; scroll instructions, use arrow keys, press Escape.
  expected: Guide pauses, joystick centres, Help closes, focus returns to the Help button.
- id: JRN-1272
  steps: Check walk and model views at 480/568/640/740 × 220 and 230 with a 34 px bottom inset.
  expected: No overlap; room picker centre reachable; every control ≥ 44 × 44 px.
- id: JRN-1273
  steps: Read the Marine import report.
  expected: 61 manifest files listed with stored / failed; every stored file's sha256 matches; failures named with reason.
- id: JRN-1274
  steps: Request a .glb and the film with a Range header.
  expected: 206 with the requested bytes, correct MIME, ETag and cache headers.
- id: JRN-1275
  steps: Open /experience/marine in preview.
  expected: 360, guided walk, plan, gallery and film load from VV's own route (no chatgpt.site requests); first 360 within 6 s.
- id: JRN-1276
  steps: Check production settings and Present for a family.
  expected: Production mediaBase empty; Present, tour links and families unchanged.
- id: JRN-1277
  steps: Open /app/memory/product/exp/reply_006.md.
  expected: Revision, merged files, checks, skips, failures; local vs integrated vs real-Android separated; media origin details.
