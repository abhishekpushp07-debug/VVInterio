import { useEffect, useState } from "react";
import { ChevronLeft, ChevronRight, X, ZoomIn, ZoomOut } from "lucide-react";
import { api, media } from "../../lib/api";
import { HeartBtn } from "../p6/common";
import { SeeWholeHome } from "../vibe1/HomeVibe";

const boards = new Map();  // IND2: ±2 boards fetched and their pictures decoded ahead (GAL1 technique)
const fetchBoard = (code, fid) => {
  const k = `${code}|${fid || ""}`;
  if (!boards.has(k)) boards.set(k, api.get(`/inspiration/boards/${code}`, { params: { family_id: fid } }).then((r) => { const img = new Image(); img.src = media(r.data.asset_id, "large");
    return img.decode().catch(() => null).then(() => { boards.set(`${k}#v`, r.data); return r.data; }); }).catch((e) => { boards.delete(k); throw e; }));
  return boards.get(k);
};

export function BoardViewer({ code, order = [], fam, tv, onGo, onClose, onHeart, extra, heartSlot }) {
  const [b, setB] = useState(null);
  const [zoom, setZoom] = useState(false);
  const at = order.indexOf(code);
  const go = (k) => { const n = order[at + k]; if (n) { setZoom(false); onGo(n); } };
  useEffect(() => {
    let live = true;
    const hit = boards.get(`${code}|${fam?.id || ""}#v`);
    setB(hit || null);
    fetchBoard(code, fam?.id).then((x) => live && setB(x)).catch(() => live && setB(false));
    [1, 2, -1, -2].forEach((k) => { const n = order[order.indexOf(code) + k]; if (n) fetchBoard(n, fam?.id).catch(() => {}); });
    return () => { live = false; };
  }, [code, fam?.id]);  // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => {
    const k = (e) => { if (e.key === "Escape") onClose(); if (e.key === "ArrowRight") go(1); if (e.key === "ArrowLeft") go(-1); };
    window.addEventListener("keydown", k); return () => window.removeEventListener("keydown", k);
  });
  const btn = "glass flex h-11 w-11 items-center justify-center rounded-full text-ink disabled:opacity-30";
  return <div className="fixed inset-0 z-[80] flex bg-ink/80 backdrop-blur-xl" role="dialog" aria-label="Board" data-testid="insp-viewer">
    <div className={`relative flex-1 overflow-auto ${zoom ? "cursor-zoom-out" : "flex items-center justify-center cursor-zoom-in"}`} onClick={() => setZoom((z) => !z)} data-testid="insp-viewer-stage">
      {b && <img src={media(b.asset_id, "large")} alt={`${b.title} · ${b.room}`} className={zoom ? "max-w-none w-[160%]" : "max-h-[94vh] max-w-full object-contain"} data-testid="insp-viewer-img" />}
      {b === null && <div className="lg-skeleton h-[80vh] w-[64vh] rounded-3xl" />}
      {b === false && <p className="text-white" data-testid="insp-viewer-missing">This board isn't available any more.</p>}
    </div>
    {!tv && <aside className="glass-chrome flex w-[340px] shrink-0 flex-col gap-4 overflow-y-auto p-5" data-testid="insp-viewer-panel">
      <div className="flex items-center gap-2">
        <button type="button" className={btn} onClick={() => go(-1)} disabled={at <= 0} aria-label="Previous board" data-testid="insp-prev"><ChevronLeft className="h-5 w-5" /></button>
        <span className="text-xs text-ink/60" data-testid="insp-position">{at + 1} of {order.length}</span>
        <button type="button" className={btn} onClick={() => go(1)} disabled={at < 0 || at >= order.length - 1} aria-label="Next board" data-testid="insp-next"><ChevronRight className="h-5 w-5" /></button>
        <button type="button" className={btn} onClick={() => setZoom((z) => !z)} aria-label="Zoom" data-testid="insp-zoom">{zoom ? <ZoomOut className="h-5 w-5" /> : <ZoomIn className="h-5 w-5" />}</button>
        <button type="button" className={`${btn} ml-auto`} onClick={onClose} aria-label="Close" data-testid="insp-close"><X className="h-5 w-5" /></button></div>
      {b && <>
        <div><div className="eyebrow">{b.room} · {b.level_label}</div>
          <div className="flex items-start justify-between gap-2"><h2 className="font-serif text-3xl text-ink" data-testid="insp-viewer-title">{b.title}</h2>
            {heartSlot ? heartSlot(b) : fam && <HeartBtn on={b.hearted} label="Save board" testid="insp-viewer-heart" onClick={async () => { await onHeart(b); setB({ ...b, hearted: !b.hearted }); }} />}</div>
          <div className="text-sm text-ink/60" data-testid="insp-viewer-style">{b.style} · {b.code}</div>
          {!tv && <SeeWholeHome code={b.code} staff />}
          {!fam && <div className="mt-1 text-xs text-ink/55" data-testid="insp-viewer-no-family">Open a family to save boards to their favourites</div>}</div>
        {b.story && <p className="text-sm leading-relaxed text-ink/80" data-testid="insp-viewer-story">{b.story}</p>}
        <div className="space-y-1.5" data-testid="insp-viewer-palette">{b.palette.map((c) => <div key={c.role + c.hex} className="flex items-center gap-3 text-sm">
          <span className="h-7 w-7 rounded-full shadow-inner" style={{ background: c.hex }} /><span className="font-semibold text-ink">{c.name}</span><span className="ml-auto text-xs text-ink/55">{c.role} · {c.hex}</span></div>)}</div>
        {!!b.mood_words?.length && <div className="text-xs text-ink/60">{b.mood_words.join(" · ")}</div>}
        {extra?.(b, setB)}
        {!!b.credits?.length && <details className="text-xs text-ink/60" data-testid="insp-viewer-credits"><summary className="cursor-pointer font-semibold">Picture credits ({b.credits.length})</summary>
          <ul className="mt-2 space-y-1">{b.credits.map((c, i) => <li key={i}>{[c.name, c.source, c.licence].filter(Boolean).join(" · ")}</li>)}</ul></details>}
      </>}
    </aside>}
  </div>;
}
