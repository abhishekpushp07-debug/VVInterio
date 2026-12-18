import { useEffect, useState } from "react";
import { api, BASE, media } from "../../lib/api";
import { PrimaryButton, QuietButton } from "../../components/glass";
import { Heart } from "lucide-react";
import { LgBubbles } from "../../components/kit";
import { FitOptionCard, absPic, sketchUrl } from "../../components/fit";
import { SpaceNote, SpaceToggles, layered } from "../../components/space/Space";
import { useViewer } from "../../components/viewer/Viewer";
import { SeeWholeHome } from "../vibe1/HomeVibe";
import { Credit, picSrc } from "../id1/common";
import { tvMedia } from "./common";

export const MODES = [{ value: "fit", label: "Fits my rooms" }, { value: "posters", label: "Mood posters" }, { value: "woa", label: "World of Aesthetics" }, { value: "all", label: "Show all" }];

// FIT1 REQ-809/812: Made for your flat first (the normal design cards), then per room the fitted options, each captioned with its fit
export function FitView({ fit, styles, renderCard, onOption }) {
  const { open: view } = useViewer();
  const [layers, setLayers] = useState({ sizes: false, spacing: false });
  const made = (fit.made_for_flat || []).map((m) => ({ m, s: styles.find((x) => x.style_id === m.style_id) })).filter((x) => x.s);
  const openOpt = (o, list) => {
    onOption(o.id);
    view(list.map((y) => layered(y, layers)).map((x) => ({ src: x.picture ? picSrc(absPic(x.picture), "large") : sketchUrl(x), alt: x.caption, caption: x.caption, credit: x.picture ? <Credit p={x.picture} /> : undefined, label: ["VV visualisation", "Similar look"].includes(x.source) ? (x.source === "Similar look" ? "Similar look — sized for your room" : x.source) : undefined })), list.indexOf(o));
  };
  return <div className="space-y-8" data-testid="fit-view">
    <section className="space-y-3" data-testid="fit-made-for-flat">
      <div className="eyebrow">Made for your flat</div>
      {made.length ? <div className="grid gap-5 md:grid-cols-2 xl:grid-cols-3">{made.map(({ m, s }) => <div key={s.style_id} className="min-w-0 space-y-1.5" data-testid={`fit-made-${s.style_id}`}>
        {renderCard(m.cover ? { ...s, hero: m.cover } : s)}<p className="px-2 text-xs text-ink/60" data-testid={`fit-made-note-${s.style_id}`}>{m.total ? `Fits ${m.ok} of ${m.total} pieces in your rooms${m.misses?.[0] ? ` · ${m.misses[0]}` : ""}` : "Chosen for your flat by your designer"}</p></div>)}</div>
        : <p className="text-sm text-ink/60">Getting designs ready…</p>}
    </section>
    <SpaceToggles layers={layers} onChange={setLayers} />
    {fit.rooms.map((r) => <section key={r.room_id} className="space-y-3" data-testid={`fit-room-${r.room_id}`}>
      <div className="flex flex-wrap items-baseline gap-3"><h3 className="font-serif text-3xl text-ink">{r.name}</h3><span className="text-sm text-ink/55">{r.size}</span></div>
      {r.categories.map((c) => <div key={c.category} className="space-y-2">
        <div className="text-sm font-semibold text-ink/70">{c.label || c.category}</div>
        <div className="flex snap-x items-stretch gap-3 overflow-x-auto pb-2" data-testid={`fit-row-${r.room_id}-${c.category.replace(/\s/g, "-").toLowerCase()}`}>
          {c.options.map((o) => <FitOptionCard key={o.id} o={layered(o, layers)} testid={`fit-opt-${o.id}`} onOpen={() => openOpt(o, c.options)}>
            <SpaceNote o={o} layers={layers} testid={`fit-space-${o.id}`} /></FitOptionCard>)}</div>
      </div>)}
    </section>)}
  </div>;
}

export const inspSrc = (c, size = "card") => (c.picture ? picSrc(c.picture, size) : media(c.asset_id, size));

// FIT1 REQ-810: World of Aesthetics — inspiration from Poster Studio, Interior Library, free starter library and approved pictures
export function WoaView({ fid, theme, first, onPage, hearts, onHeart, onFilter }) {
  const { open: view } = useViewer();
  const [pages, setPages] = useState(first ? [first] : []);
  const [room, setRoom] = useState("");
  const [lvl, setLvl] = useState(theme);
  useEffect(() => { setPages(first ? [first] : []); setRoom(""); setLvl(theme); }, [first, theme]);
  const params = (r, l, page) => ({ theme, page, room: r || undefined, level: l === "all" ? "" : l });
  const filt = async (r, l) => { setRoom(r); setLvl(l); onFilter?.(r, l); const x = await api.get(`/families/${fid}/inspiration`, { params: params(r, l, 0) }); setPages([x.data]); };
  if (!pages.length) return <div className="p-8"><LgBubbles label="Loading inspiration" /></div>;
  const cards = pages.flatMap((p) => p.cards);
  const last = pages[pages.length - 1];
  const more = async () => { const n = last.page + 1; const r = await api.get(`/families/${fid}/inspiration`, { params: params(room, lvl, n) }); setPages([...pages, r.data]); onPage(n); };
  const chip = (on, label, onClick, testid) => <button key={testid} type="button" onClick={onClick} data-testid={testid} className={`rounded-full px-3.5 py-1.5 text-xs font-semibold transition-colors duration-200 ${on ? "pearl text-ink ring-2 ring-blush-edge" : "bg-white/55 text-ink/65 hover:bg-white/80"}`}>{label}</button>;
  return <div className="space-y-4" data-testid="woa-view">
    <p className="pearl inline-block rounded-full px-4 py-1.5 text-sm font-semibold text-ink" data-testid="woa-label">{last.label}</p>
    <div className="flex flex-wrap gap-1.5" data-testid="woa-rooms">{[chip(!room, "All rooms", () => filt("", lvl), "woa-room-all"), ...(last.rooms || []).map((r) => chip(room === r, r, () => filt(r, lvl), `woa-room-${r}`))]}</div>
    <div className="flex flex-wrap gap-1.5" data-testid="woa-levels">{[["all", "All levels"], ["minimal", "Minimal"], ["modern", "Modern"], ["royal", "Luxe"]].map(([v, l]) => chip((lvl || "all") === v, l, () => filt(room, v), `woa-level-${v}`))}</div>
    <p className="text-xs text-ink/55" data-testid="woa-counts">{last.total} room scenes</p>
    <div className="grid grid-cols-2 gap-3 md:grid-cols-3 xl:grid-cols-4">{cards.map((c, i) => <div key={`${c.kind}-${c.id}`} className="relative"><button type="button"
      onClick={() => view(cards.map((x) => ({ src: inspSrc(x, "large"), alt: x.title, caption: [x.title, x.room, "inspiration"].filter(Boolean).join(" · ") })), i)}
      className="glass group block w-full overflow-hidden rounded-[20px] text-left" data-testid={`woa-card-${i}`}>
      <span className="block aspect-[4/3] overflow-hidden bg-paper-2"><img src={inspSrc(c)} alt={c.title || c.source} loading="lazy" className="h-full w-full object-cover transition-transform duration-500 group-hover:scale-[1.03]" /></span>
      <span className="block p-3"><span className="line-clamp-1 text-sm font-semibold text-ink">{c.title || "Inspiration"}</span><span className="text-xs text-ink/55">{c.room ? `${c.room} · inspiration` : "Inspiration"}</span></span></button>
      <HeartBtn card={{ kind: c.kind, id: c.id, title: c.title, asset_id: c.asset_id, picture_id: c.picture?.id }} hearts={hearts} onHeart={onHeart} testid={`woa-heart-${i}`} /></div>)}</div>
    {cards.length < last.total && <QuietButton onClick={more} data-testid="woa-more">Show more inspiration</QuietButton>}
  </div>;
}

export const tvPic = (p, t) => (p.vv ? `${BASE}${p.display.src}` : p.display ? p.display.src : tvMedia(p.asset_id, t, "large"));

// PRES2 REQ-822: a heart on a poster or inspiration picture goes to the family's hearts (same selection as design pictures)
export function HeartBtn({ card, hearts, onHeart, testid }) {
  const key = `${card.kind}:${card.id}`;
  const on = hearts?.has(key);
  if (!onHeart) return null;
  return <button type="button" onClick={(e) => { e.stopPropagation(); onHeart(card, !on); }} aria-label={on ? "Remove heart" : "Heart"} data-testid={testid} data-on={on ? "true" : "false"}
    className={`absolute right-2 top-2 flex h-9 w-9 items-center justify-center rounded-full bg-white/90 transition-transform duration-200 hover:scale-110 ${on ? "text-[#9B2C4B]" : "text-ink/60"}`}>
    <Heart className={`h-4 w-4 ${on ? "fill-current" : ""}`} /></button>;
}

const LV = [{ value: "minimal", label: "Minimal" }, { value: "modern", label: "Modern" }, { value: "royal", label: "Luxe" }];

// PRES2 REQ-818/819: Poster Studio's finished boards as "Mood posters", by level and room; open full screen with the design it belongs to
export function PostersView({ data, theme, hearts, onHeart, onSee, onFocus }) {
  const lv = theme || "minimal";  // the InDesign level tabs pick the posters' level
  const [open, setOpen] = useState(null);
  useEffect(() => { onFocus({ poster: open?.code || null, poster_level: lv }); }, [open, lv]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => { if (!open) return undefined; const k = (e) => e.key === "Escape" && setOpen(null); window.addEventListener("keydown", k); return () => window.removeEventListener("keydown", k); }, [open]);
  if (!data) return <div className="p-8"><LgBubbles label="Loading mood posters" /></div>;
  const ps = data.posters.filter((p) => p.levels.includes(lv));
  const byRoom = [{ r: "Whole home", list: ps.filter((p) => p.home) }, ...data.rooms.map((r) => ({ r, list: ps.filter((p) => !p.home && p.rooms.includes(r)) }))].filter((x) => x.list.length);
  const design = open && (open.designs.find((d) => d.theme === lv) || open.designs[0]);
  return <div className="space-y-6" data-testid="posters-view">
    <p className="text-xs text-ink/55" data-testid="posters-count">{ps.length} {LV.find((x) => x.value === lv)?.label} mood posters · grouped by room</p>
    {byRoom.map(({ r, list }) => <section key={r} className="space-y-3" data-testid={`posters-room-${r}`}><h3 className="font-serif text-3xl text-ink">{r}</h3>
      <div className="flex snap-x gap-4 overflow-x-auto pb-2">{list.map((p) => <div key={p.code} className="relative w-[230px] shrink-0 snap-start">
        <button type="button" onClick={() => setOpen(p)} className="glass block w-full overflow-hidden rounded-[22px] text-left" data-testid={`poster-${p.code}`}>
          <img src={media(p.asset_id, "card")} alt={p.title} loading="lazy" className="aspect-[3/4] w-full object-cover" />
          <span className="flex">{p.colours.map((c) => <span key={c.hex} style={{ background: c.hex }} className="h-3 flex-1" />)}</span>
          <span className="block px-3 py-2"><span className="block text-sm font-semibold text-ink">{p.name}</span><span className="text-xs text-ink/55">{p.designs.length ? `Design: ${p.designs[0].name}` : "Studio mood poster"}</span></span></button>
        <HeartBtn card={{ kind: "poster", id: p.code, title: p.name, asset_id: p.asset_id }} hearts={hearts} onHeart={onHeart} testid={`poster-heart-${p.code}`} /></div>)}</div></section>)}
    {open && <div className="fixed inset-0 z-50 flex items-center justify-center bg-[#F4EFE8]/95 p-4" role="dialog" aria-label={open.name} data-testid="poster-open" onClick={() => setOpen(null)}>
      <div className="grid max-h-full w-full max-w-6xl gap-6 overflow-y-auto lg:grid-cols-[3fr_2fr]" onClick={(e) => e.stopPropagation()}>
        <img src={media(open.asset_id, "large")} alt={open.title} className="max-h-[84vh] w-full rounded-[28px] object-contain" data-testid="poster-open-img" />
        <div className="space-y-4 self-center"><div className="eyebrow">{LV.find((x) => x.value === lv)?.label} · {open.rooms.join(", ")}</div>
          <h2 className="font-serif text-4xl text-ink" data-testid="poster-open-name">{open.name}</h2>
          <div className="flex overflow-hidden rounded-2xl">{open.colours.map((c) => <div key={c.hex} className="flex-1"><div style={{ background: c.hex }} className="h-16" /><div className="bg-white/80 px-2 py-1 text-[11px]"><b>{c.name}</b></div></div>)}</div>
          {design ? <><p className="text-sm text-ink/70" data-testid="poster-open-design">Part of the design <b>{design.name}</b></p>
            <PrimaryButton onClick={() => { setOpen(null); onSee(design); }} data-testid="poster-see-look">See the look for my flat</PrimaryButton></>
            : <p className="text-sm text-ink/60" data-testid="poster-open-nodesign">A mood poster from our studio (not tied to one design)</p>}
          <SeeWholeHome code={open.code} staff />
          <QuietButton onClick={() => setOpen(null)} data-testid="poster-close">Close</QuietButton></div></div></div>}
  </div>;
}
