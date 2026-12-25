import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { toast } from "sonner";
import { X } from "lucide-react";
import { api, errMsg } from "../lib/api";
import { Card, Viewer, src } from "./cards/Card";
import { HeartSheet } from "./cards/HeartSheet";
import { SafeImg } from "../components/SafeImg";
import { Crumbs, useBackLevel } from "./backstack";

// HJ3 — Home Jewels: a calm boutique per room (approved jewels only). ♥ = CARD1 kind `jewel`, several per room, 10 s Undo.
const FILTERS = [["style", "Style"], ["material", "Material"], ["colours", "Colour"], ["placement", "Placement"], ["size", "Size"]];
const cache = new Map();
let on = null;
export const jewelsOn = () => (on ||= api.get("/hj3/settings").then((r) => r.data.show_chapter).catch(() => false));
const has = (c, k, v) => (Array.isArray(c[k]) ? c[k].includes(v) : c[k] === v);

function Chips({ items, f, setF }) {
  const [open, setOpen] = useState(null);
  const vals = (k) => [...new Set(items.flatMap((c) => (Array.isArray(c[k]) ? c[k] : c[k] ? [c[k]] : [])))].sort();
  return <div className="relative flex flex-wrap items-center gap-2" data-testid="jewels-filters">
    {FILTERS.map(([k, l]) => <div key={k} className="relative">
      <button type="button" onClick={() => setOpen(open === k ? null : k)} className={`min-h-[40px] rounded-full px-4 text-sm font-semibold capitalize ${f[k] ? "bg-ink text-white" : "glass text-ink/75"}`} data-testid={`jewels-filter-${k}`}>{f[k] || l}</button>
      {open === k && <div className="glass absolute left-0 top-12 z-30 flex max-h-72 w-56 flex-col overflow-y-auto rounded-2xl p-2 shadow-xl" data-testid={`jewels-filter-menu-${k}`}>
        {vals(k).map((v) => <button key={v} type="button" onClick={() => { setF({ ...f, [k]: v }); setOpen(null); }} className="min-h-[40px] rounded-xl px-3 text-left text-sm capitalize hover:bg-white/60" data-testid={`jewels-filter-${k}-${v.toLowerCase().replace(/[^a-z0-9]+/g, "-")}`}>{v}</button>)}</div>}
    </div>)}
    {Object.values(f).some(Boolean) && <button type="button" onClick={() => setF({})} className="min-h-[40px] rounded-full px-3 text-sm font-semibold text-[#17628D]" data-testid="jewels-clear"><X className="mr-1 inline h-3.5 w-3.5" />Clear</button>}
  </div>;
}

// LIVE3: one horizontal row per category, best first, with "Show all (N)" → that category's grid
function Aisle({ a, cards, open, heart, chipOf, onAisle, onAll }) {
  return <section className="space-y-3" data-testid={`jewels-aisle-${a.key}`}>
    <div className="flex items-baseline justify-between gap-3">
      <button type="button" onClick={() => onAisle(a.key)} className="min-w-0 truncate text-left font-serif text-2xl text-ink" data-testid={`jewels-aisle-title-${a.key}`}>{a.name} <span className="text-sm text-ink/45">{cards.length}</span></button>
      <button type="button" onClick={() => onAll(a.key)} className="min-h-[40px] shrink-0 whitespace-nowrap rounded-full px-4 text-sm font-semibold text-[#17628D] transition-colors hover:bg-white/60" data-testid={`jewels-showall-${a.key}`}>Show all ({cards.length})</button>
    </div>
    <div className="flex snap-x gap-4 overflow-x-auto pb-2">{cards.slice(0, 12).map((c) => <div key={c.key} className="w-[min(290px,72vw)] shrink-0 snap-start" data-testid={`jewel-${c.id}`}>
      <Card c={c} chip={chipOf(c)} onOpen={() => open(c, a.key)} onInfo={() => open(c, a.key)} onHeart={() => heart(c)} /></div>)}</div>
  </section>;
}

export function JewelStore({ sid, patch, initRoom, onFocus }) {
  const [room, setRoom] = useState(initRoom || null);
  const [d, setD] = useState(cache.get(`${sid}:${initRoom || ""}`) || null);
  const [f, setF] = useState({});
  const [all, setAll] = useState(null);  // LIVE3: the category open in Show all
  const [cat, setCat] = useState(null);  // LIVE3: the category chip
  const at = useRef(0);
  const [view, setView] = useState(null);
  const [sheet, setSheet] = useState(null);
  const [hearts, setHearts] = useState(d?.hearts || {});
  const filtered = Object.values(f).some(Boolean);
  const showAll = (k) => { at.current = window.scrollY; setAll(k); window.scrollTo({ top: 0 }); onFocus?.({ jewel_room: d.room || "whole", jewel_aisle: k, jewel_all: true }); };
  const closeAll = () => { setAll(null); const go = () => window.scrollTo({ top: at.current }); requestAnimationFrame(go); setTimeout(go, 120); onFocus?.({ jewel_room: d?.room || "whole", jewel_aisle: null, jewel_all: false }); };
  useBackLevel(!!all, closeAll);  // LIVE3: back leaves Show all (same scroll), then the filter
  useBackLevel(!!cat && !all, () => setCat(null));
  useBackLevel(filtered, () => setF({}));
  const load = useCallback(() => api.get(`/hj3/${sid}/store`, { params: { room: room || undefined } }).then((r) => { cache.set(`${sid}:${room || ""}`, r.data); setD(r.data); setHearts(r.data.hearts); })
    .catch((e) => setD({ rooms: [], items: [], aisles: [], goes: [], mine: [], message: errMsg(e) })), [sid, room]);
  useEffect(() => { load(); }, [load]);
  useEffect(() => { if (d?.room !== undefined) onFocus?.({ jewel_room: d.room || "whole", jewel_aisle: null }); }, [d?.room]);  // eslint-disable-line react-hooks/exhaustive-deps
  const items = useMemo(() => (d?.items || []).filter((c) => Object.entries(f).every(([k, v]) => !v || has(c, k, v))).map((c) => ({ ...c, hearted: !!hearts[c.key] })), [d, f, hearts]);
  const by = useMemo(() => Object.fromEntries(items.map((c) => [c.key, c])), [items]);
  const mine = Object.entries(hearts).filter(([k, h]) => k.startsWith("jewel:") && h.rooms.includes(d?.room)).map(([k]) => (d?.items || []).find((c) => c.key === k)).filter(Boolean);
  const chipOf = (c) => (hearts[c.key] ? `♥ ${hearts[c.key].chip}` : null);
  const mirror = (c) => patch?.({ viewer: c ? { asset_id: c.asset_id, caption: c.title, key: c.key } : {} });
  const open = (c, aisle, list = items) => { setView({ list, i: list.findIndex((x) => x.key === c.key) }); mirror(c); if (aisle) onFocus?.({ jewel_room: d.room || "whole", jewel_aisle: aisle }); };
  const done = (r, msg) => { setHearts(r.data.hearts); toast(msg, { duration: 10000, position: "top-center", action: { label: "Undo", onClick: () => api.post(`/card1/${sid}/undo`, { undo_id: r.data.undo_id }).then((u) => setHearts(u.data.hearts)).catch((e) => toast.error(errMsg(e))) } }); };
  const save = async (c, sel) => { const r = await api.post(`/card1/${sid}/heart`, { key: c.key, kind: "jewel", title: c.title, asset_id: c.asset_id, img: c.large, source: "Home Jewels", ...sel }); setSheet(null); done(r, `♥ ${c.title}`); };
  const remove = async (c) => { const r = await api.post(`/card1/${sid}/unheart`, { key: c.key }); setSheet(null); done(r, "Removed"); };
  if (!d) return <div className="mx-auto mt-8 h-[60vh] max-w-[1500px] animate-pulse rounded-[32px] bg-paper-2" data-testid="jewels-loading" />;
  const goes = d.goes.map((k) => by[k]).filter(Boolean);
  const aisles = [...(goes.length ? [{ key: "goes", name: "Goes with your pattern", cards: goes }] : []), ...d.aisles.map((a) => ({ ...a, cards: a.keys.map((k) => by[k]).filter(Boolean) })).filter((a) => a.cards.length)];
  const roomName = [...d.rooms, { id: "whole", name: "Whole home" }].find((r) => r.id === (d.room || "whole"))?.name;
  return <main className="mx-auto mt-8 max-w-[1500px] space-y-8 pb-28" data-testid="chapter-jewels">
    {(all || filtered) && <Crumbs testid="jewels-crumbs" onBack={() => (all ? closeAll() : setF({}))} items={[
      { label: "Home Jewels", onClick: () => { if (all) closeAll(); setF({}); } },
      ...(filtered && !all ? [{ label: Object.values(f).filter(Boolean).join(" · ") }] : []),
      ...(all ? [{ label: aisles.find((a) => a.key === all)?.name || "All" }] : [])]} />}
    <div className="flex gap-2 overflow-x-auto pb-1" data-testid="jewels-rooms">{[...d.rooms, { id: "whole", name: "Whole home" }].map((r) => <button key={r.id} type="button" onClick={() => { setRoom(r.id); setF({}); setAll(null); setCat(null); onFocus?.({ jewel_room: r.id, jewel_aisle: null }); }}
      className={`min-h-[44px] whitespace-nowrap rounded-full px-4 text-sm font-semibold transition-colors ${(d.room || "whole") === r.id ? "bg-ink text-white" : "bg-white/60 text-ink/70"}`} data-testid={`jewels-room-${r.id}`}>{r.name}</button>)}</div>
    {d.message && <p className="pearl max-w-xl rounded-2xl p-5 text-sm text-ink/75" data-testid="jewels-message">{d.message}</p>}
    {d.hero && !all && <section className="relative overflow-hidden rounded-[32px]" data-testid="jewels-hero">
      <SafeImg src={src(d.hero.large)} alt={d.hero.title} title={d.hero.title} className="h-[44vh] min-h-[280px] w-full object-cover" box="h-[44vh] w-full" />
      <div className="absolute inset-x-0 bottom-0 bg-gradient-to-t from-black/55 to-transparent p-8"><h1 className="font-serif text-4xl text-white sm:text-5xl" data-testid="jewels-hero-line">{d.room ? `Little things that make ${d.room_name} yours` : "Little things that make your home yours"}</h1></div></section>}
    {!d.items.length && !d.message && <p className="font-serif text-2xl text-ink/60" data-testid="jewels-empty">No jewels for this room yet</p>}
    {d.items.length > 0 && !all && <div className="flex flex-wrap items-center gap-3"><Chips items={d.items} f={f} setF={setF} /></div>}
    {aisles.length > 1 && !all && <div className="flex gap-2 overflow-x-auto pb-1" data-testid="jewels-cats">{[{ key: null, name: "All" }, ...aisles].map((a) => <button key={a.key || "all"} type="button" onClick={() => setCat(a.key)}
      className={`min-h-[40px] whitespace-nowrap rounded-full px-4 text-sm font-semibold transition-colors ${cat === a.key ? "bg-[#17628D] text-white" : "glass text-ink/70"}`} data-testid={`jewels-cat-${a.key || "all"}`}>{a.name}{a.cards && <span className="ml-1.5 opacity-60">{a.cards.length}</span>}</button>)}</div>}
    {d.items.length > 0 && !items.length && <p className="text-lg text-ink/60" data-testid="jewels-nomatch">Nothing matches — <button type="button" onClick={() => setF({})} className="font-semibold text-[#17628D] underline" data-testid="jewels-nomatch-clear">Clear filters</button></p>}
    {all ? (() => { const a = aisles.find((x) => x.key === all); const list = a?.cards || []; return <div className="grid grid-cols-2 gap-4 sm:grid-cols-3 xl:grid-cols-4" data-testid="jewels-grid" data-count={list.length}>{list.map((c) => <div key={c.key} data-testid={`jewel-grid-${c.id}`}>
      <Card c={c} chip={chipOf(c)} onOpen={() => open(c, all, list)} onInfo={() => open(c, all, list)} onHeart={() => setSheet(c)} /></div>)}</div>; })()
      : aisles.filter((a) => !cat || a.key === cat).map((a) => <Aisle key={a.key} a={a} cards={a.cards} open={(c, k) => open(c, k, a.cards)} heart={setSheet} chipOf={chipOf} onAll={showAll} onAisle={(k) => onFocus?.({ jewel_room: d.room || "whole", jewel_aisle: k })} />)}
    {d.room && <div className="glass fixed bottom-4 left-1/2 z-20 flex w-max max-w-[calc(100%-2rem)] -translate-x-1/2 items-center gap-3 overflow-x-auto rounded-full px-4 py-2" data-testid="jewels-tray">
      <span className="whitespace-nowrap text-sm font-semibold text-ink">Your jewels · {mine.length}</span>
      {mine.map((c) => <button key={c.key} type="button" onClick={() => open(c, null, mine.map((x) => ({ ...x, hearted: true })))} className="h-11 w-11 shrink-0 overflow-hidden rounded-full" data-testid={`jewels-tray-${c.id}`}><img src={src(c.img)} alt={c.title} className="h-full w-full object-cover" /></button>)}
      {!mine.length && <span className="hidden truncate text-sm text-ink/50 sm:inline">Tap ♥ on a jewel to add it to {d.room_name}</span>}</div>}
    {view && <Viewer list={view.list} index={view.i} onIndex={(i) => { setView({ ...view, i }); mirror(view.list[i]); }} onClose={() => { setView(null); mirror(null); }} chipOf={chipOf} onHeart={(c) => setSheet(c)} />}
    {sheet && <HeartSheet c={sheet} spaces={d.rooms} current={d.room} saved={hearts[sheet.key]} onSave={(sel) => save(sheet, sel)} onRemove={() => remove(sheet).catch((e) => toast.error(errMsg(e)))} onClose={() => setSheet(null)} />}
  </main>;
}
