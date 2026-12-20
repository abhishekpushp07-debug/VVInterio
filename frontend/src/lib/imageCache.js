// INSP5 — one image engine for every viewer (Inspiration card viewer, InDesign board viewer, GAL1 player, TV):
// decoded LRU (≈40), img.decode() before a swap, ±3 prefetch with the direction of travel first.
const MAX = 40;
const lru = new Map();  // url → {p: Promise, ok: bool}

export function warm(url) {
  if (!url) return Promise.resolve(null);
  const hit = lru.get(url);
  if (hit) { lru.delete(url); lru.set(url, hit); return hit.p; }
  const img = new Image();
  img.decoding = "async";
  const e = { ok: false };
  e.p = new Promise((res) => { img.onload = () => res(img); img.onerror = () => res(null); img.src = url; })
    .then((im) => (im && im.decode ? im.decode().then(() => im, () => im) : im)).then((im) => { e.ok = !!im; return im; });
  lru.set(url, e);
  while (lru.size > MAX) lru.delete(lru.keys().next().value);
  return e.p;
}

export const ready = (url) => !!lru.get(url)?.ok;

/* Warm the ±n neighbours of `index`, the direction of travel first (dir = +1 / -1). */
export function around(list, index, toUrl, dir = 1, n = 3) {
  const len = list.length;
  if (len < 2) return;
  const order = [];
  for (let k = 1; k <= n; k += 1) order.push(dir * k);
  for (let k = 1; k <= n; k += 1) order.push(-dir * k);
  order.forEach((d) => { const it = list[(((index + d) % len) + len) % len]; const u = it && toUrl(it); if (u) warm(u); });
}

/* A right-sized card image from the media route (server-resized once, ?w=480|960). */
export const sized = (url, w) => (url && /\/api\/(public\/tv\/)?media\/[^/?]+\/card/.test(url) ? `${url}${url.includes("?") ? "&" : "?"}w=${w}` : url);
