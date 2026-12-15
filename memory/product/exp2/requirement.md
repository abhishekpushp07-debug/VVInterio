# EXP2 — Marine rev 02: acceptance register + v2 rehearsal + report 002 (preview only)

Source of truth: the Experience team's 21-page brief "Marine_Emergent_Brief.pdf" (rev 02, 16 Dec 2026), staged at `/tmp/marine/rev2/brief.pdf` and text at `/tmp/marine/rev2/brief.txt`. Pages 1–6 are owner instructions; pages 7–21 are the acceptance register: 250 pockets in 10 phases (157 NOW, 85 MEDIA, 8 PLAN). Builds on EXP1 (iteration_35 13/13 + polish).

## Owner-approved deltas vs EXP1 (must change)
- REQ-1074 [always] The system shall resolve every media file as `mediaBase + "/marine/" + filename` exactly once (brief 2.1). It shall accept only an HTTPS library root, with no query, fragment or credentials, and trailing slashes stripped. Same-site `/path` values are no longer accepted.
- REQ-1075 [always] The system shall treat a missing, loading, unknown or invalid release value as Off, and the viewer's missing-value default shall be Off, not Marine (brief 1.4).
- REQ-1076 [always] The system shall keep preview and live release settings separate; nothing written in preview can enable production (brief 1.4).
- REQ-1077 [state] While mediaBase is empty or invalid, the system shall make zero heavy-media requests. It shall keep the overview, room list, dimensions, clean drawing, measurement and pin switches, editor and local export usable, show "This view is being prepared. Please check back soon." only where a remote asset is required, and never auto-retry in a loop (brief 2.2).
- REQ-1078 [always] The system shall serve `/experience/plan/*.svg` and `/experience/thumbs/*.jpg` as static files before the SPA route fallback.

## Work
- Run all 157 NOW pockets and mark each pass / fail / blocked with evidence.
  - Emulation is labelled as emulation; physical-device and hosted-playback evidence is never simulated.
  - The 85 MEDIA pockets stay pending.
  - The 8 PLAN pockets are written as proposals only.
- Assignment proofs (brief p5) on a disposable fixture database or by read-only comparison, never on VV data:
  - one asset in many places, with inheritance through society / tower / flat type;
  - additions, exclusions and restore;
  - Minimal / Modern / Luxe / General isolation;
  - whole collection vs single item.
  - Report the real current behaviour.
- In-memory import rehearsal (brief 5.4), with no database writes:
  - an empty fixture gives 41 new assets;
  - a replay gives 0 changes;
  - a new version of one night variant gives 1 change, with assignments kept and the old version retained;
  - a duplicate id, a checksum mismatch, a conflicting revision and a missing roomId are each rejected.
  - **Blocker:** the v2 manifest and JSON Schema have not been supplied, only the v1 manifest at `/tmp/marine/x/manifest.json`. Run the rehearsal on a provisional v2 built from v1, clearly labelled "provisional", and list exactly what the real v2 must contain.
- Write the 10-point report (brief 3.3) and reply 002 (brief 6.5) to `/app/memory/product/exp2/reply_002.md`. Redact personal data. Use the message format from brief 6.3.

## Unchanged
Present, ERP, Families, auth, payments, booking, existing APIs, asset assignments, the meeting PDF workflow, the design system and production all stay unchanged. No media uploads, `/api/experience` routes, AWS, DNS or GitHub writes.
