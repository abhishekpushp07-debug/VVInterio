import { useEffect, useRef } from "react";
import { ArrowLeft, ChevronLeft, ChevronRight, Maximize2 } from "lucide-react";
import { media } from "../../lib/api";
import { SafeImg } from "../../components/SafeImg";
import { useViewer } from "../../components/viewer/Viewer";
import { RoomHeart, RoomHearts } from "../RoomHeart";
import { useBelowBar } from "./useBelowBar";
import { useBackLevel } from "../backstack";

// IND4 — InDesign → "Home ♥": the flat's own boards, laid out like the Pattern chapter (spaces down, a space's boards across).
const heart = (b, space) => ({ key: b.key, kind: "design", title: b.title || `${space.name} board`, asset_id: b.asset_id, source: "Home ♥" });

function Row({ s, onOpen }) {
  const ref = useRef(null);
  const nudge = (d) => ref.current?.scrollBy({ left: d * ref.current.clientWidth * 0.85, behavior: "smooth" });
  return <section className="mt-12 first:mt-0" data-testid={`hb-space-${s.name}`}>
    <div className="mb-4 flex items-end justify-between gap-4">
      <h2 className="font-serif text-[28px] font-semibold leading-none text-ink sm:text-[32px]">{s.name} <span className="ml-1 align-middle font-sans text-sm font-normal text-ink/40">{s.boards.length}</span></h2>
      <div className="flex items-center gap-2">
        <button type="button" onClick={() => nudge(-1)} className="hidden h-10 w-10 items-center justify-center rounded-full border border-ink/10 bg-white text-ink hover:bg-paper-2 lg:flex" aria-label="Scroll left" data-testid={`hb-left-${s.name}`}><ChevronLeft className="h-4 w-4" /></button>
        <button type="button" onClick={() => nudge(1)} className="hidden h-10 w-10 items-center justify-center rounded-full border border-ink/10 bg-white text-ink hover:bg-paper-2 lg:flex" aria-label="Scroll right" data-testid={`hb-right-${s.name}`}><ChevronRight className="h-4 w-4" /></button></div>
    </div>
    <div ref={ref} className="-mx-4 flex snap-x snap-mandatory scroll-px-4 gap-5 overflow-x-auto scroll-smooth px-4 pb-4 sm:scroll-px-8 [scrollbar-width:none] sm:-mx-8 sm:px-8" data-testid={`hb-row-${s.name}`}>
      {s.boards.map((b) => <article key={b.id} className="group w-[78vw] max-w-[340px] shrink-0 snap-start sm:w-[300px] xl:w-[316px]" data-testid={`hb-card-${b.id}`}>
        <button type="button" onClick={() => onOpen(s, b)} className="relative block aspect-[4/5] w-full overflow-hidden rounded-[24px] bg-paper-2 shadow-[0_20px_40px_-30px_rgba(31,42,55,0.55)]" data-testid={`hb-open-${b.id}`}>
          <img src={media(b.asset_id, "card")} alt={b.title || s.name} loading="lazy" className="h-full w-full object-cover transition-transform duration-700 group-hover:scale-[1.03]" /></button>
        <div className="mt-3 flex items-start justify-between gap-2"><span className="truncate text-sm font-semibold text-ink">{b.title || s.name}</span>
          <RoomHeart c={heart(b, s)} presetName={s.name} fixed testid={`hb-heart-${b.id}`} /></div>
      </article>)}
    </div>
  </section>;
}

function Detail({ s, b, onMove, onClose }) {
  const top = useBelowBar();
  const viewer = useViewer();
  useBackLevel(true, onClose);
  const i = s.boards.findIndex((x) => x.id === b.id);
  useEffect(() => { const k = (e) => { if (document.querySelector("[data-testid=viewer-stage]")) return;  /* the full-screen viewer has the keys (Esc closes only it) */ if (e.key === "Escape") onClose(); if (e.key === "ArrowRight" && i < s.boards.length - 1) onMove(s.boards[i + 1]); if (e.key === "ArrowLeft" && i > 0) onMove(s.boards[i - 1]); };
    window.addEventListener("keydown", k, true); return () => window.removeEventListener("keydown", k, true); }, [i, s, onMove, onClose]);  // capture: runs before the viewer's Esc closes it
  const zoom = () => viewer.open(s.boards.map((x) => ({ asset_id: x.asset_id, caption: x.title || s.name })), i);
  return <div className="fixed inset-x-0 bottom-0 z-[15] overflow-y-auto rounded-t-[28px] bg-paper shadow-[0_-20px_40px_-30px_rgba(31,42,55,0.4)]" style={{ top }} role="dialog" aria-modal="true" aria-label={b.title || s.name} data-testid="hb-detail">
    <header className="sticky top-0 z-10 flex items-center justify-between border-b border-ink/10 bg-paper/90 px-4 py-3 backdrop-blur-xl sm:px-8">
      <button type="button" onClick={onClose} className="inline-flex min-h-[44px] items-center gap-2 rounded-full px-3 text-sm font-semibold text-ink hover:bg-paper-2" data-testid="hb-detail-back"><ArrowLeft className="h-4 w-4" />Back</button>
      <span className="truncate text-sm text-ink/55" data-testid="hb-detail-crumbs">InDesign › Home ♥ › {s.name} › <b className="font-semibold text-ink">{b.title || `Board ${i + 1}`}</b></span>
      <span className="w-10" />
    </header>
    <div className="mx-auto grid max-w-[1500px] gap-8 px-4 py-8 sm:px-8 lg:grid-cols-[1.15fr_1fr] lg:gap-14">
      <div className="min-w-0 lg:sticky lg:top-24 lg:self-start">
        <div className="overflow-hidden rounded-[28px] bg-[#EEE9E1]"><SafeImg src={media(b.asset_id, "large")} retry={media(b.asset_id, "card")} alt={b.title || s.name} title={b.title || s.name} className="mx-auto max-h-[78vh] w-full object-contain" testid="hb-detail-picture" /></div>
      </div>
      <div className="min-w-0">
        <p className="text-xs font-semibold uppercase tracking-[0.2em] text-ink/45" data-testid="hb-detail-space">Home ♥ · {s.name}</p>
        <h2 className="mt-2 font-serif text-4xl font-semibold leading-[1.02] text-ink sm:text-5xl lg:text-6xl" data-testid="hb-detail-title">{b.title || `${s.name} board ${i + 1}`}</h2>
        <div className="mt-5"><RoomHeart c={heart(b, s)} presetName={s.name} fixed testid="hb-detail-heart" /></div>
        <p className="mt-4 text-sm text-ink/55" data-testid="hb-detail-pos">Board {i + 1} of {s.boards.length} in {s.name}</p>
        <div className="mt-6 flex flex-wrap gap-2">
          <button type="button" disabled={i === 0} onClick={() => onMove(s.boards[i - 1])} className="inline-flex min-h-[44px] items-center gap-2 rounded-full border border-ink/15 px-4 text-sm font-semibold disabled:opacity-30" data-testid="hb-detail-prev"><ChevronLeft className="h-4 w-4" />Previous</button>
          <button type="button" disabled={i === s.boards.length - 1} onClick={() => onMove(s.boards[i + 1])} className="inline-flex min-h-[44px] items-center gap-2 rounded-full border border-ink/15 px-4 text-sm font-semibold disabled:opacity-30" data-testid="hb-detail-next">Next<ChevronRight className="h-4 w-4" /></button>
          <button type="button" onClick={zoom} className="inline-flex min-h-[44px] items-center gap-2 rounded-full border border-ink/15 px-4 text-sm font-semibold" data-testid="hb-detail-zoom"><Maximize2 className="h-4 w-4" />Zoom · full screen</button>
        </div>
        <p className="mt-6 text-sm text-ink/55">♥ saves this board for {s.name} — hearts for several boards of a space all stay there. Once hearted, add a note from the ♥.</p>
      </div>
    </div>
  </div>;
}

export function HomeBoards({ sid, spaces, open, setOpen, tv }) {
  const cur = open && spaces.find((s) => s.id === open.space);
  const b = cur && cur.boards.find((x) => x.id === open.board);
  const go = (s, x) => { setOpen(x ? { space: s.id, board: x.id } : null); tv(x ? { hb: x.id } : {}); };
  return <RoomHearts sid={sid}><div className="mx-auto max-w-[1500px] px-4 sm:px-8" data-testid="p2-home">
    {spaces.map((s) => <Row key={s.id} s={s} onOpen={go} />)}
    {b && <Detail s={cur} b={b} onMove={(x) => go(cur, x)} onClose={() => go(cur, null)} />}
  </div></RoomHearts>;
}
