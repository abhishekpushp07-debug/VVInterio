import { useEffect, useRef, useState } from "react";
import { ArrowLeft, ArrowRight, Archive, Info, RotateCcw, Upload } from "lucide-react";
import { toast } from "sonner";
import { api, errMsg, media } from "../../lib/api";
import { Sheet, SheetContent, SheetTitle, SheetDescription } from "../../components/ui/sheet";
import { Switch } from "../../components/ui/switch";
import { VvButton, VvQuiet, cx } from "./kit";
import { bothUnits } from "./spaces";

export const sayRefused = (r) => (r.refused || []).forEach((x) => toast.error(`${x.name}: ${x.reason}`));

export function AddPictures({ path, onDone, testid, label = "Add patterns" }) {
  const ref = useRef();
  const [busy, setBusy] = useState(false);
  const up = async (files) => {
    if (!files?.length) return;
    setBusy(true);
    const fd = new FormData();
    [...files].forEach((f) => fd.append("files", f));
    try { const r = await api.post(path, fd); if (r.data.added) toast.success(`${r.data.added} added`); sayRefused(r.data); onDone(r.data); }
    catch (e) { toast.error(errMsg(e)); } finally { setBusy(false); ref.current.value = ""; }
  };
  return <>
    <input ref={ref} type="file" multiple accept="image/jpeg,image/png,image/webp,.heic,.heif" className="hidden" onChange={(e) => up(e.target.files)} data-testid={`${testid}-file`} />
    <VvQuiet onClick={() => ref.current.click()} disabled={busy} className="min-h-[36px] px-3 text-xs" data-testid={testid}><Upload className="h-3.5 w-3.5" />{busy ? "Adding…" : label}</VvQuiet>
  </>;
}

function Card({ c, i, n, canMove, move, open }) {
  return <div className="group relative aspect-square overflow-hidden rounded-2xl bg-paper-2" data-testid={`vv-pattern-${c.id}`}>
    <img src={media(c.asset_id, "thumb")} alt={c.title || "Pattern"} loading="lazy" className="h-full w-full object-cover transition-transform duration-500 group-hover:scale-[1.03]" />
    {c.default && <span className="vv-btn absolute bottom-2 left-2 rounded-full px-2 py-0.5 text-[10px] font-semibold !shadow-none" data-testid={`vv-pattern-default-${c.id}`}>{c.first ? "First pattern" : "In walkthrough"}</span>}
    {c.source !== "model" && <span className="absolute bottom-2 right-2 max-w-[70%] truncate rounded-full bg-white/90 px-2 py-0.5 text-[10px] font-semibold text-ink/70" data-testid={`vv-pattern-source-${c.id}`}>{c.label}</span>}
    <button onClick={() => open(c)} className="absolute right-2 top-2 grid h-8 w-8 place-items-center rounded-full bg-white/90 text-ink/70 shadow-sm transition-transform hover:scale-105" aria-label="Details" data-testid={`vv-pattern-info-${c.id}`}><Info className="h-4 w-4" /></button>
    {canMove && <span className="absolute bottom-2 right-2 flex gap-1 transition-opacity sm:opacity-0 sm:group-hover:opacity-100">
      <button disabled={!i} onClick={() => move(-1)} className="grid h-7 w-7 place-items-center rounded-full bg-white/90 disabled:opacity-30" aria-label="Move left" data-testid={`vv-pattern-left-${c.id}`}><ArrowLeft className="h-3.5 w-3.5" /></button>
      <button disabled={i === n - 1} onClick={() => move(1)} className="grid h-7 w-7 place-items-center rounded-full bg-white/90 disabled:opacity-30" aria-label="Move right" data-testid={`vv-pattern-right-${c.id}`}><ArrowRight className="h-3.5 w-3.5" /></button>
    </span>}
  </div>;
}

export function Grid({ items, canEdit, owner, onOrder, open }) {
  const own = items.filter((c) => c.source === owner);
  const move = (c, d) => { const ids = own.map((x) => x.id); const i = ids.indexOf(c.id); const j = i + d; if (j < 0 || j >= ids.length) return; [ids[i], ids[j]] = [ids[j], ids[i]]; onOrder(ids); };
  return <div className="grid grid-cols-3 gap-2.5 sm:grid-cols-5 xl:grid-cols-6">
    {items.map((c) => <Card key={c.id} c={c} i={own.indexOf(c)} n={own.length} canMove={canEdit && c.source === owner} move={(d) => move(c, d)} open={open} />)}
  </div>;
}

export function Archived({ items, canEdit, onDone }) {
  const [show, setShow] = useState(false);
  if (!items.length) return null;
  const restore = async (c) => { try { await api.post(`/vv/patterns/${c.id}/archive`, { archived: false }); toast.success("Restored"); onDone(); } catch (e) { toast.error(errMsg(e)); } };
  return <div className="mt-3">
    <button onClick={() => setShow(!show)} className="text-xs font-semibold text-ink/50" data-testid="vv-archived-toggle">Archived ({items.length})</button>
    {show && <div className="mt-2 flex flex-wrap gap-2">{items.map((c) => <div key={c.id} className="relative h-20 w-20 overflow-hidden rounded-xl opacity-70" data-testid={`vv-archived-${c.id}`}>
      <img src={media(c.asset_id, "thumb")} alt="" className="h-full w-full object-cover grayscale" />
      {canEdit && <button onClick={() => restore(c)} className="absolute inset-x-1 bottom-1 flex items-center justify-center gap-1 rounded-full bg-white/95 py-0.5 text-[10px] font-semibold" data-testid={`vv-restore-${c.id}`}><RotateCcw className="h-3 w-3" />Restore</button>}
    </div>)}</div>}
  </div>;
}

function UsedIn({ id, canMove, onMoved }) {  // COPY1 REQ-1967 + Move to tower / project
  const [u, setU] = useState(null);
  useEffect(() => { api.get(`/vv/copy/used-in/${id}`).then((r) => setU(r.data)).catch(() => setU(null)); }, [id]);
  const move = (to) => api.post(`/vv/copy/move/${id}`, { to }).then(() => { toast.success(`Moved to the ${to} — Undo in Copy history`); onMoved(); }).catch((e) => toast.error(errMsg(e)));
  if (!u) return null;
  return <div className="mt-3 space-y-2"><p className="text-xs text-ink/60" data-testid="vv-used-in">{u.text}</p>
    {canMove && <div className="flex flex-wrap gap-2"><button type="button" onClick={() => move("tower")} className="min-h-[44px] rounded-full border border-forest/20 px-4 text-xs font-semibold" data-testid="vv-move-tower">Move to tower</button>
      <button type="button" onClick={() => move("project")} className="min-h-[44px] rounded-full border border-forest/20 px-4 text-xs font-semibold" data-testid="vv-move-project">Move to project</button></div>}</div>;
}

export function Details({ c, space, flats, canEdit, onMark, onClose, onDone, shared }) {
  const [title, setTitle] = useState(c.title);
  const [notes, setNotes] = useState(c.notes);
  const [hidden, setHidden] = useState(new Set(c.hidden_units));
  const ref = useRef();
  const run = async (fn, ok) => { try { await fn(); if (ok) toast.success(ok); onDone(); } catch (e) { toast.error(errMsg(e)); } };
  const flip = (u, on) => run(() => api.post(`/vv/patterns/${c.id}/hide`, { unit_ids: [u.id], hidden: !on }).then(() => setHidden((s) => { const n = new Set(s); on ? n.delete(u.id) : n.add(u.id); return n; })));
  const replace = (f) => { if (!f) return; const fd = new FormData(); fd.append("file", f); run(() => api.post(`/vv/patterns/${c.id}/replace`, fd), "Picture replaced"); };
  return <Sheet open onOpenChange={(o) => !o && onClose()}>
    <SheetContent className="vv w-full overflow-y-auto sm:max-w-md" data-testid="vv-pattern-sheet">
      <img src={media(c.asset_id, "card")} alt="" className="mb-4 mt-6 aspect-[4/3] w-full rounded-2xl object-cover" data-testid="vv-pattern-sheet-img" />
      <SheetTitle className="text-base font-semibold">{space?.name}</SheetTitle>
      <SheetDescription data-testid="vv-pattern-sheet-meta">{[space && bothUnits(space.size || {}), c.label].filter(Boolean).join(" · ")}</SheetDescription>
      {c.from_pdf && <p className="mt-1 text-xs font-semibold text-ink/55" data-testid="vv-pattern-from-pdf">From {c.from_pdf}</p>}
      <UsedIn id={c.id} canMove={canEdit && !shared} onMoved={onDone} />
      {shared && <p className="vv-tint mt-4 rounded-2xl border px-4 py-3 text-xs font-semibold" data-testid="vv-pattern-shared-note">{c.label} — edit it on the {c.source === "tower" ? "tower page" : "project page"}</p>}
      {canEdit && !shared ? <form className="mt-4 grid gap-3" onSubmit={(e) => { e.preventDefault(); run(() => api.patch(`/vv/patterns/${c.id}`, { title, notes }), "Saved"); }}>
        <input value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Title, e.g. L-shaped sofa, TV in front" maxLength={120} className="glass min-h-[44px] rounded-2xl px-4 text-sm text-ink" data-testid="vv-pattern-title" />
        <textarea value={notes} onChange={(e) => setNotes(e.target.value)} placeholder="Notes" rows={3} maxLength={1000} className="glass rounded-2xl p-4 text-sm text-ink" data-testid="vv-pattern-notes" />
        <VvButton type="submit" className="justify-self-start" data-testid="vv-pattern-save">Save</VvButton>
      </form> : <div className="mt-4 space-y-2 text-sm"><div className="font-semibold" data-testid="vv-pattern-title-ro">{c.title}</div><p className="text-ink/65">{c.notes}</p></div>}
      {canEdit && <div className="mt-6 space-y-4 border-t border-forest/10 pt-5">
        {onMark && <label className="flex items-center justify-between text-sm font-semibold">In walkthrough<Switch checked={c.default && !c.first} onCheckedChange={(v) => run(() => onMark(v ? c.id : null))} data-testid="vv-pattern-default-switch" /></label>}
        {!shared && <div className="flex flex-wrap gap-2">
          <input ref={ref} type="file" accept="image/jpeg,image/png,image/webp" className="hidden" onChange={(e) => replace(e.target.files[0])} data-testid="vv-pattern-replace-file" />
          <VvQuiet onClick={() => ref.current.click()} data-testid="vv-pattern-replace">Replace picture</VvQuiet>
          <VvQuiet onClick={() => run(() => api.post(`/vv/patterns/${c.id}/archive`, { archived: true }), "Archived").then(onClose)} data-testid="vv-pattern-archive"><Archive className="h-4 w-4" />Archive</VvQuiet>
        </div>}
        {!!flats?.length && <div><div className="mb-2 text-xs font-semibold text-ink/55">Show on flats</div>
          <div className="flex flex-wrap gap-1.5">{flats.map((u) => <button key={u.id} onClick={() => flip(u, hidden.has(u.id))} data-on={!hidden.has(u.id)} className={cx("vv-chip rounded-full px-3 py-1 text-xs font-semibold")} data-testid={`vv-pattern-flat-${u.number}`}>{u.number}</button>)}</div></div>}
      </div>}
    </SheetContent>
  </Sheet>;
}
