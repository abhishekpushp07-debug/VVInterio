import { useCallback, useEffect, useState } from "react";
import { toast } from "sonner";
import { Play } from "lucide-react";
import { api, errMsg } from "../../lib/api";
import { inr } from "../../lib/calc";
import { PageHead, PrimaryButton, QuietButton, Segmented } from "../../components/glass";
import { StatusPill } from "../../components/kit";
import { ProductImg } from "../p6/common";
import { PriceAnalysis } from "./ReviewChapter";
import { useAuth } from "../../lib/auth";

const LV = [{ value: "minimal", label: "Minimal" }, { value: "modern", label: "Modern" }, { value: "royal", label: "Luxe" }];

function Queue({ reload }) {
  const [q, setQ] = useState(null);
  const load = useCallback(() => api.get("/bands/queue").then((r) => setQ(r.data.items)), []);
  useEffect(() => { load(); }, [load]);
  const set = async (key, level) => { try { await api.patch(`/bands/items/${encodeURIComponent(key)}`, { level, reason: "Estimator review" }); toast.success("Band set and locked"); load(); reload(); } catch (e) { toast.error(errMsg(e)); } };
  if (!q) return null;
  return <section className="space-y-2" data-testid="band-queue"><div className="eyebrow">Review queue · confidence below 0.6 · {q.length}</div>
    {q.map((x) => <div key={x.item_key} className="glass flex flex-wrap items-center gap-3 rounded-2xl p-2.5" data-testid={`queue-${x.item_key}`}><ProductImg id={x.hero_asset} variant="thumb" className="h-12 w-14 rounded-lg" />
      <div className="min-w-0 flex-1"><div className="text-sm font-semibold">{x.title}</div><div className="text-xs text-ink/55">{x.family_name} · AI: {{ minimal: "Minimal", modern: "Modern", royal: "Luxe" }[x.level] || x.level} · {x.confidence} · {x.reason}</div></div>
      <Segmented value={x.level} onChange={(lv) => set(x.item_key, lv)} testid={`queue-set-${x.item_key}`} options={LV} /></div>)}
    {!q.length && <p className="text-sm text-ink/55">Nothing to review.</p>}</section>;
}

export default function Bands() {
  const [d, setD] = useState(null);
  const [job, setJob] = useState(null);
  const [fams, setFams] = useState([]);
  const [fid, setFid] = useState("");
  const { user } = useAuth();
  const [n, setN] = useState(10);
  const load = useCallback(() => api.get("/bands").then((r) => { setD(r.data); if (r.data.job?.status === "Running") setJob(r.data.job); }).catch((e) => toast.error(errMsg(e))), []);
  useEffect(() => { load(); api.get("/bands/families").then((r) => setFams(r.data.families)).catch(() => {}); }, [load]);
  useEffect(() => {
    if (!job || job.status !== "Running") return undefined;
    const t = setInterval(() => api.get(`/bands/jobs/${job.id}`).then((r) => { setJob(r.data); if (r.data.status !== "Running") load(); }), 1500);
    return () => clearInterval(t);
  }, [job, load]);
  const start = async () => { try { const r = await api.post("/bands/classify", { limit: n }); setJob({ ...r.data, done: 0, failed: 0, status: "Running" }); } catch (e) { toast.error(errMsg(e)); } };
  if (!d) return <div className="h-96 lg-skeleton rounded-3xl" />;
  return (
    <div className="space-y-8 pb-24" data-testid="bands-page">
      <PageHead eyebrow="Estimating" title="Price bands" testid="bands-title" />
      <div className="flex flex-wrap items-center gap-3 text-sm"><StatusPill tone={d.reviewed ? "sky" : "amber"} data-testid="bands-reviewed">{d.reviewed ? "Reviewed" : "Starter bands — not reviewed"}</StatusPill>
        <span>Bands v{d.version} · rate book v{d.rate_book_version}</span><span data-testid="bands-unbanded">{d.unbanded} of {d.items_total} products unbanded</span></div>
      <section className="glass flex flex-wrap items-center gap-3 rounded-[26px] p-4" data-testid="classify-panel"><div className="eyebrow">Classify catalogue (Claude Sonnet 5.5)</div>
        <input type="number" min={1} max={200} value={n} onChange={(e) => setN(Number(e.target.value))} className="glass h-10 w-24 rounded-full px-3 text-sm" aria-label="How many" data-testid="classify-limit" />
        <PrimaryButton onClick={start} disabled={job?.status === "Running"} data-testid="classify-start-btn"><Play className="h-4 w-4" />Classify unbanded</PrimaryButton>
        {job && <div className="flex min-w-[220px] flex-1 items-center gap-3" data-testid="classify-progress"><div className="h-2 flex-1 overflow-hidden rounded-full bg-paper-2"><div className="h-full rounded-full bg-sky-400 transition-[width]" style={{ width: `${job.total ? (job.done / job.total) * 100 : 100}%` }} /></div>
          <span className="text-xs">{job.done}/{job.total} · {job.status}{job.failed ? ` · ${job.failed} failed` : ""}</span></div>}</section>
      <Queue key={`${job?.id || ""}-${job?.status || ""}`} reload={load} />
      <section className="space-y-2" data-testid="family-breakdown"><div className="eyebrow">Family breakdown (bands, confidence, source)</div>
        <select value={fid} onChange={(e) => setFid(e.target.value)} className="glass h-10 rounded-full px-3 text-sm" aria-label="Family" data-testid="breakdown-family"><option value="">Choose a family…</option>{fams.map((f) => <option key={f.id} value={f.id}>{f.name} · {f.ref}</option>)}</select>
        {fid && <PriceAnalysis key={fid} fid={fid} detail canExplain={user?.role !== "Estimator"} />}</section>
      <section className="space-y-2"><div className="eyebrow">Bands per category × level</div><div className="overflow-x-auto rounded-3xl glass"><table className="w-full min-w-[640px] text-sm" data-testid="bands-table">
        <thead className="bg-paper-2 text-left text-[11px] uppercase tracking-[0.14em] text-ink/55"><tr><th className="p-2">Category</th>{LV.map((l) => <th key={l.value} className="p-2">{l.label}</th>)}</tr></thead>
        <tbody>{Object.entries(d.bands).map(([k, v]) => <tr key={k} className="border-t border-sand"><td className="p-2 font-semibold">{d.family_names?.[k] || k}</td>{LV.map((l) => <td key={l.value} className="p-2 tabular-nums">{inr(v[l.value].low)} – {inr(v[l.value].high)}</td>)}</tr>)}</tbody></table></div></section>
      <section className="grid gap-4 md:grid-cols-2"><div data-testid="ai-log"><div className="eyebrow">AI calls</div>{d.ai_calls.map((x) => <div key={x.id} className="border-t border-sand py-1 text-xs"><span className="text-ink/45">{x.ist}</span> · {x.kind} · {x.ref} · {x.ok ? "ok" : "failed"} · {x.ms} ms · {x.actor} {x.detail && <span className="text-ink/50">· {String(x.detail).slice(0, 80)}</span>}</div>)}</div>
        <div data-testid="band-audit"><div className="eyebrow">Overrides</div>{d.audit.map((x) => <div key={x.id} className="border-t border-sand py-1 text-xs"><span className="text-ink/45">{x.ist}</span> · {x.item_key}: {x.from || "—"} → {x.to} · {x.actor}</div>)}{!d.audit.length && <p className="text-xs text-ink/55">No overrides yet.</p>}</div></section>
      <QuietButton onClick={load} data-testid="bands-refresh">Refresh</QuietButton>
    </div>
  );
}
