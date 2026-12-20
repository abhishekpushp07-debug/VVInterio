import { useEffect, useState } from "react";
import { BASE } from "../lib/api";
import { PlansInline } from "./PlansInline";
import { around, warm } from "../lib/imageCache";
import { SafeImg } from "../components/SafeImg";

/* GAL1 TV: mirrors the tablet's Your home — the photo it shows (decoded before the swap), or the plan tab / page / 3D camera. */
const url = (id, t) => `${BASE}/api/public/tv/media/${id}/large?token=${t}`;

export function TvGallery({ g, token }) {
  const n = g.items.length;
  const want = Math.min(g.i || 0, n - 1);
  const [shown, setShown] = useState(want);
  useEffect(() => {
    let live = true;
    warm(url(g.items[want].asset_id, token)).then(() => live && setShown(want));
    around(g.items, want, (x) => url(x.asset_id, token), 1, 3);
    return () => { live = false; };
  }, [want, g.items, token, n]);
  if (g.tab === "2d" || g.tab === "3d") return <div className="mx-auto max-w-[1700px]" data-testid="tv-gal-plans" data-tab={g.tab}><PlansInline plans={g.plans} gal={g} tv tvToken={token} /></div>;
  const it = g.items[Math.min(shown, n - 1)];  // the list can shrink mid-meeting
  return <div className="fixed inset-0 bg-black" data-testid="tv-gal" data-index={Math.min(shown, n - 1)}>
    <SafeImg src={url(it.asset_id, token)} alt={it.label} title={it.label} className="absolute inset-0 h-full w-full object-contain" testid="tv-gal-img" />
    <div className="absolute left-8 top-8 rounded-full bg-black/55 px-6 py-3 text-2xl font-semibold text-white" data-testid="tv-gal-label">{it.label} · {Math.min(shown, n - 1) + 1}/{n}</div>
  </div>;
}
