# Q-1101 Film.Seek — Atelier in the VV `<video>` (Studio → Films & walkthroughs → Play film)

Preview, desktop Chromium, 16 Dec 2026. Seek → playback resumed (`timeupdate` with readyState ≥ 3):

| Trial | Seek to | Resumed in | Position after |
|---|---|---|---|
| 1 | 2:00 | 0.06 s | 120.0 s |
| 2 | 1:00 | 0.11 s | 60.0 s |
| 3 | 2:30 | 0.03 s | 150.0 s |

Must 5 s · Plan 2 s → pass. Film duration 3:00. Cover frame: 0:06 of the local copy (`/opt/vv_uploads/Atelier_Mobile.mp4`), stored as a cover asset; the film itself plays from its public URL (Range 206, CORS *) and is not copied. Evidence: tour1_atelier_cover.jpeg, tour1_atelier_seek.jpeg.
