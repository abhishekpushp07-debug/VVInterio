import { useCallback, useEffect, useRef, useState } from "react";
import { ChevronLeft, ChevronRight, Download, List, BookOpen } from "lucide-react";
import { BookPage } from "./BookPage";

// BOOK1: page-turn reader — swipe, arrows and keys. `onPage(n)` lets Present mirror the open spread on the TV.
let active = null;  // the reader the keyboard turns

// BOOK2: a draft book (never a version) carries a light diagonal "Draft" and the eyebrow "Draft · <date>" on every page
export function DraftMark({ when, tv }) {
  return <div className="pointer-events-none absolute inset-0 z-10 overflow-hidden" data-testid="book-draft-mark">
    <span className={`absolute left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2 -rotate-[28deg] font-serif text-[#7A7065]/[0.12] ${tv ? "text-[16rem]" : "text-[clamp(4rem,14vw,11rem)]"}`}>Draft</span>
    <span className={`absolute bottom-[3%] left-[4%] font-semibold uppercase tracking-[0.18em] text-[#7A7065] ${tv ? "text-lg" : "text-[10px]"}`} data-testid="book-draft-eyebrow">Draft · {when}</span></div>;
}

export function BookReader({ book, img, himg, onPage, onList, onDownload, downloading, downloadLabel = "Download book" }) {
  const [i, setI] = useState(0);
  const x0 = useRef(null);
  const total = book.pages.length;
  const go = useCallback((d) => setI((v) => Math.min(Math.max(v + d, 0), total - 1)), [total]);
  useEffect(() => { onPage?.(i + 1); }, [i]); // eslint-disable-line react-hooks/exhaustive-deps
  const me = useRef({});
  useEffect(() => {  // BOOK2: with two readers on one page, the keys turn only the one used last (the newest one until then)
    const mine = me.current;
    active = mine;
    return () => { if (active === mine) active = null; };
  }, []);
  useEffect(() => {
    const k = (e) => { if (["INPUT", "TEXTAREA"].includes(e.target.tagName) || (active && active !== me.current)) return; if (e.key === "ArrowRight" || e.key === "PageDown") go(1); if (e.key === "ArrowLeft" || e.key === "PageUp") go(-1); };
    window.addEventListener("keydown", k);
    return () => window.removeEventListener("keydown", k);
  }, [go]);
  const p = { ...book.pages[i], total };
  const btn = "grid h-11 w-11 place-items-center rounded-full border border-[#C9BBA6] bg-[#F7F3EC] text-[#1F1A14] transition-[transform,background-color] hover:bg-white active:scale-95 disabled:opacity-30";
  return <section className="mx-auto max-w-[1180px] space-y-5" onPointerDown={() => { active = me.current; }} data-testid="book-reader">
    <div className="flex flex-wrap items-center justify-between gap-3">
      <p className="font-serif text-2xl text-[#1F1A14]" data-testid="book-title">{book.title}</p>
      <div className="flex items-center gap-2">
        {onList && <button type="button" onClick={onList} className="inline-flex h-10 items-center gap-2 rounded-full border border-[#C9BBA6] px-4 text-sm text-[#1F1A14] hover:bg-white" data-testid="book-list-view-btn"><List size={15} /> List view</button>}
        {onDownload && <button type="button" onClick={onDownload} disabled={downloading} className="inline-flex h-10 items-center gap-2 rounded-full bg-[#1F1A14] px-4 text-sm text-[#F7F3EC] hover:bg-black disabled:opacity-60" data-testid="book-download-btn"><Download size={15} /> {downloading ? "Making your book…" : downloadLabel}</button>}
      </div></div>
    <div key={i} className="relative animate-[bookIn_.45s_ease-out]" onTouchStart={(e) => { x0.current = e.touches[0].clientX; }}
      onTouchEnd={(e) => { const dx = e.changedTouches[0].clientX - (x0.current ?? 0); if (Math.abs(dx) > 50) go(dx < 0 ? 1 : -1); x0.current = null; }} data-testid="book-spread">
      <BookPage p={p} img={img} himg={himg} />{book.draft && <DraftMark when={book.draft} />}</div>
    <nav className="sticky bottom-4 z-10 mx-auto flex w-fit items-center justify-center gap-4 rounded-full bg-[#F7F3EC]/85 px-3 py-2 shadow-[0_10px_30px_-18px_rgba(31,26,20,0.5)] backdrop-blur-md" aria-label="Turn pages">
      <button type="button" className={btn} onClick={() => go(-1)} disabled={i === 0} aria-label="Previous page" data-testid="book-prev-btn"><ChevronLeft size={18} /></button>
      <div className="flex max-w-[60vw] flex-wrap justify-center gap-1.5">{book.pages.map((x, j) => <button key={j} type="button" onClick={() => setI(j)} aria-label={`Page ${j + 1}: ${x.title}`}
        className={`h-1.5 rounded-full transition-[width,background-color] ${j === i ? "w-6 bg-[#1F1A14]" : "w-1.5 bg-[#C9BBA6]"}`} data-testid={`book-dot-${j + 1}`} />)}</div>
      <button type="button" className={btn} onClick={() => go(1)} disabled={i === total - 1} aria-label="Next page" data-testid="book-next-btn"><ChevronRight size={18} /></button>
    </nav>
    <p className="text-center text-xs text-[#7A7065]" data-testid="book-page-indicator"><BookOpen size={12} className="mr-1 inline" />{book.pages[i].title} · {i + 1} of {total}</p>
  </section>;
}
