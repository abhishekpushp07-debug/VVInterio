import { useEffect, useState } from "react";
import { toast } from "sonner";
import { BookOpen, Download, SlidersHorizontal, X } from "lucide-react";
import { api, errMsg, media } from "../lib/api";
import { BookReader } from "../pages/book1/BookReader";
import { TONE, VibeHead, useRoomPlan } from "./RoomPlan";
import { SafeImg } from "../components/SafeImg";
import { useHeart } from "./HeartHub";
import { FinalConfirm, hubChanged, usePdfOn } from "./ChooseHub";

// BOOK2 — Summary for every VV family, any time: "Your choices" by room (HRT1 data), Preview book (Draft), staff Draft PDF + Book options. No prices.
const LABEL = { home: "Your home", indesign: "InDesign hearts", rooms: "Each room", inspiration: "Inspiration", notes: "Notes", remarks: "Remarks", closing: "Closing", colours: "Colours", loved: "Loved", selections: "Selections" };

const VIBE = ["vibe", "skipped"];
function VibeKeep({ sid, room, p, onChange }) {  // MEET3: Keep ON = in the plan; OFF = Rejected (card1_vibe_skips via skip / tick, with Undo)
  const keep = p.source === "vibe";
  const body = { room_id: room.id, category: p.category, item_ref: p.item_ref || "" };
  const done = () => { onChange(); hubChanged(); };
  const set = (on) => api.post(`/roomplan/${sid}/${on ? "tick" : "skip"}`, body).then(() => {
    done();
    toast.success(on ? `${p.title} kept` : `${p.title} rejected`, { duration: 10000, action: { label: "Undo", onClick: () => api.post(`/roomplan/${sid}/${on ? "skip" : "tick"}`, body).then(done).catch((e) => toast.error(errMsg(e))) } });
  }).catch((e) => toast.error(errMsg(e) || "Couldn't save — try again"));
  return <li className="flex min-w-0 items-center gap-2" data-testid={`summary-vibe-item-${room.id}-${p.category}`}>
    <span className="min-w-0 flex-1"><span className="block truncate text-[11px] leading-4 text-ink/50" data-testid="summary-vibe-cat">{p.category_label || p.category}</span>
      <span className={`block truncate ${keep ? "text-ink" : "text-ink/40 line-through"}`}>{p.title}</span></span>
    {!keep && <span className="shrink-0 rounded-full bg-[#F6E1E4] px-2 py-0.5 text-[10px] font-semibold text-[#A2384B]" data-testid="summary-vibe-rejected">Rejected</span>}
    <button type="button" role="switch" aria-checked={keep} aria-label={keep ? "Keep — on" : "Keep — off"} onClick={() => set(!keep)}
      className={`relative inline-flex h-7 w-12 shrink-0 items-center rounded-full transition-colors ${keep ? "bg-ink" : "bg-ink/20"}`} data-testid="summary-vibe-keep">
      <span className={`inline-block h-5 w-5 rounded-full bg-white shadow transition-transform ${keep ? "translate-x-6" : "translate-x-1"}`} /></button>
    <span className="w-9 shrink-0 text-[10px] font-semibold uppercase tracking-[0.1em] text-ink/55">Keep</span></li>;
}

function PlanList({ sid, room, onChange }) {  // SEL1: the room plan, each product with its source (VB1: the room's vibe board first)
  if (!room?.products.length) return null;
  const vb = room.vibe?.planner === "vb1";
  const own = room.products.filter((p) => !VIBE.includes(p.source));
  const vibe = room.products.filter((p) => VIBE.includes(p.source));
  return <>{vb && <div className="mt-3"><VibeHead room={room} testid={`book2-vibe-${room.id}`} /></div>}
    {own.length > 0 && <ul className="mt-3 space-y-1 text-xs" data-testid={`book2-plan-${room.id}`}>{own.map((p, i) => <li key={i} className="flex min-w-0 items-center gap-2">
      <span className="min-w-0 flex-1"><span className="block truncate text-[11px] leading-4 text-ink/50" data-testid="book2-plan-cat">{p.category_label || p.category}</span>
        <span className={`block truncate ${p.source === "off" ? "text-ink/40 line-through" : "text-ink"}`}>{p.title}</span></span>
      <span className={`shrink-0 rounded-full px-2 py-0.5 text-[10px] font-semibold ${TONE[p.source]}`} data-testid="book2-plan-label">{p.label}{vb && p.source === "hearted" && p.replaces ? ` · replaces ${p.replaces}` : ""}</span></li>)}</ul>}
    {vibe.length > 0 && <div className="mt-4 rounded-2xl bg-paper-2/70 p-3" data-testid={`summary-vibe-${room.id}`}>
      <p className="text-[11px] font-semibold uppercase tracking-[0.14em] text-ink/60">Products from the vibe</p>
      <ul className="mt-2 space-y-2 text-xs">{vibe.map((p, i) => <VibeKeep key={i} sid={sid} room={room} p={p} onChange={onChange} />)}</ul></div>}</>;
}

export function YourChoices({ sid }) {
  const { d } = useHeart(sid);
  const { plan, load } = useRoomPlan(sid, d);
  if (!d || d.error) return null;
  const rooms = [...d.rooms, ...(d.whole.items.length ? [{ ...d.whole, id: "whole" }] : [])];
  const all = (sp) => (sp.id === "whole" ? sp.items : [...sp.looks, ...(sp.pattern && sp.pattern.state !== "missing" ? [sp.pattern] : []), ...sp.patterns, ...sp.categories.flatMap((c) => c.items), ...sp.products, ...sp.picks, ...(sp.homes || [])]);
  return <section className="mx-auto max-w-[1180px] space-y-4" data-testid="book2-choices">
    <div className="flex flex-wrap items-baseline gap-3"><h2 className="font-serif text-3xl text-ink sm:text-4xl">Your choices</h2>
      <span className="text-sm text-ink/60" data-testid="book2-choices-top">{d.n} heart{d.n === 1 ? "" : "s"}{d.vv ? ` · ${d.to_choose} to choose` : ""}</span></div>
    <div className="grid gap-3 sm:grid-cols-2">{rooms.map((sp) => { const its = all(sp); return <div key={sp.id} className="rounded-3xl bg-white/60 p-4 shadow-sm" data-testid={`book2-choices-room-${sp.id}`}>
      <p className="flex items-baseline justify-between gap-2"><span className="truncate font-serif text-xl text-ink">{sp.name}</span><span className="shrink-0 text-xs font-semibold text-[#A2384B]">{sp.n} ♥</span></p>
      <div className="mt-2 flex gap-1.5 overflow-hidden">{its.slice(0, 6).map((it, i) => <span key={i} className="h-14 w-14 shrink-0 overflow-hidden rounded-xl bg-[#EFE9E0]">
        {(it.asset_id || it.img) && <SafeImg src={it.asset_id ? media(it.asset_id, "thumb") : it.img} alt="" title={it.title} small className="h-full w-full object-cover" />}</span>)}
        {!its.length && <span className="py-1 text-xs text-ink/45">Nothing hearted yet</span>}
        {its.length > 6 && <span className="grid h-14 w-14 shrink-0 place-items-center rounded-xl bg-ink/5 text-xs font-semibold text-ink/60">+{its.length - 6}</span>}</div>
      {sp.homes?.length > 0 && <ul className="mt-2 space-y-1" data-testid={`book2-choices-homes-${sp.id}`}>{sp.homes.map((h, i) => <li key={h.key || i} className="flex items-center gap-2 text-xs text-ink/75" data-testid={`book2-choices-home-${sp.id}-${i}`}>
        <span className="font-semibold text-ink/50">Home design</span><span className="min-w-0 truncate text-ink">{h.title}</span>
        <span className="flex shrink-0 gap-1">{(h.home?.colours || []).slice(0, 6).map((c, j) => <span key={j} title={c.name} className="h-3.5 w-3.5 rounded-full ring-1 ring-black/10" style={{ background: c.hex }} />)}</span></li>)}</ul>}
      <PlanList sid={sid} room={plan?.rooms.find((r) => r.id === sp.id)} onChange={load} />
      {sp.missing?.length > 0 && <p className="mt-2 text-xs text-ink/60" data-testid={`book2-choices-missing-${sp.id}`}>Still to choose: {sp.missing.map((m) => m.category).join(", ")}</p>}
    </div>; })}</div>
    <FinalConfirm sid={sid} />
  </section>;
}

export async function getDraftPdf(sid, name) {
  const r = await api.get(`/book2/${sid}/draft.pdf`, { responseType: "blob", timeout: 60000 });
  const fname = `${name || "Your home"} draft book.pdf`;
  const file = new File([r.data], fname, { type: "application/pdf" });
  if (navigator.canShare?.({ files: [file] }) && window.matchMedia("(max-width: 820px)").matches) {
    try { await navigator.share({ files: [file], title: fname }); return; } catch (e) { if (e?.name === "AbortError") return; }
  }
  const a = document.createElement("a");
  a.href = URL.createObjectURL(r.data); a.download = fname; a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 4000);
}

export function BookOptions({ fid, unitId, onClose, onSaved }) {
  const [o, setO] = useState(null);
  const [busy, setBusy] = useState(false);
  useEffect(() => {  // one load per open — a late / duplicate answer never overwrites what staff already changed
    let live = true;
    api.get(`/book2/options/${fid}`, { params: { unit_id: unitId } }).then((r) => { if (live) setO((cur) => cur || r.data); }).catch((e) => live && toast.error(errMsg(e)));
    return () => { live = false; };
  }, [fid, unitId]);
  const save = async () => {
    setBusy(true);
    try { const r = await api.put(`/book2/options/${fid}`, { unit_id: o.unit_id, chapters: o.chapters, cover: o.cover }); setO(r.data); toast.success("Book options saved"); onSaved?.(); onClose(); }
    catch (e) { toast.error(errMsg(e)); } finally { setBusy(false); }
  };
  return <div className="fixed inset-0 z-[90] flex items-end justify-center bg-ink/40 p-3 sm:items-center" role="dialog" aria-label="Book options" data-testid="book2-options">
    <div className="glass max-h-[90vh] w-full max-w-[560px] overflow-y-auto rounded-[28px] p-6">
      <div className="flex items-center justify-between"><h3 className="font-serif text-3xl text-ink">Book options</h3>
        <button type="button" onClick={onClose} className="grid h-11 w-11 place-items-center rounded-full hover:bg-ink/5" aria-label="Close" data-testid="book2-options-close"><X className="h-5 w-5" /></button></div>
      {!o ? <div className="mt-6 h-40 animate-pulse rounded-2xl bg-paper-2" /> : <>
        <p className="mt-1 text-sm text-ink/60">Chapters stay in their order; switch off what this family doesn't need.</p>
        <div className="mt-4 space-y-1">{Object.entries(o.chapters).map(([k, v]) => <label key={k} className="flex min-h-[48px] cursor-pointer items-center justify-between rounded-2xl px-3 hover:bg-white/50">
          <span className="text-base text-ink">{LABEL[k] || k}</span>
          <input type="checkbox" checked={v} onChange={(e) => setO({ ...o, chapters: { ...o.chapters, [k]: e.target.checked } })} className="h-5 w-5 accent-[#1F1A14]" data-testid={`book2-opt-${k}`} /></label>)}</div>
        {o.vv && <><p className="mt-5 text-sm font-semibold text-ink">Cover photo</p>
          <div className="mt-2 grid grid-cols-3 gap-2 sm:grid-cols-4">
            <button type="button" onClick={() => setO({ ...o, cover: null })} className={`aspect-[4/3] rounded-2xl border-2 text-xs text-ink/60 ${!o.cover ? "border-ink" : "border-transparent bg-white/50"}`} data-testid="book2-cover-auto">Automatic</button>
            {o.covers.map((c) => <button key={c.asset_id} type="button" onClick={() => setO({ ...o, cover: c.asset_id })} title={c.label}
              className={`aspect-[4/3] overflow-hidden rounded-2xl border-2 ${o.cover === c.asset_id ? "border-ink" : "border-transparent"}`} data-testid={`book2-cover-${c.asset_id}`}>
              <SafeImg src={media(c.asset_id, "thumb")} alt={c.label} title={c.label} small className="h-full w-full object-cover" /></button>)}</div></>}
        <button type="button" disabled={busy} onClick={save} className="mt-6 min-h-[48px] w-full rounded-full bg-ink text-sm font-semibold text-white disabled:opacity-50" data-testid="book2-options-save">{busy ? "Saving…" : "Save"}</button>
      </>}
    </div></div>;
}

export function DraftTools({ sid, fid, unitId, family, onDraftPage }) {
  const [book, setBook] = useState(null);
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const [opts, setOpts] = useState(false);
  const pdf = usePdfOn();
  const load = () => api.get(`/book2/${sid}/book`).then((r) => setBook(r.data)).catch((e) => toast.error(errMsg(e)));
  useEffect(() => () => onDraftPage?.(null), []);  // eslint-disable-line react-hooks/exhaustive-deps
  const toggle = () => {
    const next = !open;
    setOpen(next);
    if (next && !book) load();
    if (!next) onDraftPage?.(null);  // closing the preview stops the TV mirroring the draft
    if (next) setTimeout(() => document.querySelector('[data-testid="book2-draft"] [data-testid="book-reader"]')?.scrollIntoView({ behavior: "smooth", block: "start" }), 400);
  };
  const dl = async () => { setBusy(true); try { await getDraftPdf(sid, family || book?.family); } catch { toast.error("Couldn't make the draft — try again"); } finally { setBusy(false); } };
  return <section className="mx-auto max-w-[1180px] space-y-4" data-testid="book2-draft">
    <div className="flex flex-wrap items-center gap-2">
      <button type="button" onClick={toggle} className="inline-flex min-h-[44px] items-center gap-2 rounded-full bg-ink px-5 text-sm font-semibold text-white" data-testid="book2-preview-btn"><BookOpen className="h-4 w-4" />{open ? "Close preview" : "Preview book"}</button>
      {pdf && <button type="button" onClick={dl} disabled={busy} className="inline-flex min-h-[44px] items-center gap-2 rounded-full border border-ink/20 px-5 text-sm font-semibold text-ink disabled:opacity-60" data-testid="book2-draft-pdf-btn"><Download className="h-4 w-4" />{busy ? "Making your draft…" : "Download draft PDF"}</button>}
      {fid && <button type="button" onClick={() => setOpts(true)} className="inline-flex min-h-[44px] items-center gap-2 rounded-full px-4 text-sm font-semibold text-ink/70 hover:bg-white/60" data-testid="book2-options-btn"><SlidersHorizontal className="h-4 w-4" />Book options</button>}
    </div>
    {open && (book ? <BookReader book={book} img={(id) => media(id, "large")} himg={(h) => (h?.asset_id ? media(h.asset_id, "large") : h?.img || null)} onPage={onDraftPage} />
      : <div className="aspect-[297/210] animate-pulse rounded-[6px] bg-[#EFE8DC]" data-testid="book2-preview-loading" />)}
    {opts && <BookOptions fid={fid} unitId={unitId} onClose={() => setOpts(false)} onSaved={() => { setBook(null); if (open) load(); }} />}
  </section>;
}
