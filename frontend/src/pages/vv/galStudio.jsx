import { useCallback, useEffect, useRef, useState } from "react";
import { ArrowLeft, ArrowRight, Download, Plus, RefreshCw, Trash2, Undo2, X } from "lucide-react";
import { toast } from "sonner";
import { api, errMsg, media } from "../../lib/api";
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "../../components/ui/dialog";
import { VvButton, VvQuiet } from "./kit";
import { SafeImg } from "../../components/SafeImg";

/* GAL1 Studio: the model's own gallery — Import / Refresh from link (added · changed · removed first, then Apply; Undo), Map rooms, add / remove / reorder. */
export function LinkPreview({ url, title, onClose }) {
  return <Dialog open={!!url} onOpenChange={(o) => !o && onClose()}>
    <DialogContent className="flex h-[88vh] max-w-[min(1400px,96vw)] flex-col gap-3 bg-white p-4 [&>button]:hidden" data-testid="vv-link-preview">
      <div className="flex items-center gap-3"><DialogTitle className="min-w-0 flex-1 truncate text-base">{title}</DialogTitle>
        <DialogDescription className="sr-only">In-app preview of the link</DialogDescription>
        <button type="button" onClick={onClose} aria-label="Close preview" className="grid h-11 w-11 place-items-center rounded-full hover:bg-ink/5" data-testid="vv-link-preview-close"><X className="h-5 w-5" /></button></div>
      {url && <iframe src={url} title={title} className="min-h-0 w-full flex-1 rounded-xl border-0 bg-paper-2" allow="autoplay; fullscreen; xr-spatial-tracking" data-testid="vv-link-preview-frame" />}
    </DialogContent>
  </Dialog>;
}

function Preview({ pv, onApply, onCancel }) {
  const Row = ({ label, rows, k }) => <div data-testid={`vv-gal-preview-${k}`}><p className="mb-1.5 text-sm font-semibold">{rows.length} {label}</p>
    <div className="flex flex-wrap gap-2">{rows.map((r) => <figure key={r.source_url} className="w-24"><SafeImg src={media(r.asset_id, "thumb")} alt="" title={r.room || r.label} small className="h-16 w-24 rounded-lg object-cover" />
      <figcaption className="truncate text-[11px] text-ink/60">{r.room}</figcaption></figure>)}</div></div>;
  const none = !pv.added.length && !pv.changed.length && !pv.removed.length;
  return <div className="space-y-3 rounded-2xl border border-forest/15 bg-white/70 p-4" data-testid="vv-gal-preview">
    {none ? <p className="text-sm" data-testid="vv-gal-preview-none">Nothing changed on the link ({pv.same} photos the same).</p>
      : <><Row label="added" rows={pv.added} k="added" /><Row label="changed" rows={pv.changed} k="changed" /><Row label="removed" rows={pv.removed} k="removed" /></>}
    <div className="flex gap-2">{!none && <VvButton onClick={onApply} data-testid="vv-gal-apply">Apply</VvButton>}<VvQuiet onClick={onCancel} className="min-h-[44px]" data-testid="vv-gal-preview-cancel">{none ? "Close" : "Cancel"}</VvQuiet></div>
  </div>;
}

function MapRooms({ g, set }) {
  const map = (room, body) => api.put(`/vv/models/${g.model_id}/gallery/map`, { room, ...body }).then((r) => { set(r.data); toast.success(body.skip ? `${room} skipped` : "Room mapped"); }).catch((e) => toast.error(errMsg(e)));
  const rows = g.rooms.filter((r) => !r.space_id || r.mapped === "staff" || r.skipped);
  if (!rows.length) return null;
  return <div className="space-y-2 rounded-2xl border border-forest/10 bg-white/60 p-4" data-testid="vv-gal-map">
    <p className="text-sm font-semibold">Map rooms</p>
    {rows.map((r) => <div key={r.room} className="flex flex-wrap items-center gap-2 text-sm" data-testid={`vv-gal-map-${r.room.toLowerCase().replace(/[^a-z0-9]+/g, "-")}`}>
      <span className="min-w-[140px] font-semibold">{r.room}</span>
      <span className={`rounded-full px-3 py-1 text-xs font-semibold ${r.skipped ? "bg-ink/10 text-ink/60" : r.space_id ? "bg-forest/10 text-forest" : "bg-red-50 text-red-800"}`}>{r.skipped ? "Skipped" : r.space ? `→ ${r.space}` : "Not mapped"}</span>
      {g.can_edit && <>
        <select value={r.mapped === "staff" ? r.space_id || "" : ""} onChange={(e) => e.target.value && map(r.room, { space_id: e.target.value })} className="glass min-h-[44px] rounded-2xl px-3 text-sm" aria-label={`Map ${r.room} to a space`} data-testid="vv-gal-map-select">
          <option value="">Map to a space…</option>{g.spaces.map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}</select>
        {!r.skipped && <VvQuiet onClick={() => map(r.room, { skip: true })} className="min-h-[44px]" data-testid="vv-gal-map-skip">Skip</VvQuiet>}
        {(r.skipped || r.mapped === "staff") && <VvQuiet onClick={() => map(r.room, {})} className="min-h-[44px]" data-testid="vv-gal-map-auto">Automatic</VvQuiet>}</>}
    </div>)}
  </div>;
}

function Photos({ g, set, undoable }) {
  const file = useRef();
  const [space, setSpace] = useState("");
  const order = (ids) => api.put(`/vv/models/${g.model_id}/gallery/order`, { ids }).then((r) => set(r.data)).catch((e) => toast.error(errMsg(e)));
  const shift = (i, d) => { const ids = g.items.map((x) => x.id); [ids[i], ids[i + d]] = [ids[i + d], ids[i]]; order(ids); };
  const remove = (x) => api.delete(`/vv/models/${g.model_id}/gallery/photos/${x.id}`).then((r) => { set(r.data); undoable(r.data.undo_id, "Photo removed"); }).catch((e) => toast.error(errMsg(e)));
  const add = async (f) => {
    if (!f || !space) return;
    const fd = new FormData(); fd.append("file", f); fd.append("space_id", space);
    try { set((await api.post(`/vv/models/${g.model_id}/gallery/photos`, fd)).data); toast.success("Photo added"); } catch (e) { toast.error(errMsg(e)); }
  };
  return <div className="space-y-3">
    <p className="text-xs text-ink/55">Present shows the photos in this order.</p>
    <ol className="grid grid-cols-2 gap-3 sm:grid-cols-3 xl:grid-cols-4" data-testid="vv-gal-photos">{g.items.map((x, i) => <li key={x.id} className={`overflow-hidden rounded-2xl border bg-white/70 ${x.skipped ? "opacity-50" : ""}`} data-testid={`vv-gal-photo-${i}`}>
      <SafeImg src={media(x.asset_id, "card")} alt={x.short} title={x.short} className="aspect-[4/3] w-full bg-black object-contain" />
      <div className="px-3 pt-2 text-xs"><b>{i + 1}. {x.short}</b> <span className="text-ink/55">{x.skipped ? "· Skipped" : x.space ? `· ${x.space}` : "· Not mapped"}</span></div>
      {g.can_edit && <div className="flex items-center gap-1 p-1">
        <button type="button" onClick={() => shift(i, -1)} disabled={i === 0} aria-label="Move earlier" className="grid h-11 w-11 place-items-center rounded-full hover:bg-ink/5 disabled:opacity-30" data-testid={`vv-gal-photo-up-${i}`}><ArrowLeft className="h-4 w-4" /></button>
        <button type="button" onClick={() => shift(i, 1)} disabled={i === g.items.length - 1} aria-label="Move later" className="grid h-11 w-11 place-items-center rounded-full hover:bg-ink/5 disabled:opacity-30" data-testid={`vv-gal-photo-down-${i}`}><ArrowRight className="h-4 w-4" /></button>
        <button type="button" onClick={() => remove(x)} aria-label="Remove photo" className="ml-auto grid h-11 w-11 place-items-center rounded-full hover:bg-ink/5" data-testid={`vv-gal-photo-remove-${i}`}><Trash2 className="h-4 w-4" /></button></div>}
    </li>)}</ol>
    {g.can_edit && <div className="flex flex-wrap items-center gap-2">
      <select value={space} onChange={(e) => setSpace(e.target.value)} className="glass min-h-[44px] rounded-2xl px-3 text-sm" aria-label="Space for the new photo" data-testid="vv-gal-add-space">
        <option value="">Add a photo to…</option>{g.spaces.map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}</select>
      <input ref={file} type="file" accept=".jpg,.jpeg,.png,.webp" className="hidden" onChange={(e) => { add(e.target.files[0]); e.target.value = ""; }} data-testid="vv-gal-add-file" />
      <VvQuiet onClick={() => file.current.click()} disabled={!space} className="min-h-[44px]" data-testid="vv-gal-add"><Plus className="h-4 w-4" />Add photo</VvQuiet></div>}
  </div>;
}

export function ModelGallery({ m, onChanged }) {
  const [g, setG] = useState(null);
  const [url, setUrl] = useState("");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const [pv, setPv] = useState(null);
  const [undoId, setUndoId] = useState(null);
  const load = useCallback(() => api.get(`/vv/models/${m.id}/gallery`).then((r) => { setG(r.data); setUrl((u) => u || r.data.link || ""); }), [m.id]);
  useEffect(() => { load(); }, [load]);
  const importing = g?.auto?.state === "importing";
  useEffect(() => { if (!importing) return undefined; const t = setInterval(load, 3000); return () => clearInterval(t); }, [importing, load]);  // GAL2: follow the background import
  const set = (d) => { setG(d); onChanged?.(); };
  const undo = (id) => api.post(`/vv/models/${m.id}/gallery/undo`, { undo_id: id }).then((r) => { set(r.data); setUndoId(null); toast.success("Undone"); }).catch((e) => toast.error(errMsg(e)));
  const undoable = (id, msg) => { setUndoId(id); toast(msg, { duration: 10000, action: { label: "Undo", onClick: () => undo(id) } }); };
  const run = async (fn) => { setBusy(true); setErr(""); try { await fn(); } catch (e) { setErr(errMsg(e)); } finally { setBusy(false); } };
  if (!g) return null;
  const linked = g.items.some((x) => !x.manual);
  const doImport = () => run(async () => { const r = await api.post(`/vv/models/${m.id}/gallery/import`, { url }); set(r.data); undoable(r.data.undo_id, `${r.data.added} photos imported`); });
  const doRefresh = () => run(async () => setPv((await api.post(`/vv/models/${m.id}/gallery/refresh`, { url })).data));
  const apply = () => run(async () => { const r = await api.post(`/vv/models/${m.id}/gallery/refresh/${pv.id}/apply`); setPv(null); set(r.data); undoable(r.data.undo_id, "Gallery refreshed"); });
  return <div className="mt-5 space-y-4 border-t border-forest/10 pt-5" data-testid="vv-gal">
    <div className="flex flex-wrap items-baseline justify-between gap-2"><p className="text-sm font-semibold">Our gallery <span className="font-normal text-ink/55" data-testid="vv-gal-count">· {g.items.filter((x) => !x.skipped).length} photo{g.items.filter((x) => !x.skipped).length === 1 ? "" : "s"} shown in Present</span></p>
      {g.import?.at && <span className="text-xs text-ink/50" data-testid="vv-gal-imported">From link · {new Date(g.import.at).toLocaleString("en-IN", { dateStyle: "medium", timeStyle: "short" })}{g.import.plans?.length ? ` · plans: ${g.import.plans.join(", ")}` : ""}</span>}</div>
    {g.auto?.label && <p className={`text-xs font-semibold ${g.auto.state === "failed" ? "text-red-800" : "text-ink/60"}`} data-testid="vv-gal-auto">{g.auto.label}</p>}
    {g.can_edit && <div className="flex flex-wrap gap-2">
      <input value={url} onChange={(e) => setUrl(e.target.value)} placeholder="Walkthrough link to read photos from" className="glass min-h-[44px] min-w-0 flex-1 rounded-2xl px-4 text-sm" data-testid="vv-gal-url" />
      {linked ? <VvQuiet onClick={doRefresh} disabled={busy || !url.trim()} className="min-h-[44px]" data-testid="vv-gal-refresh"><RefreshCw className={`h-4 w-4 ${busy ? "animate-spin" : ""}`} />{busy ? "Reading…" : "Refresh from link"}</VvQuiet>
        : <VvButton onClick={doImport} disabled={busy || !url.trim()} data-testid="vv-gal-import"><Download className="h-4 w-4" />{busy ? "Reading…" : "Import from link"}</VvButton>}
      {undoId && <VvQuiet onClick={() => undo(undoId)} className="min-h-[44px]" data-testid="vv-gal-undo"><Undo2 className="h-4 w-4" />Undo</VvQuiet>}</div>}
    {err && <p className="rounded-2xl bg-red-50 px-4 py-3 text-sm font-semibold text-red-800" role="alert" data-testid="vv-gal-error">{err}</p>}
    {pv && <Preview pv={pv} onApply={apply} onCancel={() => setPv(null)} />}
    <MapRooms g={g} set={set} />
    {g.items.length ? <Photos g={g} set={set} undoable={undoable} /> : <p className="text-sm text-ink/55" data-testid="vv-gal-empty">No photos yet — they import by themselves from the link; you can also import or add some.</p>}
    {!g.items.length && g.can_edit && <Photos g={g} set={set} undoable={undoable} />}
  </div>;
}
