import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { toast } from "sonner";
import { Check, ChevronDown, ChevronUp } from "lucide-react";
import { api, errMsg } from "../lib/api";
import { Toggle } from "../components/kit";
import InspirationChapter from "../pages/insp2/InspirationChapter";
import { Card, Details, Viewer, src } from "./cards/Card";
import { HeartSheet } from "./cards/HeartSheet";
import { CatBar, InspoBrowse, headTop, scrollToAisle } from "./InspoBrowse";
import { backKey } from "./ChooseHub";
import { SafeImg } from "../components/SafeImg";

// PRE3 — Inspiration chapter: Pattern · Specific (new, VV flats) · Inspirational · World of Aesthetics (existing, unchanged).
const TABS = [["pattern", "Pattern"], ["specific", "Specific"], ["inspirational", "Inspirational"], ["woa", "World of Aesthetics"]];
const FIRST = 12;

function useInspo(sid, init, patch, tab) {
  const [space, setSpace] = useState(init || null);
  const [d, setD] = useState(null);
  const load = useCallback((sp) => api.get(`/card1/${sid}/inspo`, { params: { space: sp || undefined } }).then((r) => setD(r.data)).catch((e) => setD({ vv: false, error: errMsg(e) })), [sid]);
  useEffect(() => { load(space); }, [load, space]);
  const cur = space || d?.space?.id;
  useEffect(() => { if (cur) patch?.({ sub: tab, focus: { p3_space: cur } }); }, [cur]);  // eslint-disable-line react-hooks/exhaustive-deps -- the TV follows tab + space
  const recount = () => api.get(`/card1/${sid}/inspo`, { params: { space: cur } }).then((r) => setD(r.data)).catch(() => {});
  return { d, setD, space: cur, setSpace, load, recount };
}

function Chips({ d, cur, onPick, mode }) {
  return <div className="flex gap-2 overflow-x-auto pb-1" data-testid={`p3-chips-${mode}`}>{d.spaces.map((c) => {
    const on = c.id === cur;
    const tag = mode === "pattern" ? (c.pattern ? <Check className="h-3.5 w-3.5" /> : c.default_pattern ? <span className="text-[10px] font-semibold uppercase tracking-wider opacity-60">Default</span> : null)
      : <span className="text-[11px] opacity-70">{c.chosen}/{c.categories}</span>;
    return <button key={c.id} type="button" onClick={() => onPick(c.id)} aria-pressed={on} data-testid={`p3-chip-${mode}-${c.id}`}
      className={`flex min-h-[44px] shrink-0 items-center gap-2 rounded-full px-4 text-sm font-semibold transition-colors ${on ? "bg-ink text-white" : "bg-white/60 text-ink/75"}`}>{c.name}{tag}</button>;
  })}</div>;
}

export function useHearts(sid, d, setD, patch, after) {
  const [view, setView] = useState(null);
  const [info, setInfo] = useState(null);
  const [sheet, setSheet] = useState(null);
  const set = (h) => setD((x) => ({ ...x, hearts: h }));
  const undoable = (r, msg) => toast(msg, { duration: 10000, action: { label: "Undo", onClick: () => api.post(`/card1/${sid}/undo`, { undo_id: r.data.undo_id }).then((u) => { set(u.data.hearts); after?.(); }).catch((e) => toast.error(errMsg(e))) } });
  const save = async (c, sel) => {
    const r = await api.post(`/card1/${sid}/heart`, { key: c.key, kind: c.kind, title: c.title, asset_id: c.asset_id, img: c.img, source: c.source, category_id: c.category_id, allow_several: c.allow_several, ...sel });
    set(r.data.hearts);
    after?.();
    if (r.data.replaced.length) undoable(r, "Replaced · Undo");
    return r;
  };
  const remove = async (c) => { const r = await api.post(`/card1/${sid}/unheart`, { key: c.key }); set(r.data.hearts); after?.(); undoable(r, "Removed · Undo"); };
  const mirror = (c) => patch?.({ viewer: c ? { asset_id: c.asset_id, caption: c.title, key: c.key } : {} });
  return { view, setView, info, setInfo, sheet, setSheet, save, remove, mirror };
}

export function Overlays({ h, list, d, current, chipOf, cats }) {
  return <>
    {h.view !== null && <Viewer list={list} index={h.view} onIndex={(i) => { h.setView(i); h.mirror(list[i]); }} onClose={() => { h.setView(null); h.mirror(null); }} chipOf={chipOf} onHeart={(c) => h.setSheet(c)} />}
    {h.info && <Details c={{ ...h.info, hearted: !!d.hearts[h.info.key] }} staff onClose={() => h.setInfo(null)} onRefile={() => { h.setSheet(h.info); h.setInfo(null); }} />}
    {h.sheet && <HeartSheet c={h.sheet} cats={cats} spaces={d.all_spaces} current={current} saved={d.hearts[h.sheet.key]} onSave={async (sel) => { await h.save(h.sheet, sel); h.setSheet(null); }}
      onRemove={() => h.remove(h.sheet).then(() => h.setSheet(null)).catch((e) => toast.error(errMsg(e)))} onClose={() => h.setSheet(null)} />}
  </>;
}

export const chipFor = (d) => (c) => (d.hearts[c.key] ? `♥ ${d.hearts[c.key].chip}` : c.show_default ? "Default" : null);
const EMPTY = { pattern: "No patterns for this room yet", items: "No items in this category yet" };  // INSP5 REQ-2174, as written
const Empty = ({ kind = "items" }) => <div className="flex min-h-[220px] items-center justify-center rounded-[22px] border border-dashed border-ink/15 bg-paper-2/50 px-6 text-center" data-testid="p3-empty">
  <p className="text-sm text-ink/55">{EMPTY[kind]}</p></div>;

function PatternView({ sid, patch, onDone, init }) {
  const { d, setD, space, setSpace, recount } = useInspo(sid, init, patch, "pattern");
  const [auto, setAuto] = useState(true);
  const h = useHearts(sid, d, setD, patch, recount);
  const timer = useRef(null);
  useEffect(() => () => clearTimeout(timer.current), []);
  if (!d) return <div className="h-64 animate-pulse rounded-3xl bg-paper-2" data-testid="p3-loading" />;
  if (!d.vv) return onDone(d);
  const cards = d.space.patterns.map((c) => ({ ...c, hearted: !!d.hearts[c.key] }));
  const love = async (c) => {
    if (d.hearts[c.key]) return h.remove(c);
    await h.save(c, { rooms: [space], whole: false });
    const i = d.spaces.findIndex((x) => x.id === space);
    if (auto && i < d.spaces.length - 1) timer.current = setTimeout(() => setSpace(d.spaces[i + 1].id), 600);  // Auto-advance
  };
  return <section className="space-y-5" data-testid="p3-pattern">
    <div className="flex flex-wrap items-center justify-between gap-3"><Chips d={d} cur={space} onPick={setSpace} mode="pattern" />
      <label className="flex min-h-[44px] cursor-pointer items-center gap-2 px-2 text-xs text-ink/60" data-testid="p3-auto">Auto-advance<Toggle checked={auto} onChange={setAuto} label="Auto-advance" testid="p3-auto-toggle" /></label></div>
    {!cards.length ? <Empty kind="pattern" /> : <div className="grid grid-cols-1 gap-4 lg:grid-cols-2 min-[1600px]:grid-cols-3" data-testid="p3-pattern-grid">
      {cards.map((c, i) => <Card key={c.key} big c={c} chip={chipFor(d)(c)} onOpen={() => { h.setView(i); h.mirror(c); }} onInfo={() => h.setInfo(c)} onHeart={() => love(c).catch((e) => toast.error(errMsg(e)))} />)}</div>}
    <Overlays h={h} list={cards} d={d} current={space} chipOf={chipFor(d)} />
  </section>;
}

function Row({ r, d, h, only, onOpen }) {
  const [open, setOpen] = useState(true);
  const [all, setAll] = useState(false);
  const list = r.cards.filter((c) => !only || d.hearts[c.key]);
  const shown = all ? list : list.slice(0, FIRST);
  return <div className="space-y-2" data-testid={`p3-row-${r.id}`}>
    <button type="button" onClick={() => setOpen(!open)} className="flex min-h-[44px] w-full items-center justify-between text-left" aria-expanded={open} data-testid={`p3-row-toggle-${r.id}`}>
      <span className="text-sm font-semibold text-ink">{r.name} <span className="font-normal text-ink/45">{list.length}</span></span>{open ? <ChevronUp className="h-4 w-4 text-ink/50" /> : <ChevronDown className="h-4 w-4 text-ink/50" />}</button>
    {open && (list.length ? <div className="grid grid-cols-2 gap-3 lg:grid-cols-3 xl:grid-cols-4" data-testid={`p3-row-grid-${r.id}`}>
      {shown.map((c) => <Card key={c.key} c={{ ...c, hearted: !!d.hearts[c.key] }} chip={chipFor(d)(c)} onOpen={() => onOpen(c)} onInfo={() => h.setInfo(c)} onHeart={() => h.setSheet(c)} />)}</div>
      : <p className="text-xs text-ink/45">Nothing here yet</p>)}
    {open && !all && list.length > FIRST && <button type="button" onClick={() => setAll(true)} className="min-h-[44px] text-xs font-semibold text-ink/60 underline-offset-4 hover:underline" data-testid={`p3-row-all-${r.id}`}>Show all ({list.length})</button>}
  </div>;
}

function SpecificView({ sid, patch, onDone, init }) {
  const { d, setD, space, setSpace, recount } = useInspo(sid, init, patch, "specific");
  const [only, setOnly] = useState(false);
  const h = useHearts(sid, d, setD, patch, recount);
  const flat = useMemo(() => (d?.space?.categories || []).flatMap((r) => r.cards), [d]);
  const jumped = useRef(false);
  useEffect(() => {  // PRE5 REQ-1929: "Options" on a category lands on its row, open
    const cat = d?.space && !jumped.current && JSON.parse(sessionStorage.getItem(backKey(sid)) || "null")?.cat;
    if (!cat) return;
    jumped.current = true;
    requestAnimationFrame(() => document.querySelector(`[data-testid="p3-row-${cat}"]`)?.scrollIntoView({ block: "center" }));
  }, [d, sid]);
  if (!d) return <div className="h-64 animate-pulse rounded-3xl bg-paper-2" data-testid="p3-loading" />;
  if (!d.vv) return onDone(d);
  const top = d.space.patterns.find((c) => d.hearts[c.key]) || d.space.patterns.find((c) => c.show_default);
  return <section className="space-y-5" data-testid="p3-specific">
    <div className="flex flex-wrap items-center justify-between gap-3"><Chips d={d} cur={space} onPick={setSpace} mode="specific" />
      <label className="flex min-h-[44px] cursor-pointer items-center gap-2 px-2 text-xs text-ink/60" data-testid="p3-hearted-only">Hearted only<Toggle checked={only} onChange={setOnly} label="Hearted only" testid="p3-hearted-only-toggle" /></label></div>
    {top && <div className="flex items-center gap-3" data-testid="p3-top-pattern"><SafeImg src={src(top.img)} alt="" title={top.title} small className="h-14 w-14 rounded-2xl object-cover" />
      <span className="text-xs text-ink/55">{d.hearts[top.key] ? "Chosen pattern" : "Default pattern"}</span></div>}
    {d.space.categories.length > 0 && <CatBar prefix="p3" items={d.space.categories.map((r) => ({ id: r.id, name: r.name, count: r.cards.filter((c) => !only || d.hearts[c.key]).length }))}
      onPick={(id) => scrollToAisle(id, 8, "p3-row")} />}{/* INSP6 REQ-2542: the World of Aesthetics category bar; rows and their order unchanged */}
    {!d.space.categories.length ? <Empty /> : d.space.categories.map((r) => <Row key={r.id} r={r} d={d} h={h} only={only} onOpen={(c) => { h.setView(flat.findIndex((x) => x.key === c.key)); h.mirror(c); }} />)}
    <Overlays h={h} list={flat.map((c) => ({ ...c, hearted: !!d.hearts[c.key] }))} d={d} current={space} chipOf={chipFor(d)} />
  </section>;
}

export function InspirationShell({ sid, patch, fam, flatRooms, role, onViewing, init }) {
  const [tab, setTab] = useState(() => (TABS.some(([k]) => k === init?.sub) ? init.sub : "pattern"));  // reopening a meeting resumes its tab + space
  const pick = (k) => { setTab(k); if (k !== tab) patch?.({ sub: k }); };  // NOTE2: the step's Notes follow the tab
  useEffect(() => { api.get(`/card1/${sid}/inspirational`, { params: { warm: true } }).catch(() => {}); }, [sid]);  // PRE4: Inspirational opens fast
  const [legacy, setLegacy] = useState(false);
  const [back] = useState(() => !!sessionStorage.getItem(backKey(sid)));  // PRE5: came here from Choose items → "Options"
  const fallback = <InspirationChapter fam={fam} flatRooms={flatRooms} role={role} sid={sid} onViewing={onViewing} />;
  if (legacy) return <div data-testid="p3-legacy"><p className="mb-5 text-sm text-ink/55" data-testid="p3-coming-soon">Patterns for this home are coming soon</p>{fallback}</div>;
  const toLegacy = () => { setTimeout(() => setLegacy(true)); return null; };
  return <div data-testid="p3-inspiration">
    <div className="sticky z-30 -mx-2 mb-6 flex gap-6 overflow-x-auto border-b border-ink/10 bg-[#F4EFE7]/92 px-2 backdrop-blur-xl" style={{ top: headTop() }} data-sticky-tabs role="tablist" data-testid="p3-tabs">{TABS.map(([k, l]) => <button key={k} type="button" role="tab" aria-selected={tab === k} onClick={() => pick(k)} data-testid={`p3-tab-${k}`}
      className={`-mb-px min-h-[44px] shrink-0 border-b-2 pb-3 font-serif text-lg transition-colors duration-200 ${tab === k ? "border-ink text-ink" : "border-transparent text-ink/45 hover:text-ink/75"}`}>{l}</button>)}</div>
    {tab === "pattern" && <PatternView sid={sid} patch={patch} onDone={toLegacy} init={init?.space} />}
    {tab === "specific" && <SpecificView sid={sid} patch={patch} onDone={toLegacy} init={init?.space} />}
    {(tab === "inspirational" || tab === "woa") && <InspoBrowse key={tab} tab={tab} sid={sid} patch={patch} init={init} onDone={toLegacy} />}
    {back && <button type="button" onClick={() => patch({ chapter: "customise" })} data-testid="p5-back-to-hub"
      className="fixed bottom-6 left-1/2 z-40 min-h-[48px] -translate-x-1/2 rounded-full bg-ink px-6 text-sm font-semibold text-white shadow-[0_18px_40px_-16px_rgba(0,0,0,0.6)] transition-transform hover:scale-[1.02]">Back to Heart</button>}
  </div>;
}
