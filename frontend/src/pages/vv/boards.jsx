import { useCallback, useEffect, useRef, useState } from "react";
import { Archive, ArrowLeft, ArrowRight, Info, RotateCcw, Upload } from "lucide-react";
import { toast } from "sonner";
import { api, errMsg, media } from "../../lib/api";
import { Sheet, SheetContent, SheetDescription, SheetTitle } from "../../components/ui/sheet";
import { AddPictures } from "./patterns";
import { PdfDrop } from "./pdfDrop";
import { VvButton, VvQuiet, cx } from "./kit";
import { useItemsChanged } from "./fix1Parts";
import { ItemActions } from "../../components/edit1/ItemActions";

// IND4: "Upload custom InDesigns" — the flat's spaces, each with its boards "n / 20"; pictures or a PDF (the shared cutter) per space
const inp = "min-h-[44px] w-full rounded-xl border border-ink/15 bg-white px-3 text-sm";
const undo = (msg, id, done) => toast.success(msg, { duration: 10000, action: id ? { label: "Undo", onClick: () => api.post(`/vv/changes/${id}/undo`).then(() => { toast.success("Undone"); done(); }).catch((e) => toast.error(errMsg(e))) } : undefined });

function Board({ c, i, n, canEdit, move, open, onDone }) {
  return <div className="group relative aspect-[4/3] overflow-hidden rounded-2xl bg-paper-2" data-testid={`ind4-board-${c.id}`}>
    <img src={media(c.asset_id, "thumb")} alt={c.title || "Board"} loading="lazy" className="h-full w-full object-cover transition-transform duration-500 group-hover:scale-[1.03]" />
    {c.title && <span className="absolute bottom-2 left-2 max-w-[70%] truncate rounded-full bg-white/90 px-2 py-0.5 text-[10px] font-semibold text-ink/75">{c.title}</span>}
    {c.hidden_units.length > 0 && <span className="absolute left-2 top-11 rounded-full bg-ink/80 px-2 py-0.5 text-[10px] font-semibold text-white">Hidden on {c.hidden_units.length}</span>}
    <button type="button" onClick={() => open(c)} className="absolute right-2 top-2 grid h-8 w-8 place-items-center rounded-full bg-white/90 text-ink/70 shadow-sm" aria-label="Details" data-testid={`ind4-info-${c.id}`}><Info className="h-4 w-4" /></button>
    <ItemActions compact name={c.title || "this board"} canEdit={canEdit} className="absolute left-2 top-2" testid={`ind4-card-${c.id}`} usage={`/vv/usage/board/${c.id}`}
      onEdit={() => open(c)} onDelete={async () => { const r = await api.delete(`/vv/items/${c.id}`, { params: { force: true } }); onDone(); return r; }}
      onUndo={() => api.post(`/vv/items/${c.id}/restore`).then(onDone)} />
    {canEdit && <span className="absolute bottom-2 right-2 flex gap-1 sm:opacity-0 sm:transition-opacity sm:group-hover:opacity-100">
      <button type="button" disabled={!i} onClick={() => move(-1)} className="grid h-7 w-7 place-items-center rounded-full bg-white/90 disabled:opacity-30" aria-label="Move left" data-testid={`ind4-left-${c.id}`}><ArrowLeft className="h-3.5 w-3.5" /></button>
      <button type="button" disabled={i === n - 1} onClick={() => move(1)} className="grid h-7 w-7 place-items-center rounded-full bg-white/90 disabled:opacity-30" aria-label="Move right" data-testid={`ind4-right-${c.id}`}><ArrowRight className="h-3.5 w-3.5" /></button></span>}
  </div>;
}

function Details({ c, d, onClose, onDone }) {
  const [title, setTitle] = useState(c.title);
  const [to, setTo] = useState("");
  const [busy, setBusy] = useState(false);
  const rep = useRef(null);
  const run = async (fn, msg) => { setBusy(true); try { const r = await fn(); onClose(); undo(msg, r.data.undo_id, onDone); onDone(); return r; } catch (e) { toast.error(errMsg(e)); } finally { setBusy(false); } };  // the sheet closes first so the toast's Undo is clickable
  const replace = (f) => { const fd = new FormData(); fd.append("file", f); run(() => api.post(`/vv/boards/${c.id}/replace`, fd), "Picture replaced"); };
  const ed = d.can_edit;
  return <div className="space-y-5" data-testid="ind4-details">
    <img src={media(c.asset_id, "large")} alt={c.title || "Board"} className="max-h-[50vh] w-full rounded-2xl bg-paper-2 object-contain" />
    {c.from_pdf && <p className="text-xs text-ink/50">From {c.from_pdf}</p>}
    {ed ? <>
      <div className="flex gap-2"><input value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Name (optional)" maxLength={120} className={inp} data-testid="ind4-name" />
        <VvButton onClick={() => run(() => api.patch(`/vv/boards/${c.id}`, { title }), "Name saved")} loading={busy} data-testid="ind4-name-save">Save</VvButton></div>
      <div className="flex gap-2"><select value={to} onChange={(e) => setTo(e.target.value)} className={inp} data-testid="ind4-move-space"><option value="">Move to another space…</option>
        {d.spaces.filter((s) => s.id !== c.space_id).map((s) => <option key={s.id} value={s.id}>{s.name} ({s.count} / {s.max})</option>)}</select>
        <VvQuiet disabled={!to} onClick={() => run(() => api.post(`/vv/boards/${c.id}/move`, { space_id: to }), "Board moved")} data-testid="ind4-move">Move</VvQuiet></div>
      <div className="flex flex-wrap gap-2">
        <input ref={rep} type="file" accept="image/jpeg,image/png,image/webp" className="hidden" onChange={(e) => e.target.files[0] && replace(e.target.files[0])} data-testid="ind4-replace-input" />
        <VvQuiet onClick={() => rep.current?.click()} data-testid="ind4-replace"><Upload className="h-4 w-4" />Replace picture</VvQuiet>
        <VvQuiet onClick={() => run(() => api.post(`/vv/boards/${c.id}/archive`, { archived: true }), "Board archived")} data-testid="ind4-archive"><Archive className="h-4 w-4" />Archive</VvQuiet></div>
      {d.flats.length > 0 && <div className="space-y-2"><div className="text-sm font-semibold">Show on flats</div><div className="flex flex-wrap gap-1.5">{d.flats.map((u) => { const off = c.hidden_units.includes(u.id); return <button key={u.id} type="button" aria-pressed={!off}
        onClick={() => run(() => api.post(`/vv/boards/${c.id}/hide`, { unit_ids: [u.id], hidden: !off }), off ? `Shown on ${u.number}` : `Hidden from ${u.number}`)}
        className={cx("min-h-[40px] rounded-full px-3 text-xs font-semibold", off ? "bg-ink/5 text-ink/40 line-through" : "bg-ink text-white")} data-testid={`ind4-flat-${u.id}`}>{u.number}</button>; })}</div></div>}
    </> : <p className="text-sm text-ink/60">{c.title || "Board"} · read only</p>}
  </div>;
}

export function CustomInDesigns({ mid, stamp }) {
  const [d, setD] = useState(null);
  const [open, setOpen] = useState(null);
  const load = useCallback(() => api.get(`/vv/models/${mid}/boards`).then((r) => setD(r.data)).catch(() => {}), [mid]);
  useEffect(() => { load(); }, [load, stamp]);
  useItemsChanged(load);
  if (!d || !d.spaces.length) return null;
  const order = (s, c, k) => { const ids = s.items.map((x) => x.id); const i = ids.indexOf(c.id); [ids[i], ids[i + k]] = [ids[i + k], ids[i]];
    api.put(`/vv/models/${mid}/spaces/${s.id}/boards/order`, { ids }).then((r) => { setD(r.data); undo("Order saved", r.data.undo_id, load); }).catch((e) => toast.error(errMsg(e))); };
  const restore = (c) => api.post(`/vv/boards/${c.id}/archive`, { archived: false }).then(() => { toast.success("Restored"); load(); }).catch((e) => toast.error(errMsg(e)));
  const added = (r) => { if (r.limit_message) toast.error(r.limit_message); if (r.undo_id) undo(`${r.added} board${r.added === 1 ? "" : "s"} added`, r.undo_id, load); load(); };
  return <section className="glass mt-10 rounded-[24px] p-6" data-testid="ind4-section">
    <h2 className="text-base font-semibold md:text-lg">Upload custom InDesigns</h2>
    <p className="mb-5 mt-1 text-sm text-ink/60">Boards for each space — the meeting shows them first in InDesign → Home ♥. Up to {d.max} per space. A PDF goes through the PDF cutter: tick pictures or whole pages, then Add as boards.</p>
    <div className="space-y-7">{d.spaces.map((s) => <div key={s.id} data-testid={`ind4-space-${s.name}`}>
      <div className="mb-2.5 flex flex-wrap items-center gap-3"><span className="text-sm font-semibold">{s.name}</span>
        <span className="text-xs font-semibold text-ink/45" data-testid={`ind4-count-${s.name}`}>{s.count} / {s.max}</span>
        {d.can_edit && s.count < s.max && <span className="ml-auto flex gap-1.5"><PdfDrop mid={mid} target="boards" spaceId={s.id} testid={`ind4-pdf-${s.name}`} />
          <AddPictures path={`/vv/models/${mid}/spaces/${s.id}/boards`} onDone={added} label="Add pictures" testid={`ind4-add-${s.name}`} /></span>}
        {d.can_edit && s.count >= s.max && <span className="ml-auto text-xs font-semibold text-[#7A4B0B]" data-testid={`ind4-full-${s.name}`}>20 boards is the limit for a space</span>}</div>
      {s.items.length ? <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-4 xl:grid-cols-5">{s.items.map((c, i) => <Board key={c.id} c={c} i={i} n={s.items.length} canEdit={d.can_edit} onDone={load} move={(k) => order(s, c, k)} open={setOpen} />)}</div>
        : <p className="text-xs text-ink/40">No boards yet — this space stays out of Home ♥</p>}
      {s.archived.length > 0 && <div className="mt-3 flex flex-wrap gap-2">{s.archived.map((c) => <div key={c.id} className="relative h-16 w-20 overflow-hidden rounded-xl opacity-70" data-testid={`ind4-archived-${c.id}`}>
        <img src={media(c.asset_id, "thumb")} alt="" className="h-full w-full object-cover grayscale" />
        {d.can_edit && <button type="button" onClick={() => restore(c)} className="absolute inset-x-1 bottom-1 flex items-center justify-center gap-1 rounded-full bg-white/95 py-0.5 text-[10px] font-semibold" data-testid={`ind4-restore-${c.id}`}><RotateCcw className="h-3 w-3" />Restore</button>}</div>)}</div>}
    </div>)}</div>
    <Sheet open={!!open} onOpenChange={(o) => !o && setOpen(null)}><SheetContent className="w-full overflow-y-auto sm:max-w-lg"><SheetTitle>{open?.title || "Board"}</SheetTitle><SheetDescription>{d.spaces.find((s) => s.id === open?.space_id)?.name}</SheetDescription>
      {open && <div className="mt-4"><Details key={open.id + open.asset_id} c={open} d={d} onClose={() => setOpen(null)} onDone={load} /></div>}</SheetContent></Sheet>
  </section>;
}
