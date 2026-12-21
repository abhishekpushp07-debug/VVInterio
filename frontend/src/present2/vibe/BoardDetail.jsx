import { useEffect, useState } from "react";
import { ArrowLeft, Info } from "lucide-react";
import { toast } from "sonner";
import { api, errMsg } from "../../lib/api";
import { SafeImg } from "../../components/SafeImg";
import { src } from "../cards/Card";
import { ProductTile } from "./ProductTile";
import { Swatch } from "./VibeCard";
import { useBelowBar } from "./useBelowBar";
import { useBackLevel } from "../backstack";

// VB1 — board detail: the board exactly as stored (never altered), its swatches and room boards, then "In this board" and "Also in this vibe" by category.
const byCat = (list) => list.reduce((a, p) => { const k = p.category_label || "More pieces"; (a[k] = a[k] || []).push(p); return a; }, {});

function Group({ title, note, list, palette, testid }) {
  if (!list.length) return null;
  const cats = byCat(list);
  return <section className="mt-10" data-testid={testid}>
    <div className="flex items-baseline justify-between gap-3 border-b border-ink/10 pb-3"><h3 className="font-serif text-2xl font-semibold text-ink">{title}</h3><span className="text-xs text-ink/45">{list.length} pieces · {Object.keys(cats).length} categories</span></div>
    {note && <p className="mt-3 text-xs text-ink/55">{note}</p>}
    <div className="mt-5 grid grid-cols-2 gap-x-4 gap-y-6 sm:grid-cols-3 xl:grid-cols-4">{list.map((p, n) => <div key={`${p.kind}-${p.key || p.name}-${n}`}>
      <p className="mb-1.5 truncate text-[10px] font-semibold uppercase tracking-[0.16em] text-ink/40">{p.category_label || "More pieces"}</p>
      <ProductTile p={p} palette={palette} i={n} testid={`${testid}-tile-${n + 1}`} /></div>)}</div>
  </section>;
}

export function BoardDetail({ code, inUse, onUse, onClose, onBoard }) {
  useBackLevel(true, onClose);  // LIVE2: phone / browser back closes this level
  const [d, setD] = useState(null);
  const [cur, setCur] = useState(code);
  useEffect(() => { setD(null); api.get(`/vb1/boards/${cur}`).then((r) => { setD(r.data); onBoard?.(r.data); }).catch((e) => { if (e?.response?.status === 404 && e.response.data?.error?.code === "vibe_removed") { toast("This vibe was removed"); onClose(); } else setD({ error: errMsg(e) }); }); }, [cur]);  // eslint-disable-line react-hooks/exhaustive-deps -- the TV follows
  useEffect(() => { const k = (e) => e.key === "Escape" && onClose(); window.addEventListener("keydown", k); return () => window.removeEventListener("keydown", k); }, [onClose]);
  const v = d?.vibe;
  const top = useBelowBar();
  return <div className="fixed inset-x-0 bottom-0 z-[15] overflow-y-auto rounded-t-[28px] bg-paper shadow-[0_-20px_40px_-30px_rgba(31,42,55,0.4)]" style={{ top }} role="dialog" aria-modal="true" aria-label={v?.title || "Vibe board"} data-testid="vb-detail">
    <header className="sticky top-0 z-10 flex items-center justify-between border-b border-ink/10 bg-paper/90 px-4 py-3 backdrop-blur-xl sm:px-8">
      <button type="button" onClick={onClose} className="inline-flex min-h-[44px] items-center gap-2 rounded-full px-3 text-sm font-semibold text-ink hover:bg-paper-2" data-testid="vb-detail-back"><ArrowLeft className="h-4 w-4" />Back</button><span className="truncate text-sm text-ink/55" data-testid="vb-detail-crumbs">InDesign › Vibe Board › <b className="font-semibold text-ink">{d?.title || d?.name || code}</b></span>
      {v && <button type="button" onClick={() => onUse(v, d.board)} className="min-h-[44px] rounded-full bg-ink px-6 text-sm font-semibold text-white transition-transform active:scale-[0.98]" data-testid="vb-detail-use">{v.colours_only ? "Use these colours" : "Use this vibe"}</button>}
    </header>
    {!d && <div className="mx-auto grid max-w-[1500px] gap-8 px-4 py-8 sm:px-8 lg:grid-cols-[1.15fr_1fr]" data-testid="vb-detail-loading"><div className="aspect-[4/5] animate-pulse rounded-[28px] bg-paper-2" /><div className="space-y-4"><div className="h-10 w-2/3 animate-pulse rounded-full bg-paper-2" /><div className="h-4 w-1/2 animate-pulse rounded-full bg-paper-2" /></div></div>}
    {d?.error && <p className="px-8 py-16 text-center text-sm text-[#A2384B]" role="alert" data-testid="vb-detail-error">Couldn't load this board — try again. {d.error}</p>}
    {v && <div className="mx-auto grid max-w-[1500px] gap-8 px-4 py-8 sm:px-8 lg:grid-cols-[1.15fr_1fr] lg:gap-14">
      <div className="min-w-0 lg:sticky lg:top-24 lg:self-start">
        {v.colours_only ? <div className="flex aspect-[4/5] w-full flex-col overflow-hidden rounded-[28px]" data-testid="vb-detail-palette">{v.palette.map((p, i) => <div key={i} className="flex flex-1 items-end justify-between px-6 pb-3 text-white/90" style={{ background: p.hex }}>
          <span className="text-sm font-semibold drop-shadow-sm">{p.name}</span><span className="font-mono text-xs drop-shadow-sm">{p.hex}</span></div>)}</div>
          : <div className="overflow-hidden rounded-[28px] bg-[#EEE9E1]"><SafeImg src={src(d.board.large_url)} retry={src(d.board.thumb_url)} alt={v.title} title={v.title} className="mx-auto max-h-[78vh] w-full object-contain" testid="vb-detail-picture" /></div>}
      </div>
      <div className="min-w-0">
        <p className="text-xs font-semibold uppercase tracking-[0.2em] text-ink/45" data-testid="vb-detail-style">{v.style}{d.board.room && !v.colours_only ? ` · ${d.board.room}` : ""}</p>
        <h2 className="mt-2 font-serif text-4xl font-semibold leading-[1.02] text-ink sm:text-5xl lg:text-6xl" data-testid="vb-detail-title">{v.title}</h2>
        {v.story && <p className="mt-4 max-w-xl text-[15px] leading-relaxed text-ink/65">{v.story}</p>}
        <div className="mt-6" data-testid="vb-detail-swatches"><Swatch palette={v.palette} className="h-3" />
          <div className="mt-2 flex flex-wrap gap-x-4 gap-y-1">{v.palette.map((p, i) => <span key={i} className="text-[11px] text-ink/55">{p.name || p.hex}</span>)}</div></div>
        {d.looks?.length > 1 && <div className="mt-7" data-testid="vb-detail-looks"><p className="mb-2 text-[11px] font-semibold uppercase tracking-[0.18em] text-ink/45">{d.looks.length} looks of this vibe</p>
          <div className="flex gap-2 overflow-x-auto pb-1">{d.looks.map((lk, i) => <button key={lk.code} type="button" onClick={() => setCur(lk.code)} aria-pressed={lk.on} data-testid={`vb-detail-look-${i}`}
            className={`flex min-h-[44px] shrink-0 items-center gap-2 rounded-full border py-1 pl-1 pr-4 text-sm font-semibold transition-colors ${lk.on ? "border-ink bg-ink text-white" : "border-ink/10 bg-white text-ink hover:border-ink/30"}`}>
            <SafeImg src={src(lk.thumb_url)} alt="" small className="h-9 w-9 rounded-full object-cover" />{lk.label}</button>)}</div></div>}
        {inUse(v) && <p className="mt-4 inline-flex rounded-full bg-paper-2 px-3 py-1 text-xs font-semibold text-ink" data-testid="vb-detail-in-use">In use · {inUse(v)}</p>}
        {d.boards.length > 1 && <div className="mt-7"><p className="mb-2 text-[11px] font-semibold uppercase tracking-[0.18em] text-ink/45">Rooms in this vibe</p>
          <div className="flex gap-2 overflow-x-auto pb-1" data-testid="vb-detail-rooms">{d.boards.map((b) => <button key={b.code} type="button" onClick={() => setCur(b.code)} aria-pressed={b.code === d.board.code} data-testid={`vb-detail-room-${b.code}`}
            className={`flex min-h-[44px] shrink-0 items-center gap-2 rounded-full border py-1 pl-1 pr-4 text-sm font-semibold transition-colors ${b.code === d.board.code ? "border-ink bg-ink text-white" : "border-ink/10 bg-white text-ink hover:border-ink/30"}`}>
            <SafeImg src={src(b.thumb_url)} alt="" small className="h-9 w-9 rounded-full object-cover" />{b.room}</button>)}</div></div>}
        {v.colours_only && <p className="mt-8 flex items-center gap-2 text-sm text-ink/55" data-testid="vb-detail-colours-only"><Info className="h-4 w-4" />Colours only — a palette adds no products.</p>}
        {d.empty && <p className="mt-10 rounded-2xl border border-dashed border-ink/15 px-6 py-10 text-center text-sm text-ink/55" data-testid="vb-detail-empty">{d.empty}</p>}
        <Group title="In this board" list={d.in_board} palette={v.palette} testid="vb-in-board" />
        <Group title="Also in this vibe" list={d.also} palette={v.palette} testid="vb-also"
          note={d.flag_note || null} />
      </div>
    </div>}
  </div>;
}
