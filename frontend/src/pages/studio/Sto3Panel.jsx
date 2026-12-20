import { useCallback, useEffect, useState } from "react";
import { toast } from "sonner";
import { AlertTriangle, CheckCircle2, CloudUpload, RefreshCw, Trash2 } from "lucide-react";
import { api, errMsg } from "../../lib/api";

// STO3 — "Save everything in Supabase": where uploads go, space used vs plan, Move to Supabase later, Clean up Supabase, last 10 uploads.
const pill = "glass inline-flex min-h-[40px] items-center gap-1.5 rounded-full px-4 text-xs font-semibold transition-transform hover:-translate-y-px disabled:opacity-40";
const dark = "inline-flex min-h-[40px] items-center gap-1.5 rounded-full bg-ink px-4 text-xs font-semibold text-white transition-transform hover:-translate-y-px disabled:opacity-40";

export function WhereBanner({ testid = "sto3-where" }) {
  const [w, setW] = useState(null);
  useEffect(() => { api.get("/sto3/where").then((r) => setW(r.data)).catch(() => setW(null)); }, []);
  if (!w) return null;
  const ok = w.to === "supabase";
  const warn = w.space?.level === "warn" || w.space?.level === "full";
  return <div className="space-y-2" data-testid={testid}>
    <p className={`flex flex-wrap items-center gap-2 rounded-2xl px-4 py-3 text-sm font-semibold ${ok ? "bg-emerald-50 text-emerald-900" : "bg-amber-50 text-amber-900"}`} data-testid={`${testid}-banner`}>
      {ok ? <CheckCircle2 className="h-4 w-4" /> : <AlertTriangle className="h-4 w-4" />}
      {ok ? "New uploads are going to Supabase ✓" : `New uploads are going to Emergent — ${w.reason}`}
      {w.pending_move > 0 && <span className="font-normal">· {w.pending_move} files wait to move to Supabase</span>}</p>
    {warn && <p className="rounded-2xl bg-amber-50 px-4 py-2 text-xs text-amber-900" data-testid={`${testid}-space`}>Supabase space {w.space.pct}% of the {w.space.plan_gb} GB plan ({w.space.used_mb} MB){w.space.level === "full" ? " — full: new uploads go to Emergent" : " — nearly full"}</p>}
  </div>;
}

function Space({ s, reload }) {
  const [plan, setPlan] = useState(s.plan);
  const [gb, setGb] = useState("");
  const [busy, setBusy] = useState(false);
  const save = () => api.put("/sto3/plan", { plan, gb: plan === "custom" ? Number(gb) : undefined }).then(() => { toast.success("Plan saved"); reload(); }).catch((e) => toast.error(errMsg(e)));
  const measure = () => { setBusy(true); api.post("/sto3/measure", null, { timeout: 600000 }).then(reload).catch((e) => toast.error(errMsg(e))).finally(() => setBusy(false)); };
  const bar = Math.min(100, s.pct || 0);
  return <div className="space-y-3 rounded-2xl bg-white/50 p-4" data-testid="sto3-space">
    <div className="flex flex-wrap items-baseline justify-between gap-2">
      <p className="text-sm font-semibold text-ink" data-testid="sto3-space-line">Supabase used {s.used_mb} MB of {s.plan_gb} GB · {s.pct}%</p>
      <span className="text-xs text-ink/55" data-testid="sto3-measured">Measured {s.measured?.measured_at?.slice(0, 16).replace("T", " ") || "never"} · {s.measured?.files || 0} files</span></div>
    <div className="h-2 overflow-hidden rounded-full bg-ink/10"><div className={`h-full ${s.level === "ok" ? "bg-emerald-600" : s.level === "warn" ? "bg-amber-500" : "bg-red-600"}`} style={{ width: `${bar}%` }} /></div>
    {s.measured?.by_area && <p className="text-xs text-ink/60" data-testid="sto3-by-area">{Object.entries(s.measured.by_area).map(([k, v]) => `${k} ${v.mb} MB / ${v.files}`).join(" · ")}</p>}
    <div className="flex flex-wrap items-center gap-2">
      <select value={plan} onChange={(e) => setPlan(e.target.value)} className="glass min-h-[40px] rounded-full px-3 text-xs" data-testid="sto3-plan">
        <option value="free">Free · 1 GB</option><option value="pro">Pro · 100 GB</option><option value="custom">Custom GB</option></select>
      {plan === "custom" && <input value={gb} onChange={(e) => setGb(e.target.value)} placeholder="GB" className="glass min-h-[40px] w-24 rounded-full px-3 text-xs" data-testid="sto3-plan-gb" />}
      <button onClick={save} className={pill} data-testid="sto3-plan-save">Save plan</button>
      <button onClick={measure} disabled={busy} className={pill} data-testid="sto3-measure"><RefreshCw className={`h-3.5 w-3.5 ${busy ? "animate-spin" : ""}`} />{busy ? "Measuring… (a few minutes)" : "Measure now"}</button>
    </div>
  </div>;
}

function Cleanup() {
  const [p, setP] = useState(null);
  const [typed, setTyped] = useState("");
  const [busy, setBusy] = useState(false);
  const dry = () => { setBusy(true); api.get("/sto3/cleanup", { timeout: 300000 }).then((r) => setP(r.data)).catch((e) => toast.error(errMsg(e))).finally(() => setBusy(false)); };
  const run = () => { setBusy(true); api.post("/sto3/cleanup", { confirm: typed }, { timeout: 600000 }).then((r) => { toast.success(`Deleted ${r.data.deleted_files} files`); setP(null); setTyped(""); }).catch((e) => toast.error(errMsg(e))).finally(() => setBusy(false)); };
  return <div className="space-y-3 rounded-2xl bg-white/50 p-4" data-testid="sto3-cleanup">
    <div className="flex flex-wrap items-center gap-2"><p className="text-sm font-semibold text-ink">Clean up Supabase</p>
      <button onClick={dry} disabled={busy} className={`${pill} ml-auto`} data-testid="sto3-cleanup-dry">{busy && !p ? "Counting…" : "Preview what would go"}</button></div>
    <p className="text-xs text-ink/55">Only files this app's own records prove it wrote, and that nothing uses. Never media, model plans, real gallery imports, approved HJ or accepted crops.</p>
    {p && <><ul className="space-y-1 text-xs" data-testid="sto3-cleanup-groups">{Object.entries(p.groups).map(([k, g]) => <li key={k} className="flex justify-between gap-3">
      <span className="text-ink/70">{k}{g.kept_referenced ? ` · ${g.kept_referenced} kept (in use)` : ""}</span><span className="font-semibold">{g.files} files · {g.mb} MB</span></li>)}</ul>
      <p className="text-sm font-semibold" data-testid="sto3-cleanup-total">Total {p.files} files · {p.mb} MB</p>
      <div className="flex flex-wrap items-center gap-2"><input value={typed} onChange={(e) => setTyped(e.target.value)} placeholder="Type CLEAN" className="glass min-h-[40px] w-36 rounded-full px-3 text-xs" data-testid="sto3-cleanup-input" />
        <button onClick={run} disabled={typed !== "CLEAN" || busy || !p.files} className={dark} data-testid="sto3-cleanup-run"><Trash2 className="h-3.5 w-3.5" />Delete {p.files} files</button></div></>}
  </div>;
}

function Recent() {
  const [r, setR] = useState(null);
  useEffect(() => { api.get("/sto3/recent").then((x) => setR(x.data.rows)).catch(() => setR([])); }, []);
  return <div className="rounded-2xl bg-white/50 p-4" data-testid="sto3-recent">
    <p className="mb-2 text-sm font-semibold text-ink">Last 10 real uploads</p>
    <ul className="space-y-1 text-xs">{(r || []).map((x, i) => <li key={i} className="flex flex-wrap gap-x-3" data-testid={`sto3-recent-${i}`}>
      <span className="text-ink/55">{new Date(x.at).toLocaleString("en-IN", { timeZone: "Asia/Kolkata" })}</span><span className="text-ink/70">{x.area}</span><span className="truncate text-ink/50">{x.file}</span>
      <span className={`ml-auto font-semibold ${x.store === "Supabase" ? "text-emerald-700" : "text-amber-700"}`}>{x.store}{x.reason ? ` · ${x.reason}` : ""}</span></li>)}
      {r && !r.length && <li className="text-ink/50">No uploads yet.</li>}</ul>
  </div>;
}

export function Sto3Panel() {
  const [s, setS] = useState(null);
  const load = useCallback(() => api.get("/sto3/status").then((r) => setS(r.data)).catch((e) => toast.error(errMsg(e))), []);
  useEffect(() => { load(); }, [load]);
  const move = () => api.post("/sto3/move-later").then((r) => { toast.success(`${r.data.moved} moved · ${r.data.left} left`); load(); }).catch((e) => toast.error(errMsg(e)));
  if (!s) return <div className="h-24 animate-pulse rounded-2xl bg-white/40" data-testid="sto3-loading" />;
  return <section className="glass space-y-4 rounded-[24px] p-6" data-testid="sto3-panel">
    <WhereBanner />
    <Space s={s} reload={load} />
    <div className="flex flex-wrap items-center gap-2"><button onClick={move} disabled={!s.pending_move} className={pill} data-testid="sto3-move-later"><CloudUpload className="h-3.5 w-3.5" />Move to Supabase later ({s.pending_move})</button>
      <span className="text-xs text-ink/55">Files that fell back to Emergent are copied to Supabase once it is back; reads then come from Supabase.</span></div>
    <Recent />
    <Cleanup />
  </section>;
}
