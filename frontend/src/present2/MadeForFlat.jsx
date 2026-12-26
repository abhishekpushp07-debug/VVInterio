import { useEffect, useState } from "react";
import { ArrowLeft } from "lucide-react";
import { api, media } from "../lib/api";
import { RoomHeart, RoomHearts } from "./RoomHeart";

// IND3: the InDesign chapter's "Made for your flat" — the flat's own uploaded InDesigns, first, each like a standard style
const heroCard = (m) => ({ key: m.key, kind: "design", title: m.name, asset_id: m.hero.asset_id, source: "InDesign · Made for your flat" });

export function MadeForFlat({ made, hearts, onOpen }) {
  if (!made?.length) return null;
  return <section className="space-y-4" data-testid="made-for-flat">
    <div className="flex items-baseline gap-3"><h3 className="font-serif text-3xl text-ink">Made for your flat</h3><span className="text-sm text-ink/55" data-testid="made-for-flat-count">{made.length}</span></div>
    <div className="grid gap-5 sm:grid-cols-2 xl:grid-cols-3">{made.map((m) => <article key={m.id} className="glass overflow-hidden rounded-[26px]" data-testid={`made-card-${m.id}`}>
      <button type="button" onClick={() => onOpen(m.id)} className="block w-full text-left" data-testid={`made-open-${m.id}`}>
        <div className="relative aspect-[4/3] w-full overflow-hidden bg-paper-2"><img src={media(m.hero.asset_id, "card")} alt={m.name} className="h-full w-full object-cover transition-transform duration-500 hover:scale-[1.03]" />
          {m.category && <span className="absolute left-3 top-3 rounded-full bg-white/90 px-3 py-1 text-xs font-semibold text-forest">{m.category}</span>}</div>
        <div className="space-y-1 p-4 pb-2"><div className="font-serif text-2xl text-ink">{m.name}</div>
          {m.story && <p className="line-clamp-2 text-sm text-ink/65">{m.story}</p>}
          <p className="text-xs font-semibold text-ink/45">{m.rooms.length ? `${m.rooms.length} room picture${m.rooms.length === 1 ? "" : "s"}` : "Hero picture"}</p></div></button>
      {hearts && <div className="px-4 pb-4"><RoomHeart c={heroCard(m)} testid={`made-heart-${m.id}`} /></div>}
    </article>)}</div>
  </section>;
}

export function MadeTour({ m, hearts, onBack }) {
  return <div className="space-y-5" data-testid={`made-tour-${m.id}`}>
    <button type="button" onClick={onBack} className="inline-flex min-h-[44px] items-center gap-2 rounded-full px-3 text-sm font-semibold text-ink/70 hover:text-ink" data-testid="made-tour-back"><ArrowLeft className="h-4 w-4" />All designs</button>
    <div className="grid gap-6 xl:grid-cols-[2fr_1fr]">
      <img src={media(m.hero.asset_id, "large")} alt={m.name} className="aspect-[16/10] w-full rounded-[28px] object-cover" data-testid="made-tour-hero" />
      <aside className="glass h-fit space-y-3 rounded-[28px] p-5"><p className="eyebrow">Made for your flat{m.category ? ` · ${m.category}` : ""}</p>
        <div className="font-serif text-3xl text-ink">{m.name}</div>{m.story && <p className="text-sm text-ink/75" data-testid="made-tour-story">{m.story}</p>}
        {hearts && <RoomHeart c={heroCard(m)} testid={`made-tour-heart-${m.id}`} />}</aside>
    </div>
    {m.rooms.length > 0 && <div className="grid gap-5 sm:grid-cols-2 xl:grid-cols-3">{m.rooms.map((r) => <figure key={r.key} className="glass overflow-hidden rounded-[24px]" data-testid={`made-room-${m.id}-${r.n}`}>
      <img src={media(r.asset_id, "card")} alt={r.room} className="aspect-[4/3] w-full object-cover" />
      <figcaption className="flex items-center justify-between gap-2 p-3"><span className="font-serif text-xl text-ink">{r.room}</span>
        {hearts && <RoomHeart c={{ key: r.key, kind: "design", title: `${m.name} · ${r.room}`, asset_id: r.asset_id, source: "InDesign · Made for your flat" }} presetName={r.room} testid={`made-room-heart-${m.id}-${r.n}`} />}</figcaption>
    </figure>)}</div>}
  </div>;
}

export function MadeSection({ fid, unitId, sid, patch }) {  // the Vibe Board tab: "Made for your flat" first (nothing when the flat has none)
  const [made, setMade] = useState(null);
  const [open, setOpen] = useState(null);
  useEffect(() => { if (fid && unitId) api.get(`/vv/families/${fid}/made`, { params: { unit_id: unitId } }).then((r) => setMade(r.data.made)).catch(() => setMade([])); }, [fid, unitId]);
  const go = (id) => { setOpen(id); patch?.({ focus: { made: id } }); };  // the TV follows
  if (!made?.length) return null;
  const m = open && made.find((x) => x.id === open);
  return <RoomHearts sid={sid}><div className="mx-auto mb-10 max-w-[1500px]" data-testid="p2-made">{m ? <MadeTour m={m} hearts onBack={() => go(null)} /> : <MadeForFlat made={made} hearts onOpen={go} />}</div></RoomHearts>;
}
