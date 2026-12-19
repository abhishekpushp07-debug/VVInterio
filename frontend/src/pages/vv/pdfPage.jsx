import { useRef, useState } from "react";
import { Undo2 } from "lucide-react";
import { toast } from "sonner";
import { api, BASE, errMsg } from "../../lib/api";

// PDF power-up review: confidence colours, the page beside its products, drag a box to fix it, Undo.
export const tone = (v) => (v == null ? "border-ink/20 text-ink/50" : v >= 0.8 ? "border-emerald-600 text-emerald-800" : v >= 0.6 ? "border-amber-500 text-amber-800" : "border-red-600 text-red-700");
const stroke = (v) => (v == null ? "#64748b" : v >= 0.8 ? "#059669" : v >= 0.6 ? "#d97706" : "#dc2626");

export function Confidence({ c }) {
  if (c.confidence == null) return null;
  return <span className={`rounded-full border bg-white px-1.5 py-0.5 text-[10px] font-bold ${tone(c.confidence)}`} title={c.source === "ai" ? "Found by AI" : "Read from the page"}
    data-testid={`pdf2-conf-${c.id}`}>{Math.round(c.confidence * 100)}%{c.review ? " · Needs review" : ""}</span>;
}

export function UndoBox({ c, onDone }) {
  if (!c.undo) return null;
  const undo = () => api.post(`/vv/pdfs/candidates/${c.id}/box/undo`).then(() => { toast.success("Box undone"); onDone(); }).catch((e) => toast.error(errMsg(e)));
  return <button onClick={undo} className="grid h-7 w-7 place-items-center rounded-full bg-white/80" aria-label="Undo box" title="Undo box" data-testid={`pdf2-box-undo-${c.id}`}><Undo2 className="h-3.5 w-3.5" /></button>;
}

function Box({ c, n, box, onDown }) {
  const [x0, y0, x1, y1] = box;
  return <div onPointerDown={(e) => onDown(e, c, "move")} className="absolute cursor-move touch-none border-2" data-testid={`pdf2-box-${c.id}`}
    style={{ left: `${x0 * 100}%`, top: `${y0 * 100}%`, width: `${(x1 - x0) * 100}%`, height: `${(y1 - y0) * 100}%`, borderColor: stroke(c.confidence), background: `${stroke(c.confidence)}14` }}>
    <span className="absolute -left-0.5 -top-5 rounded px-1 text-[10px] font-bold text-white" style={{ background: stroke(c.confidence) }}>{n}</span>
    <span onPointerDown={(e) => { e.stopPropagation(); onDown(e, c, "size"); }} className="absolute -bottom-1.5 -right-1.5 h-3.5 w-3.5 cursor-nwse-resize rounded-sm border-2 border-white" style={{ background: stroke(c.confidence) }} data-testid={`pdf2-box-handle-${c.id}`} />
  </div>;
}

export function PageView({ g, cands, onSaved }) {
  const ref = useRef(null);
  const [drag, setDrag] = useState(null);
  const render = g.candidates.find((c) => c.kind === "page");
  if (!render) return <p className="text-xs text-ink/50" data-testid={`pdf2-page-view-${g.page}`}>No page image for this page.</p>;
  const down = (e, c, mode) => { e.preventDefault(); e.currentTarget.setPointerCapture?.(e.pointerId); setDrag({ c, mode, sx: e.clientX, sy: e.clientY, box: c.pbox }); };
  const now = (e) => {
    const r = ref.current.getBoundingClientRect(), dx = (e.clientX - drag.sx) / r.width, dy = (e.clientY - drag.sy) / r.height;
    const [x0, y0, x1, y1] = drag.box, cl = (v) => Math.max(0, Math.min(1, v));
    return drag.mode === "move" ? [cl(x0 + dx), cl(y0 + dy), cl(x1 + dx), cl(y1 + dy)] : [x0, y0, cl(Math.max(x0 + 0.03, x1 + dx)), cl(Math.max(y0 + 0.03, y1 + dy))];
  };
  const up = (e) => {
    if (!drag) return;
    const box = now(e);
    setDrag(null);
    if (Math.abs(box[0] - drag.box[0]) + Math.abs(box[1] - drag.box[1]) + Math.abs(box[2] - drag.box[2]) + Math.abs(box[3] - drag.box[3]) < 0.004) return;
    api.post(`/vv/pdfs/candidates/${drag.c.id}/box`, { box }).then(() => { toast.success("Box saved — Undo on the picture"); onSaved(); }).catch((er) => toast.error(errMsg(er)));
  };
  return <div ref={ref} onPointerMove={(e) => drag && setDrag({ ...drag, live: now(e) })} onPointerUp={up} className="relative select-none overflow-visible rounded-xl border border-forest/15 bg-white" data-testid={`pdf2-page-view-${g.page}`}>
    <img src={`${BASE}${render.thumb.replace(/\/thumb$/, "/card")}`} alt={`Page ${g.page}`} draggable={false} className="block w-full rounded-xl" />
    {cands.filter((c) => c.pbox).map((c, i) => <Box key={c.id} c={c} n={i + 1} box={drag?.c.id === c.id && drag.live ? drag.live : c.pbox} onDown={down} />)}
  </div>;
}
