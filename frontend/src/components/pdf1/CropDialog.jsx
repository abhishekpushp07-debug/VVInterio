import { useRef, useState } from "react";
import { toast } from "sonner";
import { api, BASE, errMsg } from "../../lib/api";
import { PrimaryButton, QuietButton } from "../glass";
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from "../ui/dialog";

const clamp = (v) => Math.min(1, Math.max(0, v));

// PDF1: drag a rectangle over the picture; the crop becomes the picture, the original is kept
export function CropDialog({ c, onClose, onSaved }) {
  const box = useRef(null);
  const [r, setR] = useState(c.crop);
  const [start, setStart] = useState(null);
  const at = (e) => { const b = box.current.getBoundingClientRect(); return [clamp((e.clientX - b.left) / b.width), clamp((e.clientY - b.top) / b.height)]; };
  const move = (e) => { if (!start) return; const [x, y] = at(e); setR({ x: Math.min(x, start[0]), y: Math.min(y, start[1]), w: Math.abs(x - start[0]), h: Math.abs(y - start[1]) }); };
  const save = async (body) => {
    if (body && (body.w < 0.05 || body.h < 0.05)) return toast.error("Drag a bigger area");
    try { await api.post(`/spec-pdf/candidates/${c.id}/crop`, body || undefined); toast.success(body ? "Cropped — the original is kept" : "Crop removed"); onSaved(); } catch (e) { toast.error(errMsg(e)); }
  };
  return <Dialog open onOpenChange={(o) => !o && onClose()}><DialogContent className="max-w-3xl" data-testid="pdf-crop-dialog">
    <DialogHeader><DialogTitle>Crop · page {c.page}</DialogTitle><DialogDescription>Drag over the part to keep.</DialogDescription></DialogHeader>
    <div ref={box} className="relative cursor-crosshair select-none touch-none" onPointerDown={(e) => { e.currentTarget.setPointerCapture(e.pointerId); setStart(at(e)); setR(null); }}
      onPointerMove={move} onPointerUp={() => setStart(null)} data-testid="pdf-crop-area">
      <img src={`${BASE}/api/spec-pdf/candidates/${c.id}/card?raw=1`} alt="" draggable={false} className="block max-h-[60vh] w-full object-contain" />
      {r && <div className="pointer-events-none absolute border-2 border-brass bg-brass/15 shadow-[0_0_0_9999px_rgba(0,0,0,0.35)]"
        style={{ left: `${r.x * 100}%`, top: `${r.y * 100}%`, width: `${r.w * 100}%`, height: `${r.h * 100}%` }} data-testid="pdf-crop-box" />}
    </div>
    <div className="flex flex-wrap gap-2"><PrimaryButton onClick={() => save(r)} disabled={!r} data-testid="pdf-crop-save">Save crop</PrimaryButton>
      {c.crop && <QuietButton onClick={() => save(null)} data-testid="pdf-crop-clear">Remove crop</QuietButton>}
      <QuietButton onClick={onClose} data-testid="pdf-crop-cancel">Cancel</QuietButton></div>
  </DialogContent></Dialog>;
}
