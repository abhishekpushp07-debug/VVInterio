# TOUR1 host check (T1.1, REQ-1100)

Re-run: `cd /app/backend && python scripts/tour1_host_check.py`. Last run: 2026-12-16T20:32:33.188018+00:00.

## Marine host `https://vv-interio-marine.quick-hare-6379.chatgpt.site/`
- Root: HTTP 200 · X-Frame-Options: none · frame-ancestors: none → **embeddable: yes**
- Media contract (Range 206 + CORS incl. Range + OPTIONS 200 + media.json paths): **FAIL**
- **Decision: embedded walkthrough (FM1 pattern); mediaBase stays empty**

| File | Range (bytes=0-99) | Content-Range | CORS | OPTIONS | Allow-Headers | Contract |
|---|---|---|---|---|---|---|
| views/d0.jpg | 200 | — | none | 405 | — | no |
| gallery/0.jpg | 200 | — | none | 405 | — | no |
| film.mp4 | 200 | — | none | 405 | — | no |

media.json path `marine/d0.jpg` (key `marine-room-living-pano-day`): HTTP 404

### View links
| View | Link | HTTP |
|---|---|---|
| 360° tour | `?view=pano` | 200 |
| Guided walk | `?view=walk&auto=1` | 200 |
| Free walk | `?view=walk` | 200 |
| Measured plan | `?view=plan` | 200 |
| Furniture planner | `?view=plan&edit=1` | 200 |
| 3D cutaway | `?view=model` | 200 |
| Room gallery | `?view=gallery` | 200 |
| Walkthrough film | `?view=video` | 200 |
| Downloads | `download.html` | 200 |

## Atelier film
`https://customer-assets-lxgj4vgw.emergentagent.net/job_vv-interiors--7a7aqah4/artifacts/764dbcf0781194f4_Atelier_Mobile.mp4` · Range 206 (bytes 0-99/24545684) · video/mp4 · CORS * · OPTIONS 403 → plays and seeks in a VV `<video>`: **yes**
