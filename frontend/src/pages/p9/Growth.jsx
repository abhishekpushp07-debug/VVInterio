import { useCallback, useEffect, useState } from "react";
import { toast } from "sonner";
import { Check, X } from "lucide-react";
import { api, errMsg, media } from "../../lib/api";
import { PageHead, Segmented } from "../../components/glass";
import { StatusPill } from "../../components/kit";
import { ViewTrigger } from "../../components/viewer/Viewer";
import { useAuth } from "../../lib/auth";

const LV = { minimal: "Minimal", modern: "Modern", royal: "Luxe" };

const Stat = ({ label, value, testid }) => <div className="glass rounded-2xl p-4" data-testid={testid}><div className="text-[10px] font-semibold uppercase tracking-[0.16em] text-ink/50">{label}</div><div className="mt-1 font-serif text-3xl text-ink">{value}</div></div>;

function Concept({ c, onReview }) {
  return <div className="glass overflow-hidden rounded-2xl" data-testid={`concept-${c.id}`}>
    <div className="grid grid-cols-2 gap-0.5">{(c.images || []).map((i, n) => <ViewTrigger key={i.kind} index={n} items={(c.images || []).map((x) => ({ asset_id: x.asset_id, src: media(x.asset_id, "large"), thumb: media(x.asset_id, "thumb"), caption: `${c.name} · ${x.kind}`, label: "AI concept — VV Interio" }))} testid={`concept-open-${c.id}-${i.kind}`}><img src={media(i.asset_id, "card")} alt={`${c.name} ${i.kind} — ${i.label}`} className="aspect-square w-full object-cover" /></ViewTrigger>)}</div>
    <div className="space-y-1 p-3"><div className="font-serif text-lg leading-tight">{c.name}</div><div className="line-clamp-3 text-xs text-ink/60" title={`${c.form} · ${c.mechanism}`}>{c.family} · {LV[c.level]} · {c.form} · {c.mechanism}</div>
      <div className="flex flex-wrap items-center gap-1.5"><StatusPill tone={c.status === "approved" ? "sky" : "pink"} data-testid={`concept-status-${c.id}`}>{c.status}</StatusPill>{c.approval_label && <span className="text-[11px] text-ink/60">{c.approval_label}</span>}</div>
      <div className="text-[11px] text-ink/50">{c.label}</div>
      {onReview && c.status !== "generating" && <div className="flex gap-2 pt-1"><button type="button" onClick={() => onReview(c, true)} className="droplet-pill inline-flex items-center gap-1 rounded-full px-3 py-1 text-xs font-semibold" data-testid={`concept-approve-${c.id}`}><Check className="h-3 w-3" />Approve {LV[c.level]}</button>
        <button type="button" onClick={() => onReview(c, false)} className="glass inline-flex items-center gap-1 rounded-full px-3 py-1 text-xs font-semibold" data-testid={`concept-reject-${c.id}`}><X className="h-3 w-3" />Reject</button></div>}</div></div>;
}

export default function Growth() {
  const { user } = useAuth();
  const [d, setD] = useState(null);
  const [q, setQ] = useState([]);
  const [st, setSt] = useState("");
  const canReview = ["Owner", "Designer"].includes(user?.role);
  const load = useCallback(() => {
    api.get("/growth/dashboard").then((r) => setD(r.data)).catch((e) => toast.error(errMsg(e)));
    if (canReview) api.get("/growth/queue", { params: { status: st || undefined } }).then((r) => setQ(r.data.concepts)).catch((e) => toast.error(errMsg(e)));
  }, [st, canReview]);
  useEffect(() => { load(); }, [load]);
  const review = async (c, approved) => { try { await api.patch(`/growth/concepts/${c.id}`, { level: c.level, approved }); toast.success(approved ? "Approved for this level" : "Rejected"); load(); } catch (e) { toast.error(errMsg(e)); } };
  const waveAct = async (w, act) => { try { await api.post(`/growth/waves/${w.id}/${act}`); toast.success(act === "resume" ? "Wave resumed" : "Paused by Owner — resume anytime"); load(); } catch (e) { toast.error(errMsg(e)); } };
  const toggle = async () => { try { await api.patch("/growth/settings", { preapproval: !d.settings.preapproval }); load(); } catch (e) { toast.error(errMsg(e)); } };
  if (!d) return <div className="h-96 animate-pulse rounded-[30px] bg-paper-2" data-testid="growth-loading" />;
  const pct = (100 * d.total_unique) / d.goal10x;
  return <div className="space-y-6" data-testid="growth-page">
    <PageHead eyebrow="Design growth engine" title="Growth dashboard" testid="growth-head">Unique approved designs, counted once per form or mechanism within a family.</PageHead>
    <div className="grid grid-cols-2 gap-3 md:grid-cols-4"><Stat label="Unique approved" value={d.total_unique.toLocaleString("en-IN")} testid="growth-total" /><Stat label="10X goal" value={d.goal10x.toLocaleString("en-IN")} testid="growth-goal" />
      <Stat label="Images generated" value={d.images_generated} testid="growth-images" /><Stat label="Duplicates caught" value={d.duplicates_caught} testid="growth-duplicates" /></div>
    <div className="glass rounded-2xl p-4" data-testid="growth-progress"><div className="flex justify-between text-xs text-ink/60"><span>{d.total_unique} of {d.goal10x} (stretch {d.stretch20x})</span><span>{pct.toFixed(1)}%</span></div>
      <div className="mt-2 h-2 overflow-hidden rounded-full bg-white/70"><div className="h-full bg-sky" style={{ width: `${Math.min(100, pct)}%` }} /></div>
      <div className="mt-3 flex flex-wrap items-center gap-3 text-xs text-ink/70"><span data-testid="growth-in-review">{d.in_review} in review</span><span>{d.rejects} rejected</span><span>{d.settings.images_today} / {d.settings.daily_image_cap} images today</span><span>Wave cap {d.settings.wave_cap}</span>
        {user?.role === "Owner" ? <button type="button" onClick={toggle} aria-pressed={d.settings.preapproval} className={`rounded-full px-3 py-1 font-semibold ${d.settings.preapproval ? "droplet-pill" : "glass"}`} data-testid="growth-preapproval-toggle">Studio pre-approval {d.settings.preapproval ? "on" : "off"}</button>
          : <span data-testid="growth-preapproval-state">Studio pre-approval {d.settings.preapproval ? "on" : "off"}</span>}</div></div>
    <div className="space-y-2" data-testid="growth-waves">{d.waves.map((w) => <div key={w.id} className="glass flex flex-wrap items-center gap-3 rounded-2xl px-4 py-2 text-sm" data-testid={`wave-${w.id}`}>
      <StatusPill tone={w.status === "done" ? "sky" : "pink"}>{w.status}</StatusPill><span className="font-semibold">{w.name || "Wave"}</span><span data-testid={`wave-report-${w.id}`}>{w.plan_summary || `${LV[w.level]} · ${w.families.length} families`} · {w.designs}/{w.cap} generated · {w.report?.approved ?? 0} approved · {w.report?.review ?? 0} in review · {w.report?.rejected ?? 0} rejected · {w.duplicates} duplicates · {w.images} images</span>{w.message && <span className="text-ink/70" data-testid={`wave-message-${w.id}`}>{w.message}{w.status === "paused" && w.auto_resume_at && ` · next retry ${new Date(w.auto_resume_at).toLocaleString("en-IN", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" })}`}</span>}
      {user?.role === "Owner" && w.status !== "done" && w.pause_kind !== "owner" && <button type="button" onClick={() => waveAct(w, "owner-pause")} className="glass rounded-full px-3 py-1 text-xs font-semibold" data-testid={`wave-owner-pause-${w.id}`}>Pause (Owner)</button>}
      {user?.role === "Owner" && w.status === "paused" && <button type="button" onClick={() => waveAct(w, "resume")} className="droplet-pill rounded-full px-3 py-1 text-xs font-semibold" data-testid={`wave-resume-${w.id}`}>Resume</button>}</div>)}</div>
    {canReview && <div className="space-y-3"><Segmented value={st} onChange={setSt} testid="growth-queue-filter" options={[{ value: "", label: "All" }, { value: "review", label: "In review" }, { value: "approved", label: "Approved" }, { value: "rejected", label: "Rejected" }]} />
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3" data-testid="growth-queue">{q.map((c) => <Concept key={c.id} c={c} onReview={review} />)}</div></div>}
    <div className="glass overflow-x-auto rounded-[22px] p-2" data-testid="growth-families"><table className="w-full min-w-[560px] text-left text-sm"><thead><tr className="text-[10px] uppercase tracking-[0.16em] text-ink/50"><th className="p-2">Family</th><th className="p-2">Baseline</th><th className="p-2">Approved</th><th className="p-2">10X</th><th className="p-2">20X</th><th className="p-2">Gap</th></tr></thead>
      <tbody>{d.families.map((f) => <tr key={f.family} className="border-t border-ink/5" data-testid={`growth-family-${f.family}`}><td className="p-2 font-semibold">{f.name}</td><td className="p-2">{f.baseline}</td><td className="p-2">{f.approved}</td><td className="p-2">{f.target10x}</td><td className="p-2">{f.target20x}</td><td className="p-2">{f.gap}</td></tr>)}</tbody></table></div>
  </div>;
}
