import { useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { Link } from "react-router-dom";
import { toast } from "sonner";
import { Copy, History, RotateCcw } from "lucide-react";
import { api, errMsg, media } from "../../lib/api";
import { plural } from "../../components/TrashButton";

// COPY1 — the Copy dialog (Owner / Designer): what → where → Link or Copy → conflicts → Preview → Apply with progress, Retry, Undo.
const pill = (on) => `min-h-[44px] rounded-full px-4 text-sm font-semibold transition-colors ${on ? "bg-ink text-white" : "bg-white/70 text-ink/75 hover:bg-white"}`;
const COUNTS = [["spaces", "spaces"], ["categories", "categories"], ["patterns", "patterns"], ["indesigns", "InDesigns"], ["boards", "boards"], ["products", "products"], ["replace", "replace"], ["skip", "skip"], ["links", "links"], ["plans", "plans"], ["home", "Home link"]];

export function CopyButton({ kind, id, siteId, canEdit, label = "Copy…", home }) {
  const [open, setOpen] = useState(false);
  if (!canEdit) return null;  // VVC2: the shell already shows "View only" once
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
    <div className="space-y-1.5"><p className="text-[11px] font-semibold uppercase tracking-[0.14em] text-ink/45">All flats on a model</p>
      {t.models.filter((m) => !(source?.kind === "model" && source.id === m.id)).map((m) => <Row key={m.id} k={`model:${m.id}`} title={`${m.name} · all ${plural(m.flats, "flat")}`} sub={m.tower} />)}</div>
    <div className="space-y-1.5"><p className="text-[11px] font-semibold uppercase tracking-[0.14em] text-ink/45">Shared (tower / project)</p>
      {t.towers.map((x) => <Row key={x.id} k={`tower:${x.id}`} title={`All flats in ${x.name}`} sub={`${plural(x.flats, "flat")} · shared`} />)}
      <Row k={`project:${t.project.id}`} title={`${t.project.name} (whole project)`} sub="all towers" />
      {t.homes.length > 0 && <p className="pt-2 text-[11px] font-semibold uppercase tracking-[0.14em] text-ink/45">Independent homes</p>}
      {t.homes.slice(0, 40).map((h) => <Row key={h.id} k={`home:${h.id}`} title={`Home ${h.code}`} sub={h.tower} />)}</div>
    <div className="sm:col-span-2"><FlatsPicker t={t} sel={sel} setSel={setSel} /></div>
  </div>;
}

function Tri({ ids, sel, setSel, label, count, testid, open, onOpen }) {  // tri-state: all / some / none of the items under it
  const n = ids.filter((i) => sel.has(i)).length;
  const ref = useRef(null);
  useEffect(() => { if (ref.current) ref.current.indeterminate = n > 0 && n < ids.length; }, [n, ids.length]);
  const flip = () => setSel((s) => { const x = new Set(s); ids.forEach((i) => (n === ids.length ? x.delete(i) : x.add(i))); return x; });
  return <div className="flex min-h-[44px] items-center gap-2">
    <input ref={ref} type="checkbox" checked={ids.length > 0 && n === ids.length} onChange={flip} className="h-5 w-5 accent-ink" data-testid={testid} />
    <button type="button" onClick={onOpen} className="flex-1 text-left text-sm">{label} <span className="text-xs text-ink/45" data-testid={`${testid}-count`}>{n}/{count}</span>{onOpen && <span className="ml-1 text-ink/40">{open ? "▾" : "▸"}</span>}</button></div>;
}

function ChooseTree({ tree, sel, setSel }) {  // REQ-1952: spaces → categories → individual patterns / products
  const [open, setOpen] = useState({});
  const tg = (k) => setOpen((o) => ({ ...o, [k]: !o[k] }));
  const tid = (s) => s.replace(/[^a-z0-9]+/gi, "-").toLowerCase();
  return <div className="max-h-[320px] space-y-1 overflow-y-auto rounded-2xl bg-white/60 p-3" data-testid="copy-tree">{tree.spaces.map((g) => {
    const rows = [{ key: "patterns", name: g.key === "__indesign" ? "InDesigns" : "Patterns", items: g.patterns }, { key: "boards", name: "Home ♥ boards", items: g.boards || [] }, ...g.categories.map((c) => ({ key: c.key, name: c.name, items: c.products }))].filter((r) => r.items.length);
    const all = rows.flatMap((r) => r.items.map((x) => x.id));
    return <div key={g.key}>
      <Tri ids={all} sel={sel} setSel={setSel} label={g.name} count={all.length} testid={`copy-tree-space-${tid(g.key)}`} open={open[g.key]} onOpen={() => tg(g.key)} />
      {open[g.key] && <div className="ml-6">{rows.map((r) => <div key={r.key}>
        <Tri ids={r.items.map((x) => x.id)} sel={sel} setSel={setSel} label={r.name} count={r.items.length} testid={`copy-tree-cat-${tid(g.key)}-${tid(r.key)}`} open={open[`${g.key}/${r.key}`]} onOpen={() => tg(`${g.key}/${r.key}`)} />
        {open[`${g.key}/${r.key}`] && <div className="ml-6 grid grid-cols-1 sm:grid-cols-2">{r.items.map((x) => <label key={x.id} className="flex min-h-[44px] cursor-pointer items-center gap-2 text-xs" data-testid={`copy-tree-item-${x.id}`}>
          <input type="checkbox" checked={sel.has(x.id)} onChange={() => setSel((s) => { const y = new Set(s); y.has(x.id) ? y.delete(x.id) : y.add(x.id); return y; })} className="h-5 w-5 accent-ink" />
          {x.asset_id && <img src={media(x.asset_id, "thumb")} alt="" className="h-8 w-8 rounded-md object-cover" />}<span className="truncate">{x.name}</span></label>)}</div>}
      </div>)}</div>}</div>;
  })}</div>;
}

function FlatsPicker({ t, sel, setSel }) {  // REQ-1956: individual flats get flat-level content — only these flats
  const [q, setQ] = useState("");
  const shown = t.flats.filter((f) => !q || `${f.code} ${f.tower} ${f.model}`.toLowerCase().includes(q.toLowerCase())).slice(0, 200);
  const ks = shown.map((f) => `flat:${f.id}`);
  return <div className="space-y-1.5"><p className="text-[11px] font-semibold uppercase tracking-[0.14em] text-ink/45">Individual flats (only these flats)</p>
    <div className="flex gap-2"><input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search flat, tower or model" className="min-h-[44px] flex-1 rounded-xl border border-ink/15 bg-white px-3 text-sm" data-testid="copy-flats-search" />
      <button type="button" onClick={() => setSel((s) => [...new Set([...s, ...ks])])} className={pill(false)} data-testid="copy-flats-all">Select {shown.length}</button></div>
    <div className="grid max-h-[180px] grid-cols-2 gap-1 overflow-y-auto sm:grid-cols-4">{shown.map((f) => { const k = `flat:${f.id}`; const on = sel.includes(k);
      return <button key={f.id} type="button" onClick={() => setSel((s) => (on ? s.filter((x) => x !== k) : [...s, k]))} aria-pressed={on} data-testid={`copy-flat-${f.id}`}
        className={`min-h-[44px] rounded-lg px-2 text-left text-xs ${on ? "bg-ink text-white" : "bg-white/60 text-ink"}`}>{f.code}<span className="block truncate opacity-60">{f.tower} · {f.model}</span></button>; })}</div></div>;
}

function Mapping({ p, map, setMap }) {
  const un = [...new Map(p.targets.flatMap((r) => r.unmatched).map((u) => [u.key, u])).values()];
  if (!un.length) return null;
  const opts = [...new Set(p.targets.flatMap((r) => r.spaces || []))];
  return <div className="space-y-2" data-testid="copy-mapping"><p className="text-sm font-semibold text-ink">Spaces with no match</p>
    {un.map((u) => <div key={u.key} className="flex flex-wrap items-center gap-2 text-sm"><span className="w-40 text-ink/75">{u.name}</span>
      <select value={map[u.key] || u.default || "new"} onChange={(e) => setMap({ ...map, [u.key]: e.target.value })} className="min-h-[44px] rounded-xl border border-ink/15 bg-white px-3" data-testid={`copy-map-${u.key.replace(/\s+/g, "-")}`}>
        <option value="new">Create new</option><option value="skip">Skip</option>{opts.map((o) => <option key={o} value={o}>→ {o}</option>)}</select></div>)}</div>;
}

function Preview({ p }) {
  return <div className="overflow-x-auto rounded-2xl bg-white/70 p-3" data-testid="copy-preview"><table className="w-full min-w-[520px] text-xs">
    <thead><tr className="text-left text-ink/45"><th className="py-1 pr-2">Target</th>{COUNTS.map(([k, l]) => <th key={k} className="pr-2 text-right">{l}</th>)}</tr></thead>
    <tbody>{p.targets.map((r) => <tr key={r.id} className="border-t border-ink/10" data-testid={`copy-preview-row-${r.id}`}><td className="py-1.5 pr-2 font-medium">{r.label}</td>
      {COUNTS.map(([k]) => <td key={k} className="pr-2 text-right tabular-nums">{r.counts[k] ?? 0}</td>)}</tr>)}</tbody></table>
    {p.targets.filter((r) => r.limited?.length).map((r) => <p key={r.id} className="mt-2 text-xs font-semibold text-[#7A4B0B]" data-testid={`copy-limited-${r.id}`}>
      {r.label}: over the limit (20 per space) — skipped {r.limited.join(", ")}</p>)}</div>;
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
  const [items, setItems] = useState(new Set());
  const [tree, setTree] = useState(null);
  const [o, setO] = useState({ mode: "link", conflict: "skip", links: true, plans: true, home: false });
  const [map, setMap] = useState({});
  const [p, setP] = useState(null);
  const [typed, setTyped] = useState("");
  const [b, setB] = useState(null);
  const timer = useRef(null);
  useEffect(() => { api.get(`/vv/copy/targets/${siteId}`).then((r) => setT(r.data)).catch((e) => toast.error(errMsg(e))); return () => clearInterval(timer.current); }, [siteId]);
  const spec = () => ({ source_kind: source.kind, source_id: source.id, targets: sel.map((k) => ({ kind: k.split(":")[0], id: k.split(":")[1] })), mode: o.mode, conflict: o.conflict,
    links: o.links, plans: o.plans, home: source?.kind === "model" && o.home, mapping: map, pick: what === "all" ? null : { items: [...items] }, confirm_text: typed || null });
  useEffect(() => { if (what === "choose" && source) api.get(`/vv/copy/source/${source.kind}/${source.id}`).then((r) => setTree(r.data)).catch((e) => toast.error(errMsg(e))); }, [what, source]);
  const preview = () => api.post("/vv/copy/preview", spec()).then((r) => setP(r.data)).catch((e) => toast.error(errMsg(e)));
  useEffect(() => { setP(null); }, [source, sel, what, items, o, map]);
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
          <label className="flex min-h-[44px] items-center gap-2 px-2 text-sm"><input type="checkbox" checked={o.plans} onChange={(e) => setO({ ...o, plans: e.target.checked })} data-testid="copy-plans" />Plans</label>
          {source?.kind === "model" && <label className="flex min-h-[44px] items-center gap-2 px-2 text-sm"><input type="checkbox" checked={o.home} onChange={(e) => setO({ ...o, home: e.target.checked })} data-testid="copy-home" />Home link + space matches</label>}</div>
        {what === "choose" && (tree ? <ChooseTree tree={tree} sel={items} setSel={setItems} /> : <div className="h-24 animate-pulse rounded-2xl bg-white/50" />)}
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
          <button type="button" disabled={!source || !sel.length || (what === "choose" && !items.size)} onClick={preview} className={`${pill(false)} disabled:opacity-40`} data-testid="copy-preview-btn">Preview</button>
          <button type="button" disabled={!p || (p.needs_confirm && typed !== p.needs_confirm)} onClick={apply} className={`${pill(true)} disabled:opacity-40`} data-testid="copy-apply">Apply</button></div>
      </>}
    </div></div>;
}

export function CopyHistoryLink() {
  return <Link to="/vv/copy-history" className="inline-flex min-h-[44px] items-center gap-2 rounded-full bg-white/15 px-4 text-sm font-semibold text-white transition-colors hover:bg-white/25" data-testid="copy-history-link"><History className="h-4 w-4" />Copy history</Link>;
}

export function UsedIn({ id, canEdit, onMoved }) {  // COPY1 REQ-1967 + Move to tower / project / down to one model (undo in Copy history)
  const [u, setU] = useState(null);
  const [m, setM] = useState("");
  useEffect(() => { api.get(`/vv/copy/used-in/${id}`).then((r) => setU(r.data)).catch(() => setU(null)); }, [id]);
  const move = (to, model_id) => api.post(`/vv/copy/move/${id}`, { to, model_id }).then(() => { toast.success(`Moved — Undo in Copy history`); onMoved?.(); }).catch((e) => toast.error(errMsg(e)));
  if (!u) return null;
  const btn = "min-h-[44px] rounded-full border border-ink/20 px-4 text-xs font-semibold";
  return <div className="mt-3 space-y-2"><p className="text-xs text-ink/60" data-testid="vv-used-in">{u.text}</p>
    {canEdit && u.owner_kind === "model" && <div className="flex flex-wrap gap-2"><button type="button" onClick={() => move("tower")} className={btn} data-testid="vv-move-tower">Move to tower</button>
      <button type="button" onClick={() => move("project")} className={btn} data-testid="vv-move-project">Move to project</button></div>}
    {canEdit && u.move_down?.length > 0 && <div className="flex flex-wrap items-center gap-2"><select value={m} onChange={(e) => setM(e.target.value)} className="min-h-[44px] rounded-xl border border-ink/15 bg-white px-3 text-xs" data-testid="vv-move-down-model">
      <option value="">Move down to…</option>{u.move_down.map((x) => <option key={x.id} value={x.id}>{x.name}</option>)}</select>
      <button type="button" disabled={!m} onClick={() => move("model", m)} className={`${btn} disabled:opacity-40`} data-testid="vv-move-down">Move down</button></div>}</div>;
}
