import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { toast } from "sonner";
import { api, errWithRef } from "../../lib/api";

// VBL1: Home Vibe + Design boards from preview (with posters and pictures, by reference). Dry run → type IMPORT → Import → Undo. Owner only; insert-only.
const btn = "min-h-[44px] rounded-full px-6 text-sm font-semibold transition-opacity disabled:opacity-40";
const LABEL = { homevibe: "Home Vibe boards", designs: "Design boards", posters: "Posters", pictures: "Pictures", source_boards: "Source boards", picture_records: "Picture records" };

function Counts({ counts }) {
  return <table className="w-full text-sm" data-testid="vibe-import-counts"><thead><tr className="text-left text-xs uppercase tracking-[0.12em] text-ink/50"><th className="py-1">Kind</th><th>To add</th><th>To skip</th></tr></thead>
    <tbody>{Object.entries(counts).map(([k, v]) => <tr key={k} className="border-t border-ink/10" data-testid={`vibe-import-count-${k}`}><td className="py-1.5">{LABEL[k] || k}</td><td className="font-semibold">{v.to_add}</td><td className="text-ink/60">{v.to_skip}</td></tr>)}</tbody></table>;
}

function GateState({ batch }) {
  const [g, setG] = useState(null);
  useEffect(() => {
    let stop = false;
    const tick = () => api.get(`/lib1/live/vibe/import/${batch}`).then((r) => { if (stop) return; if (r.data.gate) setG(r.data.gate); else setTimeout(tick, 3000); }).catch(() => {});
    tick();
    return () => { stop = true; };
  }, [batch]);
  if (!g) return <p className="text-sm text-ink/70" data-testid="vibe-import-gate-running">Quality check is looking at the new pictures…</p>;
  return <p className="text-sm text-ink/80" data-testid="vibe-import-gate-done">{g.failed ? "The quality check stopped — it re-runs on its own within a day." : `Quality check done · ${g.checked} pictures checked.`}{" "}
    <Link to="/studio/vibe-sources" className="font-semibold underline underline-offset-2" data-testid="vibe-import-sources-link">See Vibe Board sources</Link></p>;
}

export function ImportState({ prefix, busy, err, done, pct = null, stage }) {  // LIVE1 P38: Working / Done / Stopped · Ref, live
  if (busy) return <p className="w-full text-sm font-semibold text-ink/70" role="status" data-testid={`${prefix}-state`}>Working…{pct !== null && pct !== undefined ? ` ${pct}%` : ""}{stage ? ` · ${stage}` : ""}</p>;
  if (err) return <p className="w-full text-sm font-semibold text-[#A2384B]" role="alert" data-testid={`${prefix}-state`}>{String(err).startsWith("Stopped") ? err : `Stopped · ${err}`}</p>;
  if (done) return <p className="w-full text-sm font-semibold text-[#1E5B2E]" data-testid={`${prefix}-state`}>Done</p>;
  return null;
}

export function VibeBoardsPart() {
  const [dry, setDry] = useState(null);
  const [typed, setTyped] = useState("");
  const [done, setDone] = useState(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const run = async (fn) => { setBusy(true); setErr(""); try { await fn(); } catch (e) { setErr(errWithRef(e, "That didn't work")); } finally { setBusy(false); } };
  const publish = () => run(async () => { const r = await api.post("/lib1/live/vibe/publish", null, { timeout: 180000 }); toast.success(`Published · ${r.data.homevibe} Home Vibe + ${r.data.designs} Design boards`); });
  const dryRun = () => run(async () => { setDone(null); setDry((await api.post("/lib1/live/vibe/import-from-preview", { dry_run: true }, { timeout: 180000 })).data); });
  const apply = () => run(async () => { const r = await api.post("/lib1/live/vibe/import-from-preview", { dry_run: false, confirm: typed }, { timeout: 180000 }); setDone(r.data); setDry(null); setTyped(""); toast.success(`Added ${r.data.to_add} records`); });
  const undo = () => run(async () => { await api.post(`/lib1/live/vibe/undo/${done.batch}`); setDone(null); toast("Vibe boards import undone"); });
  return <section className="max-w-2xl space-y-4 rounded-[28px] bg-white/80 p-6 ring-1 ring-ink/10" data-testid="vibe-import">
    <h2 className="font-serif text-2xl text-ink">Vibe boards</h2>
    <p className="text-sm text-ink/70">Brings in the Home Vibe and Design boards from preview with their posters and pictures. It only adds — a board or picture already on this site is never changed.</p>
    <div className="flex flex-wrap gap-2">
      <button type="button" disabled={busy} onClick={dryRun} className={`${btn} bg-ink text-white`} data-testid="vibe-import-dry">{busy && !done ? "Working…" : "Dry run"}</button>
      <button type="button" disabled={busy} onClick={publish} className={`${btn} text-ink ring-1 ring-ink/20`} data-testid="vibe-import-publish">Publish vibe boards (preview)</button>
      <ImportState prefix="vibe-import" busy={busy} err={err} done={!!done} />
    </div>
    {err && <p role="alert" className="rounded-2xl bg-[#F6E1E4] p-3 text-sm font-semibold text-[#A2384B]" data-testid="vibe-import-error">{err} · nothing was changed</p>}
    {dry && <div className="space-y-3 rounded-2xl bg-paper p-4" data-testid="vibe-import-dry-result">
      <p className="text-sm font-semibold text-ink">Bundle from {String(dry.bundle?.made_at || "").slice(0, 16).replace("T", " ")} · {dry.to_add} records to add</p>
      <Counts counts={dry.counts} />
      {dry.to_add > 0 ? <>
        <label className="block text-sm text-ink/70">Type IMPORT to apply
          <input value={typed} onChange={(e) => setTyped(e.target.value)} className="mt-1 min-h-[44px] w-full rounded-xl bg-white px-3 ring-1 ring-ink/15" data-testid="vibe-import-confirm" /></label>
        <button type="button" disabled={busy || typed !== "IMPORT"} onClick={apply} className={`${btn} bg-ink text-white`} data-testid="vibe-import-apply">Import vibe boards</button></>
        : <p className="text-sm text-ink/70" data-testid="vibe-import-nothing">Everything is already here — nothing to add.</p>}
    </div>}
    {done && <div className="space-y-2 rounded-2xl bg-paper p-4" data-testid="vibe-import-done">
      <p className="text-sm font-semibold text-ink">Added {done.counts.homevibe.to_add} Home Vibe and {done.counts.designs.to_add} Design boards (batch {done.batch.slice(0, 8)}).</p>
      <GateState batch={done.batch} />
      <button type="button" disabled={busy} onClick={undo} className={`${btn} text-ink ring-1 ring-ink/20`} data-testid="vibe-import-undo">Undo this import</button>
    </div>}
  </section>;
}
