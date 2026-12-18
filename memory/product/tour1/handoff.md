# TOUR1 handoff note: preview media switched to VV's library (18 Dec 2026)

- **Why it changed:** TOUR1 (T1.4) set preview mediaBase to empty, so `/experience/marine` embedded the hosted chatgpt.site tour. That was only because the external host failed the media contract. With EXP6 and EXP6b, VV's own library (`/api/exp/media/marine/<file>`) holds 61/61 files and meets the contract (MIME, Range 206, ETag/304).
- **CTO decision (root):** preview mediaBase is now `https://<preview>/api/exp/media`. The hosted tour link `https://vv-interio-marine.quick-hare-6379.chatgpt.site/` stays stored as a **fallback** only. `site/ExperienceGate.jsx` probes VV's library first, and embeds the hosted tour only if that probe fails or no media base is set.
- **Production:** unchanged (live scope: mode off, empty media base, empty tour link) until deploy.
- **Verified in a real browser session, with no request rewriting:**
  - 360 living room, 3D model and Free walk render with no broken images.
  - The furnished plan shows its camera pins.
  - Both films seek to 1:15 from `Marine-1080p.mp4` and `Marine-720p.mp4`.
  - All 7 Downloads links and the 4 PDF deep links point at `/api/exp/media`.
  - **0 requests to chatgpt.site.**
- **To undo:** in Website settings, clear the Experience media base. The hosted tour embed comes back at once.
