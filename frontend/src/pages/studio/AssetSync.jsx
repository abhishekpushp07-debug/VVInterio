import { useCallback, useEffect, useState } from "react";
import { toast } from "sonner";
import { RefreshCw, Plus, Download, History } from "lucide-react";
import { api, errMsg } from "../../lib/api";
import { PageHead } from "../../components/glass";
import { StoragePanel } from "./StoragePanel";
import { Sto3Panel } from "./Sto3Panel";
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "../../components/ui/dialog";

// SYNC1 — Owner: asset sources per collection (Marine, Pearl, Olive, Neon…), Check for updates, Approve import, versions, log + Report B.
// Asset library only: it never touches assignments, Specific items, patterns / products or Present.
const pill = "glass inline-flex min-h-[40px] items-center gap-1.5 rounded-full px-4 text-xs font-semibold transition-transform hover:-translate-y-px disabled:opacity-40";
const dark = "inline-flex min-h-[40px] items-center gap-1.5 rounded-full bg-ink px-4 text-xs font-semibold text-white transition-transform hover:-translate-y-px disabled:opacity-40";
const mb = (n) => `${((n || 0) / 1e6).toFixed(1)} MB`;
const TONE = { new: "bg-emerald-100 text-emerald-900", updated: "bg-sky-100 text-sky-900", unchanged: "bg-ink/5 text-ink/55", mismatch: "bg-red-100 text-red-800", missing: "bg-amber-100 text-amber-900" };

function Versions({ col, file, onClose }) {
  const [vs, setVs] = useState(null);
  const load = useCallback(() => api.get(`/sync/files/${col}/${encodeURIComponent(file)}/versions`).then((r) => setVs(r.data.versions)), [col, file]);
  useEffect(() => { load(); }, [load]);
  const restore = async (v) => { try { await api.post(`/sync/files/${col}/${encodeURIComponent(file)}/restore`, { v }); toast.success(`Version ${v} is current`); load(); } catch (e) { toast.error(errMsg(e)); } };
  return <Dialog open onOpenChange={(o) => !o && onClose()}><DialogContent className="max-w-lg" data-testid="sync-versions">
    <DialogTitle>{file}</DialogTitle><DialogDescription>Older versions stay stored; restoring makes one current again.</DialogDescription>
    <div className="divide-y divide-ink/10 text-sm">{(vs || []).map((v) => <div key={v.v} className="flex items-center gap-3 py-2" data-testid={`sync-version-${v.v}`}>
      <span className="font-semibold">v{v.v}</span><span className="font-mono text-[11px] text-ink/50">{v.sha256.slice(0, 12)}</span><span className="text-xs text-ink/50">{mb(v.bytes)} · {v.at?.slice(0, 10)}</span>
      {v.current ? <span className="ml-auto text-xs font-semibold text-emerald-700">Current</span> : <button onClick={() => restore(v.v)} className={`${pill} ml-auto`} data-testid={`sync-restore-${v.v}`}>Restore</button>}
    </div>)}</div>
  </DialogContent></Dialog>;
}

function Diff({ src, chk, onImported }) {
  const [show, setShow] = useState("changes");
  const [imp, setImp] = useState(null);
  const [ver, setVer] = useState(null);
  const c = chk.counts;
  const todo = c.new + c.updated + c.mismatch;
  useEffect(() => {
    if (!imp || imp.status !== "running") return undefined;
    const t = setTimeout(() => api.get(`/sync/imports/${imp.id}`).then((r) => { setImp(r.data); if (r.data.status === "done") onImported(); }), 1500);
    return () => clearTimeout(t);
  }, [imp, onImported]);
  const approve = async () => { try { setImp((await api.post(`/sync/sources/${src.id}/import`, { check_id: chk.id })).data); } catch (e) { toast.error(errMsg(e)); } };
  const rows = chk.rows.filter((r) => (show === "all" ? true : show === "changes" ? r.status !== "unchanged" : r.status === show));
  return <div className="mt-4 space-y-3" data-testid={`sync-diff-${src.collection}`}>
    <div className="flex flex-wrap items-center gap-1.5">{["changes", "new", "updated", "unchanged", "mismatch", "missing", "all"].map((k) => <button key={k} onClick={() => setShow(k)}
      className={`rounded-full px-3 py-1 text-xs font-semibold ${show === k ? "bg-ink text-white" : TONE[k] || "bg-ink/5"}`} data-testid={`sync-filter-${k}`}>{k}{c[k] !== undefined ? ` ${c[k]}` : ""}</button>)}
      {c.kept_not_in_manifest > 0 && <span className="text-xs text-ink/50">{c.kept_not_in_manifest} kept (not in this manifest)</span>}</div>
    <p className="text-sm" data-testid="sync-diff-summary">Revision {chk.revision} · {todo ? `${c.new} new, ${c.updated} updated (${mb(chk.bytes_to_fetch)} to fetch)${c.mismatch ? `, ${c.mismatch} mismatch` : ""}` : "Everything is current — nothing to import"}</p>
    <div className="max-h-80 overflow-y-auto rounded-xl bg-white/50">{rows.map((r) => <div key={r.file} className="flex flex-wrap items-center gap-x-3 gap-y-1 border-b border-ink/5 px-3 py-2 text-xs" data-testid={`sync-row-${r.file}`}>
      <span className={`rounded-full px-2 py-0.5 font-semibold ${TONE[r.status]}`}>{r.status}{r.new_version ? ` → v${r.new_version}` : ""}</span>
      <span className="min-w-0 flex-1 truncate font-semibold">{r.file}</span><span className="text-ink/50">{mb(r.bytes)}</span>
      {r.reason && <span className="w-full text-red-700">{r.reason}</span>}
      <button onClick={() => setVer(r.file)} className="text-ink/50 hover:text-ink" aria-label="Versions" data-testid={`sync-versions-${r.file}`}><History className="h-3.5 w-3.5" /></button>
    </div>)}{!rows.length && <p className="p-3 text-xs text-ink/45">Nothing here.</p>}</div>
    <div className="flex flex-wrap items-center gap-2">
      <button onClick={approve} disabled={!todo || imp?.status === "running"} className={dark} data-testid={`sync-approve-${src.collection}`}>{imp?.status === "running" ? "Importing…" : `Approve import${todo ? ` (${todo})` : ""}`}</button>
      {imp && <span className="text-xs" data-testid="sync-import-state">{imp.status === "done" ? "Done" : "Running"} · {imp.counts.stored} stored · {imp.counts.linked} linked · {imp.counts.failed} failed · {mb(imp.bytes_downloaded)}</span>}
      {imp?.status === "done" && <ReportB id={imp.id} />}
    </div>
    {ver && <Versions col={src.collection} file={ver} onClose={() => setVer(null)} />}
  </div>;
}

function ReportB({ id }) {
  const get = async () => {
    try {
      const r = await api.get(`/sync/imports/${id}/report.md`, { responseType: "text" });
      const a = document.createElement("a");
      a.href = URL.createObjectURL(new Blob([r.data], { type: "text/markdown" }));
      a.download = `report_b_${id}.md`; a.click(); URL.revokeObjectURL(a.href);
    } catch (e) { toast.error(errMsg(e)); }
  };
  return <button onClick={get} className={pill} data-testid={`sync-report-${id}`}><Download className="h-3.5 w-3.5" />Report B</button>;
}

function Source({ s, reload }) {
  const [chk, setChk] = useState(null);
  const [busy, setBusy] = useState(false);
  const [log, setLog] = useState(null);
  const check = async () => { setBusy(true); try { setChk((await api.post(`/sync/sources/${s.id}/check`)).data); } catch (e) { toast.error(errMsg(e)); } finally { setBusy(false); } };
  const openLog = async () => setLog(log ? null : (await api.get(`/sync/sources/${s.id}/log`)).data);
  const current = s.files === s.manifest_files && s.bytes === s.manifest_bytes;
  const editUrl = async () => {
    const url = window.prompt("Manifest URL (https)", s.manifest_url || "");
    if (!url || url === s.manifest_url) return;
    try { await api.patch(`/sync/sources/${s.id}`, { manifest_url: url.trim() }); toast.success("Manifest URL saved"); reload(); } catch (e) { toast.error(errMsg(e)); }
  };
  return <section className="glass rounded-[24px] p-6" data-testid={`sync-source-${s.collection}`}>
    <div className="flex flex-wrap items-start gap-4">
      <div className="min-w-0 flex-1"><h2 className="font-serif text-2xl">{s.name} <span className="font-sans text-xs font-semibold text-ink/45">{s.collection}</span></h2>
        <p className="mt-1 text-sm text-ink/65" data-testid={`sync-source-meta-${s.collection}`}>Manifest revision {s.revision} · {s.manifest_files} files · {(s.manifest_bytes || 0).toLocaleString()} bytes</p>
        <p className="text-xs text-ink/50">Library {s.files} files · {(s.bytes || 0).toLocaleString()} bytes {current ? "· all current" : ""} · {s.last_import ? `last import ${s.last_import.at.slice(0, 16).replace("T", " ")} by ${s.last_import.by}` : "no imports yet"}</p>
        <p className="mt-1 truncate text-[11px] text-ink/40">{s.manifest_url || s.note} · served at {s.media_route}</p></div>
      <div className="flex gap-2"><button onClick={check} disabled={busy} className={dark} data-testid={`sync-check-${s.collection}`}><RefreshCw className={`h-3.5 w-3.5 ${busy ? "animate-spin" : ""}`} />Check for updates</button>
        <button onClick={openLog} className={pill} data-testid={`sync-log-${s.collection}`}>Import log</button>
        <button onClick={editUrl} className={pill} data-testid={`sync-edit-url-${s.collection}`}>Manifest URL</button></div>
    </div>
    {chk && <Diff src={s} chk={chk} onImported={reload} />}
    {log && <div className="mt-4 space-y-1 text-xs" data-testid={`sync-log-list-${s.collection}`}>{log.imports.map((i) => <div key={i.id} className="flex flex-wrap items-center gap-2 rounded-xl bg-white/50 px-3 py-2">
      <span className="font-semibold">{i.at.slice(0, 16).replace("T", " ")}</span><span>by {i.by}</span><span>{i.counts.stored} stored · {i.counts.linked} linked · {i.counts.failed} failed · {mb(i.bytes_downloaded)}</span><ReportB id={i.id} /></div>)}
      {log.log.slice(0, 12).map((x) => <p key={x.id} className="text-ink/55">{x.at.slice(0, 16).replace("T", " ")} · {x.by} · {x.text}</p>)}</div>}
  </section>;
}

function AddSource({ onDone }) {
  const [v, setV] = useState({ collection: "", name: "", manifest_url: "", folders: "" });
  const [open, setOpen] = useState(false);
  const set = (k) => (e) => setV({ ...v, [k]: e.target.value });
  const save = async (e) => {
    e.preventDefault();
    try { await api.post("/sync/sources", { ...v, folders: v.folders ? v.folders.split(",").map((x) => x.trim()) : [""] }); toast.success("Source added"); setOpen(false); onDone(); } catch (er) { toast.error(errMsg(er)); }
  };
  if (!open) return <button onClick={() => setOpen(true)} className={pill} data-testid="sync-add-source"><Plus className="h-3.5 w-3.5" />Add source</button>;
  const f = "glass min-h-[44px] rounded-2xl px-4 text-sm";
  return <form onSubmit={save} className="glass grid gap-3 rounded-[24px] p-6 sm:grid-cols-2" data-testid="sync-add-form">
    <input value={v.name} onChange={set("name")} placeholder="Name, e.g. Pearl" className={f} data-testid="sync-add-name" />
    <input value={v.collection} onChange={set("collection")} placeholder="Collection id, e.g. pearl" className={f} data-testid="sync-add-collection" />
    <input value={v.manifest_url} onChange={set("manifest_url")} placeholder="https://…/manifest.json" className={`${f} sm:col-span-2`} data-testid="sync-add-url" />
    <input value={v.folders} onChange={set("folders")} placeholder="Folders on the host (optional, comma-separated: views, gallery)" className={`${f} sm:col-span-2`} data-testid="sync-add-folders" />
    <div className="flex gap-2"><button type="submit" className={dark} data-testid="sync-add-save">Fetch and add</button><button type="button" onClick={() => setOpen(false)} className={pill}>Cancel</button></div>
  </form>;
}

export default function AssetSync() {
  const [d, setD] = useState(null);
  const load = useCallback(() => api.get("/sync/sources").then((r) => setD(r.data)).catch((e) => toast.error(errMsg(e))), []);
  useEffect(() => { load(); }, [load]);
  return <div className="space-y-6" data-testid="asset-sync-page">
    <PageHead eyebrow="Studio · Owner" title="Asset sync" testid="asset-sync-title"><AddSource onDone={load} /></PageHead>
    <p className="max-w-2xl text-sm text-ink/60">Point each collection at its manifest, check what's new, and approve. Files are verified by size and SHA-256, identical files are stored once, and older versions stay restorable. This only manages the asset library — assignments, products and Present are untouched.</p>
    <Sto3Panel />
    <StoragePanel />
    {d?.sources.map((s) => <Source key={s.id} s={s} reload={load} />)}
  </div>;
}
