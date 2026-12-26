import { useCallback, useEffect, useMemo, useState } from "react";
import { useParams } from "react-router-dom";
import { CheckSquare, ClipboardPaste, Search, X } from "lucide-react";
import { toast } from "sonner";
import { Switch } from "../../components/ui/switch";
import { api, errMsg } from "../../lib/api";
import { Changes, InlineName, Progress, VvButton, VvQuiet, VvShell, WalkLink } from "./kit";
import { AddFlat, EditFlat, PasteCodes } from "./flats";
import { ModelSelect, Models, liveModels } from "./models";
import { SharedPatterns } from "./patternRows";
import { InDesigns } from "./indesigns";
import { SharedProducts } from "./products";
import { CopyButton } from "./copy1";
import { plural } from "../../components/TrashButton";

function ApplyModel({ tid, ids, models, onDone }) {
  const [mid, setMid] = useState("");
  const go = async () => {
    const t0 = performance.now();
    try { const r = await api.post(`/vv/towers/${tid}/apply-model`, { ids, model_id: mid === "none" ? null : mid }); toast.success(`${plural(r.data.updated, "flat")} → ${r.data.model || "No model"}`); onDone(t0); }
    catch (er) { toast.error(errMsg(er)); }
  };
  return <span className="flex items-center gap-2">
    <select value={mid} onChange={(e) => setMid(e.target.value)} className="min-h-[40px] rounded-xl border border-forest/15 bg-white px-3 text-sm text-ink" data-testid="vv-bulk-model">
      <option value="" disabled>Model…</option><option value="none">No model</option>{liveModels(models).map((m) => <option key={m.id} value={m.id}>{m.name}</option>)}
    </select>
    <VvButton type="button" onClick={go} disabled={!ids.length || !mid} className="min-h-[40px]" data-testid="vv-bulk-model-apply">Apply model</VvButton>
  </span>;
}

function TypeBar({ tid, ids, types, models, onDone, onClear }) {
  const [ft, setFt] = useState("");
  const apply = async (e) => {
    e.preventDefault();
    try { const r = await api.post(`/vv/towers/${tid}/flat-type`, { ids, flat_type: ft }); toast.success(`${plural(r.data.updated, "flat")} → ${r.data.flat_type || "no type"}`); setFt(""); onDone(); }
    catch (er) { toast.error(errMsg(er)); }
  };
  return <form onSubmit={apply} className="vv-tint vv-rise sticky top-3 z-20 mb-6 flex flex-wrap items-center gap-3 rounded-[20px] border px-5 py-3" data-testid="vv-type-bar">
    <span className="text-sm font-semibold" data-testid="vv-selected-count">{ids.length} selected</span>
    <input list="vv-types" value={ft} onChange={(e) => setFt(e.target.value)} placeholder="Flat type, e.g. L02" maxLength={20} className="min-h-[40px] w-40 rounded-xl border border-forest/15 bg-white px-3 text-sm text-ink" data-testid="vv-type-input" />
    <datalist id="vv-types">{types.map((t) => <option key={t} value={t} />)}</datalist>
    <VvButton type="submit" disabled={!ids.length} className="min-h-[40px]" data-testid="vv-type-apply">Set flat type</VvButton>
    <ApplyModel tid={tid} ids={ids} models={models} onDone={onDone} />
    <VvQuiet type="button" onClick={onClear} className="min-h-[40px]" data-testid="vv-type-cancel"><X className="h-4 w-4" />Done</VvQuiet>
  </form>;
}

function Floor({ f, picking, sel, toggle, open, rows, models, canEdit, tid, reload }) {
  const all = f.flats.every((x) => sel.has(x.id));
  return <section className="vv-rise" data-testid={`vv-floor-${f.floor ?? "none"}`}>
    <div className="mb-2.5 flex items-center gap-3">
      <h3 className="text-sm font-semibold text-ink/70">{f.label}</h3><span className="text-xs text-ink/40">{f.flats.length}</span>
      {picking && <button onClick={() => toggle(f.flats.map((x) => x.id), !all)} className="text-xs font-semibold vv-text" data-testid={`vv-floor-select-${f.floor ?? "none"}`}>{all ? "Clear floor" : "Select floor"}</button>}
    </div>
    {rows ? <div className="grid gap-2 sm:grid-cols-2 xl:grid-cols-3">{f.flats.map((x) => <div key={x.id} className="vv-flat flex items-center justify-between gap-2 rounded-2xl px-3.5 py-2" data-testid={`vv-flat-row-${x.code}`}>
      <span className="text-sm font-semibold text-ink">{x.code}</span><ModelSelect flat={x} models={models} canEdit={canEdit} tid={tid} onDone={reload} /></div>)}</div> :
    <div className="flex flex-wrap gap-2">
      {f.flats.map((x) => <button key={x.id} onClick={() => (picking ? toggle([x.id], !sel.has(x.id)) : open(x))} data-on={sel.has(x.id)}
        className="vv-flat flex min-h-[44px] min-w-[76px] flex-col items-start justify-center rounded-2xl px-3.5 py-1.5 text-left" data-testid={`vv-flat-${x.code}`}>
        <span className="text-sm font-semibold text-ink">{x.code}</span>
        <span className="text-[11px] text-ink/50" data-testid={`vv-flat-type-${x.code}`}>{x.flat_type || "—"}{x.used ? " · in use" : ""}</span>
      </button>)}
    </div>}
  </section>;
}

export default function VvTower() {
  const { tid } = useParams();
  const [d, setD] = useState(null);
  const [err, setErr] = useState("");
  const [q, setQ] = useState("");
  const [paste, setPaste] = useState(false);
  const [edit, setEdit] = useState(null);
  const [picking, setPicking] = useState(false);
  const [sel, setSel] = useState(new Set());
  const [rows, setRows] = useState(false);
  const [tick, setTick] = useState(0);
  const load = useCallback(() => api.get(`/vv/towers/${tid}`).then((r) => setD(r.data)).catch((e) => setErr(errMsg(e))), [tid]);
  useEffect(() => { load(); }, [load]);
  const floors = useMemo(() => {
    const k = q.replace(/\s+/g, "").toUpperCase();
    return (d?.floors || []).map((f) => ({ ...f, flats: k ? f.flats.filter((x) => x.code.includes(k)) : f.flats })).filter((f) => f.flats.length);
  }, [d, q]);
  if (err) return <p className="glass rounded-[22px] p-6 text-ink/70" data-testid="vv-no-access">{err}</p>;
  if (!d) return null;
  const t = d.tower;
  const toggle = (ids, on) => setSel((s) => { const n = new Set(s); ids.forEach((i) => (on ? n.add(i) : n.delete(i))); return n; });
  const rename = async (name) => { try { await api.patch(`/vv/towers/${tid}`, { name }); toast.success("Name saved"); load(); return true; } catch (e) { toast.error(errMsg(e)); return false; } };
  return (
    <VvShell back={d.project.test ? `/vv?project=${d.project.id}` : "/vv"} title={<InlineName value={t.name} canEdit={d.can_edit} onSave={rename} testid="vv-tower-name" />} sub={d.project.name} viewOnly={!d.can_edit}
      right={<div className="flex flex-wrap items-center justify-end gap-3"><CopyButton kind="tower" id={t.id} siteId={d.project.id} canEdit={d.can_edit} />
        {d.can_edit && <CopyButton kind="home" home siteId={d.project.id} canEdit label="Copy from…" />}<div className="min-w-[160px] text-right"><div className="text-sm font-semibold" data-testid="vv-tower-counter">{t.count} of {t.target}</div><div className="mt-1.5 rounded-full bg-white/20"><Progress count={t.count} target={t.target} /></div></div></div>}>
      <div className="mb-8 flex flex-wrap items-center gap-3">
        <label className="glass flex min-h-[44px] items-center gap-2 rounded-2xl px-4"><Search className="h-4 w-4 text-ink/40" />
          <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search code" className="w-32 bg-transparent text-sm text-ink outline-none" data-testid="vv-search" /></label>
        {d.can_edit && <>
          <AddFlat tid={tid} onAdded={load} />
          <VvQuiet onClick={() => setPaste(true)} data-testid="vv-paste-btn"><ClipboardPaste className="h-4 w-4" />Paste codes</VvQuiet>
          {!picking && <VvQuiet onClick={() => setPicking(true)} disabled={!t.count} data-testid="vv-select-btn"><CheckSquare className="h-4 w-4" />Select flats</VvQuiet>}
        </>}
        {!!d.models.length && <label className="ml-auto flex items-center gap-2 text-sm font-semibold text-ink/70"><Switch checked={rows} onCheckedChange={setRows} data-testid="vv-model-view-toggle" />Models</label>}
      </div>
      <Models d={d} tid={tid} flats={d.floors.flatMap((f) => f.flats)} />
      {picking && <TypeBar tid={tid} ids={[...sel]} types={d.flat_types} models={d.models} onDone={() => { setSel(new Set()); load(); }} onClear={() => { setPicking(false); setSel(new Set()); }} />}
      <div className="grid gap-8 lg:grid-cols-[1fr_340px]">
        <div className="space-y-7" data-testid="vv-floors">
          {!t.count && <p className="glass rounded-[22px] p-8 text-sm text-ink/60" data-testid="vv-empty">No flats yet. Add a code or paste a list.</p>}
          {!!t.count && !floors.length && <p className="text-sm text-ink/55" data-testid="vv-search-empty">No flat matches “{q}”.</p>}
          {floors.map((f) => <Floor key={f.floor ?? "none"} f={f} picking={picking} sel={sel} toggle={toggle} open={(x) => setEdit(x)}
            rows={rows && !picking} models={d.models} canEdit={d.can_edit} tid={tid} reload={load} />)}
        </div>
        <aside className="lg:sticky lg:top-6 lg:self-start">
          <WalkLink key={t.walkthrough?.url || "none"} walk={t.walkthrough} canEdit={d.can_edit} path={`/vv/towers/${tid}/walkthrough`} onSaved={load} testid="vv-tower-walk" />
        </aside>
      </div>
      <SharedPatterns kind="tower" oid={tid} onChange={load} stamp={tick} />
      <InDesigns path={`/vv/shared/tower/${tid}`} owner="tower" title="Shared InDesigns" collapsible onChange={load} stamp={tick} />
      <SharedProducts kind="tower" oid={tid} onChange={load} stamp={tick} />
      <Changes rows={d.changes} canEdit={d.can_edit} onUndone={() => { load(); setTick((t) => t + 1); }} />
      {d.can_edit && <PasteCodes tid={tid} open={paste} onOpenChange={setPaste} onAdded={load} />}
      {edit && <EditFlat key={edit.id} flat={edit} readOnly={!d.can_edit} onClose={() => setEdit(null)} onSaved={load} />}
    </VvShell>
  );
}
