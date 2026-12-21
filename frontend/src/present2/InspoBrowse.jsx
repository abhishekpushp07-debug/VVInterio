import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { toast } from "sonner";
import { ChevronDown, ChevronUp, Search, X } from "lucide-react";
import { filterCats } from "../lib/catsearch";
import { api, errMsg } from "../lib/api";
import { Card } from "./cards/Card";
import { Overlays, chipFor, useHearts } from "./InspirationShell";
import { Crumbs, useBackLevel } from "./backstack";

// PRE4 — Inspirational (pool + "From other homes") and World of Aesthetics as CARD1 cards by category: room chips, category toggles, lazy rows.
const FIRST = 12;
const STEP = 4;  // REL1: rows mount a few at a time as the list scrolls, so the first screen paints fast and stays light

function More({ onMore }) {
  const ref = useRef(null);
  useEffect(() => {
    const io = new IntersectionObserver((e) => { if (e[0].isIntersecting) onMore(); }, { rootMargin: "600px" });
    if (ref.current) io.observe(ref.current);
    return () => io.disconnect();
  }, [onMore]);
  return <div ref={ref} className="h-24 animate-pulse rounded-3xl bg-paper-2" data-testid="p4-more" />;
}
const TAB_NAME = { inspirational: "Inspirational", woa: "World of Aesthetics" };
const pill = (on) => `flex min-h-[44px] shrink-0 items-center gap-1.5 rounded-full px-4 text-sm font-semibold transition-colors duration-200 ${on ? "bg-ink text-white" : "bg-white/60 text-ink/75 hover:bg-white"}`;

function useBrowse(sid, tab, init, patch) {
  const [room, setRoom] = useState(init?.sub === tab ? init.room || null : null);
  const [cat, setCat] = useState(init?.sub === tab ? init.cat || null : null);
  const [d, setD] = useState(null);
  const seq = useRef(0);
  const load = useCallback(() => {
    const n = ++seq.current;  // REQ-1947: only the newest room / category answer is shown
    return api.get(`/card1/${sid}/${tab}`, { params: { room: room || undefined, category: cat || undefined } })
      .then((r) => { if (n === seq.current) setD(r.data); }).catch((e) => { if (n === seq.current) setD({ error: errMsg(e), groups: [], rooms: [], categories: [], hearts: {}, room, category: cat }); });
  }, [sid, tab, room, cat]);
  useEffect(() => { setD(null); load(); }, [load]);
  useEffect(() => { patch?.({ sub: tab, focus: { p3_room: room, p3_cat: cat } }); }, [tab, room, cat]);  // eslint-disable-line react-hooks/exhaustive-deps -- the TV follows
  const ready = !!d && (d.room ?? null) === (room ?? null) && (d.category ?? null) === (cat ?? null);  // the list on screen is for the chip that is on
  return { d, setD, room, setRoom, cat, setCat, load, ready };
}

// INSP6: the WoA sticky category bar, shared with the Specific section (same chips, same scroll-to-row)
export function CatBar({ items, active, onPick, prefix = "p4" }) {
  return <div className="sticky z-20 -mx-1 flex gap-2 overflow-x-auto rounded-2xl bg-[#F4EFE7]/90 px-1 py-1.5 backdrop-blur-xl" style={{ top: stickTop() }} data-testid={`${prefix}-cats`}>{items.map((x) => <button key={x.id} type="button" aria-pressed={active === x.id} onClick={() => onPick(x.id)}
    className={`flex min-h-[44px] shrink-0 items-center gap-1.5 rounded-full border px-3.5 text-xs font-semibold transition-colors ${active === x.id ? "border-ink bg-ink text-white" : "border-ink/15 text-ink/70"}`} data-testid={`${prefix}-cat-${x.id}`}>
    {x.name}<span className="opacity-60">{x.count}</span></button>)}</div>;
}

export function CatSearch({ q, setQ, testid = "p4-cat-search" }) {  // INSP6 REQ-2545: names + synonyms (tv cabinet, almirah, mandir …)
  return <div className="flex h-11 max-w-md items-center gap-2 rounded-full bg-white/70 px-4 ring-1 ring-ink/10 focus-within:ring-ink/30">
    <Search className="h-4 w-4 shrink-0 text-ink/40" /><input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Find a category — sofa, TV unit, almirah…" aria-label="Find a category"
      className="min-w-0 flex-1 bg-transparent text-sm outline-none" data-testid={testid} />
    {q && <button type="button" onClick={() => setQ("")} aria-label="Clear" className="flex h-8 w-8 items-center justify-center rounded-full text-ink/50 hover:bg-ink/5" data-testid={`${testid}-clear`}><X className="h-4 w-4" /></button>}</div>;
}

export function NoCat({ q, onClear, testid = "p4-cat-nomatch" }) {  // REQ-2547
  return <div className="flex flex-wrap items-center gap-3 rounded-2xl border border-dashed border-ink/15 px-5 py-6 text-sm text-ink/60" data-testid={testid}>
    No category matches '{q}'<button type="button" onClick={onClear} className="min-h-[44px] rounded-full bg-ink px-5 text-sm font-semibold text-white" data-testid={`${testid}-clear`}>Clear</button></div>;
}

function Filters({ b, jump, cats }) {
  const { d, room, setRoom, cat } = b;
  return <div className="contents">
    <div className="flex gap-2 overflow-x-auto pb-1" data-testid="p4-rooms">
      <button type="button" onClick={() => setRoom(null)} className={pill(!room)} data-testid="p4-room-all">All rooms</button>
      {d.rooms.map((x) => <button key={x.id} type="button" onClick={() => setRoom(room === x.id ? null : x.id)} className={pill(room === x.id)} data-testid={`p4-room-${x.id}`}>
        {x.name}<span className="text-[11px] opacity-60">{x.count}</span></button>)}</div>
    <CatBar items={cats} active={cat} onPick={jump} />
  </div>;
}

// INSP5: sticky category chips scroll to their aisle (the aisle filter stays for "See all" and when the aisle isn't on the page)
export const headTop = () => (document.querySelector("[data-testid=present-header]")?.getBoundingClientRect().height || 0) + 20;
export const stickTop = () => headTop() + (document.querySelector("[data-sticky-tabs]")?.getBoundingClientRect().height || 0);  // LIVE2: CatBar stacks under the sticky section tabs
export const scrollToAisle = (id, tries = 8, row = "p4-row") => {
  const el = document.querySelector(`[data-testid="${row}-${id}"]`);
  if (!el) { if (tries) requestAnimationFrame(() => scrollToAisle(id, tries - 1, row)); return; }
  const go = (smooth) => window.scrollTo({ top: el.getBoundingClientRect().top + window.scrollY - stickTop() - 70, behavior: smooth ? "smooth" : "auto" });
  go(true);
  [450, 800, 1150].forEach((t) => setTimeout(() => { if (Math.abs(el.getBoundingClientRect().top - stickTop() - 70) > 8) go(false); }, t));  // lazy rows settle their real height while scrolling
};

function Row({ g, d, h, onOpen, onAll }) {
  const [open, setOpen] = useState(true);
  return <div className="space-y-2" data-testid={`p4-row-${g.id}`}>
    <button type="button" onClick={() => setOpen(!open)} className="flex min-h-[44px] w-full items-center justify-between text-left" aria-expanded={open} data-testid={`p4-row-toggle-${g.id}`}>
      <span className="text-sm font-semibold text-ink">{g.name} <span className="font-normal text-ink/45">{g.count}</span></span>{open ? <ChevronUp className="h-4 w-4 text-ink/50" /> : <ChevronDown className="h-4 w-4 text-ink/50" />}</button>
    {open && <div className="grid grid-cols-2 gap-3 lg:grid-cols-3 xl:grid-cols-4" data-testid={`p4-row-grid-${g.id}`}>
      {g.cards.map((c) => <Card key={c.key} c={{ ...c, hearted: !!d.hearts[c.key] }} chip={d.hearts[c.key] ? `♥ ${d.hearts[c.key].chip}` : null} onOpen={() => onOpen(c)} onInfo={() => h.setInfo(c)} onHeart={() => h.setSheet(c)} />)}</div>}
    {open && g.count > g.cards.length && <button type="button" onClick={onAll} className="min-h-[44px] text-xs font-semibold text-ink/60 underline-offset-4 hover:underline" data-testid={`p4-row-all-${g.id}`}>Show all ({g.count})</button>}
  </div>;
}

export function InspoBrowse({ sid, tab, patch, init, onDone }) {
  const b = useBrowse(sid, tab, { sub: init?.sub, room: init?.room, cat: init?.cat }, patch);
  const { d, setD, room, cat } = b;
  const h0 = useHearts(sid, d, setD, patch);
  const h = { ...h0, setSheet: (c) => { if (c && !b.ready) { toast("One moment — loading this room"); return; } h0.setSheet(c); } };  // never a heart for the previous room
  useEffect(() => { h0.setSheet(null); }, [room, cat]);  // eslint-disable-line react-hooks/exhaustive-deps
  const [q, setQ] = useState("");
  const groups = useMemo(() => (tab === "woa" && q ? filterCats(d?.groups || [], q) : d?.groups || []), [d, q, tab]);
  const catList = useMemo(() => (tab === "woa" && q ? filterCats(d?.categories || [], q) : d?.categories || []), [d, q, tab]);
  const flat = useMemo(() => groups.flatMap((g) => g.cards), [groups]);
  const [shown, setShown] = useState(STEP);
  useEffect(() => { setShown(STEP); }, [room, cat, tab, q]);
  const more = useCallback(() => setShown((n) => n + STEP), []);
  const jump = (id) => {  // INSP5: a chip mounts the rows up to its aisle, then scrolls there; with a filter on it stays a filter
    const i = groups.findIndex((g) => g.id === id);
    if (cat || i < 0) { b.setCat(cat === id ? null : id); return; }
    if (i >= shown) setShown(i + 1);
    scrollToAisle(id);
  };
  useBackLevel(!!room, () => b.setRoom(null));  // LIVE2: phone / browser back steps out of a room, then a category
  useBackLevel(!!cat, () => b.setCat(null));
  const all = (g) => api.get(`/card1/${sid}/${tab}`, { params: { room: room || undefined, category: cat || undefined, group: g.id } })
    .then((r) => setD((x) => ({ ...x, groups: x.groups.map((y) => (y.id === g.id ? r.data.groups.find((z) => z.id === g.id) || y : y)) }))).catch((e) => toast.error(errMsg(e)));
  if (!d) return <div className="space-y-3" data-testid="p4-loading">{[0, 1].map((i) => <div key={i} className="h-48 animate-pulse rounded-3xl bg-paper-2" />)}</div>;
  if (!d.error && !d.vv) return onDone(d);  // older (non-VV) flats keep the existing Inspiration chapter
  const cats = [...new Set([...(d.flat_categories || []), ...d.categories.map((x) => x.name).filter((x) => x !== "More ideas" && x !== "Boards" && x !== "Patterns")])].slice(0, 16);
  return <section className="space-y-5" data-testid={`p4-${tab}`}>
    {(room || cat) && <Crumbs testid="p4-crumbs" onBack={() => (cat ? b.setCat(null) : b.setRoom(null))} items={[
      { label: "Inspiration", onClick: () => { b.setCat(null); b.setRoom(null); } },
      { label: TAB_NAME[tab], onClick: () => { b.setCat(null); b.setRoom(null); } },
      ...(room ? [{ label: d.rooms?.find((x) => x.id === room)?.name || "Room", onClick: () => b.setCat(null) }] : []),
      ...(cat ? [{ label: d.categories?.find((x) => x.id === cat)?.name || "Category" }] : [])]} />}
    {tab === "woa" && <CatSearch q={q} setQ={setQ} />}
    <Filters b={b} jump={jump} cats={catList} />
    <p className="text-xs text-ink/50" data-testid="p4-count">{q ? `${groups.reduce((n, g) => n + g.count, 0)} ideas in ${groups.length} ${groups.length === 1 ? "category" : "categories"}` : `${d.total} ${d.total === 1 ? "idea" : "ideas"}`}</p>
    {d.error && <p className="text-sm text-ink/55" data-testid="p4-error">{d.error}</p>}
    {q && !groups.length ? <NoCat q={q} onClear={() => setQ("")} />
      : !groups.length ? <p className="text-sm text-ink/55" data-testid="p4-empty">No items in this category yet</p>
      : groups.slice(0, shown).map((g) => <Row key={g.id} g={g} d={d} h={h} onAll={() => all(g)} onOpen={(c) => { h.setView(flat.findIndex((x) => x.key === c.key)); h.mirror(c); }} />)}
    {groups.length > shown && <More onMore={more} />}
    <Overlays h={h} list={flat.map((c) => ({ ...c, hearted: !!d.hearts[c.key] }))} d={d} current={d.room || d.all_spaces[0]?.id} chipOf={chipFor(d)} cats={cats} />
  </section>;
}
