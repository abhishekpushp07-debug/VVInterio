import { useCallback, useEffect, useState } from "react";
import { toast } from "sonner";
import { AlertTriangle, CloudUpload, RefreshCw } from "lucide-react";
import { api, errMsg } from "../../lib/api";

// SUPA1 — storage panel in Asset sync: Supabase status, bucket, plan limit, usage per store, warnings, Mirror to Supabase.
const pill = "glass inline-flex min-h-[40px] items-center gap-1.5 rounded-full px-4 text-xs font-semibold transition-transform hover:-translate-y-px disabled:opacity-40";
const mb = (n) => `${((n || 0) / 1e6).toFixed(1)} MB`;

function Usage({ u }) {
  const rows = [["Asset library", u?.asset_library], ["New uploads", u?.new_writes]];
  return <div className="grid gap-3 sm:grid-cols-2" data-testid="storage-usage">{rows.map(([label, g]) => <div key={label} className="rounded-2xl bg-white/50 p-4">
    <p className="text-xs font-semibold uppercase tracking-[0.14em] text-ink/45">{label}</p>
    {["supabase", "emergent"].map((k) => <p key={k} className="mt-1 flex justify-between text-sm" data-testid={`storage-usage-${label === "Asset library" ? "lib" : "new"}-${k}`}>
      <span className="capitalize text-ink/70">{k}</span><span className="font-semibold text-ink">{g?.[k]?.files || 0} files · {mb(g?.[k]?.bytes)}</span></p>)}</div>)}</div>;
}

function Mirror({ col, connected, on, onDone }) {
  const [job, setJob] = useState(null);
  const poll = useCallback(() => api.get(`/storage/supabase/mirror/${col}`).then((r) => setJob(r.data)), [col]);
  useEffect(() => { poll(); }, [poll]);
  useEffect(() => {
    if (job?.status !== "running") return undefined;
    const t = setInterval(() => poll().then(() => {}), 2000);
    return () => clearInterval(t);
  }, [job?.status, poll]);
  useEffect(() => { if (job?.status === "done") onDone?.(); }, [job?.status]); // eslint-disable-line react-hooks/exhaustive-deps
  const start = () => api.post(`/storage/supabase/mirror/${col}`).then((r) => setJob(r.data)).catch((e) => toast.error(errMsg(e)));
  const c = job?.counts || {};
  return <div className="flex flex-wrap items-center gap-3" data-testid={`storage-mirror-${col}`}>
    <button onClick={start} disabled={!on || !connected || job?.status === "running"} className={pill} data-testid={`storage-mirror-${col}-btn`}>
      <CloudUpload className="h-3.5 w-3.5" />{job?.status === "running" ? `Mirroring ${col}… ${(job.items || []).length}` : `Mirror ${col} to Supabase`}</button>
    {!on && <span className="text-xs text-ink/50" data-testid={`storage-mirror-${col}-off`}>Mirror is off — existing files stay on Emergent</span>}
    {job?.status && <span className="text-xs text-ink/60" data-testid={`storage-mirror-${col}-result`}>
      {c.mirrored || 0} mirrored · {c.already || 0} already · {c.kept_on_emergent || 0} kept on Emergent · {c.failed || 0} failed</span>}
    {(job?.items || []).filter((x) => x.reason).slice(0, 4).map((x) => <span key={x.file} className="w-full text-xs text-ink/50">{x.file}: {x.reason}</span>)}
  </div>;
}

export function StoragePanel() {
  const [h, setH] = useState(null);
  const [busy, setBusy] = useState(false);
  const load = useCallback(() => api.get("/storage/supabase/health").then((r) => setH(r.data)).catch((e) => setH({ connected: false, message: errMsg(e) })), []);
  useEffect(() => { load(); }, [load]);
  const verify = () => { setBusy(true); api.post("/storage/supabase/verify").then((r) => setH(r.data)).catch((e) => toast.error(errMsg(e))).finally(() => setBusy(false)); };
  const toggle = (on) => { setBusy(true); api.put("/storage/supabase/switches", { new_uploads: on }).then(load).catch((e) => toast.error(errMsg(e))).finally(() => setBusy(false)); };
  if (!h) return <div className="glass h-40 animate-pulse rounded-[24px]" data-testid="storage-loading" />;
  return <section className="glass space-y-4 rounded-[24px] p-6" data-testid="storage-panel">
    <div className="flex flex-wrap items-center gap-3">
      <span className={`inline-flex items-center gap-2 rounded-full px-3 py-1 text-xs font-semibold ${h.connected ? "bg-emerald-100 text-emerald-900" : "bg-amber-100 text-amber-900"}`} data-testid="storage-status">
        <span className={`h-2 w-2 rounded-full ${h.connected ? "bg-emerald-600" : "bg-amber-600"}`} />{h.connected ? "Supabase connected · bucket ok" : "Supabase not connected"}</span>
      {h.connected && <span className="text-xs text-ink/60" data-testid="storage-facts">{h.bucket?.id} (private) · per-file limit {h.file_limit_mb} MB · {h.latency_ms} ms · edge {h.edge}</span>}
      <button onClick={verify} disabled={busy} className={`${pill} ml-auto`} data-testid="storage-verify"><RefreshCw className={`h-3.5 w-3.5 ${busy ? "animate-spin" : ""}`} />Check connection</button>
    </div>
    {!h.connected && h.message && <p className="text-sm text-ink/70" data-testid="storage-message">{h.message}. New files are saved on Emergent until this is fixed.</p>}
    {h.warning && <p className="flex items-start gap-2 rounded-2xl bg-amber-50 p-3 text-xs text-amber-900" data-testid="storage-warning">
      <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0" />Last fallback to Emergent ({h.fallbacks}×): {h.warning.message} · {new Date(h.warning.at).toLocaleString()}</p>}
    <label className="flex items-center gap-3 text-sm text-ink/75" data-testid="storage-switch-new-uploads">
      <input type="checkbox" checked={!!h.switches?.new_uploads} onChange={(e) => toggle(e.target.checked)} disabled={busy} className="h-4 w-4 accent-ink" data-testid="storage-switch-new-uploads-input" />
      Save new uploads and imports to Supabase <span className="text-xs text-ink/45">({h.switches?.new_uploads ? "on — Emergent copy kept, falls back on any failure" : "off — everything saves to Emergent as before"})</span></label>
    <Usage u={h.store_usage} />
    {(h.too_large_stay_on_emergent || []).length > 0 && <p className="text-xs text-ink/55" data-testid="storage-too-large">Over the plan's per-file limit, kept on Emergent: {h.too_large_stay_on_emergent.map((x) => `${x.file} (${mb(x.bytes)})`).join(", ")}</p>}
    <Mirror col="marine" connected={h.connected} on={!!h.switches?.mirror} onDone={load} />
  </section>;
}
