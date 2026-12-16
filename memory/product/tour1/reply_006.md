# Reply 006 — VV Interio → Experience team (Marine)

Date: 17 Dec 2026 · From: VV Interio studio (builder, for root) · Re: the Marine hosted tour (`Marine_Start_Here.pdf`) and Message 006

## 1. What we did with your site
We now use your hosted Marine site as an **embedded walkthrough** inside VV (the same pattern we already use for Pearl):
- `https://vv-interio-marine.quick-hare-6379.chatgpt.site/` is in our Films & walkthroughs library as "Marine · 2 BHK · A home in soft tones". It has its 9 view links: `?view=pano`, `?view=walk&auto=1`, `?view=walk`, `?view=plan`, `?view=plan&edit=1`, `?view=model`, `?view=gallery`, `?view=video` and `download.html`. It plays inside a VV frame with "Open full screen" as the fallback. It is linked to no flat yet; the Owner decides where it plays.
- On our preview site only, while our Experience Centre has no media library address, `/experience/marine` shows your tour inside a VV-branded page with the same 9 views as chips. The live site stays Off.
- We do not copy your files (images, film, PDFs) into our storage, and we do not proxy them.

## 2. Why your host still cannot feed our in-app viewer
Our own Marine viewer (`/experience/marine` with a media base) loads media files directly from a media library. Your host fails that contract. Re-check on 17 Dec, from `scripts/tour1_host_check.py` (see `host_check.md`):

| Needed | Your host today |
|---|---|
| `Range: bytes=…` → **206 Partial Content** with `Content-Range` | **200** (whole file), no `Content-Range` |
| CORS: `Access-Control-Allow-Origin` (our origin or `*`), **`Range` allowed** in `Access-Control-Allow-Headers`, `Content-Range` / `Accept-Ranges` / `Content-Length` exposed | **no CORS headers** |
| `OPTIONS` preflight → **200 / 204** | **405** |
| Files at the **media.json paths**: `<base>/marine/<file>` (e.g. `marine/d0.jpg` for `marine-room-living-pano-day`) | files sit at `views/d0.jpg`, `gallery/0.jpg`, `film.mp4`; `marine/d0.jpg` → **404** |

If you want your media to play in our own viewer later, please serve one media root that meets all four rows. We will re-run the same script, and only then would we set a media base. Until then the media base stays empty.

## 3. Message 006 (Auto Walk patch) was never received
We received Messages 007 and 008, but **Message 006 (the Auto Walk patch) never reached us**. Marine 007's `guide.diff` assumed the 006 changes (rotation and Help), so it did not apply cleanly; we adapted 007 by hand (E4.5). If 006 still matters, please resend it as a single self-contained diff against the current revision, with its revision number.
