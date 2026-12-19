import { useEffect, useState } from "react";
import { api } from "../lib/api";
import { Walkthrough } from "./Welcome";
import { GalleryHome } from "./GalleryHome";
import { PlansInline } from "./PlansInline";

/* PRE1 Your home: only this flat — code, tower, floor, flat type, spaces (ft-in + m), plans — and its walkthrough on Gallery.
   GAL1: imported photos → our own player full width first, details scroll below, plans inline; none → the existing gallery embed stays. */
export function HomeDetails({ sid, s, patch, onWalk }) {
  const [d, setD] = useState(null);
  const [g, setG] = useState(null);
  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => { api.get(`/present2/${sid}/home`).then((r) => { setD(r.data); onWalk?.(!!r.data.walkthrough); }).catch(() => setD(null)); }, [sid]);
  useEffect(() => { api.get(`/present2/${sid}/gallery`).then((r) => setG(r.data)).catch(() => setG({ items: [] })); }, [sid]);
  if (!d || !d.code || !g) return null;
  const facts = <div className="space-y-5" data-testid="p2-home-facts">
    <h1 className="font-serif text-5xl text-ink" data-testid="p2-home-code">{d.code}</h1>
    <p className="text-base text-ink/65" data-testid="p2-home-meta">{[d.tower, d.floor, d.flat_type].filter(Boolean).join(" · ")}</p>
    {!!d.spaces.length && <ul className="divide-y divide-ink/10" data-testid="p2-home-spaces">{d.spaces.map((x) => <li key={x.name} className="flex justify-between gap-4 py-2 text-sm">
      <span className="font-semibold">{x.name}</span><span className="text-ink/55">{x.size || "—"}</span></li>)}</ul>}
  </div>;
  const plans = <PlansInline sid={sid} gal={s.gal} onGal={(gal) => patch({ gal })} />;
  if (g.items.length) return <section className="mx-auto mb-10 max-w-[1500px] space-y-8" data-testid="p2-home" data-gallery="ours">
    <GalleryHome sid={sid} s={s} patch={patch} g={g} setG={setG} />
    <div className="grid gap-8 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.6fr)]">{facts}{plans}</div>
  </section>;
  return <section className="mx-auto mb-10 max-w-[1500px] space-y-8" data-testid="p2-home" data-gallery="embed">
    <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.4fr)]">
      {facts}
      {d.walkthrough && <div className="aspect-video overflow-hidden rounded-[24px]" data-testid="p2-home-walk"><Walkthrough w={d.walkthrough} view="gallery" mode={s.walk} onMode={(m) => patch({ walk: m })} testid="p2-home-walk" /></div>}
    </div>
    {plans}
  </section>;
}
