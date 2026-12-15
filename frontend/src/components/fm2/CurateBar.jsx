import { useEffect, useState } from "react";
import { toast } from "sonner";
import { Download, ListOrdered, Upload } from "lucide-react";
import { api, errMsg } from "../../lib/api";
import { Dialog, DialogContent, DialogHeader, DialogTitle } from "../ui/dialog";
import { QuietButton } from "../glass";
import { ChooseDialog } from "./Curate";

const LV = { minimal: "Minimal", modern: "Modern", royal: "Luxe" };

function Needed({ open, onClose }) {
  const [d, setD] = useState(null);
  useEffect(() => { if (open) api.get("/fm2/needed").then((r) => setD(r.data)); }, [open]);
  return <Dialog open={open} onOpenChange={(v) => !v && onClose()}><DialogContent className="max-h-[85vh] max-w-3xl overflow-y-auto" data-testid="fm2-needed-dialog">
    <DialogHeader><DialogTitle>Most needed pictures · {d?.total ?? "…"} empty options</DialogTitle></DialogHeader>
    {!d ? <div className="h-40 lg-skeleton rounded-2xl" /> : <ol className="space-y-1.5 text-sm" data-testid="fm2-needed-list">{d.needed.map((x, i) => <li key={x.oid} className="flex flex-wrap items-center gap-2 rounded-2xl bg-white/60 px-3 py-2" data-testid={`fm2-needed-${i}`}>
      <b className="w-6 text-ink/50">{i + 1}</b><span className="flex-1">{x.room} · {x.category} · {x.type} · {x.level}</span>
      <span className="text-xs text-ink/60">{x.flats} {x.flats === 1 ? "flat" : "flats"} · {x.meetings} {x.meetings === 1 ? "meeting" : "meetings"} · {x.flat_types.join(", ")}</span><code className="text-xs">{x.kit}</code></li>)}</ol>}
  </DialogContent></Dialog>;
}

function MadeFor({ lid, flat, setFlat, onDone }) {
  const [cover, setCover] = useState(null);
  const designs = flat.designs || [];
  const rank = flat.ranking || {};
  const cur = (lv) => (flat.made_for || {})[lv] || (rank[lv] || []).slice(0, 3).map((x) => x.style_id);
  const save = async (body) => { try { await api.patch(`/fm2/layouts/${lid}`, body); setFlat({ ...flat, ...body }); toast.success("Saved — new meetings follow"); onDone(); } catch (e) { toast.error(errMsg(e)); } };
  const setPick = (lv, i, v) => { const a = [...cur(lv)]; a[i] = v; save({ made_for: { ...(flat.made_for || {}), [lv]: a.filter(Boolean) } }); };
  return <section className="glass space-y-3 rounded-[26px] p-5" data-testid="fm2-made-for">
    <div className="eyebrow">Made for your flat · your picks and covers for this flat type</div>
    <div className="grid gap-4 md:grid-cols-3">{Object.entries(LV).map(([lv, l]) => <div key={lv} className="space-y-1.5" data-testid={`fm2-made-${lv}`}><div className="font-serif text-lg">{l}</div>
      {[0, 1, 2].map((i) => { const v = cur(lv)[i] || ""; return <div key={i} className="flex items-center gap-1.5">
        <select value={v} onChange={(e) => setPick(lv, i, e.target.value)} className="glass-well min-h-[40px] flex-1 rounded-full px-3 text-xs" aria-label={`${l} pick ${i + 1}`} data-testid={`fm2-made-${lv}-${i}`}>
          <option value="">—</option>{designs.filter((x) => x.theme === lv).map((x) => <option key={x.style_id} value={x.style_id}>{x.name || `${l} design ${x.style_no ?? x.style_id}`}</option>)}</select>
        {v && <button type="button" onClick={() => setCover(v)} className="text-[11px] font-semibold underline" data-testid={`fm2-cover-${lv}-${i}`}>{(flat.covers || {})[v] ? "Cover ✓" : "Cover"}</button>}</div>; })}
    </div>)}</div>
    <ChooseDialog open={!!cover} onClose={() => setCover(null)} title={`Cover picture for ${cover}`} category="" room="" onPick={(c) => { save({ covers: { ...(flat.covers || {}), [cover]: c.id } }); setCover(null); }} />
  </section>;
}

// Page bar: coverage, Most needed, render kit ZIP, bulk drop by kit code (REQ-919..921, 927)
export function CurateBar({ lid, code, flat, setFlat, onDone }) {
  const [cov, setCov] = useState(null);
  const [need, setNeed] = useState(false);
  const [res, setRes] = useState(null);
  const [busy, setBusy] = useState(false);
  const [prog, setProg] = useState(null);
  useEffect(() => { api.get("/fm2/coverage").then((r) => setCov(r.data)); }, [flat]);
  const me = cov?.flat_types.find((x) => x.layout_id === lid);
  const kit = async () => {
    setBusy(true);
    try { const r = await api.get(`/fm2/layouts/${lid}/kit.zip`, { responseType: "blob" }); const u = URL.createObjectURL(r.data); const a = document.createElement("a"); a.href = u; a.download = `render-kit-${code}.zip`; a.click(); setTimeout(() => URL.revokeObjectURL(u), 4000); }
    catch (e) { toast.error(errMsg(e)); } finally { setBusy(false); }
  };
  const bulk = async (files) => {
    if (!files?.length) return;
    const fd = new FormData(); [...files].forEach((f) => fd.append("files", f));
    setBusy(true);
    try { const r = await api.post("/fm2/bulk-drop", fd); setRes(r.data); setProg({ total: r.data.cards_total, done: 0, job: r.data.job }); toast.success(`${r.data.placed.length} placed · ${r.data.missed.length} not placed — approve them on their options`); onDone(); }
    catch (e) { toast.error(errMsg(e)); } finally { setBusy(false); }
  };
  useEffect(() => {  // picture cards are built in the background after the drop
    if (!prog || prog.done >= prog.total) return undefined;
    const t = setTimeout(() => api.get(`/fm2/bulk-drop/${prog.job}`).then((r) => setProg({ ...prog, done: r.data.done })).catch(() => setProg(null)), 2000);
    return () => clearTimeout(t);
  }, [prog]);
  return <div className="space-y-4">
    <section className="glass flex flex-wrap items-center gap-4 rounded-[26px] p-5" data-testid="fm2-bar">
      <div data-testid="fm2-coverage"><div className="text-[11px] font-semibold uppercase tracking-[0.16em] text-ink/60">Options with a real picture</div>
        <div className="font-serif text-3xl">{me ? `${me.pct}%` : "…"}</div><div className="text-xs text-ink/60">{me && `${me.with_picture} of ${me.options} · ${me.vv} VV visualisations`}</div></div>
      <div className="ml-auto flex flex-wrap gap-2">
        <QuietButton onClick={async () => { try { await api.post(`/fm2/layouts/${lid}/undo`); const r = await api.get(`/fm2/layouts/${lid}`); setFlat(r.data); toast.success("Undone"); onDone(); } catch (e) { toast.error(errMsg(e)); } }} data-testid="fm2-layout-undo">Undo last pin / hide / order / Made-for change</QuietButton>
        <QuietButton onClick={() => setNeed(true)} data-testid="fm2-needed-open"><ListOrdered className="h-4 w-4" />Most needed pictures</QuietButton>
        <QuietButton onClick={kit} disabled={busy} data-testid="fm2-kit-download"><Download className="h-4 w-4" />Download render kit</QuietButton>
        <label className="pearl inline-flex min-h-[44px] cursor-pointer items-center gap-2 rounded-full px-4 text-sm font-semibold text-ink" data-testid="fm2-bulk-drop">
          <Upload className="h-4 w-4" />{busy ? "Working…" : "Bulk drop (kit codes in file names)"}<input type="file" multiple accept=".jpg,.jpeg,.png,.webp" className="hidden" onChange={(e) => { bulk(e.target.files); e.target.value = ""; }} data-testid="fm2-bulk-input" /></label>
      </div>
      {prog && prog.total > 0 && <div className="w-full text-xs font-semibold text-ink/70" data-testid="fm2-bulk-progress">Placing {prog.total} · cards {prog.done}/{prog.total}{prog.done >= prog.total ? " · done" : ""}</div>}
      {res && <div className="w-full text-xs text-ink/70" data-testid="fm2-bulk-result">Placed: {res.placed.map((p) => `${p.file} → ${p.kit}`).join(", ") || "none"}{res.missed.length > 0 && <div className="text-amber-800">Not placed: {res.missed.map((m) => `${m.file} (${m.why})`).join(", ")}</div>}</div>}
      {cov && <details className="w-full text-xs text-ink/70" data-testid="fm2-coverage-projects"><summary className="cursor-pointer font-semibold">Coverage per project and flat type</summary>
        <div className="mt-2 grid gap-1 sm:grid-cols-2">{cov.projects.map((p) => <div key={p.site_id}>{p.project}: <b>{p.pct}%</b> ({p.with_picture}/{p.options})</div>)}</div></details>}
    </section>
    {flat && <MadeFor lid={lid} flat={flat} setFlat={setFlat} onDone={onDone} />}
    <Needed open={need} onClose={() => setNeed(false)} />
  </div>;
}

