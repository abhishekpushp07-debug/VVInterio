import { useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { Link } from "react-router-dom";
import { toast } from "sonner";
import { Copy, History, RotateCcw } from "lucide-react";
import { api, errMsg } from "../../lib/api";

// COPY1 — the Copy dialog (Owner / Designer): what → where → Link or Copy → conflicts → Preview → Apply with progress, Retry, Undo.
const pill = (on) => `min-h-[44px] rounded-full px-4 text-sm font-semibold transition-colors ${on ? "bg-ink text-white" : "bg-white/70 text-ink/75 hover:bg-white"}`;
const COUNTS = [["spaces", "spaces"], ["categories", "categories"], ["patterns", "patterns"], ["products", "products"], ["replace", "replace"], ["skip", "skip"], ["links", "links"], ["plans", "plans"]];

export function CopyButton({ kind, id, siteId, canEdit, label = "Copy…", home }) {
  const [open, setOpen] = useState(false);
  if (!canEdit) return <span className="inline-flex min-h-[44px] items-center rounded-full bg-white/15 px-4 text-xs font-semibold text-white/80" data-testid="copy-view-only">View only</span>;
  return <>
    <button type="button" onClick={() => setOpen(true)} className="inline-flex min-h-[44px] items-center gap-2 rounded-full bg-white/15 px-4 text-sm font-semibold text-white transition-colors hover:bg-white/25" data-testid={`copy-open-${kind}`}>
      <Copy className="h-4 w-4" />{label}</button>
    {open && createPortal(<CopyDialog source={home ? null : { kind, id }} home={home} siteId={siteId} onClose={() => setOpen(false)} />, document.body)}
  </>;
}

function Targets({ t, sel, setSel, source, onlyHomes }) {
  const tog = (k) => setSel((s) => (s.includes(k) ? s.filter((x) => x !== k) : [...s, k]));
  const Row = ({ k, title, sub }) => <button type="button" onClick={() => tog(k)} aria-pressed={sel.includes(k)} data-testid={`copy-target-${k.replace(":", "-")}`}
    className={`flex min-h-[44px] w-full items-center justify-between rounded-xl px-3 text-left text-sm ${sel.includes(k) ? "bg-ink text-white" : "bg-white/60 text-ink hover:bg-white"}`}>
    <span>{title}</span><span className="text-xs opacity-70">{sub}</span></button>;
  if (onlyHomes) return <div className="space-y-1.5" data-testid="copy-homes"><p className="text-[11px] font-semibold uppercase tracking-[0.14em] text-ink/45">Independent homes (no model)</p>
    {t.homes.length ? t.homes.slice(0, 60).map((h) => <Row key={h.id} k={`home:${h.id}`} title={`Home ${h.code}`} sub={h.tower} />) : <p className="text-sm text-ink/55">Every flat has a model.</p>}</div>;
  return <div className="grid gap-4 sm:grid-cols-2">
    <div className="space-y-1.5"><p className="text-[11px] font-semibold uppercase tracking-[0.14em] text-ink/45">Models (all their flats)</p>
      {t.models.filter((m) => !(source?.kind === "model" && source.id === m.id)).map((m) => <Row key={m.id} k={`model:${m.id}`} title={m.name} sub={`${m.tower} · ${m.flats} flats`} />)}</div>
    <div className="space-y-1.5"><p className="text-[11px] font-semibold uppercase tracking-[0.14em] text-ink/45">Shared (tower / project)</p>
      {t.towers.map((x) => <Row key={x.id} k={`tower:${x.id}`} title={`${x.name} (whole tower)`} sub={`${x.flats} flats`} />)}
      <Row k={`project:${t.project.id}`} title={`${t.project.name} (whole project)`} sub="all towers" />
      {t.homes.length > 0 && <p className="pt-2 text-[11px] font-semibold uppercase tracking-[0.14em] text-ink/45">Independent homes</p>}
      {t.homes.slice(0, 40).map((h) => <Row key={h.id} k={`home:${h.id}`} title={`Home ${h.code}`} sub={h.tower} />)}</div>
  </div>;
}

function Mapping({ p, map, setMap }) {
  const un = [...new Map(p.targets.flatMap((r) => r.unmatched).map((u) => [u.key, u])).values()];
  if (!un.length) return null;
  const opts = [...new Set(p.targets.flatMap((r) => r.spaces || []))];
  return <div className="space-y-2" data-testid="copy-mapping"><p className="text-sm font-semibold text-ink">Spaces with no match</p>
    {un.map((u) => <div key={u.key} className="flex flex-wrap items-center gap-2 text-sm"><span className="w-40 text-ink/75">{u.name}</span>
      <select value={map[u.key] || "new"} onChange={(e) => setMap({ ...map, [u.key]: e.target.value })} className="min-h-[44px] rounded-xl border border-ink/15 bg-white px-3" data-testid={`copy-map-${u.key.replace(/\s+/g, "-")}`}>
        <option value="new">Create new</option><option value="skip">Skip</option>{opts.map((o) => <option key={o} value={o}>→ {o}</option>)}</select></div>)}</div>;
}

function Preview({ p }) {
  return <div className="overflow-x-auto rounded-2xl bg-white/70 p-3" data-testid="copy-preview"><table className="w-full min-w-[520px] text-xs">
    <thead><tr className="text-left text-ink/45"><th className="py-1 pr-2">Target</th>{COUNTS.map(([k, l]) => <th key={k} className="pr-2 text-right">{l}</th>)}</tr></thead>
    <tbody>{p.targets.map((r) => <tr key={r.id} className="border-t border-ink/10" data-testid={`copy-preview-row-${r.id}`}><td className="py-1.5 pr-2 font-medium">{r.label}</td>
      {COUNTS.map(([k]) => <td key={k} className="pr-2 text-right tabular-nums">{r.counts[k]}</td>)}</tr>)}</tbody></table></div>;
}

export function Progress({ b, onRetry, onUndo }) {
  const failed = b.targets.filter((t) => t.status === "failed");
  return <div className="space-y-2 rounded-2xl bg-white/70 p-4" data-testid="copy-progress">
    <p className="text-sm font-semibold text-ink" data-testid="copy-progress-text">{b.status === "running" ? `Copying… ${b.progress}` : b.status === "done" ? `Done · ${b.progress}` : `Finished with ${failed.length} failed · ${b.progress}`}</p>
    {failed.map((t) => <p key={t.key} className="text-xs text-[#A2384B]" data-testid={`copy-failed-${t.id}`}>{t.label}: {t.error}</p>)}
    <div className="flex flex-wrap gap-2">{failed.length > 0 && <button type="button" onClick={onRetry} className={pill(false)} data-testid="copy-retry">Retry failed</button>}
      {b.status !== "running" && (b.undo === "available" ? <button type="button" onClick={onUndo} className={pill(false)} data-testid="copy-undo"><RotateCcw className="mr-1 inline h-4 w-4" />Undo</button>
        : <span className="text-xs text-ink/50" data-testid="copy-undo-state">{b.undo === "expired" ? "Undo expired" : "Undone"}</span>)}</div></div>;
}

export function CopyDialog({ source: src0, home, siteId, onClose }) {
  const [t, setT] = useState(null);
  const [source, setSource] = useState(src0);
  const [sel, setSel] = useState(typeof home === "string" ? [`home:${home}`] : []);
  const [what, setWhat] = useState("all");
  const [spaces, setSpaces] = useState([]);
  const [o, setO] = useState({ mode: "link", conflict: "skip", links: true, plans: true });
  const [map, setMap] = useState({});
  const [p, setP] = useState(null);
  const [typed, setTyped] = useState("");
  const [b, setB] = useState(null);
  const timer = useRef(null);
  useEffect(() => { api.get(`/vv/copy/targets/${siteId}`).then((r) => setT(r.data)).catch((e) => toast.error(errMsg(e))); return () => clearInterval(timer.current); }, [siteId]);
  const spec = () => ({ source_kind: source.kind, source_id: source.id, targets: sel.map((k) => ({ kind: k.split(":")[0], id: k.split(":")[1] })), mode: o.mode, conflict: o.conflict,
    links: o.links, plans: o.plans, mapping: map, pick: what === "all" ? null : { spaces }, confirm_text: typed || null });
  const preview = () => api.post("/vv/copy/preview", spec()).then((r) => setP(r.data)).catch((e) => toast.error(errMsg(e)));
  useEffect(() => { setP(null); }, [source, sel, what, spaces, o, map]);
  const poll = (id) => { clearInterval(timer.current); timer.current = setInterval(() => api.get(`/vv/copy/batches/${id}`).then((r) => { setB(r.data); if (r.data.status !== "running") clearInterval(timer.current); }), 600); };
  const apply = () => api.post("/vv/copy/apply", spec()).then((r) => { setB(r.data); poll(r.data.id); }).catch((e) => toast.error(errMsg(e)));
  const retry = () => api.post(`/vv/copy/batches/${b.id}/retry`).then((r) => setB(r.data)).catch((e) => toast.error(errMsg(e)));
  const undo = () => api.post(`/vv/copy/batches/${b.id}/undo`).then((r) => { setB(r.data); toast.success("Undone"); }).catch((e) => toast.error(errMsg(e)));
  return <div className="fixed inset-0 z-[60] flex items-end justify-center bg-ink/40 backdrop-blur-sm sm:items-center sm:p-6" onClick={onClose} data-testid="copy-dialog">
    <div className="max-h-[92vh] w-full max-w-3xl space-y-5 overflow-y-auto rounded-t-3xl bg-[#F7F3EC] p-6 text-ink sm:rounded-3xl" onClick={(e) => e.stopPropagation()}>
      <div className="flex items-center justify-between"><h2 className="font-serif text-3xl">{home ? "Copy from…" : "Copy"}</h2>
        <button type="button" onClick={onClose} className="min-h-[44px] px-3 text-sm text-ink/60" data-testid="copy-close">Close</button></div>
      {!t ? <div className="h-40 animate-pulse rounded-2xl bg-white/50" /> : b ? <Progress b={b} onRetry={retry} onUndo={undo} /> : <>
        {home && <div className="space-y-1.5"><p className="text-sm font-semibold">From which model?</p><div className="flex flex-wrap gap-2">{t.models.map((m) =>
          <button key={m.id} type="button" onClick={() => setSource({ kind: "model", id: m.id })} className={pill(source?.id === m.id)} data-testid={`copy-source-${m.id}`}>{m.name}</button>)}</div></div>}
        <div className="flex flex-wrap gap-2">{[["all", "Everything"], ["choose", "Choose"]].map(([k, l]) => <button key={k} type="button" onClick={() => setWhat(k)} className={pill(what === k)} data-testid={`copy-what-${k}`}>{l}</button>)}
          <label className="flex min-h-[44px] items-center gap-2 px-2 text-sm"><input type="checkbox" checked={o.links} onChange={(e) => setO({ ...o, links: e.target.checked })} data-testid="copy-links" />Walkthrough + gallery links</label>
          <label className="flex min-h-[44px] items-center gap-2 px-2 text-sm"><input type="checkbox" checked={o.plans} onChange={(e) => setO({ ...o, plans: e.target.checked })} data-testid="copy-plans" />Plans</label></div>
        {what === "choose" && p === null && <p className="text-xs text-ink/50">Tap Preview once to list the spaces, then pick.</p>}
        {what === "choose" && (p?.source_spaces || []).length > 0 && <div className="flex flex-wrap gap-2" data-testid="copy-spaces">{p.source_spaces.map((s) =>
          <button key={s.key} type="button" onClick={() => setSpaces((x) => (x.includes(s.key) ? x.filter((y) => y !== s.key) : [...x, s.key]))} className={pill(spaces.includes(s.key))} data-testid={`copy-space-${s.key.replace(/\s+/g, "-")}`}>{s.name}</button>)}</div>}
        {typeof home !== "string" && <Targets t={t} sel={sel} setSel={setSel} source={source} onlyHomes={!!home} />}
        <div className="grid gap-3 sm:grid-cols-2">
          <div className="space-y-1.5"><div className="flex gap-2">{[["link", "Link"], ["copy", "Copy"]].map(([k, l]) => <button key={k} type="button" onClick={() => setO({ ...o, mode: k })} className={pill(o.mode === k)} data-testid={`copy-mode-${k}`}>{l}</button>)}</div>
            <p className="text-xs text-ink/55">{o.mode === "link" ? "Later edits to the source show everywhere it's linked." : "Its own record — edits stay separate. Same stored file, no new space used."}</p></div>
          <div className="space-y-1.5"><p className="text-xs font-semibold text-ink/55">If it's already there</p><div className="flex flex-wrap gap-2">{[["skip", "Skip"], ["replace", "Replace"], ["alongside", "Add alongside"]].map(([k, l]) =>
            <button key={k} type="button" onClick={() => setO({ ...o, conflict: k })} className={pill(o.conflict === k)} data-testid={`copy-conflict-${k}`}>{l}</button>)}</div></div></div>
        {p && <Mapping p={p} map={map} setMap={setMap} />}
        {p && <Preview p={p} />}
        {p?.needs_confirm && <input value={typed} onChange={(e) => setTyped(e.target.value)} placeholder={`Type "${p.needs_confirm}" to confirm`} className="min-h-[44px] w-full rounded-xl border border-ink/20 bg-white px-3 text-sm" data-testid="copy-typed" />}
        <div className="flex flex-wrap gap-2">
          <button type="button" disabled={!source || !sel.length} onClick={preview} className={`${pill(false)} disabled:opacity-40`} data-testid="copy-preview-btn">Preview</button>
          <button type="button" disabled={!p || (p.needs_confirm && typed !== p.needs_confirm)} onClick={apply} className={`${pill(true)} disabled:opacity-40`} data-testid="copy-apply">Apply</button></div>
      </>}
    </div></div>;
}

export function CopyHistoryLink() {
  return <Link to="/vv/copy-history" className="inline-flex min-h-[44px] items-center gap-2 rounded-full bg-white/15 px-4 text-sm font-semibold text-white transition-colors hover:bg-white/25" data-testid="copy-history-link"><History className="h-4 w-4" />Copy history</Link>;
}
