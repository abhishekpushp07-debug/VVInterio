# REL2 lightness (production build, `CI=true yarn build`, sizes after gzip)

| Chunk | gzip | What | Loaded when |
|---|---|---|---|
| `main.*.js` | 143 kB | shell: React, router, axios, auth, public site | every visit |
| `840.*.chunk.js` | 381 kB | all staff screens (StaffRoutes, lazy) | after staff sign-in |
| `624.*.chunk.js` | 292 kB | 3D plan viewer: `@google/model-viewer` + three.js | only when a 3D plan is opened (`PlansInline.loadViewer()` dynamic import) |
| `118.*.chunk.js` | 54 kB | icons, date picker, Radix | with staff screens |
| `main.*.css` | 28 kB | Tailwind | every visit |

- **3D viewer: lazy ✅** — never in the first load; the TV and tablet fetch it the first time a 3D plan shows.
- **PDF viewer: none shipped ✅** — books are rendered as HTML pages (BookReader); PDFs are downloaded/shared, never parsed in the browser.
- **Public share / quote pages: lazy ✅** (`SharePage`, `QuotePage`, `site/Pages`).
- **Images:** right-sized media variants (`thumb` / `card` / `large`) with the INSP5 shared image engine (decode before swap, ±3 prefetch, LRU); no Base64 images in Mongo.
- **Backend packages:** no unused ML packages in `requirements.txt` (onnxruntime + opencv serve rapidocr OCR, kept). `torch` / `open_clip` are not in requirements (used only by `pictures_clip.py` / an offline script, imported lazily).

Recommendation (not done — a refactor, no user-visible gain on the studio Wi-Fi): split the 381 kB staff chunk per area (Studio / Present / Settings) with route-level `lazy()`; expected first staff paint −40 %.
