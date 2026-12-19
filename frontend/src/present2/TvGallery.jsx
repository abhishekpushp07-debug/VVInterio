import { useEffect, useState } from "react";
import { BASE } from "../lib/api";
import { PlansInline } from "./PlansInline";

/* GAL1 TV: mirrors the tablet's Your home — the photo it shows (decoded before the swap), or the plan tab / page / 3D camera. */
const url = (id, t) => `${BASE}/api/public/tv/media/${id}/large?token=${t}`;
const cache = new Map();
const warm = (u) => { if (!cache.has(u)) { const i = new Image(); i.src = u; cache.set(u, i.decode().catch(() => null)); } return cache.get(u); };

export function TvGallery({ g, token }) {
  const n = g.items.length;
  const want = Math.min(g.i || 0, n - 1);
  const [shown, setShown] = useState(want);
  useEffect(() => {
    let live = true;
    warm(url(g.items[want].asset_id, token)).then(() => live && setShown(want));
    [1, 2, -1, -2].forEach((d) => warm(url(g.items[(want + d + n) % n].asset_id, token)));
    return () => { live = false; };
  }, [want, g.items, token, n]);
  if (g.tab === "2d" || g.tab === "3d") return <div className="mx-auto max-w-[1700px]" data-testid="tv-gal-plans" data-tab={g.tab}><PlansInline plans={g.plans} gal={g} tv tvToken={token} /></div>;
  const it = g.items[Math.min(shown, n - 1)];  // the list can shrink mid-meeting
  return <div className="fixed inset-0 bg-black" data-testid="tv-gal" data-index={Math.min(shown, n - 1)}>
    <img src={url(it.asset_id, token)} alt={it.label} className="absolute inset-0 h-full w-full object-contain" data-testid="tv-gal-img" />
    <div className="absolute left-8 top-8 rounded-full bg-black/55 px-6 py-3 text-2xl font-semibold text-white" data-testid="tv-gal-label">{it.label} · {Math.min(shown, n - 1) + 1}/{n}</div>
  </div>;
}
