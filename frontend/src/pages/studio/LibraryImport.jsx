import { useEffect, useState } from "react";
import { toast } from "sonner";
import { api, errWithRef } from "../../lib/api";
import { PageHead } from "../../components/glass";
import { ImportState, VibeBoardsPart } from "./VibeImport";

// Deploy: preview publishes its LIB1 reads (tags, decisions, crops by sb:// reference, seen products, flags, VB1 look-alikes); live imports them —
// dry run with counts → type IMPORT → apply → Undo. Owner only.
const btn = "min-h-[44px] rounded-full px-6 text-sm font-semibold transition-opacity disabled:opacity-40";

export default function LibraryImport() {
  return <div className="space-y-8" data-testid="library-import-page">
    <LibraryPart />
    <HomeJewelsPart />
    <VibeBoardsPart />
  </div>;
}

function HomeJewelsPart() {
  const [dry, setDry] = useState(null);
  const [typed, setTyped] = useState("");
  const [done, setDone] = useState(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const run = async (fn) => { setBusy(true); setErr(""); try { await fn(); } catch (e) { setErr(errWithRef(e, "That didn't work")); } finally { setBusy(false); } };
  const publish = () => run(async () => { const r = await api.post("/lib1/live/hj/publish"); toast.success(`Published · ${r.data.jewels} approved jewels`); });
  const dryRun = () => run(async () => { setDone(null); setDry((await api.post("/lib1/live/hj/import-from-preview", { dry_run: true })).data); });
  const apply = () => run(async () => { const r = await api.post("/lib1/live/hj/import-from-preview", { dry_run: false, confirm: typed }); setDone(r.data); setDry(null); setTyped(""); toast.success(`${r.data.jewels_to_add} Home Jewels added`); });
  const undo = () => run(async () => { await api.post(`/lib1/live/hj/undo/${done.batch}`); setDone(null); toast("Home Jewels import undone"); });
  const rows = (r) => [["Jewels in the bundle", r.jewels_in_bundle], ["Already here (kept as they are)", r.jewels_already_here], ["Jewels to add", r.jewels_to_add], ["Pictures to add", r.assets_to_add], ["Colour palettes", r.palettes_to_add], ["Categories", r.categories_to_add]];
  return <section className="max-w-2xl space-y-4 rounded-[28px] bg-white/80 p-6 ring-1 ring-ink/10" data-testid="hj-import">
    <h2 className="font-serif text-2xl text-ink">Home Jewels</h2>
    <p className="text-sm text-ink/70">Brings in the approved Home Jewels from preview with their pictures, credits and colours. It only adds — a jewel already on this site is never changed.</p>
    <div className="flex flex-wrap gap-2">
      <button type="button" disabled={busy} onClick={dryRun} className={`${btn} bg-ink text-white`} data-testid="hj-import-dry">Dry run</button>
      <button type="button" disabled={busy} onClick={publish} className={`${btn} text-ink ring-1 ring-ink/20`} data-testid="hj-import-publish">Publish Home Jewels (preview)</button>
      <ImportState prefix="hj-import" busy={busy} err={err} done={!!done} />
    </div>
    {dry && <div className="space-y-3 rounded-2xl bg-paper p-4" data-testid="hj-import-dry-result">
      <p className="text-sm font-semibold text-ink">Bundle from {String(dry.bundle?.made_at || "").slice(0, 16).replace("T", " ")}</p>
      <ul className="grid grid-cols-2 gap-1 text-sm text-ink/80">{rows(dry).map(([k, v]) => <li key={k}>{k}: <b>{v}</b></li>)}</ul>
      <label className="block text-sm text-ink/70">Type IMPORT to apply
        <input value={typed} onChange={(e) => setTyped(e.target.value)} className="mt-1 min-h-[44px] w-full rounded-xl bg-white px-3 ring-1 ring-ink/15" data-testid="hj-import-confirm" /></label>
      <button type="button" disabled={busy || typed !== "IMPORT"} onClick={apply} className={`${btn} bg-ink text-white`} data-testid="hj-import-apply">Import Home Jewels</button>
    </div>}
    {done && <div className="space-y-2 rounded-2xl bg-paper p-4" data-testid="hj-import-done">
      <p className="text-sm font-semibold text-ink">Added {done.jewels_to_add} Home Jewels (batch {done.batch.slice(0, 8)}).</p>
      <button type="button" disabled={busy} onClick={undo} className={`${btn} text-ink ring-1 ring-ink/20`} data-testid="hj-import-undo">Undo this import</button>
    </div>}
  </section>;
}

function LibraryPart() {
  const [dry, setDry] = useState(null);
  const [typed, setTyped] = useState("");
  const [done, setDone] = useState(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const run = async (fn) => { setBusy(true); setErr(""); try { await fn(); } catch (e) { setErr(errWithRef(e, "That didn't work")); } finally { setBusy(false); } };
  const publish = () => run(async () => { const r = await api.post("/lib1/live/bundle/publish"); toast.success(`Published · ${r.data.counts.inventory} pictures`, { description: r.data.path }); });
  const dryRun = () => run(async () => { setDone(null); setDry((await api.post("/lib1/live/bundle/import-from-preview", { dry_run: true })).data); });
  const [job, setJob] = useState(null);  // LIVE1 P8: the import runs as a background job — % and stage without a reload
  useEffect(() => {
    if (!job || !["running", "queued"].includes(job.state)) return undefined;
    const t = setInterval(() => api.get("/lib1/live/bundle/import-job").then((r) => { const j = r.data.job; setJob(j); if (j?.state === "done") { setDone({ batch: j.batch || r.data.undo_batch, ...j }); toast.success("Library imported"); } if (j?.state === "failed" || j?.state === "stopped") setErr(`Stopped at ${j.stage_label} · Ref ${j.ref || j.id?.slice(0, 8)}`); }).catch(() => {}), 1500);
    return () => clearInterval(t);
  }, [job]);
  const apply = () => run(async () => { const r = await api.post("/lib1/live/bundle/import-job", { confirm: typed }); setJob(r.data); setDry(null); setTyped(""); });
  const undo = () => run(async () => { await api.post(`/lib1/live/bundle/undo/${done.batch}`); setDone(null); toast("Import undone"); });
  const stopped = ["failed", "stopped"].includes(job?.state);
  const retry = () => run(async () => { await api.post(`/lib1/live/bundle/import-job/${job.id}/resume`); setErr(null); setJob({ ...job, state: "running" }); });
  const counts = (r) => Object.entries(r).filter(([, v]) => typeof v === "number");
  return <div className="space-y-8" data-testid="library-import">
    <PageHead eyebrow="Studio setup · Owner" title="Import library from preview" testid="library-import-title" />
    <section className="max-w-2xl space-y-4 rounded-[28px] bg-white/80 p-6 ring-1 ring-ink/10">
      <p className="text-sm text-ink/70">On the live site: bring in the picture tags, decisions, crops and look-alikes preview has already read, so nothing is paid for twice. First a dry run shows what would change; nothing is written until you type IMPORT.</p>
      <div className="flex flex-wrap gap-2">
        <button type="button" disabled={busy} onClick={dryRun} className={`${btn} bg-ink text-white`} data-testid="library-import-dry">Dry run</button>
        <button type="button" disabled={busy} onClick={publish} className={`${btn} text-ink ring-1 ring-ink/20`} data-testid="library-import-publish">Publish this library (preview)</button>
        <ImportState prefix="library-import" busy={busy || ["running", "queued"].includes(job?.state)} err={err} done={!!done} pct={job?.state === "running" ? job.pct : null} stage={job?.stage_label} />
        {stopped && <button type="button" disabled={busy} onClick={retry} className={`${btn} bg-ink text-white`} data-testid="library-import-retry">Retry from {job.stage_label}</button>}
      </div>
      {dry && <div className="space-y-3 rounded-2xl bg-paper p-4" data-testid="library-import-dry-result">
        <p className="text-sm font-semibold text-ink">Bundle from {String(dry.bundle?.made_at || "").slice(0, 16).replace("T", " ")} · would change:</p>
        <ul className="grid grid-cols-2 gap-1 text-sm text-ink/80">{counts(dry).map(([k, v]) => <li key={k}>{k.replace(/_/g, " ")}: <b>{v}</b></li>)}</ul>
        <label className="block text-sm text-ink/70">Type IMPORT to apply
          <input value={typed} onChange={(e) => setTyped(e.target.value)} className="mt-1 min-h-[44px] w-full rounded-xl bg-white px-3 ring-1 ring-ink/15" data-testid="library-import-confirm" /></label>
        <button type="button" disabled={busy || typed !== "IMPORT"} onClick={apply} className={`${btn} bg-ink text-white`} data-testid="library-import-apply">Import</button>
      </div>}
      {done && <div className="space-y-2 rounded-2xl bg-paper p-4" data-testid="library-import-done">
        <p className="text-sm font-semibold text-ink">Imported (batch {done.batch}).</p>
        <ul className="grid grid-cols-2 gap-1 text-sm text-ink/80">{counts(done).map(([k, v]) => <li key={k}>{k.replace(/_/g, " ")}: <b>{v}</b></li>)}</ul>
        <button type="button" disabled={busy} onClick={undo} className={`${btn} text-ink ring-1 ring-ink/20`} data-testid="library-import-undo">Undo this import</button>
      </div>}
    </section>
  </div>;
}
