import { useCallback, useEffect, useState } from "react";
import { toast } from "sonner";
import { api, errMsg, media } from "../../lib/api";
import { Segmented } from "../glass";

// PRES1 REQ-757 / 762: 2D plan (JPG / PNG / WebP / PDF) + 3D views (JPG / PNG / WebP) on a flat type — every flat of the type uses them
export function PlanManager({ layoutId, title = "Plans (every flat of this type)" }) {
  const [plans, setPlans] = useState([]);
  const [kind, setKind] = useState("2d");
  const [busy, setBusy] = useState(false);
  const load = useCallback(() => api.get("/plans", { params: { layout_id: layoutId } }).then((r) => setPlans(r.data.plans)), [layoutId]);
  useEffect(() => { load(); }, [load]);
  const send = async (files) => {
    setBusy(true);
    for (const file of files) {
      const fd = new FormData(); fd.append("kind", kind); fd.append("layout_id", layoutId); fd.append("file", file);
      try { await api.post("/plans", fd); toast.success(`${file.name} added`); } catch (e) { toast.error(errMsg(e)); }
    }
    setBusy(false); load();
  };
  const del = async (p) => { try { await api.delete(`/plans/${p.id}`); toast.success("Removed"); load(); } catch (e) { toast.error(errMsg(e)); } };
  return <section className="glass space-y-3 rounded-[26px] p-5" data-testid="plan-manager">
    <div className="flex flex-wrap items-center justify-between gap-3"><span className="eyebrow">{title}</span>
      <div className="flex flex-wrap items-center gap-2"><Segmented value={kind} onChange={setKind} testid="plan-kind" options={[{ value: "2d", label: "2D plan" }, { value: "3d", label: "3D views" }]} />
        <label className={`pearl cursor-pointer rounded-full px-4 py-2 text-sm font-semibold text-ink ${busy ? "opacity-60" : ""}`}>{busy ? "Uploading…" : "Upload"}
          <input type="file" multiple={kind === "3d"} accept={kind === "2d" ? ".jpg,.jpeg,.png,.webp,.pdf" : ".jpg,.jpeg,.png,.webp"} className="hidden" onChange={(e) => { send([...e.target.files]); e.target.value = ""; }} data-testid="plan-input" /></label></div></div>
    <p className="text-xs text-ink/55">JPG, PNG, WebP or PDF up to 25 MB. A family's own plan (added in the meeting) overrides these for that family.</p>
    {plans.length > 0 && <div className="flex flex-wrap gap-3">{plans.map((p) => <figure key={p.id} className="w-44 overflow-hidden rounded-2xl bg-white/70 p-1.5" data-testid={`plan-file-${p.id}`}>
      <img src={media(p.asset_id, "card")} alt={p.name} className="aspect-[4/3] w-full rounded-xl object-contain" />
      <figcaption className="flex items-center justify-between gap-2 px-1 pt-1 text-[11px] text-ink/65"><span className="truncate">{p.kind === "2d" ? "2D plan" : "3D view"}{p.pdf ? " · PDF" : ""}</span>
        <button type="button" onClick={() => del(p)} className="font-semibold underline" data-testid={`plan-remove-${p.id}`}>Remove</button></figcaption></figure>)}</div>}
  </section>;
}
