import { BASE as API_BASE } from "../../lib/api";
import { createContext, useCallback, useContext, useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { ChevronLeft, ChevronRight, X, ZoomIn, ZoomOut } from "lucide-react";
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "../ui/dialog";

const BASE = API_BASE;
// staff images use the signed-in route; public pages only ever pass public-eligible ids
export const imgUrl = (id, variant = "large", pub = false) => (id ? `${BASE}/api/${pub ? "public/" : ""}media/${id}/${variant}` : null);
export const AI_LABEL = { concept: "AI concept — VV Interio", visual: "AI visualisation" };

const Ctx = createContext({ open: () => {} });
export const useViewer = () => useContext(Ctx);

/** Wrap any image: makes it a keyboard-reachable button that opens the shared viewer at `index` of `items`. */
export function ViewTrigger({ items, index = 0, label, className = "", children, onOpen, testid }) {
  const { open } = useViewer();
  return (
    <button type="button" onClick={(e) => { e.stopPropagation(); e.preventDefault(); open(items, index); onOpen?.(items[index]); }} aria-label={label || `Open image: ${items[index]?.caption || "full screen"}`}
      className={`group/vt relative block cursor-zoom-in overflow-hidden text-left focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#1C6E9E] ${className}`} data-testid={testid || "view-trigger"}>
      {children}
    </button>
  );
}

function useZoom(reset) {
  const [z, setZ] = useState(1);
  const [off, setOff] = useState({ x: 0, y: 0 });
  const pts = useRef(new Map());
  const start = useRef(null);
  useEffect(() => { setZ(1); setOff({ x: 0, y: 0 }); }, [reset]);
  const dist = () => { const [a, b] = [...pts.current.values()]; return Math.hypot(a.x - b.x, a.y - b.y); };
  const handlers = {
    onPointerDown: (e) => { pts.current.set(e.pointerId, { x: e.clientX, y: e.clientY }); const pinch = pts.current.size === 2 || !!(start.current?.pinch && pts.current.size > 1); start.current = { z, off, d: pts.current.size === 2 ? dist() : 0, x: e.clientX, y: e.clientY, t: Date.now(), pinch }; },
    onPointerMove: (e) => {
      if (!pts.current.has(e.pointerId) || !start.current) return;
      pts.current.set(e.pointerId, { x: e.clientX, y: e.clientY });
      if (pts.current.size === 2 && start.current.d) setZ(Math.min(4, Math.max(1, start.current.z * (dist() / start.current.d))));
      else if (start.current.z > 1) setOff({ x: start.current.off.x + e.clientX - start.current.x, y: start.current.off.y + e.clientY - start.current.y });
    },
    onPointerUp: (e) => { const s = start.current; pts.current.delete(e.pointerId); return s; },
    onWheel: (e) => setZ((v) => Math.min(4, Math.max(1, v - e.deltaY * 0.002))),
  };
  return { z, setZ, off, setOff, handlers };
}

function Stage({ items, i, setI, close }) {
  const nav = useNavigate();
  const it = items[i];
  const [loaded, setLoaded] = useState(false);
  const { z, setZ, off, setOff, handlers } = useZoom(i);
  const reduce = typeof window !== "undefined" && window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
  useEffect(() => setLoaded(false), [i]);
  const go = useCallback((d) => setI((x) => (x + d + items.length) % items.length), [items.length, setI]);
  useEffect(() => {
    const k = (e) => { if (["ArrowRight", "ArrowLeft", "+", "-"].includes(e.key)) e.stopPropagation(); if (e.key === "ArrowRight") go(1); if (e.key === "ArrowLeft") go(-1); if (e.key === "+") setZ((v) => Math.min(4, v + 0.5)); if (e.key === "-") setZ((v) => Math.max(1, v - 0.5)); };
    window.addEventListener("keydown", k, true);
    return () => window.removeEventListener("keydown", k, true);
  }, [go, setZ]);
  const up = (e) => {
    const s = handlers.onPointerUp(e);
    if (s && !s.pinch && z === 1 && Math.abs(e.clientX - s.x) > 50 && Math.abs(e.clientY - s.y) < 80 && Date.now() - s.t < 600) go(e.clientX < s.x ? 1 : -1);
  };
  const [pick, setPick] = useState({});  // ID3.09: toggle actions (Heart / Maybe / No) keep their pressed state while the viewer is open
  const pk = it.picture_id || it.src;
  const on = (a) => (a.toggle ? (pk in pick ? pick[pk] === a.value : !!a.active) : undefined);
  const act = (a) => { if (a.toggle) { const v = !on(a); setPick((p) => ({ ...p, [pk]: v ? a.value : null })); a.onClick?.(it, v); return; } if (a.onClick) a.onClick(it); if (a.close) close(); if (a.to) { close(); nav(a.to); } if (a.href) window.open(a.href, "_blank", "noopener"); };
  return (
    <div className="flex min-h-0 flex-1 flex-col">
      <div className="flex shrink-0 items-center justify-between gap-3 px-4 py-3 sm:px-6">
        <div className="min-w-0 text-xs font-semibold uppercase tracking-[0.18em] text-ink/55" data-testid="viewer-counter">{i + 1} / {items.length}</div>
        <div className="flex items-center gap-1">
          <button type="button" onClick={() => setZ((v) => Math.max(1, v - 0.5))} aria-label="Zoom out" className="flex h-11 w-11 items-center justify-center rounded-full hover:bg-paper-2" data-testid="viewer-zoom-out"><ZoomOut className="h-5 w-5" /></button>
          <button type="button" onClick={() => setZ((v) => Math.min(4, v + 0.5))} aria-label="Zoom in" className="flex h-11 w-11 items-center justify-center rounded-full hover:bg-paper-2" data-testid="viewer-zoom-in"><ZoomIn className="h-5 w-5" /></button>
          <button type="button" onClick={close} aria-label="Close viewer" className="lg-glass lg-t1 lg-noblur lg-press flex h-11 w-11 items-center justify-center rounded-full" data-testid="viewer-close"><X className="h-5 w-5" /></button>
        </div>
      </div>
      <div className="relative min-h-0 flex-1 touch-none select-none overflow-hidden" {...handlers} onPointerUp={up} onPointerCancel={up} onDoubleClick={() => { setZ((v) => (v > 1 ? 1 : 2)); setOff({ x: 0, y: 0 }); }} data-testid="viewer-stage">
        {!loaded && <div className="absolute inset-8 animate-pulse rounded-3xl bg-paper-2" aria-hidden="true" />}
        <div className="absolute inset-0 flex items-center justify-center px-2 sm:px-20">
        <img key={it.src} src={it.src} alt={it.alt || it.caption || "Image"} onLoad={() => setLoaded(true)} draggable={false} data-testid="viewer-image"
          className={`max-h-full max-w-full rounded-2xl object-contain shadow-[0_30px_80px_rgba(31,42,55,0.18)] ${reduce ? "" : "transition-[opacity,transform] duration-300"} ${loaded ? "opacity-100" : "opacity-0"}`}
          style={{ transform: `translate(${off.x}px, ${off.y}px) scale(${z})`, width: "auto", height: "auto" }} />
        </div>
        {items.length > 1 && <>
          <button type="button" onClick={() => go(-1)} aria-label="Previous image" className="lg-glass lg-t1 lg-noblur lg-press absolute left-2 top-1/2 hidden h-12 w-12 -translate-y-1/2 items-center justify-center rounded-full sm:flex" data-testid="viewer-prev"><ChevronLeft className="h-5 w-5" /></button>
          <button type="button" onClick={() => go(1)} aria-label="Next image" className="lg-glass lg-t1 lg-noblur lg-press absolute right-2 top-1/2 hidden h-12 w-12 -translate-y-1/2 items-center justify-center rounded-full sm:flex" data-testid="viewer-next"><ChevronRight className="h-5 w-5" /></button>
        </>}
      </div>
      <div className="shrink-0 space-y-3 px-4 pb-4 pt-3 sm:px-6">
        <div className="flex flex-wrap items-end justify-between gap-3">
          <div className="min-w-0">
            {it.label && <span className="mb-1 inline-block rounded-full bg-[#EAF5FB] px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-[0.16em] text-[#17628D]" data-testid="viewer-ai-label">{it.label}</span>}
            <div className="font-serif text-2xl leading-tight text-ink" data-testid="viewer-caption">{it.caption}</div>
            {it.credit && <div className="text-xs text-ink/55" data-testid="viewer-credit">{it.credit}</div>}
          </div>
          {!!it.actions?.length && <div className="flex flex-wrap gap-2" data-testid="viewer-actions">{it.actions.map((a) => (
            <button type="button" key={a.label} onClick={() => act(a)} aria-pressed={on(a)} data-testid={a.testid || `viewer-action-${a.label.toLowerCase().replace(/[^a-z]+/g, "-")}`}
              className={`min-h-[44px] rounded-full px-4 text-sm font-semibold transition-colors ${a.primary || on(a) ? "bg-[#1C6E9E] text-white hover:bg-[#155a82]" : "border border-sand bg-white text-ink hover:border-[#9CCBE6]"}`}>{a.label}</button>))}</div>}
        </div>
        {items.length > 1 && <div className="flex gap-2 overflow-x-auto pb-1" data-testid="viewer-thumbs">{items.map((x, n) => (
          <button type="button" key={`${x.src}-${n}`} onClick={() => setI(n)} aria-label={`Show image ${n + 1}`} aria-current={n === i ? "true" : undefined}
            className={`h-14 w-14 shrink-0 overflow-hidden rounded-xl border-2 ${n === i ? "border-[#1C6E9E]" : "border-transparent opacity-70 hover:opacity-100"}`} data-testid={`viewer-thumb-${n}`}>
            <img src={x.thumb || x.src} alt="" loading="lazy" className="h-full w-full object-cover" /></button>))}</div>}
      </div>
    </div>
  );
}

export function ViewerProvider({ children }) {
  const [st, setSt] = useState(null);
  const mirror = useRef(null);
  const back = useRef(null);
  const open = useCallback((items, index = 0, opts = {}) => { if (items?.length) { back.current = document.activeElement; setSt({ items, i: index, opts }); } }, []);
  const close = useCallback(() => setSt(null), []);
  const setI = useCallback((f) => setSt((s) => ({ ...s, i: typeof f === "function" ? f(s.i) : f })), []);
  const cur = st ? st.items[st.i] : null;
  // Present → paired TV: mirror only the asset id, caption and AI label (never prices, notes or names)
  useEffect(() => { cur?.track?.(); }, [cur]);  // ID3.22: picture views
  useEffect(() => { mirror.current?.(cur ? { asset_id: cur.asset_id || null, picture_id: cur.picture_id || null, caption: cur.caption || "", label: cur.label || null } : null); }, [cur]);
  const setMirror = useCallback((fn) => { mirror.current = fn; }, []);
  return (
    <Ctx.Provider value={{ open, close, setMirror }}>
      {children}
      <Dialog open={!!st} onOpenChange={(o) => !o && close()}>
        <DialogContent onOpenAutoFocus={(e) => { e.preventDefault(); document.querySelector("[data-testid=viewer-close]")?.focus(); }} onCloseAutoFocus={(e) => { e.preventDefault(); back.current?.focus?.(); }} className="flex h-[100dvh] max-h-[100dvh] w-screen max-w-none flex-col gap-0 overflow-hidden rounded-none border-0 bg-[#FBF8F3] p-0 sm:h-[94vh] sm:w-[96vw] sm:max-w-[1500px] sm:rounded-[28px] [&>button.absolute]:hidden" data-testid="viewer">
          <DialogTitle className="sr-only">{st ? st.items[st.i]?.caption || "Image viewer" : "Image viewer"}</DialogTitle>
          <DialogDescription className="sr-only">Use the arrow keys or swipe for the next image, plus and minus or pinch to zoom, Escape to close.</DialogDescription>
          {st && <Stage items={st.items} i={st.i} setI={setI} close={close} />}
        </DialogContent>
      </Dialog>
    </Ctx.Provider>
  );
}
