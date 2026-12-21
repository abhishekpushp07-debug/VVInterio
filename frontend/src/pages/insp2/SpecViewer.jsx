import { useCallback, useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { ChevronLeft, ChevronRight, EyeOff, FolderInput, Heart, Minus, Plus, Tv, X } from "lucide-react";
import { toast } from "sonner";
import { api, errMsg, media } from "../../lib/api";
import { AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent, AlertDialogDescription, AlertDialogFooter, AlertDialogHeader, AlertDialogTitle } from "../../components/ui/alert-dialog";
import { TagSelects, useSpecTags } from "../../components/spec1/TagSelects";
import { captionOf, provenance } from "./specGroups";
import { useBackLevel } from "../../present2/backstack";

const Btn = ({ onClick, label, children, testid, on }) => <button type="button" onClick={onClick} aria-label={label} title={label} data-testid={testid}
  className={`flex min-h-[44px] items-center gap-2 rounded-full px-4 text-sm font-semibold transition-colors duration-200 ${on ? "bg-[#F6F1E8] text-[#1F1A14]" : "bg-white/10 text-paper hover:bg-white/20"}`}>{children}</button>;

function useZoom(key) {
  const [z, setZ] = useState(1);
  const [off, setOff] = useState({ x: 0, y: 0 });
  const pts = useRef(new Map());
  const last = useRef(null);
  useEffect(() => { setZ(1); setOff({ x: 0, y: 0 }); }, [key]);
  const clamp = (v) => Math.min(4, Math.max(1, v));
  const handlers = {
    onWheel: (e) => setZ((v) => clamp(v * (e.deltaY < 0 ? 1.15 : 0.87))),
    onPointerDown: (e) => { if (e.target.closest("button")) return; e.currentTarget.setPointerCapture(e.pointerId); pts.current.set(e.pointerId, [e.clientX, e.clientY]); last.current = { x: e.clientX, y: e.clientY, d: null, sx: e.clientX }; },
    onPointerMove: (e) => {
      if (!pts.current.has(e.pointerId)) return;
      pts.current.set(e.pointerId, [e.clientX, e.clientY]);
      const p = [...pts.current.values()];
      if (p.length === 2) { const d = Math.hypot(p[0][0] - p[1][0], p[0][1] - p[1][1]); if (last.current.d) setZ((v) => clamp(v * (d / last.current.d))); last.current.d = d; return; }
      if (z > 1) { setOff((o) => ({ x: o.x + e.clientX - last.current.x, y: o.y + e.clientY - last.current.y })); last.current = { ...last.current, x: e.clientX, y: e.clientY }; }
    },
  };
  const end = (e, onSwipe) => { const s = last.current; pts.current.delete(e.pointerId); if (z === 1 && s && !s.d && Math.abs(e.clientX - s.sx) > 60) onSwipe(e.clientX < s.sx ? 1 : -1); if (!pts.current.size) last.current = null; };
  return { z, setZ: (f) => setZ((v) => clamp(f(v))), off, handlers, end };
}

// INSP2 REQ-1409/1411/1412: full-screen picture with swipe and zoom, caption + meta + heart; staff: Show on TV, Move to…, Hide from this flat
export function SpecViewer({ items, index, hearts, onHeart, onClose, sid, unitId, canEdit, onChanged }) {
  const [i, setI] = useState(index);
  const [tv, setTv] = useState(false);
  const [move, setMove] = useState(false);
  const [ask, setAsk] = useState(false);
  const tags = useSpecTags(canEdit && move);
  const x = items[Math.min(i, items.length - 1)];
  const zm = useZoom(x?.id);
  const go = useCallback((d) => setI((v) => (v + d + items.length) % items.length), [items.length]);
  const mirror = useCallback((it) => api.patch(`/present/${sid}`, { viewer: it ? { asset_id: it.asset_id, caption: captionOf(it) } : {} }).catch(() => {}), [sid]);
  useEffect(() => { if (tv && x) mirror(x); }, [tv, x, mirror]);
  const onTv = useRef(false);
  onTv.current = tv;
  useEffect(() => () => { if (onTv.current) mirror(null); }, [mirror]);  // leaving the chapter takes the picture off the TV
  const close = useCallback(() => { if (tv) mirror(null); onClose(); }, [tv, mirror, onClose]);
  useBackLevel(true, close);  // LIVE2: phone / browser back closes the viewer
  useEffect(() => { const k = (e) => { if (e.key === "ArrowRight") go(1); if (e.key === "ArrowLeft") go(-1); if (e.key === "Escape" && !ask) close(); }; window.addEventListener("keydown", k); return () => window.removeEventListener("keydown", k); }, [go, close, ask]);
  if (!x) return null;
  const hearted = hearts.has(`specific:${x.id}`);
  const hide = async () => {
    try {
      await api.post(`/spec/items/${x.id}/hide`, { flats: [unitId], hidden: true });
      toast.success("Hidden from this flat", { action: { label: "Undo", onClick: () => api.post(`/spec/items/${x.id}/hide`, { flats: [unitId], hidden: false }).then(onChanged) } });
      if (tv) mirror(null);
      onChanged(); onClose();
    } catch (e) { toast.error(errMsg(e)); }
  };
  const moveTo = async (p) => { try { await api.patch(`/spec/items/${x.id}`, p); toast.success("Moved — every flat showing it sees the change"); onChanged(); } catch (e) { toast.error(errMsg(e)); } };
  return createPortal(<div className="fixed inset-0 z-[70] flex flex-col bg-[#17140f]/95 text-paper backdrop-blur-xl" role="dialog" aria-label={captionOf(x)} data-testid="insp2-viewer">
    <div className="flex items-center gap-2 px-4 pt-4 sm:px-6">
      <button type="button" onClick={close} className="flex min-h-[44px] items-center gap-1 rounded-full bg-white/10 px-4 text-sm font-semibold text-paper hover:bg-white/20" data-testid="insp2-viewer-back"><ChevronLeft className="h-4 w-4" />Back</button>
      <span className="text-xs text-paper/60" data-testid="insp2-viewer-pos">{i + 1} / {items.length}</span>
      <div className="ml-auto flex items-center gap-2">
        <Btn onClick={() => zm.setZ((v) => v / 1.4)} label="Zoom out" testid="insp2-viewer-zoom-out"><Minus className="h-4 w-4" /></Btn>
        <Btn onClick={() => zm.setZ((v) => v * 1.4)} label="Zoom in" testid="insp2-viewer-zoom-in"><Plus className="h-4 w-4" /></Btn>
        <Btn onClick={close} label="Close" testid="insp2-viewer-close"><X className="h-4 w-4" /></Btn></div></div>
    <div className="relative flex min-h-0 flex-1 touch-none select-none items-center justify-center overflow-hidden px-2 sm:px-16" {...zm.handlers}
      onPointerUp={(e) => zm.end(e, go)} onPointerCancel={(e) => zm.end(e, () => {})} data-testid="insp2-viewer-stage">
      <img src={media(x.asset_id, "large")} alt={captionOf(x)} draggable={false} data-testid="insp2-viewer-img" data-zoom={zm.z.toFixed(2)}
        className="max-h-full max-w-full rounded-2xl object-contain transition-transform duration-150" style={{ transform: `translate(${zm.off.x}px, ${zm.off.y}px) scale(${zm.z})` }} />
      {items.length > 1 && <><button type="button" onClick={() => go(-1)} className="absolute left-2 top-1/2 hidden -translate-y-1/2 rounded-full bg-white/10 p-3 hover:bg-white/20 sm:block" aria-label="Previous" data-testid="insp2-viewer-prev"><ChevronLeft className="h-5 w-5" /></button>
        <button type="button" onClick={() => go(1)} className="absolute right-2 top-1/2 hidden -translate-y-1/2 rounded-full bg-white/10 p-3 hover:bg-white/20 sm:block" aria-label="Next" data-testid="insp2-viewer-next"><ChevronRight className="h-5 w-5" /></button></>}
    </div>
    <div className="space-y-3 px-4 pb-5 pt-3 sm:px-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div className="min-w-0"><div className="font-serif text-2xl sm:text-3xl" data-testid="insp2-viewer-caption">{captionOf(x)}</div>
          <div className="mt-1 text-sm text-paper/65" data-testid="insp2-viewer-meta">{[x.caption && x.category, x.caption && x.room, x.level !== "any" ? x.level_label : "Any level"].filter(Boolean).join(" · ")}</div>
          <div className="text-xs text-paper/50" data-testid="insp2-viewer-provenance">{provenance(x)}</div></div>
        <Btn on={hearted} onClick={() => onHeart(x, !hearted)} label={hearted ? "Remove heart" : "Heart"} testid="insp2-viewer-heart"><Heart className="h-4 w-4" fill={hearted ? "#e11d48" : "none"} color={hearted ? "#e11d48" : "currentColor"} />{hearted ? "Hearted" : "Heart"}</Btn>
      </div>
      <div className="flex flex-wrap gap-2 border-t border-white/10 pt-3" data-testid="insp2-viewer-staff">
        <Btn on={tv} onClick={() => { if (tv) mirror(null); setTv(!tv); }} label="Show on TV" testid="insp2-viewer-tv"><Tv className="h-4 w-4" />{tv ? "On the TV" : "Show on TV"}</Btn>
        {canEdit && <Btn on={move} onClick={() => setMove(!move)} label="Re-file (staff)" testid="insp2-viewer-move"><FolderInput className="h-4 w-4" />Re-file (staff)</Btn>}
        {canEdit && <Btn onClick={() => setAsk(true)} label="Hide from this flat" testid="insp2-viewer-hide"><EyeOff className="h-4 w-4" />Hide from this flat</Btn>}
      </div>
      {move && tags && <div className="rounded-2xl bg-paper p-3 text-ink" data-testid="insp2-viewer-move-panel"><TagSelects tags={tags} value={x} onChange={moveTo} testid="insp2-move" /></div>}
    </div>
    <AlertDialog open={ask} onOpenChange={setAsk}><AlertDialogContent data-testid="insp2-hide-confirm">
      <AlertDialogHeader><AlertDialogTitle>Hide from this flat?</AlertDialogTitle><AlertDialogDescription>“{captionOf(x)}” stops showing for this flat only. Other flats keep it, and it can be shown again from the Specific pictures panel.</AlertDialogDescription></AlertDialogHeader>
      <AlertDialogFooter><AlertDialogCancel data-testid="insp2-hide-cancel">Cancel</AlertDialogCancel><AlertDialogAction onClick={hide} data-testid="insp2-hide-ok">Hide</AlertDialogAction></AlertDialogFooter></AlertDialogContent></AlertDialog>
  </div>, document.body);
}
