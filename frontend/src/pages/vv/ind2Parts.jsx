import { useEffect, useState } from "react";
import { toast } from "sonner";
import { api, errMsg } from "../../lib/api";

// IND2 — the model's InDesign type: which flat type's designs, boards and colours its flats see in Present. Auto-guessed from the bedrooms until set.
export function InDesignType({ m }) {
  const [d, setD] = useState(null);
  const key = m.spaces.map((s) => s.name).join();
  useEffect(() => { api.get(`/vv/models/${m.id}/indesign-type`).then((r) => setD(r.data)).catch(() => setD(null)); }, [m.id, key]);
  if (!d) return null;
  const set = (layout_id) => api.put(`/vv/models/${m.id}/indesign-type`, { layout_id: layout_id || null }).then((r) => { setD(r.data); toast.success(layout_id ? "InDesign type saved" : "Back to the automatic guess"); }).catch((e) => toast.error(errMsg(e)));
  return <section className="glass rounded-[24px] p-6" data-testid="vv-model-indesign-type">
    <h2 className="text-base font-semibold md:text-lg">InDesign type</h2>
    <p className="mb-3 text-xs text-ink/55">Present's InDesign shows this flat type's designs, boards and colours for every flat on this model.</p>
    <div className="flex flex-wrap items-center gap-2">
      <select value={d.guessed ? "" : d.layout_id || ""} disabled={!d.can_edit} onChange={(e) => set(e.target.value)} className="glass min-h-[44px] rounded-2xl px-3 text-sm" aria-label="InDesign type" data-testid="vv-model-indesign-type-select">
        <option value="">{d.label ? `Automatic · ${d.label}` : "Automatic"}</option>
        {d.options.map((o) => <option key={o.id} value={o.id}>{o.label} — {o.name}</option>)}
      </select>
      <span className={`rounded-full px-3 py-1 text-xs font-semibold ${d.guessed ? "bg-amber-100 text-amber-900" : "bg-forest/10 text-forest"}`} data-testid="vv-model-indesign-type-state">
        {d.guessed ? `Guessed from ${d.bedrooms} bedroom${d.bedrooms === 1 ? "" : "s"}` : "Set by the studio"}</span>
    </div>
  </section>;
}
