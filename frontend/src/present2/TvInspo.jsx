import { useEffect, useState } from "react";
import { BASE } from "../lib/api";
import { ready, warm } from "../lib/imageCache";
import { SafeImg } from "../components/SafeImg";

// INSP5: TV tiles use the 480 px copy through the shared engine — decoded first, then shown (no half-painted tiles)
function TvImg({ u, title }) {
  const [ok, setOk] = useState(() => ready(u));
  useEffect(() => { let live = true; if (!ok) warm(u).then(() => live && setOk(true)); return () => { live = false; }; }, [u, ok]);
  return <SafeImg src={u} alt="" title={title} className={`h-full w-full object-cover transition-opacity duration-300 ${ok ? "opacity-100" : "opacity-0"}`} />;
}

// PRE3 TV: the Inspiration tab + space the tablet is on, with that space's cards (no prices, no staff hints).
export function TvInspo({ p, token }) {
  return <section className="mx-auto max-w-[1700px] space-y-8" data-testid="tv-p3">
    <header><div className="text-xs font-bold uppercase tracking-[0.2em] text-[#17628D]" data-testid="tv-p3-tab">{p.tab}</div>
      <h1 className="font-serif text-6xl text-ink" data-testid="tv-p3-space">{p.space || "Whole home"}</h1></header>
    {p.cards.length ? <div className={`grid gap-5 ${/pattern/i.test(p.tab || "") ? "grid-cols-2 min-[1600px]:grid-cols-3" : "grid-cols-3 xl:grid-cols-4"}`} data-testid="tv-p3-grid">{p.cards.map((c) => <figure key={c.key} className="relative aspect-[4/3] overflow-hidden rounded-3xl bg-[#EFE9E0]" data-testid={`tv-p3-card-${c.key}`}>
      {c.asset_id && <TvImg u={`${BASE}/api/public/tv/media/${c.asset_id}/card?token=${token}&w=480`} title={c.title} />}
      {c.label && <span className="absolute bottom-3 left-3 rounded-full bg-white/80 px-3 py-1 text-xs text-ink/70" data-testid={`tv-p3-label-${c.key}`}>{c.label}</span>}
      {c.hearted && <span className="absolute left-3 top-3 rounded-full bg-white/90 px-3 py-1 text-sm font-semibold text-[#A2384B]" data-testid={`tv-p3-heart-${c.key}`}>♥ {c.chip}</span>}
    </figure>)}</div> : <p className="text-2xl text-ink/50" data-testid="tv-p3-empty">{/pattern/i.test(p.tab || "") ? "No patterns for this room yet" : "No items in this category yet"}</p>}
  </section>;
}
