import { useCallback, useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { ArrowUpRight, Building2, Footprints } from "lucide-react";
import { toast } from "sonner";
import { api, errMsg } from "../../lib/api";
import { Changes, InlineName, Progress, VvButton, VvShell, WalkLink, cx } from "./kit";
import { SharedPatterns } from "./patternRows";
import { InDesigns } from "./indesigns";
import { SharedProducts } from "./products";
import { CopyButton, CopyHistoryLink } from "./copy1";
import { VvTabs } from "./custParts";

const PLAN = [["Aqua", 48], ["Marine", 144], ["Olive", 144], ["Pearl", 72], ["Aries", 72], ["Orion", 48]];

function Create({ isOwner, onDone }) {
  const [busy, setBusy] = useState(false);
  const go = async () => {
    setBusy(true);
    try { await api.post("/vv/projects", { name: "Veena Vatika" }); toast.success("Veena Vatika created"); onDone(); }
    catch (e) { toast.error(errMsg(e)); setBusy(false); }
  };
  return (
    <div className="glass vv-rise grid gap-8 rounded-[28px] p-8 md:grid-cols-[1fr_1.2fr] md:p-10" data-testid="vv-create">
      <div>
        <h2 className="display text-3xl">Set up the project</h2>
        <p className="mt-3 max-w-md text-sm leading-relaxed text-ink/65">Six towers with their flat targets. You type the flat codes in yourself, tower by tower.</p>
        {isOwner ? <VvButton className="mt-7" onClick={go} loading={busy} data-testid="vv-create-btn">Create Veena Vatika</VvButton>
          : <p className="mt-7 text-sm font-semibold text-ink/60" data-testid="vv-create-wait">The Owner hasn't created Veena Vatika yet.</p>}
      </div>
      <ul className="grid grid-cols-2 gap-3 sm:grid-cols-3">
        {PLAN.map(([n, t]) => <li key={n} className="rounded-2xl border border-forest/10 bg-white/60 p-4"><div className="font-semibold">{n}</div><div className="text-sm text-ink/55">{t} flats</div></li>)}
      </ul>
    </div>
  );
}

function TowerCard({ t, i, st }) {
  const w = t.walkthrough;
  return (
    <Link to={`/vv/towers/${t.id}`} className="glass vv-card vv-rise group flex flex-col gap-5 rounded-[24px] p-6" style={{ animationDelay: `${i * 60}ms` }} data-testid={`vv-tower-card-${t.code.toLowerCase()}`}>
      <div className="flex items-start justify-between gap-3">
        <div className="flex items-center gap-3"><span className="vv-tint grid h-10 w-10 place-items-center rounded-2xl border"><Building2 className="h-5 w-5" /></span>
          <span className="display text-2xl" data-testid={`vv-tower-name-${t.code.toLowerCase()}`}>{t.name}</span></div>
        <ArrowUpRight className="h-5 w-5 text-ink/40 transition-transform duration-300 group-hover:-translate-y-0.5 group-hover:translate-x-0.5" />
      </div>
      <div>
        <div className="mb-2 flex items-baseline gap-1.5" data-testid={`vv-tower-count-${t.code.toLowerCase()}`}><span className="display text-4xl">{t.count}</span><span className="text-sm text-ink/55">of {t.target}</span></div>
        <Progress count={t.count} target={t.target} />
      </div>
      <div className={cx("flex items-center gap-2 text-xs font-semibold", w ? (w.ok ? "text-ink/70" : "vv-text") : "text-ink/45")} data-testid={`vv-tower-walk-${t.code.toLowerCase()}`}>
        <Footprints className="h-3.5 w-3.5" />{w ? (w.ok ? "Walkthrough linked" : "Check the walkthrough link") : "No walkthrough yet"}
      </div>
      {st && <div className="text-xs font-semibold text-ink/65" data-testid={`vv-tower-stats-${t.code.toLowerCase()}`}>{st.customers} famil{st.customers === 1 ? "y" : "ies"} · {st.presented} presented · {st.confirmed} confirmed</div>}
    </Link>
  );
}

export default function VeenaVatika() {
  const [d, setD] = useState(null);
  const [err, setErr] = useState("");
  const [tick, setTick] = useState(0);
  const pid = useSearchParams()[0].get("project");  // a tscheck test project opens with ?project=<id>; the module normally shows the real Veena Vatika
  const load = useCallback(() => (pid ? api.get(`/vv/projects/${pid}`).then((r) => ({ data: { ...r.data, exists: true } })) : api.get("/vv"))
    .then((r) => setD(r.data)).catch((e) => setErr(errMsg(e))), [pid]);
  useEffect(() => { load(); }, [load]);
  const [stats, setStats] = useState({});
  useEffect(() => { if (d?.project?.id) api.get(`/vv/projects/${d.project.id}/tower-stats`).then((r) => setStats(r.data.towers)).catch(() => {}); }, [d?.project?.id]);
  if (err) return <p className="glass rounded-[22px] p-6 text-ink/70" data-testid="vv-no-access">{err}</p>;
  if (!d) return null;
  if (!d.exists) return <VvShell title="Veena Vatika" sub="528 flats across six towers" viewOnly={!d.can_edit} right={d.is_owner && <CoverageLink />}><Create isOwner={d.is_owner} onDone={load} /></VvShell>;
  const rename = async (name) => { try { await api.patch(`/vv/projects/${d.project.id}`, { name }); toast.success("Name saved"); load(); return true; } catch (e) { toast.error(errMsg(e)); return false; } };
  return (
    <VvShell title={<InlineName value={d.project.name} canEdit={d.can_edit} onSave={rename} testid="vv-project-name" />} sub={`${d.total} of ${d.target} flats added`} viewOnly={!d.can_edit}
      right={<div className="flex flex-wrap gap-2">{d.is_owner && <CoverageLink />}{d.can_edit && <CopyHistoryLink />}{d.can_edit && <CopyButton kind="project" id={d.project.id} siteId={d.project.id} canEdit label="Copy project…" />}</div>}>
      <VvTabs pid={pid} active="towers" />
      <section className="grid gap-5 sm:grid-cols-2 xl:grid-cols-3" data-testid="vv-towers">{d.towers.map((t, i) => <TowerCard key={t.id} t={t} i={i} st={stats[t.id] || { customers: 0, presented: 0, confirmed: 0 }} />)}</section>
      <section className="mt-10 max-w-3xl">
        <WalkLink key={d.walkthrough?.url || "none"} walk={d.walkthrough} canEdit={d.can_edit} path={`/vv/projects/${d.project.id}/walkthrough`} onSaved={load} testid="vv-project-walk" />
      </section>
      <SharedPatterns kind="project" oid={d.project.id} stamp={tick} />
      <InDesigns path={`/vv/shared/project/${d.project.id}`} owner="project" title="Shared InDesigns (whole project)" collapsible stamp={tick} />
      <SharedProducts kind="project" oid={d.project.id} stamp={tick} />
      <ProjectChanges sid={d.project.id} canEdit={d.can_edit} onUndone={() => { load(); setTick((t) => t + 1); }} stamp={d.total} />
    </VvShell>
  );
}

function CoverageLink() {  // PRE4: Owner-only "Nothing wasted" report
  return <Link to="/vv/coverage" className="flex min-h-[44px] items-center rounded-full bg-white/15 px-4 text-sm font-semibold text-white transition-colors hover:bg-white/25" data-testid="vv-coverage-link">Coverage</Link>;
}

function ProjectChanges({ sid, canEdit, onUndone, stamp }) {
  const [rows, setRows] = useState(null);
  const load = useCallback(() => api.get(`/vv/projects/${sid}/changes`).then((r) => setRows(r.data.changes)).catch(() => {}), [sid]);
  useEffect(() => { load(); }, [load, stamp]);
  return <Changes rows={rows} canEdit={canEdit} onUndone={() => { load(); onUndone(); }} />;
}
