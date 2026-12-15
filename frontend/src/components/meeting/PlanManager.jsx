import { useCallback, useEffect, useState } from "react";
import { toast } from "sonner";
import { History, RotateCcw } from "lucide-react";
import { api, errMsg, media } from "../../lib/api";
import { QuietButton, Segmented } from "../glass";

const ACCEPT2 = ".jpg,.jpeg,.png,.webp,.pdf";
const ACCEPT3 = ".jpg,.jpeg,.png,.webp";
const when = (s) => new Date(s).toLocaleString("en-IN", { day: "numeric", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit" });

export async function uploadPlans({ layoutId, unitId, plan2d, views3d = [] }) {
  const one = async (kind, file) => {
    const fd = new FormData(); fd.append("kind", kind); fd.append("file", file);
    if (unitId) fd.append("unit_id", unitId); else fd.append("layout_id", layoutId);
    try { await api.post("/plans", fd); return true; } catch (e) { toast.error(`${file.name}: ${errMsg(e)}`); return false; }
  };
  let n = 0;
  const failed = [];
  if (plan2d) { if (await one("2d", plan2d)) n += 1; else failed.push(plan2d.name); }
  for (const f of views3d) { if (await one("3d", f)) n += 1; else failed.push(f.name); }
  return { n, failed };
}

export const plansNote = ({ n, failed }) => (failed.length ? `${n} plan ${n === 1 ? "file" : "files"} saved — not saved: ${failed.join(", ")}. Add it again on the flat type's Plans.` : n ? ` with ${n} plan ${n === 1 ? "file" : "files"}` : "");

// FM1b REQ-908: 2D plan + 3D views chosen inside a create form; uploaded right after the flat type is saved
export function PlanPicker({ value, onChange, testid = "plan-picker" }) {
  const v = value || { plan2d: null, views3d: [] };
  return <div className="col-span-full flex flex-wrap items-center gap-2 rounded-2xl bg-white/50 p-3" data-testid={testid}>
    <span className="text-xs font-semibold text-ink/60">Plans (optional)</span>
    <label className="pearl cursor-pointer rounded-full px-4 py-2 text-sm font-semibold text-ink">{v.plan2d ? `2D plan · ${v.plan2d.name}` : "Add 2D plan"}
      <input type="file" accept={ACCEPT2} className="hidden" onChange={(e) => onChange({ ...v, plan2d: e.target.files[0] || null })} data-testid={`${testid}-2d`} /></label>
    <label className="pearl cursor-pointer rounded-full px-4 py-2 text-sm font-semibold text-ink">{v.views3d.length ? `${v.views3d.length} 3D ${v.views3d.length === 1 ? "view" : "views"}` : "Add 3D views"}
      <input type="file" multiple accept={ACCEPT3} className="hidden" onChange={(e) => onChange({ ...v, views3d: [...e.target.files] })} data-testid={`${testid}-3d`} /></label>
    {(v.plan2d || v.views3d.length > 0) && <button type="button" onClick={() => onChange({ plan2d: null, views3d: [] })} className="text-xs font-semibold text-ink/70 underline" data-testid={`${testid}-clear`}>Clear</button>}
    <span className="text-[11px] text-ink/55">JPG, PNG, WebP or PDF up to 25 MB</span>
  </div>;
}

function HistoryList({ layoutId, unitId, onRestored, testid }) {
  const [rows, setRows] = useState(null);
  const load = useCallback(() => api.get("/plans/history", { params: unitId ? { unit_id: unitId } : { layout_id: layoutId } }).then((r) => setRows(r.data.history)), [layoutId, unitId]);
  useEffect(() => { load(); }, [load]);
  const restore = async (p) => { try { await api.post(`/plans/${p.id}/restore`); toast.success("Restored"); load(); onRestored(); } catch (e) { toast.error(errMsg(e)); } };
  if (!rows) return <div className="h-16 lg-skeleton rounded-2xl" />;
  if (!rows.length) return <p className="text-xs text-ink/60">No plans yet.</p>;
  return <ul className="space-y-1.5" data-testid={testid}>{rows.map((p) => <li key={p.id} className="flex flex-wrap items-center gap-3 rounded-2xl bg-white/60 p-2 text-xs" data-testid={`${testid}-row-${p.id}`}>
    <img src={media(p.asset_id, "thumb")} alt="" className="h-10 w-14 rounded-lg object-contain" />
    <div className="min-w-[160px] flex-1"><div className="font-semibold text-ink">{p.kind === "2d" ? "2D plan" : "3D view"}{p.pdf ? " · PDF" : ""} · {p.name}</div>
      <div className="text-ink/60">Added {when(p.created_at)} by {p.by}{p.source?.startsWith("walkthrough") ? " (from walkthrough)" : ""}
        {p.deleted_at && ` · ${p.replaced_by ? `replaced by ${p.replaced_by}` : `removed by ${p.deleted_by || "staff"}`} ${when(p.deleted_at)}`}
        {p.current && p.restored_by && ` · restored by ${p.restored_by} ${when(p.restored_at)}`}</div></div>
    {p.current ? <span className="rounded-full bg-sky-tint px-2 py-0.5 font-semibold text-ink">In use</span>
      : <QuietButton onClick={() => restore(p)} data-testid={`${testid}-restore-${p.id}`}><RotateCcw className="h-3.5 w-3.5" />Restore</QuietButton>}
  </li>)}</ul>;
}

// PRES1 REQ-757 / 762 + FM1b REQ-909..911: plans on a flat type (every flat of the type) or a single flat (override), with history + restore
export function PlanManager({ layoutId, unitId, title = "Plans (every flat of this type)", testid = "plan-manager" }) {
  const [plans, setPlans] = useState([]);
  const [kind, setKind] = useState("2d");
  const [busy, setBusy] = useState(false);
  const [hist, setHist] = useState(false);
  const [tick, setTick] = useState(0);
  const params = unitId ? { unit_id: unitId } : { layout_id: layoutId };
  const load = useCallback(() => api.get("/plans", { params: unitId ? { unit_id: unitId } : { layout_id: layoutId } }).then((r) => setPlans(r.data.plans)), [layoutId, unitId]);
  useEffect(() => { load(); }, [load]);
  const send = async (files) => {
    setBusy(true);
    const { n } = await uploadPlans({ layoutId, unitId, ...(kind === "2d" ? { plan2d: files[0] } : { views3d: files }) });
    if (n) toast.success(kind === "2d" && plans.some((p) => p.kind === "2d") ? "2D plan replaced — the old one is in the history" : "Added");
    setBusy(false); load(); setTick(tick + 1);
  };
  const del = async (p) => { try { await api.delete(`/plans/${p.id}`); toast.success("Removed — restore it from the history"); load(); setTick(tick + 1); } catch (e) { toast.error(errMsg(e)); } };
  const has2d = plans.some((p) => p.kind === "2d");
  return <section className="glass space-y-3 rounded-[26px] p-5" data-testid={testid} data-scope={JSON.stringify(params)}>
    <div className="flex flex-wrap items-center justify-between gap-3"><span className="eyebrow">{title}</span>
      <div className="flex flex-wrap items-center gap-2"><Segmented value={kind} onChange={setKind} testid={`${testid}-kind`} options={[{ value: "2d", label: "2D plan" }, { value: "3d", label: "3D views" }]} />
        <label className={`pearl cursor-pointer rounded-full px-4 py-2 text-sm font-semibold text-ink ${busy ? "opacity-60" : ""}`}>{busy ? "Uploading…" : kind === "2d" && has2d ? "Replace" : "Upload"}
          <input type="file" multiple={kind === "3d"} accept={kind === "2d" ? ACCEPT2 : ACCEPT3} className="hidden" onChange={(e) => { send([...e.target.files]); e.target.value = ""; }} data-testid={testid === "plan-manager" ? "plan-input" : `${testid}-input`} /></label>
        <QuietButton onClick={() => setHist(!hist)} aria-pressed={hist} data-testid={`${testid}-history-toggle`}><History className="h-4 w-4" />History</QuietButton></div></div>
    <p className="text-xs text-ink/55">JPG, PNG, WebP or PDF up to 25 MB. {unitId ? "A plan here wins over the flat type for this flat only." : "A family's own plan (added in the meeting) overrides these for that family."}</p>
    {plans.length > 0 && <div className="flex flex-wrap gap-3">{plans.map((p) => <figure key={p.id} className="w-44 overflow-hidden rounded-2xl bg-white/70 p-1.5" data-testid={`plan-file-${p.id}`}>
      <img src={media(p.asset_id, "card")} alt={p.name} className="aspect-[4/3] w-full rounded-xl object-contain" />
      <figcaption className="flex items-center justify-between gap-2 px-1 pt-1 text-[11px] text-ink/65"><span className="truncate">{p.kind === "2d" ? "2D plan" : "3D view"}{p.pdf ? " · PDF" : ""}</span>
        <button type="button" onClick={() => del(p)} className="font-semibold underline" data-testid={`plan-remove-${p.id}`}>Remove</button></figcaption></figure>)}</div>}
    {hist && <HistoryList key={tick} layoutId={layoutId} unitId={unitId} onRestored={() => { load(); }} testid={`${testid}-history`} />}
  </section>;
}
