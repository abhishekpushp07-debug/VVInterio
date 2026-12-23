import { useEffect, useState } from "react";
import { Loader2 } from "lucide-react";
import { api } from "../lib/api";
import { WALK_BELOW_BAR, WalkBar, Walkthrough } from "./Welcome";
import { GalleryHome } from "./GalleryHome";
import { PlansInline } from "./PlansInline";
import { Stage } from "./Stage";

/* PRE1 Your home: only this flat — code, tower, floor, flat type, spaces (ft-in + m), plans — and its walkthrough on Gallery.
   GAL1: imported photos → our own player full width first, details scroll below, plans inline; none → the existing gallery embed stays. */
export function HomeDetails({ sid, s, patch, onWalk }) {
  const [d, setD] = useState(null);
  const [g, setG] = useState(null);
  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => { api.get(`/present2/${sid}/home`).then((r) => { setD(r.data); onWalk?.(!!r.data.walkthrough); }).catch(() => setD(null)); }, [sid]);
  const getG = () => api.get(`/present2/${sid}/gallery`).then((r) => setG(r.data)).catch(() => setG({ items: [] }));
  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => { getG(); }, [sid]);
  const waiting = !!g && !g.items.length && g.import?.state === "importing";
  // GAL2: while the model imports its photos, check every 3 s for at most 60 s, then switch to the player by itself
  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => { if (!waiting) return undefined; const t = setInterval(getG, 3000); const stop = setTimeout(() => { clearInterval(t); setG((x) => ({ ...x, import: { ...x.import, state: "timeout" } })); }, 60000); return () => { clearInterval(t); clearTimeout(stop); }; }, [waiting]);
  if (!d || !d.code || !g) return null;
  const facts = <div className="space-y-5" data-testid="p2-home-facts">
    <h1 className="font-serif text-5xl text-ink" data-testid="p2-home-code">{d.code}</h1>
    <p className="text-base text-ink/65" data-testid="p2-home-meta">{[d.tower, d.floor, d.flat_type].filter(Boolean).join(" · ")}</p>
    {!!d.spaces.length && <ul className="divide-y divide-ink/10" data-testid="p2-home-spaces">{d.spaces.map((x) => <li key={x.name} className="flex justify-between gap-4 py-2 text-sm">
      <span className="font-semibold">{x.name}</span><span className="text-ink/55">{x.size || "—"}</span></li>)}</ul>}
  </div>;
  const plans = <PlansInline sid={sid} gal={s.gal} onGal={(gal) => patch({ gal })} />;
  const below = <div className="mx-auto grid max-w-[1500px] gap-8 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.6fr)]">{facts}{plans}</div>;
  if (g.items.length) return <section className="mb-10 space-y-10" data-testid="p2-home" data-gallery="ours"><GalleryHome sid={sid} s={s} patch={patch} g={g} setG={setG} />{below}</section>;
  return <section className="mb-10 space-y-10" data-testid="p2-home" data-gallery={waiting ? "importing" : "embed"}>
    {waiting ? <Stage testid="p2-home-stage" full={false}><div className="grid h-full place-items-center text-center text-white" data-testid="p2-home-importing">
      <div><Loader2 className="mx-auto mb-5 h-8 w-8 animate-spin text-white/70" /><p className="font-serif text-3xl">Getting the photos ready…</p><p className="mt-2 text-sm text-white/60">This takes a few seconds the first time.</p></div></div></Stage>
      : d.walkthrough && <Stage testid="p2-home-stage" fsAt="right-3 top-2.5"><WalkBar project={d.project} tower={d.tower} testid="p2-home-names" /><div className={WALK_BELOW_BAR} data-testid="p2-home-walk">
        {/* GAL2: full-bleed, sandboxed — no popups or top navigation, so a click inside never opens a new tab */}
        <Walkthrough w={d.walkthrough} view="gallery" mode={s.walk} onMode={(m) => patch({ walk: m })} testid="p2-home-walk" sandbox="allow-scripts allow-same-origin" />
        <span className="pointer-events-none absolute bottom-4 left-4 rounded-full bg-black/45 px-3 py-1.5 text-[11px] font-semibold text-white/85 backdrop-blur" data-testid="p2-home-staff-note">Photos not imported — Studio → Gallery</span></div></Stage>}
    {below}
  </section>;
}
