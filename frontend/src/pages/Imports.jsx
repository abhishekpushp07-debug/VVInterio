import { useCallback, useEffect, useRef, useState } from "react";
import { CheckCircle2, AlertTriangle } from "lucide-react";
import { api, errMsg, errRef } from "../lib/api";
import { Chip, PageHead, PrimaryButton, QuietButton, Stat } from "../components/glass";
import { Progress } from "../components/ui/progress";
import { Denied, inputCls } from "./People";

const n = (x) => (x ?? 0).toLocaleString("en-IN");

const FamilyTable = ({ rows, mode, testid }) => (
  <div className="overflow-x-auto rounded-2xl border border-sand bg-white/60" data-testid={testid}>
    <table className="w-full min-w-[620px] text-sm">
      <thead className="bg-paper-2 text-left text-[11px] uppercase tracking-[0.12em] text-forest/60">
        <tr><th className="px-4 py-3">Family</th><th className="px-4 py-3 text-right">Source items</th><th className="px-4 py-3 text-right">Source images</th>
          <th className="px-4 py-3 text-right">Imported items</th><th className="px-4 py-3 text-right">Imported images</th>{mode === "report" && <th className="px-4 py-3">Match</th>}</tr>
      </thead>
      <tbody>
        {rows.map((f) => (
          <tr key={f.key} className="border-t border-sand" data-testid={`${testid}-row-${f.key}`}>
            <td className="px-4 py-2.5 font-medium text-forest">{f.name} <span className="font-mono text-[11px] text-ink/40">{f.key}</span></td>
            <td className="px-4 py-2.5 text-right font-mono">{f.source_items}</td><td className="px-4 py-2.5 text-right font-mono">{f.source_images}</td>
            <td className="px-4 py-2.5 text-right font-mono">{f.imported_items}</td><td className="px-4 py-2.5 text-right font-mono">{f.imported_images}</td>
            {mode === "report" && <td className="px-4 py-2.5">{f.match ? <CheckCircle2 className="h-4 w-4 text-sky-deep" /> : <AlertTriangle className="h-4 w-4 text-red-700" />}</td>}
          </tr>
        ))}
      </tbody>
    </table>
  </div>
);

const IssueList = ({ title, rows, testid }) => (
  <div className="rounded-2xl border border-sand bg-white/60 p-5" data-testid={testid}>
    <div className="flex items-center justify-between"><div className="font-semibold text-forest">{title}</div><Chip tone={rows.length ? "brass" : "ok"}>{rows.length}</Chip></div>
    {rows.length === 0 ? <div className="mt-2 text-sm text-ink/60" data-testid={`${testid}-none`}>None</div> : (
      <div className="mt-3 max-h-72 space-y-1.5 overflow-y-auto pr-1">
        {rows.map((r, i) => (
          <div key={i} className="rounded-xl bg-paper-2 px-3 py-2 text-[12px] leading-relaxed text-ink/75">
            <span className="font-mono text-brass">{r.imgn || "—"}</span>{r.item_id && <span className="font-mono"> · {r.item_id}</span>} — {r.reason}
          </div>
        ))}
      </div>
    )}
  </div>
);

function useJob(kind, initial) {
  const [job, setJob] = useState(initial);
  const timer = useRef(null);
  useEffect(() => setJob(initial), [initial]);
  useEffect(() => {
    clearTimeout(timer.current);
    if (job && ["queued", "running"].includes(job.state)) {
      timer.current = setTimeout(() => api.get(`/imports/jobs/${job.id}`).then((r) => setJob(r.data)).catch(() => {}), 1500);
    }
    return () => clearTimeout(timer.current);
  }, [job]);
  return [job, setJob];
}

const JobProgress = ({ job, testid }) => {
  if (!job) return null;
  const p = job.progress || {};
  const pct = p.total ? Math.round((p.done / p.total) * 100) : job.state === "completed" ? 100 : 0;
  return (
    <div className="space-y-2" data-testid={testid}>
      <div className="flex flex-wrap items-center justify-between gap-2 text-sm">
        <span className="font-semibold text-forest" data-testid={`${testid}-stage`}>{p.stage}{p.total ? ` · ${n(p.done)} / ${n(p.total)}` : ""}</span>
        <Chip tone={job.state === "completed" ? "ok" : job.state === "running" || job.state === "queued" ? "line" : "danger"} data-testid={`${testid}-state`}>{job.state}</Chip>
      </div>
      <Progress value={pct} className="h-2 bg-forest/10" />
      <div className="text-xs text-ink/50">Started {job.started_label || "—"}{job.finished_label ? ` · finished ${job.finished_label}` : ""} · attempts {job.attempts}</div>
      {job.error && <div className="text-sm text-red-800" data-testid={`${testid}-error`}>{job.error}</div>}
    </div>
  );
};

function WholeFlat({ source, latest }) {
  const [path, setPath] = useState(source.path);
  const [dry, setDry] = useState(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState("");
  const [job, setJob] = useJob("wholeflat", latest);
  const run = async (what) => {
    setError(""); setBusy(what);
    try {
      if (what === "dry") { setDry((await api.post("/imports/wholeflat/dry-run", { source_path: path })).data); }
      else if (what === "commit") { setJob((await api.post("/imports/wholeflat/commit", { source_path: path })).data); }
      else { setJob((await api.post(`/imports/jobs/${job.id}/resume`)).data); }
    } catch (e) { setError(`${errMsg(e)}${errRef(e) ? ` · ref ${errRef(e)}` : ""}`); } finally { setBusy(""); }
  };
  const r = job?.state === "completed" ? job.result : null;
  return (
    <section className="rounded-[28px] border border-sand bg-white/45 p-6 md:p-8" data-testid="import-wholeflat">
      <div className="eyebrow">Legacy migration · PDF P03</div>
      <h2 className="display mt-2 text-3xl">Whole-flat catalogue</h2>
      <p className="mt-2 max-w-2xl text-sm leading-relaxed text-ink/65">Verifies sha256 <span className="font-mono text-[11px]">{source.manifest_sha256.slice(0, 8)}…{source.manifest_sha256.slice(-4)}</span> and {n(source.manifest_bytes)} bytes, then joins IMGn (1-based WebP occurrence) to items. Originals stay private in object storage with thumbnail, card and large derivatives.</p>
      <div className="mt-5 flex flex-col gap-3 lg:flex-row">
        <input className={`${inputCls} font-mono text-[13px]`} value={path} onChange={(e) => setPath(e.target.value)} aria-label="Source file path" data-testid="wholeflat-path-input" />
        <QuietButton onClick={() => run("dry")} disabled={!!busy} data-testid="dry-run-btn">{busy === "dry" ? "Checking…" : "Run dry run"}</QuietButton>
        <PrimaryButton onClick={() => run("commit")} loading={busy === "commit"} disabled={job && ["queued", "running"].includes(job.state)} data-testid="commit-import-btn">Commit import</PrimaryButton>
      </div>
      {error && <div role="alert" className="mt-4 rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-medium text-red-800" data-testid="wholeflat-error">{error}</div>}
      {dry && (
        <div className="mt-8 space-y-4" data-testid="dry-run-result">
          <div className="flex flex-wrap items-center gap-2"><Chip tone="ok">Digest matches manifest</Chip><Chip tone="soft">Dry run — nothing written</Chip></div>
          <div className="grid grid-cols-2 gap-3 md:grid-cols-5">
            <Stat label="Families" value={dry.totals.families} testid="dry-total-families" />
            <Stat label="Items" value={n(dry.totals.items)} testid="dry-total-items" />
            <Stat label="Images" value={n(dry.totals.images)} testid="dry-total-images" />
            <Stat label="Joined to items" value={n(dry.totals.joined_images)} testid="dry-total-joined" />
            <Stat label="Not joined" value={n(dry.totals.unjoined_images)} testid="dry-total-unjoined" />
          </div>
          <FamilyTable rows={dry.families} mode="dry" testid="dry-family-table" />
        </div>
      )}
      {job && <div className="mt-8"><JobProgress job={job} testid="wholeflat-job" /></div>}
      {job && ["interrupted", "failed"].includes(job.state) && <QuietButton className="mt-3" onClick={() => run("resume")} data-testid="resume-import-btn">Resume from last stored image</QuietButton>}
      {r && (
        <div className="mt-8 space-y-4" data-testid="reconciliation-report">
          <div className="display text-2xl">Reconciliation report</div>
          <div className="grid grid-cols-2 gap-3 md:grid-cols-4 xl:grid-cols-8">
            <Stat label="Items" value={`${n(r.totals.imported_items)}/${n(r.totals.source_items)}`} testid="report-items" />
            <Stat label="Images stored" value={`${n(r.totals.stored_images)}/${n(r.totals.source_images)}`} testid="report-images" />
            <Stat label="Linked images" value={n(r.totals.imported_images_linked)} testid="report-linked" />
            <Stat label="Derivatives" value={n(r.totals.derivatives)} testid="report-derivatives" />
            <Stat label="New items" value={n(r.totals.new_items)} testid="report-new-items" />
            <Stat label="New images" value={n(r.totals.new_images)} testid="report-new-images" />
            <Stat label="Checklist" value={`${r.structure.checklist_groups}/${r.structure.checklist_questions}`} testid="report-checklist" />
            <Stat label="Proposed" value={r.structure.proposed_families} testid="report-proposed" />
          </div>
          <FamilyTable rows={r.families} mode="report" testid="report-family-table" />
          <div className="grid gap-4 lg:grid-cols-2">
            <IssueList title="Broken image references" rows={r.broken} testid="report-broken" />
            <IssueList title="Orphaned / unresolved images" rows={r.orphaned} testid="report-orphaned" />
          </div>
        </div>
      )}
    </section>
  );
}

function SimpleImport({ kind, title, eyebrow, note, latest, totals }) {
  const [job, setJob] = useJob(kind, latest);
  const [error, setError] = useState("");
  const start = async () => {
    setError("");
    try { setJob((await api.post(`/imports/${kind}/commit`, {})).data); } catch (e) { setError(errMsg(e)); }
  };
  const r = job?.state === "completed" ? job.result : null;
  return (
    <section className="rounded-[28px] border border-sand bg-white/45 p-6 md:p-8" data-testid={`import-${kind}`}>
      <div className="eyebrow">{eyebrow}</div>
      <h2 className="display mt-2 text-3xl">{title}</h2>
      <p className="mt-2 max-w-2xl text-sm text-ink/65">{note}</p>
      <QuietButton className="mt-5" onClick={start} disabled={job && ["queued", "running"].includes(job.state)} data-testid={`${kind}-import-btn`}>Import {r ? "again" : "now"}</QuietButton>
      {error && <div className="mt-3 text-sm text-red-800">{error}</div>}
      {job && <div className="mt-6"><JobProgress job={job} testid={`${kind}-job`} /></div>}
      {job && ["interrupted", "failed"].includes(job.state) && <QuietButton className="mt-3" onClick={async () => setJob((await api.post(`/imports/jobs/${job.id}/resume`)).data)} data-testid={`${kind}-resume-btn`}>Resume</QuietButton>}
      {r && (
        <div className="mt-6 grid grid-cols-2 gap-3 md:grid-cols-4" data-testid={`${kind}-result`}>
          {totals.map(([k, l]) => <Stat key={k} label={l} value={n(r.totals[k])} testid={`${kind}-${k}`} />)}
        </div>
      )}
    </section>
  );
}

export default function Imports() {
  const [d, setD] = useState(null);
  const [denied, setDenied] = useState("");
  const load = useCallback(() => api.get("/imports").then((r) => setD(r.data)).catch((e) => setDenied(errMsg(e))), []);
  useEffect(() => { load(); }, [load]);
  if (denied) return <><PageHead eyebrow="Owner" title="Import" /><Denied message={denied} testid="import-denied" /></>;
  if (!d) return <div className="h-96 animate-pulse rounded-3xl bg-paper-2" />;
  return (
    <div className="space-y-8">
      <PageHead eyebrow="Owner · catalogue migration" title="Import" testid="import-title" />
      <WholeFlat source={d.sources.wholeflat} latest={d.latest.wholeflat} />
      <div className="grid gap-8 xl:grid-cols-2">
        <SimpleImport kind="ceiling" title="Ceiling Studio" eyebrow="False ceiling family" latest={d.latest.ceiling}
          note="Imports every ceiling design with its title, collection (Premium / Luxury / Platinum), sub-collection and images. Re-running creates no new designs."
          totals={[["source_designs", "Source designs"], ["imported_designs", "Imported designs"], ["stored_images", "Images stored"], ["new_designs", "New designs"], ["new_images", "New images"], ["collections", "Collections"], ["sub_collections", "Sub-collections"], ["source_images", "Source images"]]} />
        <SimpleImport kind="freepack" title="Free starter library" eyebrow="Master PDF pp. 251–275" latest={d.latest.freepack}
          note="Room references R001–R096 and swatches T001–T042 extracted from the PDF and mapped to their captions by position; 16 model rows. Re-running creates 0 new asset IDs."
          totals={[["room_references", "Room references"], ["swatches", "Swatches"], ["models", "3D models"], ["new_asset_ids", "New asset IDs"]]} />
      </div>
    </div>
  );
}
