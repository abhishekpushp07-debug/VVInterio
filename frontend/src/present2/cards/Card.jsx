import { useCallback, useEffect, useRef, useState } from "react";
import { ChevronLeft, ChevronRight, Heart, Info, X } from "lucide-react";
import { BASE } from "../../lib/api";
import { around, ready, sized, warm } from "../../lib/imageCache";

// CARD1 — universal image card, full-screen viewer, View details. Image only: no text block, no price.
export const src = (u) => (!u ? null : /^https?:/.test(u) ? u : `${BASE}${u}`);
const round = "flex h-11 w-11 items-center justify-center rounded-full bg-white/85 text-ink shadow-sm backdrop-blur transition-transform active:scale-95";

export function Swatches({ list, className = "" }) {
  return <div className={`grid h-full w-full ${className}`} style={{ gridTemplateColumns: `repeat(${list.length}, 1fr)` }}>{list.map((h, i) => <span key={i} style={{ background: h }} />)}</div>;
}

// INSP5: the card copy paints at once; big Pattern cards swap to the sharp 960 px copy once it is decoded
function CardImg({ url, big, alt }) {
  const hi = sized(url, 960);
  const [sharp, setSharp] = useState(() => !!big && ready(hi));
  useEffect(() => {
    if (!big || sharp) return undefined;
    let live = true;
    warm(hi).then(() => { if (live && ready(hi)) setSharp(true); });
    return () => { live = false; };
  }, [big, hi, sharp]);
  return <img src={sharp ? hi : url} alt={alt} loading="lazy" decoding="async" onError={(e) => { e.currentTarget.style.visibility = "hidden"; }}
    className="h-full w-full object-cover transition-transform duration-500 group-hover:scale-[1.03]" />;
}

export function Card({ c, chip, onOpen, onInfo, onHeart, big }) {
  return <figure className="group relative overflow-hidden rounded-[22px] bg-paper-2" data-testid={`card-${c.key}`}>
    <button type="button" onClick={onOpen} className="block aspect-[4/5] w-full" aria-label={`Open ${c.title || "picture"} large`} data-testid={`card-open-${c.key}`}>
      {c.img ? <CardImg url={src(c.img)} big={big} alt={c.title || ""} />
        : c.swatches ? <Swatches list={c.swatches} /> : <span className="block h-full w-full bg-paper-2" />}
    </button>
    {(chip || c.source) && <div className="pointer-events-none absolute left-2.5 right-2.5 top-2.5 flex flex-col items-start gap-1">
      {chip && <span className="max-w-full truncate rounded-full bg-white/90 px-2.5 py-1 text-[11px] font-semibold text-ink shadow-sm" data-testid={`card-chip-${c.key}`}>{chip}</span>}
      {c.source && <span className="max-w-full truncate rounded-full bg-white/75 px-2 py-0.5 text-[10px] text-ink/70 backdrop-blur" data-testid={`card-source-${c.key}`}>{c.source}</span>}</div>}
    <div className="absolute bottom-2 right-2 flex gap-1.5">
      <button type="button" onClick={onInfo} className={round} aria-label="View details" data-testid={`card-info-${c.key}`}><Info className="h-4 w-4" /></button>
      <button type="button" onClick={onHeart} className={`${round} ${c.hearted ? "text-[#A2384B]" : ""}`} aria-label={c.hearted ? "Loved — change rooms or remove" : "Heart"} aria-pressed={!!c.hearted} data-testid={`card-heart-${c.key}`}>
        <Heart className="h-4 w-4" fill={c.hearted ? "currentColor" : "none"} /></button>
    </div>
  </figure>;
}

const big = (c) => (!c ? null : c.original ? src(c.original).replace(/\/original(\?|$)/, "/large$1") : src(c.large || c.img));  // the 1600 px copy

export function Viewer({ list, index, onIndex, onClose, chipOf, onHeart }) {
  const c = list[index];
  const touch = useRef(null);
  const dir = useRef(1);
  const go = useCallback((d) => { dir.current = d; onIndex((index + d + list.length) % list.length); }, [index, list.length, onIndex]);
  const [shown, setShown] = useState(() => ({ i: index, url: big(c) && ready(big(c)) ? big(c) : src(c?.img) }));
  useEffect(() => {  // INSP5: decoded copy at once; else the card picture now and the large one as soon as it is decoded
    const u = big(c);
    let live = true;
    if (u && ready(u)) setShown({ i: index, url: u });
    else { setShown({ i: index, url: src(c?.img) || u }); warm(u).then((im) => { if (live && im) setShown({ i: index, url: u }); }); }
    around(list, index, big, dir.current, 3);
    return () => { live = false; };
  }, [index, list]);  // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => {
    const k = (e) => { if (e.key === "Escape") onClose(); if (e.key === "ArrowRight") go(1); if (e.key === "ArrowLeft") go(-1); };
    window.addEventListener("keydown", k);
    return () => window.removeEventListener("keydown", k);
  }, [go, onClose]);
  const [full, setFull] = useState(null);  // REL1: the large copy opens at once, then the original replaces it once loaded (never upscaled)
  useEffect(() => {
    setFull(null);
    if (!c?.original || c.original === (c.large || c.img)) return undefined;
    const im = new Image();
    im.onload = () => setFull(src(c.original));
    im.src = src(c.original);
    return () => { im.onload = null; };
  }, [c?.original, c?.large, c?.img]);
  if (!c) return null;
  const chip = chipOf(c);
  return <div className="fixed inset-0 z-[80] flex items-center justify-center bg-[#0E1114]/95" role="dialog" aria-label="Large view" data-testid="card-viewer"
    onTouchStart={(e) => { touch.current = e.touches[0].clientX; }} onTouchEnd={(e) => { const dx = e.changedTouches[0].clientX - (touch.current ?? 0); if (Math.abs(dx) > 40) go(dx < 0 ? 1 : -1); }}>
    {c.large || c.img ? <img src={full || shown.url} alt={c.title || ""} className="max-h-[92vh] max-w-[94vw] object-contain" draggable={false} data-original={full || c.original === (c.large || c.img) ? "true" : "false"}
      data-index={shown.i} data-sharp={shown.url === big(c) || !!full ? "true" : "false"} data-testid="card-viewer-img" />
      : <div className="h-[60vh] w-[80vw] overflow-hidden rounded-2xl"><Swatches list={c.swatches || []} /></div>}
    <button type="button" onClick={onClose} className={`${round} absolute right-4 top-4`} aria-label="Close" data-testid="card-viewer-close"><X className="h-5 w-5" /></button>
    {list.length > 1 && <><button type="button" onClick={() => go(-1)} className={`${round} absolute left-3 top-1/2 -translate-y-1/2`} aria-label="Previous" data-testid="card-viewer-prev"><ChevronLeft className="h-5 w-5" /></button>
      <button type="button" onClick={() => go(1)} className={`${round} absolute right-3 top-1/2 -translate-y-1/2`} aria-label="Next" data-testid="card-viewer-next"><ChevronRight className="h-5 w-5" /></button></>}
    <div className="absolute bottom-5 flex items-center gap-2">
      {chip && <span className="rounded-full bg-white/90 px-3 py-1.5 text-xs font-semibold text-ink" data-testid="card-viewer-chip">{chip}</span>}
      <button type="button" onClick={() => onHeart(c)} className={`${round} ${c.hearted ? "text-[#A2384B]" : ""}`} aria-label="Heart" data-testid="card-viewer-heart"><Heart className="h-4 w-4" fill={c.hearted ? "currentColor" : "none"} /></button>
    </div>
  </div>;
}

const FIELDS = [["name", "Name"], ["room", "Room"], ["size", "Size W×D×H"], ["material", "Material"], ["finish", "Finish"], ["notes", "Notes"], ["source", "Source"]];

export function Details({ c, onClose, staff, onRefile }) {
  const rows = FIELDS.filter(([k]) => c.details?.[k]);
  const rich = rows.some(([k]) => !["room", "source"].includes(k));  // room / source alone are not details
  const small = rows.filter(([k]) => k === "room" || k === "source");
  return <div className="fixed inset-0 z-[85] flex items-end justify-center bg-ink/30 sm:items-center" onClick={onClose} data-testid="card-details">
    <div className="glass max-h-[86vh] w-full max-w-md overflow-y-auto rounded-t-[26px] p-6 sm:rounded-[26px]" onClick={(e) => e.stopPropagation()}>
      <div className="mb-3 flex items-center justify-between"><p className="text-xs font-semibold uppercase tracking-[0.16em] text-ink/45">View details</p>
        <button type="button" onClick={onClose} className={round} aria-label="Close" data-testid="card-details-close"><X className="h-4 w-4" /></button></div>
      {rich ? <dl className="space-y-2.5" data-testid="card-details-list">{rows.map(([k, l]) => <div key={k}><dt className="text-[11px] font-semibold uppercase tracking-[0.12em] text-ink/40">{l}</dt>
        <dd className="text-sm text-ink" data-testid={`card-detail-${k}`}>{c.details[k]}</dd></div>)}</dl>
        : <div data-testid="card-details-empty-wrap"><p className="text-sm text-ink/60" data-testid="card-details-empty">No details yet</p>
          {small.map(([k]) => <p key={k} className="mt-1 text-xs text-ink/45" data-testid={`card-detail-${k}`}>{c.details[k]}</p>)}</div>}
      {staff && c.hearted && <button type="button" onClick={onRefile} className="mt-5 min-h-[44px] rounded-full px-4 text-xs font-semibold text-ink/70 underline-offset-4 hover:underline" data-testid="card-refile">Re-file (staff)</button>}
    </div>
  </div>;
}
