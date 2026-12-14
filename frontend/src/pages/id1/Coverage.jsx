import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { toast } from "sonner";
import { Bot, CloudDownload, Play, Upload } from "lucide-react";
import { api, errMsg } from "../../lib/api";
import { useAuth } from "../../lib/auth";
import { Chip, PageHead, PrimaryButton, QuietButton, Stat } from "../../components/glass";
import { Switch } from "../../components/ui/switch";
import { SOURCE_LABEL, useTaxonomy } from "./common";

const field = "h-10 max-w-full rounded-full border border-sand bg-white/80 px-3 text-sm";

function Providers({ s }) {
  return (
    <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5" data-testid="provider-usage">
      {s.providers.map((p) => (
        <div key={p.id} className="rounded-2xl border border-sand bg-white/70 p-4 text-sm" data-testid={`provider-${p.id}`}>
          <div className="flex items-center justify-between"><b>{SOURCE_LABEL[p.id]}</b><Chip tone={p.enabled ? "ok" : "soft"}>{p.enabled ? "On" : "Dormant"}</Chip></div>
          <div className="mt-2 font-serif text-2xl text-ink" data-testid={`provider-${p.id}-window`}>{p.window_count}<span className="text-sm text-ink/50"> / {p.limit} per {p.per}</span></div>
          <div className="text-xs text-ink/60">{p.remaining != null ? `${p.remaining} left this ${p.per} · ` : ""}{p.total_calls} calls{p.pings ? ` · ${p.pings} download pings` : ""}</div>
          <div className="mt-1 text-xs text-ink/50">{p.note || (p.stored ? "Stored copy + credit" : "Hotlinked + attribution, never stored")}</div>
        </div>
      ))}
    </div>
  );
}

function Grid({ s, t }) {
  const used = t.styles.filter((st) => t.rooms.some((r) => s.cells[`${r.id}|${st.id}`]));
  return (
    <div className="max-w-full overflow-x-auto rounded-[22px] border border-sand bg-white/70" data-testid="coverage-grid">
      <table className="min-w-max border-collapse text-xs">
        <thead><tr><th className="sticky left-0 z-10 bg-white p-2 text-left font-semibold">Room class</th>{used.map((st) => <th key={st.id} className="p-2 text-left font-semibold"><div className="w-20 truncate" title={st.label}>{st.label}</div></th>)}</tr></thead>
        <tbody>{t.rooms.map((r) => (
          <tr key={r.id} className="border-t border-sand/60">
            <td className="sticky left-0 z-10 bg-white p-2 font-semibold">{r.label} <span className="font-normal text-ink/50">{s.rooms[r.id] || 0}</span></td>
            {used.map((st) => { const c = s.cells[`${r.id}|${st.id}`]; return (
              <td key={st.id} className="p-1">
                {c ? <Link to={`/studio/pictures?room=${r.id}&style=${st.id}`} data-testid={`cell-${r.id}-${st.id}`} title={`${c.approved} approved · ${c.candidates} candidates · ${c.needed} needed`}
                  className={`block rounded-lg px-2 py-1 ${c.needed === 0 ? "bg-[#E3F3FC]" : c.approved ? "bg-[#FBE6EC]" : "bg-paper-2"}`}>
                  <b>{c.approved}</b><span className="text-ink/50"> / {c.candidates}</span>{c.needed ? <span className="text-[#8A5A12]"> −{c.needed}</span> : null}</Link>
                  : <span className="block px-2 py-1 text-ink/30">·</span>}
              </td>); })}
          </tr>))}</tbody>
      </table>
    </div>
  );
}

function Batch({ t, s, reload }) {
  const [b, setB] = useState({ style: "japandi", room: "living", cap: 30 });
  const [job, setJob] = useState(null);
  useEffect(() => {
    if (!job || !["queued", "running"].includes(job.state)) return undefined;
    const i = setInterval(() => api.get(`/pictures/jobs/${job.id}`).then((r) => { setJob(r.data); if (!["queued", "running"].includes(r.data.state)) reload(); }), 2500);
    return () => clearInterval(i);
  }, [job, reload]);
  const run = async () => { try { const r = await api.post("/pictures/batch", { ...b, cap: Number(b.cap) }); setJob(r.data); toast.success("Sourcing batch started"); } catch (e) { toast.error(errMsg(e)); } };
  return (
    <section className="glass min-w-0 space-y-3 rounded-[26px] p-5" data-testid="batch-panel">
      <h2 className="font-serif text-2xl">Run a sourcing batch</h2>
      <p className="text-xs text-ink/60">Official APIs only · quality gate · local OpenCLIP classification (no paid AI) · {s.classifier ? "classifier ready on this server" : <span data-testid="coverage-models-missing">Picture models not installed on this server</span>}</p>
      <div className="flex flex-wrap items-center gap-2">
        <select className={field} value={b.style} onChange={(e) => setB({ ...b, style: e.target.value })} data-testid="batch-style">{t.styles.map((x) => <option key={x.id} value={x.id}>{x.label}</option>)}</select>
        <select className={field} value={b.room} onChange={(e) => setB({ ...b, room: e.target.value })} data-testid="batch-room">{t.rooms.map((x) => <option key={x.id} value={x.id}>{x.label}</option>)}</select>
        <input type="number" min={1} max={60} className={`${field} w-24`} value={b.cap} onChange={(e) => setB({ ...b, cap: e.target.value })} data-testid="batch-cap" aria-label="Cap" />
        <PrimaryButton onClick={run} disabled={job && ["queued", "running"].includes(job.state)} data-testid="batch-run"><Play className="h-4 w-4" />Run batch</PrimaryButton>
      </div>
      {job && <div className="text-sm" data-testid="batch-status"><b data-testid="batch-state">{job.state}</b> · {job.kept ?? job.new ?? 0} kept · {job.rejected ?? 0} rejected{job.last_query ? ` · ${job.last_query}` : ""}
        {!["queued", "running"].includes(job.state) && <Link className="ml-2 text-[#1F74B3] underline" to="/studio/pictures" data-testid="batch-open-queue">Open queue</Link>}</div>}
      <div className="space-y-1 text-xs text-ink/60" data-testid="job-list">{s.jobs.map((j) => <div key={j.id}>{j.id} · {j.state} · {j.new || 0} new{j.last_query ? ` · ${j.last_query}` : ""}</div>)}</div>
    </section>
  );
}

function Uploads({ t, reload }) {
  const [u, setU] = useState({ room_class: "living", style: "", kind: "photo", consent: "", site_id: "", flat: "" });
  const [files, setFiles] = useState([]);
  const [sites, setSites] = useState([]);
  const [busy, setBusy] = useState(false);
  useEffect(() => { api.get("/sites").then((r) => setSites(Array.isArray(r.data) ? r.data : r.data.items || [])).catch(() => {}); }, []);
  const send = async () => {
    const fd = new FormData();
    files.forEach((f) => fd.append("files", f));
    Object.entries(u).forEach(([k, v]) => v && fd.append(k, v));
    setBusy(true);
    try { const r = await api.post("/pictures/upload", fd); toast.success(`${r.data.uploaded} uploaded — ranked first`); setFiles([]); reload(); } catch (e) { toast.error(errMsg(e)); }
    setBusy(false);
  };
  const consents = u.kind === "render" ? t.consent.slice(2) : t.consent.slice(0, 2);
  return (
    <section className="glass min-w-0 space-y-3 rounded-[26px] p-5" data-testid="upload-panel">
      <h2 className="font-serif text-2xl">VV project photos & renders</h2>
      <p className="text-xs text-ink/60">Our own work ranks first everywhere. Client-home photos need the family's consent.</p>
      <div className="flex flex-wrap items-center gap-2">
        <select className={field} value={u.kind} onChange={(e) => setU({ ...u, kind: e.target.value, consent: "" })} data-testid="upload-kind"><option value="photo">Finished-project photo</option><option value="render">VV render</option></select>
        <select className={field} value={u.room_class} onChange={(e) => setU({ ...u, room_class: e.target.value })} data-testid="upload-room">{t.rooms.map((x) => <option key={x.id} value={x.id}>{x.label}</option>)}</select>
        <select className={field} value={u.style} onChange={(e) => setU({ ...u, style: e.target.value })} data-testid="upload-style"><option value="">Design (optional)</option>{t.styles.map((x) => <option key={x.id} value={x.id}>{x.label}</option>)}</select>
        <select className={field} value={u.site_id} onChange={(e) => setU({ ...u, site_id: e.target.value })} data-testid="upload-site"><option value="">Society (optional)</option>{sites.map((x) => <option key={x.id} value={x.id}>{x.name}</option>)}</select>
        <input className={`${field} w-28`} placeholder="Flat e.g. C-1102" value={u.flat} onChange={(e) => setU({ ...u, flat: e.target.value })} data-testid="upload-flat" />
        <select className={field} value={u.consent} onChange={(e) => setU({ ...u, consent: e.target.value })} data-testid="upload-consent"><option value="">Consent…</option>{consents.map((c) => <option key={c} value={c}>{c}</option>)}</select>
        <input type="file" multiple accept="image/jpeg,image/png,image/webp" onChange={(e) => setFiles([...e.target.files])} data-testid="upload-files" className="min-w-0 max-w-full text-sm" />
        <PrimaryButton onClick={send} loading={busy} disabled={!files.length || !u.consent} data-testid="upload-submit"><Upload className="h-4 w-4" />Upload {files.length || ""}</PrimaryButton>
      </div>
    </section>
  );
}

function OwnerSettings({ s, reload }) {
  const [cfg, setCfg] = useState(null);
  useEffect(() => { api.get("/pictures/settings").then((r) => setCfg(r.data)); }, [s]);
  if (!cfg) return null;
  const save = async (patch) => {
    const same = Object.entries(patch).every(([k, v]) => JSON.stringify(cfg[k]) === JSON.stringify(v));
    if (same) return;
    try { const r = await api.patch("/pictures/settings", patch); setCfg(r.data); toast.success("Saved"); reload(); } catch (e) { toast.error(errMsg(e)); } };
  const lane = cfg.ai_lane;
  return (
    <section className="grid gap-4 lg:grid-cols-2" data-testid="owner-settings">
      <div className="glass space-y-3 rounded-[26px] p-5">
        <label className="flex items-center justify-between gap-3 text-sm font-semibold"><span>Studio pre-approval<span className="block text-xs font-normal text-ink/60">Candidates above the thresholds become “Pre-approved — designer may reject”; {Math.round(cfg.sample_rate * 100)}% are sampled for review.</span></span>
          <Switch checked={!!cfg.pre_approval} onCheckedChange={(v) => save({ pre_approval: v })} data-testid="preapproval-switch" /></label>
        <div className="flex flex-wrap items-center gap-2 text-xs">Room confidence ≥ <input type="number" step="0.05" min="0.5" max="1" defaultValue={cfg.room_conf_min} onBlur={(e) => save({ room_conf_min: Number(e.target.value) })} className={`${field} w-20`} data-testid="preapproval-conf" />
          Coverage target per cell <input type="number" min="1" max="100" defaultValue={cfg.target_per_cell} onBlur={(e) => save({ target_per_cell: Number(e.target.value) })} className={`${field} w-20`} data-testid="coverage-target" /></div>
      </div>
      <div className="glass space-y-3 rounded-[26px] p-5" data-testid="ai-lane">
        <label className="flex items-center justify-between gap-3 text-sm font-semibold"><span className="flex items-center gap-2"><Bot className="h-4 w-4" />AI render lane <Chip tone={lane.enabled ? "pink" : "soft"} data-testid="ai-lane-state">{lane.enabled ? "On (stub — no calls)" : "Off"}</Chip></span>
          <Switch checked={!!lane.enabled} onCheckedChange={(v) => save({ ai_lane: { ...lane, enabled: v } })} data-testid="ai-lane-switch" /></label>
        <div className="flex flex-wrap items-center gap-2 text-xs">Budget cap ₹ <input type="number" min="0" defaultValue={lane.budget_cap_inr} onBlur={(e) => save({ ai_lane: { ...lane, budget_cap_inr: Number(e.target.value) } })} className={`${field} w-28`} data-testid="ai-lane-budget" />
          Images / month <input type="number" min="0" defaultValue={lane.monthly_image_cap} onBlur={(e) => save({ ai_lane: { ...lane, monthly_image_cap: Number(e.target.value) } })} className={`${field} w-24`} data-testid="ai-lane-cap" /></div>
        <p className="text-xs text-ink/60" data-testid="ai-lane-calls">Paid AI calls for pictures: {s.ai_calls_id1} · Owner pause is on — this lane makes zero calls in ID1.</p>
      </div>
    </section>
  );
}

export default function Coverage() {
  const { user } = useAuth();
  const t = useTaxonomy();
  const [s, setS] = useState(null);
  const can = ["Owner", "Designer"].includes(user?.role);
  const load = useCallback(() => (can ? api.get("/pictures/stats").then((r) => setS(r.data)).catch((e) => toast.error(errMsg(e))) : null), [can]);
  useEffect(() => { load(); }, [load]);
  if (t?.denied || !["Owner", "Designer"].includes(user?.role)) return <div className="glass rounded-[26px] p-8" data-testid="coverage-no-access"><h1 className="font-serif text-3xl">Picture coverage</h1><p className="mt-2 text-sm text-ink/70">Only the Owner or a Designer can see picture coverage.</p></div>;
  if (!t || !s) return <div className="h-96 animate-pulse rounded-3xl bg-paper-2" />;
  const tot = (st) => Object.values(s.by_source).reduce((a, x) => a + (x[st] || 0), 0);
  return (
    <div className="space-y-8" data-testid="coverage-page">
      <PageHead eyebrow="Design · pictures" title="Picture coverage" testid="coverage-title">
        <Link to="/studio/pictures"><QuietButton data-testid="coverage-open-queue">Open queue</QuietButton></Link>
        <QuietButton onClick={load} data-testid="coverage-reload"><CloudDownload className="h-4 w-4" />Refresh</QuietButton>
      </PageHead>
      <div className="grid grid-cols-2 gap-3 md:grid-cols-5" data-testid="coverage-stats">
        <Stat label={`Classified candidates (goal ${s.target.toLocaleString("en-IN")})`} value={s.classified.toLocaleString("en-IN")} testid="stat-classified" />
        <Stat label="Approved" value={(tot("Approved") + tot("Pre-approved")).toLocaleString("en-IN")} testid="stat-approved" />
        <Stat label="Waiting in queue" value={tot("Candidate").toLocaleString("en-IN")} testid="stat-candidates" />
        <Stat label="Rejected by the gate / designers" value={tot("Rejected").toLocaleString("en-IN")} testid="stat-rejected" />
        <Stat label="Unsplash download pings queued" value={s.pending_pings} testid="stat-pings" />
      </div>
      {s.auto && <div className="grid grid-cols-2 gap-3 md:grid-cols-4" data-testid="auto-stats">
        <Stat label={`Auto-approved · audited precision ${s.auto.precision != null ? Math.round(s.auto.precision * 100) + "%" : "—"}`} value={s.auto.approved.toLocaleString("en-IN")} testid="stat-auto" />
        <Stat label="Unsure (waiting for a person)" value={s.auto.unsure.toLocaleString("en-IN")} testid="stat-unsure" />
        <Stat label="Reported wrong by staff" value={s.auto.reported} testid="stat-reported" />
        <Stat label="Audits (contact sheet, 100 each)" value={<span className="block space-y-0.5 font-sans text-sm">{(s.auto.audits || []).map((a, i) => <span key={a.id || i} className="block">Batch {i + 1}: {a.wrong} wrong of {a.n} · {Math.round((1 - a.wrong / a.n) * 100)}%</span>)}{!(s.auto.audits || []).length && "—"}</span>} testid="stat-audits" />
      </div>}
      <Providers s={s} />
      <div className="flex flex-wrap gap-2 text-xs" data-testid="reject-reasons">{Object.entries(s.reasons).map(([r, n]) => <Link key={r} to={`/studio/pictures?status=Rejected`}><Chip tone="soft">{r}: {n}</Chip></Link>)}</div>
      <div className="space-y-2"><h2 className="font-serif text-2xl">Room class × style</h2><p className="text-xs text-ink/60">approved / candidates · −needed to reach {s.target_per_cell} per cell · tap a cell to curate it</p><Grid s={s} t={t} /></div>
      <div className="grid gap-4 lg:grid-cols-2"><Batch t={t} s={s} reload={load} /><Uploads t={t} reload={load} /></div>
      {user.role === "Owner" && <OwnerSettings s={s} reload={load} />}
    </div>
  );
}
