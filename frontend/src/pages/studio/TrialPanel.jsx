import { useCallback, useEffect, useMemo, useState } from "react";
import { toast } from "sonner";
import { CheckCircle2, Download, Play, ShieldCheck, Square } from "lucide-react";
import { api, errMsg } from "../../lib/api";

// SUPA2 — 7-day Supabase uploads trial + "Where files landed" (Owner only).
const pill = "glass inline-flex min-h-[40px] items-center gap-1.5 rounded-full px-4 text-xs font-semibold transition-transform hover:-translate-y-px disabled:opacity-40";
const mb = (n) => (n || 0) < 1e6 ? `${Math.max(n ? 1 : 0, Math.round((n || 0) / 1e3))} KB` : `${(n / 1e6).toFixed(1)} MB`;
const TONE = { Supabase: "bg-emerald-100 text-emerald-900", "Emergent fallback": "bg-amber-100 text-amber-900", "Emergent – over 50 MB": "bg-sky-100 text-sky-900", Emergent: "bg-paper-2 text-ink/70" };

function TrialBox({ t, connected, act }) {
  const s = t?.status;
  return <div className="flex flex-wrap items-center gap-3" data-testid="trial-box">
    {s === "running" && <span className="rounded-full bg-emerald-100 px-3 py-1 text-xs font-semibold text-emerald-900" data-testid="trial-status">Trial on · ends {t.ends_ist} · {t.days_left} {t.days_left === 1 ? "day" : "days"} left</span>}
    {s === "ended" && <span className="rounded-full bg-amber-100 px-3 py-1 text-xs font-semibold text-amber-900" data-testid="trial-status">Trial ended · new uploads are back on Emergent</span>}
    {s === "kept_on" && <span className="rounded-full bg-emerald-100 px-3 py-1 text-xs font-semibold text-emerald-900" data-testid="trial-status">Supabase kept on for new uploads</span>}
    {["stopped", "kept_off", null, undefined].includes(s) && <span className="text-xs text-ink/60" data-testid="trial-status">New uploads save to Emergent{s === "stopped" ? " · trial stopped" : s === "kept_off" ? " · kept off after the trial" : ""}</span>}
    {["running", "kept_on"].includes(s)
      ? <button onClick={() => act("stop")} className={pill} data-testid="trial-stop"><Square className="h-3.5 w-3.5" />Stop trial now</button>
      : s === "ended"
        ? <><button onClick={() => act("keep", { on: true })} className={pill} data-testid="trial-keep-on">Keep Supabase on</button>
          <button onClick={() => act("keep", { on: false })} className={pill} data-testid="trial-keep-off">Keep off</button></>
        : <button onClick={() => act("start")} disabled={!connected} className={pill} data-testid="trial-start"><Play className="h-3.5 w-3.5" />Start 7-day trial</button>}
  </div>;
}

function Totals({ tot }) {
  return <div className="grid grid-cols-1 gap-2 sm:grid-cols-3" data-testid="landed-totals">
    {[["Supabase", "On Supabase"], ["Emergent fallback", "Emergent fallback"], ["Emergent – over 50 MB", "Over 50 MB"]].map(([k, label]) =>
      <div key={k} className="rounded-2xl bg-white/55 p-3" data-testid={`landed-total-${k.split(" ")[0].toLowerCase()}${k.includes("over") ? "-over" : k.includes("fallback") ? "-fallback" : ""}`}>
        <p className="text-[11px] font-semibold uppercase tracking-[0.14em] text-ink/45">{label}</p>
        <p className="mt-0.5 text-lg font-semibold text-ink">{tot?.[k]?.files || 0} <span className="text-sm font-normal text-ink/60">files · {mb(tot?.[k]?.bytes)}</span></p></div>)}
  </div>;
}

function Row({ r }) {
  return <li className="grid gap-1 border-t border-ink/10 py-2.5 text-sm md:grid-cols-[2fr_1fr_1.6fr_0.7fr_1.2fr_1.2fr_0.5fr] md:items-center md:gap-3" data-testid={`landed-row-${r.id}`}>
    <span className="break-words font-medium text-ink">{r.name}</span>
    <span className="text-ink/70">{r.type}</span>
    <span className="break-words text-ink/60">{r.place}</span>
    <span className="text-ink/60">{mb(r.bytes)}</span>
    <span><span className={`rounded-full px-2 py-0.5 text-xs font-semibold ${TONE[r.landed]}`}>{r.served_from_backup ? "Served from backup" : r.landed}</span>
      {r.reason && <span className="block break-words text-xs text-ink/50">{r.reason}</span>}</span>
    <span className="text-xs text-ink/55">{r.at_ist}</span>
    <span className="text-xs text-emerald-800">{r.backup ? "Backup ✓" : ""}</span>
  </li>;
}

export function TrialPanel({ connected }) {
  const [t, setT] = useState(null);
  const [d, setD] = useState(null);
  const [f, setF] = useState({ landed_on: "", type: "" });
  const [more, setMore] = useState(200);
  const [check, setCheck] = useState(null);
  const [busy, setBusy] = useState(false);
  const [tests, setTests] = useState(false);  // PRE4: env 'local' fixture / script uploads stay hidden unless asked for
  const load = useCallback(() => Promise.all([api.get("/storage/supabase/trial"), api.get("/storage/supabase/trial/files", { params: { test: tests || undefined } })])
    .then(([a, b]) => { setT(a.data); setD(b.data); }).catch((e) => toast.error(errMsg(e))), [tests]);
  useEffect(() => { load(); }, [load]);
  const act = (what, body) => { setBusy(true); api.post(`/storage/supabase/trial/${what}`, body).then(load).catch((e) => toast.error(errMsg(e))).finally(() => setBusy(false)); };
  const runCheck = () => { setBusy(true); api.post("/storage/supabase/trial/check").then((r) => { setCheck(r.data); load(); }).catch((e) => toast.error(errMsg(e))).finally(() => setBusy(false)); };
  const csv = () => api.get("/storage/supabase/trial/files.csv", { responseType: "blob" }).then((r) => {
    const a = document.createElement("a"); a.href = URL.createObjectURL(r.data); a.download = "where-files-landed.csv"; a.click(); URL.revokeObjectURL(a.href);
  }).catch((e) => toast.error(errMsg(e)));
  const rows = useMemo(() => (d?.rows || []).filter((r) => (!f.landed_on || r.landed === f.landed_on) && (!f.type || r.type === f.type)), [d, f]);
  if (!t || !d) return <div className="h-24 animate-pulse rounded-2xl bg-white/40" data-testid="trial-loading" />;
  return <div className="space-y-4" data-testid="trial-panel" aria-busy={busy}>
    <TrialBox t={t} connected={connected} act={act} />
    {t.started_at && <>
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h3 className="text-base font-semibold text-ink">Where files landed <span className="text-sm font-normal text-ink/55">since {t.started_ist}</span></h3>
        <div className="flex flex-wrap gap-2">
          <button onClick={runCheck} disabled={busy} className={pill} data-testid="trial-check"><ShieldCheck className="h-3.5 w-3.5" />Check trial files</button>
          <button onClick={csv} className={pill} data-testid="trial-csv"><Download className="h-3.5 w-3.5" />Download CSV</button>
        </div>
      </div>
      {check && <p className="flex flex-wrap items-center gap-2 text-sm" data-testid="trial-check-result">
        <CheckCircle2 className={`h-4 w-4 ${check.failing.length ? "text-amber-600" : "text-emerald-600"}`} />{check.label}
        {check.failing.length > 0 && <span className="text-ink/60">· failing, now served from backup: {check.failing.join(", ")}</span>}</p>}
      <Totals tot={d.totals} />
      <div className="flex flex-wrap items-center gap-2" data-testid="landed-filters">
        <select value={f.landed_on} onChange={(e) => setF({ ...f, landed_on: e.target.value })} className="glass min-h-[40px] max-w-full rounded-full px-3 text-xs" data-testid="landed-filter-landed">
          <option value="">All places</option>{d.landed_on.map((x) => <option key={x}>{x}</option>)}</select>
        <select value={f.type} onChange={(e) => setF({ ...f, type: e.target.value })} className="glass min-h-[40px] max-w-full rounded-full px-3 text-xs" data-testid="landed-filter-type">
          <option value="">All types</option>{d.types.map((x) => <option key={x}>{x}</option>)}</select>
        <label className="flex min-h-[44px] cursor-pointer items-center gap-2 px-2 text-xs text-ink/65" data-testid="landed-show-tests">
          <input type="checkbox" checked={tests} onChange={(e) => setTests(e.target.checked)} className="h-4 w-4 accent-ink" data-testid="landed-show-tests-input" />Show test files{!tests && d.test_hidden ? ` (${d.test_hidden})` : ""}</label>
        <span className="text-xs text-ink/60" data-testid="landed-count">{rows.length} of {d.total} files</span>
      </div>
      <ul className="text-ink" data-testid="landed-list">
        <li className="hidden gap-3 pb-1 text-[11px] font-semibold uppercase tracking-[0.12em] text-ink/40 md:grid md:grid-cols-[2fr_1fr_1.6fr_0.7fr_1.2fr_1.2fr_0.5fr]">
          <span>File</span><span>Type</span><span>Project / tower / model</span><span>Size</span><span>Landed on</span><span>Time</span><span /></li>
        {rows.slice(0, more).map((r) => <Row key={r.id} r={r} />)}
        {rows.length === 0 && <li className="border-t border-ink/10 py-4 text-sm text-ink/55" data-testid="landed-empty">No new files yet.</li>}
      </ul>
      {rows.length > more && <button onClick={() => setMore(more + 300)} className={pill} data-testid="landed-more">Show more ({rows.length - more})</button>}
    </>}
  </div>;
}
