import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { ArrowLeft, ChevronLeft, ChevronRight, Heart } from "lucide-react";
import { VibeCard } from "./VibeCard";
import { around, sized } from "../../lib/imageCache";
import { src } from "../cards/Card";
import { useBelowBar } from "./useBelowBar";
import { useBackLevel } from "../backstack";

// VB1 — Show All: an in-presentation overlay grid of one row — 5×5 per page at 1280, 4×4 at 1024, 2 columns on a phone; arrows, keys, swipe, Back.
const CELL = { contentVisibility: "auto", containIntrinsicSize: "auto 460px" };  // VBL1: a page turn paints only the cards on screen (≤150 ms at 504 looks)
const perPage = () => (window.innerWidth >= 1280 ? 25 : window.innerWidth >= 1024 ? 16 : 10);

export function ShowAll({ row, inUse, onOpen, onUse, onClose, onPage }) {
  useBackLevel(true, onClose);  // LIVE2: phone / browser back closes this level
  const [per, setPer] = useState(perPage);
  const [page, setPage] = useState(0);
  useEffect(() => { setPage(0); }, [row.key, row.boards.length]);
  const pages = Math.max(1, Math.ceil(row.boards.length / per));
  const list = useMemo(() => row.boards.slice(page * per, page * per + per), [row, page, per]);
  const touch = useRef(null);
  const go = useCallback((d) => setPage((p) => Math.min(pages - 1, Math.max(0, p + d))), [pages]);
  useEffect(() => { const r = () => setPer(perPage()); window.addEventListener("resize", r); return () => window.removeEventListener("resize", r); }, []);
  useEffect(() => {  // VBL1: the TV sync and the next page's warm-up wait until this page has painted (a tap's effects otherwise run before the paint)
    const t = setTimeout(() => { onPage?.(page); around(row.boards, page * per, (v) => v.thumb_url && sized(src(v.thumb_url), 480), 1, Math.min(per, 25)); }, 80);
    return () => clearTimeout(t);
  }, [page, per]);  // eslint-disable-line react-hooks/exhaustive-deps -- warm the next page
  useEffect(() => {
    const k = (e) => { if (e.key === "ArrowRight") go(1); else if (e.key === "ArrowLeft") go(-1); else if (e.key === "Escape") onClose(); };
    window.addEventListener("keydown", k);
    return () => window.removeEventListener("keydown", k);
  }, [go, onClose]);
  const top = useBelowBar();
  const btn = "flex h-11 w-11 items-center justify-center rounded-full border border-ink/10 bg-white text-ink transition-colors hover:bg-paper-2 disabled:opacity-30";
  return <div className="fixed inset-x-0 bottom-0 z-[14] overflow-y-auto rounded-t-[28px] bg-paper shadow-[0_-20px_40px_-30px_rgba(31,42,55,0.4)]" style={{ top }} role="dialog" aria-modal="true" aria-label={`${row.name} — all vibes`} data-testid="vb-showall"
    onTouchStart={(e) => { touch.current = e.touches[0].clientX; }} onTouchEnd={(e) => { const dx = e.changedTouches[0].clientX - (touch.current ?? 0); if (Math.abs(dx) > 60) go(dx < 0 ? 1 : -1); }}>
    <header className="sticky top-0 z-10 flex items-center justify-between gap-3 border-b border-ink/10 bg-paper/90 px-4 py-3 backdrop-blur-xl sm:px-8">
      <button type="button" onClick={onClose} className="inline-flex min-h-[44px] items-center gap-2 rounded-full px-3 text-sm font-semibold text-ink hover:bg-paper-2" data-testid="vb-showall-back"><ArrowLeft className="h-4 w-4" />Back to Vibe Board</button><span className="truncate text-sm text-ink/55" data-testid="vb-showall-crumbs">InDesign › Vibe Board › <b className="font-semibold text-ink">{row.name || "All vibes"}</b></span>
      <h2 className="hidden truncate font-serif text-2xl font-semibold text-ink sm:block" data-testid="vb-showall-title">{row.name}</h2>
      <div className="flex items-center gap-2">
        <span className="text-xs tabular-nums text-ink/55" data-testid="vb-showall-page">{page + 1} / {pages}</span>
        <button type="button" className={btn} onClick={() => go(-1)} disabled={page === 0} aria-label="Previous page" data-testid="vb-showall-prev"><ChevronLeft className="h-5 w-5" /></button>
        <button type="button" className={btn} onClick={() => go(1)} disabled={page >= pages - 1} aria-label="Next page" data-testid="vb-showall-next"><ChevronRight className="h-5 w-5" /></button>
      </div>
    </header>
    <div className="mx-auto grid max-w-[1720px] grid-cols-2 gap-x-4 gap-y-6 px-4 py-6 sm:px-8 lg:grid-cols-4 xl:grid-cols-5" data-testid="vb-showall-grid">
      {list.map((v, i) => <div key={i} className="space-y-2" style={CELL}>{/* VBL1: slots are reused page to page (only pictures and words change) */}
        <VibeCard v={v} size="grid" use={inUse(v)} onOpen={() => onOpen(v)} testid={`vb-showall-card-${v.code}`} />
        {<div className="flex gap-2">
          <button type="button" onClick={() => onUse(v)} className="min-h-[40px] flex-1 rounded-full bg-ink px-3 text-xs font-semibold text-white transition-transform active:scale-[0.98]" data-testid={`vb-showall-use-${v.code}`}>{v.colours_only ? "Use these colours" : "Use this vibe"}</button>
          <button type="button" onClick={() => onUse(v)} className={`flex h-10 w-10 items-center justify-center rounded-full border border-ink/10 bg-white ${inUse(v) ? "text-[#A2384B]" : "text-ink"}`} aria-label="Heart this vibe" data-testid={`vb-showall-heart-${v.code}`}>
            <Heart className="h-4 w-4" fill={inUse(v) ? "currentColor" : "none"} /></button>
        </div>}
      </div>)}
    </div>
  </div>;
}
