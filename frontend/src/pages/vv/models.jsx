import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Layers, Plus } from "lucide-react";
import { toast } from "sonner";
import { api, errMsg } from "../../lib/api";
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "../../components/ui/dialog";
import { VvButton, VvQuiet } from "./kit";

export const liveModels = (models) => (models || []).filter((m) => !m.archived);

export function ModelSelect({ flat, models, canEdit, tid, onDone }) {
  const cur = (models || []).find((m) => m.id === flat.model_id);
  if (!canEdit) return <span className="text-xs text-ink/55" data-testid={`vv-model-of-${flat.code}`}>{cur ? `${cur.name}${cur.archived ? " (archived)" : ""}` : "No model"}</span>;
  const set = async (v) => {
    try { const r = await api.post(`/vv/towers/${tid}/apply-model`, { ids: [flat.id], model_id: v || null }); toast.success(`${flat.code} → ${r.data.model || "No model"}`); onDone(); } catch (e) { toast.error(errMsg(e)); }
  };
  return <select value={flat.model_id || ""} onChange={(e) => set(e.target.value)} className="min-h-[36px] max-w-[150px] rounded-xl border border-forest/10 bg-white/90 px-2 text-xs text-ink" data-testid={`vv-model-select-${flat.code}`}>
    <option value="">No model</option>
    {liveModels(models).map((m) => <option key={m.id} value={m.id}>{m.name}</option>)}
    {cur?.archived && <option value={cur.id}>{cur.name} (archived)</option>}
  </select>;
}

export function Models({ d, tid, flats }) {
  const nav = useNavigate();
  const [open, setOpen] = useState(false);
  const [ref, setRef] = useState("");
  const create = async () => {
    try { const r = await api.post(`/vv/towers/${tid}/models`, { ref_unit_id: ref }); toast.success(`${r.data.name} created`); nav(`/vv/models/${r.data.id}`); } catch (e) { toast.error(errMsg(e)); }
  };
  return <section className="mb-8" data-testid="vv-models">
    <div className="flex flex-wrap items-center gap-3">
      {d.models.map((m) => <Link key={m.id} to={`/vv/models/${m.id}`} className="glass vv-card flex min-h-[56px] items-center gap-3 rounded-2xl px-4 py-2" data-testid={`vv-model-card-${m.id}`}>
        <Layers className="h-4 w-4 vv-text" /><span><span className="block text-sm font-semibold">{m.name}</span>
          <span className="block text-[11px] text-ink/55">{m.archived ? "Archived" : m.status_label || (m.status === "confirmed" ? "Ready" : "In progress")} · {m.used_by} flat{m.used_by === 1 ? "" : "s"}{m.gaps ? <b className="ml-1 text-amber-800" data-testid={`vv-model-gaps-${m.id}`}>· {m.gaps} to add</b> : null}</span></span></Link>)}
      {d.can_edit && <VvQuiet onClick={() => { setRef(""); setOpen(true); }} disabled={!flats.length} data-testid="vv-create-model-btn"><Plus className="h-4 w-4" />Create model flat</VvQuiet>}
    </div>
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogContent className="vv max-w-md" data-testid="vv-create-model-dialog">
        <DialogTitle className="display text-2xl">Create model flat</DialogTitle>
        <DialogDescription>Choose the reference flat.</DialogDescription>
        <select value={ref} onChange={(e) => setRef(e.target.value)} className="glass min-h-[48px] w-full rounded-2xl px-4 text-base text-ink" data-testid="vv-create-model-ref">
          <option value="" disabled>Flat…</option>{flats.map((f) => <option key={f.id} value={f.id}>{f.code}</option>)}
        </select>
        <VvButton onClick={create} disabled={!ref} data-testid="vv-create-model-save">Create</VvButton>
      </DialogContent>
    </Dialog>
  </section>;
}
