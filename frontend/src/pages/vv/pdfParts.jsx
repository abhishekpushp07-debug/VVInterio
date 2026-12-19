import { useState } from "react";
import { Crop, Pencil, Sparkles } from "lucide-react";
import { toast } from "sonner";
import { api, BASE, errMsg } from "../../lib/api";
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "../../components/ui/dialog";
import { VvButton, VvQuiet, cx } from "./kit";
import { Confidence, UndoBox } from "./pdfPage";

const field = "glass min-h-[40px] rounded-2xl px-3 text-sm text-ink";

export function PdfCard({ c, products, on, onPick, onCrop, onEdit, onAccept, ver, n, reload }) {
  const added = c.status === "added";
  const p = c.pick;
  const ai = c.ai && (c.ai.category !== p.category || (c.ai.name && c.ai.name !== p.name));
  return <div className={cx("group overflow-hidden rounded-2xl border bg-white/50 transition-shadow", on ? "border-[var(--vv-red,#9b1c2c)] shadow-md" : "border-forest/10", added && "opacity-60")} data-testid={`pdf2-card-${c.id}`}>
    <button disabled={added} onClick={() => onPick(c.id)} className="relative block aspect-square w-full bg-paper-2" data-testid={`pdf2-pick-${c.id}`}>
      <img src={`${BASE}${c.thumb}?v=${ver}`} alt="" loading="lazy" decoding="async" className="h-full w-full object-contain" />
      {!added && <span className={cx("absolute left-2 top-2 grid h-6 w-6 place-items-center rounded-full border-2 border-white text-[11px] font-bold text-white shadow", on ? "vv-btn" : "bg-black/25")}>{on ? "✓" : ""}</span>}
      {added && <span className="vv-btn absolute left-2 top-2 rounded-full px-2 py-0.5 text-[10px] font-semibold" data-testid={`pdf2-added-${c.id}`}>Added</span>}
      {c.kind === "page" && <span className="absolute bottom-2 left-2 rounded-full bg-white/90 px-2 py-0.5 text-[10px] font-semibold">Whole page</span>}
      {n && <span className="absolute right-2 top-2 rounded bg-ink/70 px-1.5 text-[10px] font-bold text-white">{n}</span>}
    </button>
    <div className="space-y-1.5 p-2.5">
      <div className="flex flex-wrap gap-1">
        <Confidence c={c} />
        {products && <span className={cx("rounded-full px-2 py-0.5 text-[10px] font-semibold", p.category ? "vv-tint border" : "bg-amber-100 text-amber-900")} data-testid={`pdf2-cat-${c.id}`}>{p.category || "No category"}</span>}
        {ai && !added && <button onClick={() => onAccept(c)} className="inline-flex items-center gap-1 rounded-full bg-ink/80 px-2 py-0.5 text-[10px] font-semibold text-white" data-testid={`pdf2-ai-chip-${c.id}`}><Sparkles className="h-3 w-3" />AI: {c.ai.category}{c.ai.name ? ` · ${c.ai.name}` : ""}</button>}
      </div>
      <p className="truncate text-xs font-semibold" title={p.name || ""} data-testid={`pdf2-name-${c.id}`}>{p.name || <span className="text-ink/35">No name</span>}</p>
      {p.size_ft && <p className="truncate text-[11px] text-ink/55" data-testid={`pdf2-size-${c.id}`}>{p.size_ft}</p>}
      {(c.suggested?.code || c.ai?.code || c.suggested?.material || c.ai?.material) && <p className="truncate text-[11px] text-ink/55" data-testid={`pdf2-code-${c.id}`}>{[c.ai?.code || c.suggested?.code, c.ai?.material || c.suggested?.material].filter(Boolean).join(" · ")}</p>}
      {!added && <div className="flex gap-1 pt-0.5">
        <button onClick={() => onEdit(c)} className="grid h-7 w-7 place-items-center rounded-full bg-white/80" aria-label="Edit" data-testid={`pdf2-edit-${c.id}`}><Pencil className="h-3.5 w-3.5" /></button>
        <button onClick={() => onCrop(c)} className="grid h-7 w-7 place-items-center rounded-full bg-white/80" aria-label="Crop" data-testid={`pdf2-crop-${c.id}`}><Crop className="h-3.5 w-3.5" /></button>
        <UndoBox c={c} onDone={reload} />
      </div>}
    </div>
  </div>;
}

export function EditDialog({ c, spaces, products, onClose, onSaved }) {
  const p = c.pick;
  const [v, setV] = useState({ name: p.name || "", w: p.size?.w ?? "", d: p.size?.d ?? "", h: p.size?.h ?? "", space_id: p.space_id, category: p.category || "" });
  const set = (k) => (e) => setV({ ...v, [k]: e.target.value });
  const sp = spaces.find((s) => s.id === v.space_id);
  const num = (x) => (x === "" ? null : Number(x));
  const save = async (e) => {
    e.preventDefault();
    const body = { name: v.name, space_id: v.space_id, size: { w: num(v.w), d: num(v.d), h: num(v.h) } };
    if (products) body.category = v.category;
    try { await api.patch(`/vv/pdfs/candidates/${c.id}`, body); toast.success("Saved"); onSaved(); } catch (er) { toast.error(errMsg(er)); }
  };
  return <Dialog open onOpenChange={(o) => !o && onClose()}><DialogContent className="vv max-w-md" data-testid="pdf2-edit-dialog">
    <DialogTitle>p. {c.page}</DialogTitle><DialogDescription>Name, size{products ? ", space and category" : " and space"}</DialogDescription>
    <form onSubmit={save} className="grid gap-3">
      <img src={`${BASE}${c.thumb}`} alt="" className="mx-auto max-h-48 rounded-xl object-contain" />
      <input value={v.name} onChange={set("name")} placeholder="Name" maxLength={120} className={field} data-testid="pdf2-edit-name" />
      <div className="grid grid-cols-3 gap-2">{["w", "d", "h"].map((k) => <label key={k} className="text-[11px] font-semibold text-ink/55">{k.toUpperCase()} cm<input value={v[k]} onChange={set(k)} type="number" min="0" step="0.1" className={cx(field, "mt-1 w-full")} data-testid={`pdf2-edit-${k}`} /></label>)}</div>
      <select value={v.space_id} onChange={set("space_id")} className={field} data-testid="pdf2-edit-space">{spaces.map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}</select>
      {products && <CategoryInput value={v.category} onChange={(x) => setV({ ...v, category: x })} space={sp} testid="pdf2-edit-category" />}
      <VvButton type="submit" className="justify-self-start" data-testid="pdf2-edit-save">Save</VvButton>
    </form>
  </DialogContent></Dialog>;
}

export function CategoryInput({ value, onChange, space, testid }) {
  const opts = [...new Set([...(space?.categories || []).map((c) => c.name), ...(space?.suggestions || [])])];
  return <><input value={value} onChange={(e) => onChange(e.target.value)} list={`${testid}-list`} placeholder="Category" maxLength={60} className={field} data-testid={testid} />
    <datalist id={`${testid}-list`}>{opts.map((o) => <option key={o} value={o} />)}</datalist></>;
}

export function AiPanel({ jid, state, onChange }) {
  const [est, setEst] = useState(null);
  const ask = async () => { try { setEst((await api.get(`/vv/pdfs/${jid}/ai`)).data.estimate); } catch (e) { toast.error(errMsg(e)); } };
  const run = async () => { try { await api.post(`/vv/pdfs/${jid}/ai/run`); setEst(null); toast.success("Improve with AI started"); onChange(); } catch (e) { toast.error(errMsg(e)); } };
  const busy = state?.status === "running";
  return <div className="flex flex-wrap items-center gap-3" data-testid="pdf2-ai">
    <VvQuiet onClick={ask} disabled={busy} data-testid="pdf2-ai-button"><Sparkles className="h-4 w-4" />{busy ? "AI is reading…" : "Improve with AI"}</VvQuiet>
    {state && <span className="text-xs text-ink/60" data-testid="pdf2-ai-state">{state.message || (busy ? `${state.calls} calls · $${(state.spent || 0).toFixed(2)}` : `AI: ${state.calls} calls · $${(state.spent || 0).toFixed(2)} · ${state.pictures || 0} pictures${state.escalated ? ` · ${state.escalated} re-read` : ""}`)}</span>}
    {est && <Dialog open onOpenChange={(o) => !o && setEst(null)}><DialogContent className="vv max-w-sm" data-testid="pdf2-ai-dialog">
      <DialogTitle>Improve with AI</DialogTitle>
      <DialogDescription>{est.model} reads each page with pictures and finds every product, its box, name, size, material and code{est.escalate ? `; ${est.escalate}` : ""}. Nothing is added until you tap Add.</DialogDescription>
      <p className="text-2xl font-semibold" data-testid="pdf2-ai-estimate">About ${est.dollars.toFixed(2)}</p>
      <p className="text-xs text-ink/55" data-testid="pdf2-ai-detail">{est.pages ?? est.calls} pages · {est.pictures} pictures{est.up_to != null ? ` · up to $${est.up_to.toFixed(2)} if pages need a second read` : ""} · spent so far ${est.spent.toFixed(2)} · stops at ${est.cap.toFixed(2)} for this PDF</p>
      <div className="flex gap-2"><VvButton onClick={run} disabled={!est.calls} data-testid="pdf2-ai-run">Run</VvButton><VvQuiet onClick={() => setEst(null)} data-testid="pdf2-ai-cancel">Cancel</VvQuiet></div>
    </DialogContent></Dialog>}
  </div>;
}
