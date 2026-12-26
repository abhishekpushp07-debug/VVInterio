import { useEffect, useState } from "react";
import { Check, Columns3, ThumbsDown, Heart, HelpCircle, Clapperboard, MoreHorizontal } from "lucide-react";
import { Dialog, DialogContent, DialogTitle } from "../../components/ui/dialog";
import { LookFilmLoader } from "../../components/LookFilm";
import { toast } from "sonner";
import { api } from "../../lib/api";
import { range } from "../../lib/calc";
import { PrimaryButton, QuietButton, Segmented } from "../../components/glass";
import { StatusPill, Toggle } from "../../components/kit";
import { media } from "../../lib/api";
import { ProductImg, StaleBanner, useOpenFamily, useSelection } from "./common";
import { useAuth } from "../../lib/auth";
import { VibeBest, VibeSection, VibeViewer } from "../vibe1/HomeVibe";
import { PresentGallery } from "../insp1/PresentInspiration";
import { useViewer } from "../../components/viewer/Viewer";
import { Credit, PicImg, picSrc } from "../id1/common";
import { DropdownMenu, DropdownMenuCheckboxItem, DropdownMenuContent, DropdownMenuItem, DropdownMenuTrigger } from "../../components/ui/dropdown-menu";
import { absPic } from "../../components/fit";
import { FitView, MODES, WoaView } from "./FitViews";
import { RoomHeart } from "../../present2/RoomHeart";
import { MadeForFlat, MadeTour } from "../../present2/MadeForFlat";

const REACT_PIC = [{ value: "love", label: "Heart" }, { value: "maybe", label: "Maybe" }, { value: "no", label: "No" }];
// ID3.04/09/12/21: rooms as chapters, Heart / Maybe / No per picture, picture_id mirrored on the TV, alt from the picture's own description
const track = (design_id, picture_id, kind = "picture", family_id) => api.post("/designs/events", { design_id, picture_id, kind, family_id }).catch(() => {});
const designItems = (s, op, fid) => (s.strip || []).map(({ label, picture: p }) => ({ track: () => track(s.style_id, p.id, "picture", fid), src: picSrc(p, "large"), thumb: picSrc(p, "thumb"), alt: p.alt || `${s.label || ""} ${s.name} — ${label}`, picture_id: p.id,
  caption: `${s.label ? `${s.label} · ` : ""}${s.name} · ${label}`, credit: <Credit p={p} />, label: p.ai_label || undefined,
  actions: op ? REACT_PIC.map((r) => ({ ...r, toggle: true, active: (s.pic_reactions || {})[p.id] === r.value, testid: `viewer-react-${r.value}`,
    onClick: (_, on) => op({ op: "react_pic", style_id: s.style_id, target_id: p.id, value: on ? r.value : null }) })) : [] }));

function RoomPic({ r, s, className }) {  // ID3.17: the room cover is the design's real picture; the product grid stays secondary
  const { open: view } = useViewer();
  const p = r.picture;
  return <button type="button" onClick={() => view([{ src: picSrc(p, "large"), alt: p.alt, picture_id: p.id, caption: `${s?.label ? `${s.label} · ` : ""}${s?.name || ""} · ${r.name}`, credit: <Credit p={p} /> }], 0)}
    className={`block overflow-hidden bg-paper-2 ${className}`} data-testid={`room-picture-${s?.style_id || "x"}-${r.name}`} aria-label={`Open ${r.name} picture`}>
    <PicImg p={p} className="h-full w-full" /></button>;
}

// ID3.18: hotspot positions are reserved on every picture; the layer is empty until the ID5 editor pins products
const Hotspots = ({ p }) => <span className="pointer-events-none absolute inset-0" data-testid={`hotspot-layer-${p.id}`} data-count={(p.hotspots || []).length}>
  {(p.hotspots || []).map((h, i) => <span key={i} className="absolute h-3 w-3 -translate-x-1/2 -translate-y-1/2 rounded-full bg-white ring-2 ring-forest" style={{ left: `${h.x * 100}%`, top: `${h.y * 100}%` }} />)}</span>;

function DesignHero({ s, open, op, fid }) {
  const { open: view } = useViewer();
  const items = designItems(s, op, fid);
  const hearts = Object.values(s.pic_reactions || {}).filter((v) => v === "love").length;
  if (!s.hero) return <button type="button" onClick={() => s.prepared && open(s)} className="text-left" data-testid={`style-open-${s.style_id}`} disabled={!s.prepared}><Cover cover={s.rooms[0]?.cover} className="aspect-[4/3] w-full" /></button>;
  return <div className="relative">
    <button type="button" onClick={() => { view(items, 0); track(s.style_id, null, "open", fid); }} className="relative block aspect-[4/3] w-full overflow-hidden bg-paper-2" data-testid={`style-open-${s.style_id}`} aria-label={`See ${s.name} pictures`}>
      <PicImg p={s.hero} className="h-full w-full" imgClass="transition-transform duration-500 hover:scale-[1.03]" /><Hotspots p={s.hero} /></button>
    {hearts > 0 && <span className="pointer-events-none absolute right-3 top-3 inline-flex items-center gap-1 rounded-full bg-white/90 px-2.5 py-1 text-xs font-semibold text-[#9B2C4B]" data-testid={`style-pic-hearts-${s.style_id}`}><Heart className="h-3.5 w-3.5 fill-current" />{hearts}</span>}
    {s.label && <span className="pointer-events-none absolute left-3 top-3 rounded-full bg-white/90 px-3 py-1 text-xs font-semibold text-forest" data-testid={`style-hero-number-${s.style_id}`}>{s.label}</span>}
    <div className="flex snap-x gap-1 overflow-x-auto bg-white/50 p-1" data-testid={`style-strip-${s.style_id}`}>{items.map((it, i) => (
      <button key={i} type="button" onClick={() => view(items, i)} className="relative flex h-16 w-20 shrink-0 snap-start flex-col overflow-hidden rounded-lg bg-white" aria-label={it.caption} data-testid={`style-strip-${s.style_id}-${i}`}>
        <span className="block min-h-0 flex-1 overflow-hidden"><PicImg p={s.strip[i].picture} size="thumb" alt={it.alt} className="h-full w-full" /></span><span className="block truncate px-1 text-[10px] font-semibold leading-4 text-ink/75">{s.strip[i].label}</span></button>))}</div>
  </div>;
}

const fmt = range;
export const Palette = ({ colors = [] }) => <div className="flex gap-1">{colors.map((c) => <span key={c} title={c} className="h-4 w-4 rounded-full border border-white shadow-sm" style={{ background: c }} />)}</div>;

export function Cover({ cover, tvToken, className = "", view }) {
  if (!cover) return <div className={`bg-paper-2 ${className}`} />;
  if (cover.kind === "render") return <ProductImg id={cover.asset_id} variant="large" tvToken={tvToken} className={className} view={view && { ...view, label: "AI visualisation" }} />;
  if (cover.kind === "picture") return <PicImg p={absPic(cover.picture)} size="large" className={className} imgClass="h-full w-full object-cover" testid="design-cover-picture" />;
  const ps = cover.products || [];
  return <div className={`grid grid-cols-2 gap-0.5 bg-white ${className}`}>{ps.slice(0, 4).map((p, n) => <ProductImg key={p} id={p} tvToken={tvToken} className="aspect-[4/3]" view={view && { ...view, testid: `${view.testid || "cover-open"}-${n}`, index: n, items: ps.map((x) => ({ asset_id: x, src: media(x, "large"), thumb: media(x, "thumb"), caption: view.caption })) }} />)}
    {!ps.length && <div className="col-span-2 flex items-center justify-center p-4"><Palette colors={cover.palette} /></div>}</div>;
}

const REACT = [{ v: "love", icon: Heart, label: "Love" }, { v: "maybe", icon: HelpCircle, label: "Maybe" }, { v: "no", icon: ThumbsDown, label: "No" }];

const SIM_MODES = [{ value: "all", label: "Designs" }, { value: "posters", label: "Inspiration" }, { value: "vibe", label: "Home vibe" }];
const ROOM_MODE = { value: "fit", label: "Room by room" };  // FM2b-R: the fitted options per room (exact fit → shared → Similar look → sketches)

// SIM2: "Made for your flat" on top, then every design best-fit first; "Only what fits" hides designs that need changes
function AllDesigns({ d, fit, onlyFits, card }) {
  const made = new Set((fit?.made_for_flat || []).map((m) => m.style_id));
  const list = d.styles.filter((s) => !onlyFits || !s.fit || s.fit.fits);
  const top = list.filter((s) => made.has(s.style_id));
  return <div className="space-y-6" data-testid="all-designs">
    {top.length > 0 && <section data-testid="made-for-flat"><div className="eyebrow mb-3">{top.some((s) => s.fit?.fits) ? "Made for your flat" : "Closest to your flat"}</div><div className="grid gap-5 md:grid-cols-2 xl:grid-cols-3">{top.map(card)}</div></section>}
    <div className="grid gap-5 md:grid-cols-2 xl:grid-cols-3 2xl:grid-cols-5">{list.filter((s) => !made.has(s.style_id)).map(card)}</div>
    {!list.length && <p className="text-sm text-ink/60" data-testid="only-fits-empty">No design fits as it is — switch off "Only what fits" to see them all with the changes.</p>}
  </div>;
}

// SIM2 REQ-987: film + compare sit behind the card's "⋯" so each card keeps 3 main controls (look · hearts · choose)
function CardMore({ s, film, op }) {
  return <DropdownMenu modal={false}>
    <DropdownMenuTrigger asChild><button type="button" aria-label={`More for ${s.name}`} className="glass inline-flex h-11 w-11 items-center justify-center rounded-full text-ink" data-testid={`style-more-${s.style_id}`}><MoreHorizontal className="h-5 w-5" /></button></DropdownMenuTrigger>
    <DropdownMenuContent align="end" className="z-50 w-56 rounded-2xl border border-white/70 bg-white/95 text-ink shadow-xl backdrop-blur-xl">
      {s.package_id && <DropdownMenuItem className="min-h-[44px] cursor-pointer gap-2" onSelect={() => film(s)} data-testid={`style-film-${s.style_id}`}><Clapperboard className="h-4 w-4" />Play film</DropdownMenuItem>}
      <DropdownMenuCheckboxItem className="min-h-[44px] cursor-pointer" checked={!!s.compare} onCheckedChange={(x) => op({ op: "compare", style_id: s.style_id, value: x ? "on" : "off" })} data-testid={`style-compare-${s.style_id}`}>Compare</DropdownMenuCheckboxItem>
    </DropdownMenuContent>
  </DropdownMenu>;
}

const designCard = (s) => {
  const cov = s.rooms?.[0]?.cover || {};
  return { key: `design:${s.style_id}`, kind: "design", title: s.name, asset_id: s.hero?.asset_id || cov.asset_id || cov.products?.[0], source: "InDesign · Designs" };
};

function StyleCard({ s, showPrices, open, op, film, fid, hearts }) {
  return <div className={`glass flex flex-col overflow-hidden rounded-[26px] ${s.chosen ? "ring-2 ring-blush-edge" : ""}`} data-testid={`style-card-${s.style_id}`}>
    <DesignHero s={s} open={open} op={op} fid={fid} />
    <div className="flex flex-1 flex-col gap-2 p-4">
      <div className="flex items-start justify-between gap-2"><div>{s.label && !s.hero && <div className="text-[11px] font-semibold uppercase tracking-[0.16em] text-brass" data-testid={`style-number-${s.style_id}`}>{s.label}</div>}<div className="font-serif text-2xl leading-tight text-ink">{s.name}</div></div>{s.chosen && <StatusPill tone="pink" data-testid={`style-chosen-${s.style_id}`}>Chosen</StatusPill>}</div>
      <p className="line-clamp-1 text-sm text-ink/65">{s.story[0]}</p>
      {s.fit && <div data-testid={`style-fit-${s.style_id}`}><span className={`inline-flex rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${s.fit.fits ? "bg-sky-100 text-ink" : "bg-amber-100 text-ink"}`}>{s.fit.badge}</span>
        {s.fit.lines.slice(0, 2).map((l) => <p key={l} className="mt-1 text-xs text-ink/60">{l}</p>)}</div>}
      {s.prepared && <QuietButton onClick={() => open(s)} data-testid={`style-look-${s.style_id}`}>See the look for my flat</QuietButton>}
      <div className="flex items-center justify-between gap-2"><Palette colors={s.palette} />
        {s.prepared && <CardMore s={s} film={film} op={op} />}</div>
      {showPrices && s.price && <div className="text-sm font-semibold text-ink" data-testid={`style-price-${s.style_id}`}>{fmt(s.price)} <span className="text-xs font-normal text-ink/55">GST extra</span></div>}
      {!s.prepared ? <StatusPill tone="amber" data-testid={`style-preparing-${s.style_id}`}>Being prepared</StatusPill> : hearts ? <div className="flex flex-wrap items-center gap-1.5">
        <RoomHeart c={designCard(s)} legacy={s.reaction === "no" ? null : s.reaction} testid={`style-heart-${s.style_id}`} />
        {s.compare && <span className="ml-auto text-xs font-semibold text-ink/60" data-testid={`style-compare-on-${s.style_id}`}>In compare</span>}</div> : <>
        <div className="flex flex-wrap items-center gap-1.5">{REACT.map(({ v, icon: I, label }) => <button key={v} type="button" aria-pressed={s.reaction === v} onClick={() => op({ op: "react", style_id: s.style_id, value: s.reaction === v ? null : v })}
          className={`flex min-h-[44px] items-center gap-1 rounded-full px-3 py-1.5 text-xs font-semibold ${s.reaction === v ? "droplet-pill" : "glass"}`} data-testid={`style-react-${v}-${s.style_id}`}><I className="h-3.5 w-3.5" />{label}</button>)}
          {s.compare && <span className="ml-auto text-xs font-semibold text-ink/60" data-testid={`style-compare-on-${s.style_id}`}>In compare</span>}</div>
      </>}
      <PrimaryButton className="mt-auto" disabled={!s.prepared || s.chosen} onClick={() => op({ op: "choose", style_id: s.style_id }, { undo: () => op({ op: "undo_choose" }) })} data-testid={`style-choose-${s.style_id}`}>
        <Check className="h-4 w-4" />{s.chosen ? "Chosen" : "Choose this style"}</PrimaryButton>
    </div></div>;
}

// SIM2 REQ-980: room by room, the pieces that fit first; a piece that doesn't fit is marked with the plain line naming what we use instead
function TourItems({ r, at, lines }) {
  const byKey = Object.fromEntries(at.filter((x) => x.key).map((x) => [x.key, x.line]));
  const bySlot = Object.fromEntries(at.map((x) => [x.slot, x.line]));
  const miss = Object.fromEntries(r.items.map((i) => [i.slot, byKey[i.key] || bySlot[i.slot]]).filter(([, l]) => l));
  const shown = new Set(Object.values(miss));
  const roomLines = at.length ? at.map((x) => x.line).filter((l) => !shown.has(l)) : lines.filter((l) => l.includes(`your ${r.name} —`));
  const items = [...r.items].sort((a, b) => (miss[a.slot] ? 1 : 0) - (miss[b.slot] ? 1 : 0));
  return <div className="space-y-1.5"><ul className="space-y-1 text-sm text-ink/75">{items.map((i) => miss[i.slot]
    ? <li key={i.slot} className="rounded-xl bg-amber-50/80 px-2 py-1" data-testid={`tour-miss-${r.room_id}-${i.slot}`}><span className="text-ink/45 line-through">{i.title}</span><div className="text-xs font-semibold text-amber-900">{miss[i.slot]}</div></li>
    : <li key={i.slot} data-testid={`tour-fits-${r.room_id}-${i.slot}`}>· {i.title} <span className="text-ink/45">({i.slot})</span></li>)}</ul>
    {roomLines.map((l) => <p key={l} className="text-xs font-semibold text-amber-900" data-testid={`tour-line-${r.room_id}`}>{l}</p>)}</div>;
}

function Tour({ s, showPrices, onRoom, focusRoom }) {
  return <div className="space-y-4" data-testid="style-tour">{s.rooms.map((r) => <section key={r.room_id} onMouseEnter={() => onRoom(r.room_id)} onClick={() => onRoom(r.room_id)}
    className={`glass grid gap-4 rounded-[26px] p-4 md:grid-cols-[1.4fr_1fr] ${focusRoom === r.room_id ? "ring-2 ring-blush-edge" : ""}`} data-testid={`tour-room-${r.room_id}`}>
    {r.picture ? <RoomPic r={r} s={s} className="aspect-[4/3] w-full rounded-2xl" /> : <Cover cover={r.cover} className="aspect-[4/3] w-full rounded-2xl" view={{ caption: r.name, testid: `cover-open-${r.name}` }} />}
    <div className="space-y-2"><div className="font-serif text-2xl text-ink">{r.name}</div><div className="text-sm text-ink/55" data-testid={`tour-size-${r.room_id}`}>{r.L} × {r.W} ft</div>
      {r.designed_with_you && <div className="text-sm font-semibold text-ink/70" data-testid={`tour-with-you-${r.room_id}`}>{r.note || "Designed with you"}</div>}
      {r.retained && <div className="text-sm text-ink/80" data-testid={`tour-retained-${r.room_id}`}>Yours (retained): {r.retained}</div>}
      <TourItems r={r} at={(s.fit?.at || []).filter((x) => x.room_id === r.room_id)} lines={s.fit?.lines || []} />
      {showPrices && r.price && <div className="text-xs font-semibold text-ink/70">{fmt(r.price)} · GST extra</div>}</div></section>)}</div>;
}

function Compare({ fid, unitId, close, best, onVibe }) {
  const [d, setD] = useState(null);
  useEffect(() => { api.get(`/families/${fid}/indesign/compare`, { params: { unit_id: unitId } }).then((r) => setD(r.data)); }, [fid, unitId]);
  if (!d) return <div className="h-64 lg-skeleton rounded-3xl" />;
  return <div className="space-y-3" data-testid="compare-view"><div className="flex items-center justify-between"><div className="eyebrow">Compare · room by room</div><QuietButton onClick={close} data-testid="compare-close-btn">Close compare</QuietButton></div>
    <div className="overflow-x-auto"><div className="grid min-w-[640px] gap-3" style={{ gridTemplateColumns: `140px repeat(${d.styles.length}, minmax(0,1fr))` }}>
      <div />{d.styles.map((s) => <div key={s.style_id} className="space-y-2"><div className="font-serif text-xl text-ink">{s.label ? `${s.label} · ` : ""}{s.name}</div><VibeBest v={best?.[s.style_id]} onOpen={onVibe} testid={`compare-vibe-${s.style_id}`} /></div>)}
      {d.rooms.map((name) => [<div key={name} className="self-center text-sm font-semibold text-ink">{name}</div>,
        ...d.styles.map((s) => { const r = s.rooms.find((x) => x.name === name); return <div key={s.style_id + name} className="glass overflow-hidden rounded-2xl">{r ? r.picture ? <RoomPic r={r} s={s} className="aspect-[4/3] w-full" /> : <div className="flex aspect-[4/3] w-full items-center justify-center bg-paper-2 text-xs text-ink/50" data-testid={`compare-pictures-coming-${s.style_id}-${name}`}>Pictures coming</div> : <div className="p-4 text-xs text-ink/50">—</div>}</div>; })])}
    </div></div></div>;
}

export default function InDesignChapter({ fid, unitId, showPrices, onFocus, onFilm, tab, chip, hearts: oneHeart }) {
  const { user } = useAuth();
  const famName = useOpenFamily()?.name || "this family";
  const [film, setFilm] = useState(null);
  const closeFilm = () => { setFilm(null); onFilm && onFilm({ package_id: null, playing: false, pos: 0 }); };
  const [theme, setTheme] = useState("minimal");
  const { data: d, op, stale, load, error } = useSelection(fid, unitId, unitId ? `indesign?theme=${theme}${showPrices ? "&prices=true" : ""}` : null);
  const [open, setOpen] = useState(null);
  const [madeOpen, setMadeOpen] = useState(null);  // IND3: a "Made for your flat" InDesign open
  const [room, setRoom] = useState(null);
  const [cmp, setCmp] = useState(false);
  const [vibe, setVibe] = useState(null);  // VIBE1: the opened Home vibe board (mirrored on the TV)
  const [vibeTv, setVibeTv] = useState(null);
  const [best, setBest] = useState({});
  useEffect(() => { api.get("/vibe/best-all").then((r) => setBest(r.data.best)).catch(() => {}); }, []);
  const [note, setNote] = useState("");
  const [mode, setMode] = useState(null);
  useEffect(() => { const m = { designs: "all", inspiration: "posters", vibe: "vibe", rooms: "fit" }[tab]; if (m) setMode(m); }, [tab]);  // PRE1: InDesign sub-tabs drive the mode  // SIM2 (supersedes the FIT1 3-way toggle): Designs (all, best fit first) · Inspiration (Mood posters + World of Aesthetics)
  const [onlyFits, setOnlyFits] = useState(false);
  const preparing = !!d && (!d.styles?.length || !!d.preparing);
  const [ready, setReady] = useState(false);
  useEffect(() => {  // FM5 F5.1: while designs prepare, check quietly; when they finish, a calm note offers to show them (no reload, nothing moves mid-swipe, TV untouched)
    if (!preparing || ready) return undefined;
    const t = setInterval(() => api.get(`/families/${fid}/indesign`, { params: { theme, unit_id: unitId || undefined } })
      .then((r) => { if (r.data.styles?.length && !r.data.preparing) setReady(true); }).catch(() => {}), 5000);
    return () => clearInterval(t);
  }, [preparing, ready, fid, unitId, theme]);
  const showReady = () => load().then(() => setReady(false));
  const [fit, setFit] = useState(null);
  const [woa, setWoa] = useState(null);
  const [fitOpt, setFitOpt] = useState(null);
  const [woaPage, setWoaPage] = useState(0);
  const [posters, setPosters] = useState(null);  // PRES2: Mood posters + hearts on posters / inspiration
  const [hearts, setHearts] = useState(new Set());
  const [pf, setPf] = useState({});
  useEffect(() => { api.get(`/families/${fid}/posters`, { params: { unit_id: unitId } }).then((r) => { setPosters(r.data); setHearts(new Set(r.data.hearts)); }).catch(() => {}); }, [fid, unitId]);
  useEffect(() => {
    api.get(`/families/${fid}/fit`, { params: { theme, unit_id: unitId } }).then((r) => { setFit(r.data); setMode((m) => m || "all"); }).catch(() => { setFit({ has_sizes: false }); setMode((m) => m || "all"); });
    api.get(`/families/${fid}/inspiration`, { params: { theme } }).then((r) => setWoa(r.data)).catch(() => {});
  }, [fid, unitId, theme]);
  const cur = open && d?.styles.find((s) => s.style_id === open);
  useEffect(() => { onFocus({ theme, style_id: open, room_id: room, fit_mode: mode, fit_option: mode === "fit" ? fitOpt : null, woa_page: woaPage, woa_room: pf.woa_room, woa_level: pf.woa_level, poster: mode === "posters" ? pf.poster : null, poster_level: pf.poster_level, made: madeOpen, vibe: vibe?.id || (mode === "vibe" ? vibeTv : null),
    ...(oneHeart ? { insp_board: mode === "posters" ? pf.insp_board || null : null, heart: chip || null } : {}) }); }, [theme, open, room, mode, fitOpt, woaPage, pf, vibe, vibeTv, chip, madeOpen]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => { setNote(cur?.note || ""); }, [cur?.style_id, cur?.note]);
  const onHeart = unitId ? (c, on) => { const k = `${c.kind}:${c.id}`; setHearts((h) => { const n = new Set(h); if (on) n.add(k); else n.delete(k); return n; });
    op({ op: "insp_heart", value: JSON.stringify(c), note: on ? undefined : "off" }, { ok: on ? "Saved to the family's hearts" : "Heart removed" }); } : null;
  const seeLook = (x) => { setMode("all"); setTheme(x.theme); setRoom(null); setOpen(x.style_id); };
  const doOp = async (body, o) => { if (body.op === "compare" && body.value === "on" && (d?.compare.length || 0) >= 4) { toast.error("Compare up to 4 designs"); return; } return op(body, o); };
  if (!d && fit?.message) return <div className="space-y-4" data-testid="chapter-indesign">
    {!tab && <Segmented value={mode === "all" ? "all" : "posters"} onChange={setMode} testid="indesign-mode" options={SIM_MODES} />}
    {!oneHeart && <p className="text-xs font-semibold text-ink/55" data-testid="fit-staff-hint">Staff only: {fit.hint}</p>}
    {mode === "woa" ? <WoaView fid={fid} theme={theme} first={woa} onPage={setWoaPage} onFilter={(r, l) => setPf((x) => ({ ...x, woa_room: r, woa_level: l === "all" ? "all" : l }))} />
      : mode === "posters" ? <PresentGallery fam={{ id: fid, unit_id: null, name: famName }} role={user?.role} /> : <p className="pearl rounded-2xl p-4 text-sm text-ink/75" data-testid="indesign-no-flat">{fit.message}</p>}</div>;
  if (!d && error && mode !== "posters") return <p className="pearl max-w-xl rounded-2xl p-5 text-sm text-ink/75" data-testid="indesign-no-flat-type">{error}</p>;
  if (!d) return <div className="grid gap-4 md:grid-cols-3">{[0, 1, 2].map((i) => <div key={i} className="aspect-[3/4] lg-skeleton rounded-[26px]" />)}</div>;
  return (
    <div className="space-y-5" data-testid="chapter-indesign">
      <StaleBanner stale={stale} reload={load} />
      {preparing && !ready && <p className="glass rounded-2xl px-4 py-3 text-sm font-semibold text-ink/70" data-testid="designs-preparing">Getting designs ready…</p>}
      {ready && <div className="pearl flex flex-wrap items-center gap-3 rounded-2xl px-4 py-3 text-sm text-ink/80" role="status" data-testid="designs-ready-note">
        <span className="font-semibold">Designs are ready</span><span className="text-ink/60">for this flat.</span>
        <QuietButton onClick={showReady} data-testid="designs-ready-show">Show them</QuietButton></div>}
      {mode && <div className="flex flex-wrap items-center gap-3">
        {!tab && <Segmented value={["all", "fit", "vibe"].includes(mode) ? mode : "posters"} onChange={(m) => { setMode(m); setOpen(null); setRoom(null); setFitOpt(null); setWoaPage(0); }} testid="indesign-mode" options={fit?.has_sizes ? [...SIM_MODES, ROOM_MODE] : SIM_MODES} />}
        {mode === "all" && fit?.has_sizes && <label className="inline-flex min-h-[44px] items-center gap-2 text-sm font-semibold text-ink/70" data-testid="only-fits"><Toggle checked={onlyFits} onChange={setOnlyFits} label="Only what fits" testid="only-fits-toggle" />Only what fits</label>}
        {!oneHeart && fit && !fit.has_sizes && fit.hint && <span className="text-xs font-semibold text-ink/55" data-testid="fit-staff-hint">Staff only: {fit.hint}</span>}
      </div>}
      <div className="flex flex-wrap items-center gap-3">
        <Segmented value={theme} onChange={(t) => { setTheme(t); setOpen(null); setRoom(null); }} testid="indesign-tabs" options={d.categories.map((c) => ({ value: c.code, label: c.label }))} />
        <span className="text-sm text-ink/60">{d.flat_type.bhk}</span>
        {d.preparing_note && <span className="text-xs text-ink/50" data-testid="indesign-preparing-note">{d.preparing_note}</span>}
        {d.compare.length > 0 && <QuietButton onClick={() => setCmp(true)} data-testid="compare-open-btn"><Columns3 className="h-4 w-4" />Compare {d.compare.length}</QuietButton>}
      </div>
      {vibe && <VibeViewer vibe={vibe} staff onClose={() => setVibe(null)} />}
      {cmp ? <Compare fid={fid} unitId={unitId} close={() => setCmp(false)} best={best} onVibe={setVibe} /> : cur ? (
        <div className="grid gap-6 xl:grid-cols-[2fr_1fr]">
          <div className="min-w-0 space-y-3"><QuietButton onClick={() => { setOpen(null); setRoom(null); }} data-testid="tour-back-btn">All {d.theme_label} styles</QuietButton>{cur.package_id && <div data-testid="tour-film"><LookFilmLoader key={cur.package_id} pid={cur.package_id} onState={onFilm} /></div>}<Tour s={cur} showPrices={showPrices} onRoom={setRoom} focusRoom={room} /></div>
          <aside className="glass h-fit space-y-4 rounded-[28px] p-5" data-testid="style-decisions">
            <div className="font-serif text-3xl text-ink">{cur.name}</div><Palette colors={cur.palette} />
            <VibeBest v={best[cur.style_id]} onOpen={setVibe} testid="design-vibe-best" />
            <div className="pearl rounded-2xl p-4 text-sm text-ink/80" data-testid="why-this-style"><div className="eyebrow mb-1">Why this style</div>{cur.why}</div>
            <label className="grid gap-1 text-xs font-semibold text-ink/60">Staff note (never on TV)
              <textarea value={note} onChange={(e) => setNote(e.target.value)} onBlur={() => note !== cur.note && op({ op: "note", style_id: cur.style_id, note }, { ok: "Note saved" })} className="glass min-h-[70px] rounded-xl p-3 text-sm" data-testid="style-note-input" /></label>
            <PrimaryButton disabled={cur.chosen} onClick={() => op({ op: "choose", style_id: cur.style_id }, { undo: () => op({ op: "undo_choose" }) })} data-testid="tour-choose-btn"><Check className="h-4 w-4" />{cur.chosen ? "Chosen" : "Choose this style"}</PrimaryButton>
          </aside>
        </div>
      ) : mode === "fit" && fit?.has_sizes ? <FitView fit={fit} styles={d.styles} onOption={setFitOpt}
          renderCard={(s) => <StyleCard s={s} showPrices={showPrices} open={(x) => setOpen(x.style_id)} op={doOp} film={setFilm} fid={fid} hearts={oneHeart} />} />
        : mode === "woa" ? <WoaView fid={fid} theme={theme} first={woa} onPage={setWoaPage} hearts={hearts} onHeart={onHeart} onFilter={(r, l) => setPf((x) => ({ ...x, woa_room: r, woa_level: l === "all" ? "all" : l }))} />
        : mode === "vibe" ? <VibeSection staff onOpen={setVibeTv} heartSlot={oneHeart ? (v) => <RoomHeart c={{ key: `vibe:${v.id}`, kind: "vibe", title: v.title, asset_id: v.asset_id, img: v.thumb_url, source: "InDesign · Home Vibe" }} preset="whole" testid={`vibe-heart-${v.id}`} /> : null} />
        : mode === "posters" && oneHeart ? <div className="space-y-8" data-testid="inspiration-tab"><PresentGallery fam={{ id: fid, unit_id: unitId, name: famName }} role={user?.role}
          onViewing={(code) => setPf((x) => ({ ...x, insp_board: code }))}
          heartSlot={(b) => <RoomHeart c={{ key: `board:${b.code}`, kind: "board", title: b.title, asset_id: b.asset_id, source: "InDesign · Inspiration" }} presetName={b.room} legacy={b.hearted ? "love" : null} testid={`board-heart-${b.code}`} />} /></div>
        : mode === "posters" ? <div className="space-y-8" data-testid="inspiration-tab"><PresentGallery fam={{ id: fid, unit_id: unitId, name: famName }} role={user?.role} />
          <WoaView fid={fid} theme={theme} first={woa} onPage={setWoaPage} hearts={hearts} onHeart={onHeart} onFilter={(r, l) => setPf((x) => ({ ...x, woa_room: r, woa_level: l === "all" ? "all" : l }))} /></div>
        : madeOpen && d.made?.find((m) => m.id === madeOpen) ? <MadeTour m={d.made.find((m) => m.id === madeOpen)} hearts={oneHeart} onBack={() => setMadeOpen(null)} />
        : <div className="space-y-10"><MadeForFlat made={d.made} hearts={oneHeart} onOpen={setMadeOpen} />
          <AllDesigns d={d} fit={fit} onlyFits={onlyFits} card={(s) => <StyleCard key={s.style_id} s={s} showPrices={showPrices} open={(x) => setOpen(x.style_id)} op={doOp} film={setFilm} fid={fid} hearts={oneHeart} />} /></div>}
      <Dialog open={!!film} onOpenChange={(o) => !o && closeFilm()}>
        <DialogContent className="max-w-5xl bg-[#FBF7F0] p-4 sm:p-6" data-testid="film-dialog">
          <DialogTitle className="font-serif text-2xl text-ink">{film?.name} · film</DialogTitle>
          {film && <LookFilmLoader pid={film.package_id} onState={onFilm} />}
        </DialogContent>
      </Dialog>
      {d.history.length > 0 && <details className="text-sm" data-testid="choice-history"><summary className="cursor-pointer font-semibold text-ink/70">Choice history ({d.history.length})</summary>
        <ul className="mt-2 space-y-1">{[...d.history].reverse().map((h, i) => <li key={i} className="text-ink/70"><span className="text-xs text-ink/45">{h.ist}</span> · <b>{h.actor}</b> · {h.action === "chose" ? `Chose ${h.style} (${h.category}) · revision ${h.rev}` : `Undo — back to ${h.style || "no style"}`}</li>)}</ul></details>}
    </div>
  );
}
