import { useCallback, useEffect, useRef, useState } from "react";
import { ArrowLeft, ArrowRight, Archive, ChevronDown, RotateCcw, Upload, X } from "lucide-react";
import { toast } from "sonner";
import { api, errMsg, media } from "../../lib/api";
import { Sheet, SheetContent, SheetDescription, SheetTitle } from "../../components/ui/sheet";
import { VvButton, VvQuiet, cx } from "./kit";
import { useItemsChanged } from "./fix1Parts";

// IND3: "InDesigns for this flat" (model) / shared InDesigns (tower, project) — like Patterns: add, order, replace, hide per flat, archive / restore, Undo
const inp = "min-h-[44px] w-full rounded-xl border border-ink/15 bg-white px-3 text-sm";
const undoToast = (msg, id, done) => toast.success(msg, { duration: 10000, action: id ? { label: "Undo", onClick: () => api.post(`/vv/changes/${id}/undo`).then(() => { toast.success("Undone"); done(); }).catch((e) => toast.error(errMsg(e))) } : undefined });

function RoomPicker({ spaces, rows, setRows, testid }) {
  const ref = useRef(null);
  const def = spaces[0]?.key || "";
  return <div className="space-y-2" data-testid={testid}>
    {rows.map((r, i) => <div key={i} className="flex items-center gap-2"><img src={URL.createObjectURL(r.file)} alt="" className="h-11 w-14 rounded-lg object-cover" />
      <select value={r.space} onChange={(e) => setRows(rows.map((x, j) => (j === i ? { ...x, space: e.target.value } : x)))} className={inp} data-testid={`${testid}-space-${i}`}>
        {spaces.map((s) => <option key={s.key} value={s.key}>{s.name}</option>)}</select>
      <button type="button" onClick={() => setRows(rows.filter((_, j) => j !== i))} className="flex h-11 w-11 shrink-0 items-center justify-center rounded-full hover:bg-ink/5" aria-label="Remove" data-testid={`${testid}-remove-${i}`}><X className="h-4 w-4" /></button></div>)}
    <input ref={ref} type="file" multiple accept="image/jpeg,image/png,image/webp" className="hidden" data-testid={`${testid}-input`}
      onChange={(e) => { setRows([...rows, ...[...e.target.files].map((file) => ({ file, space: def }))]); e.target.value = ""; }} />
    <VvQuiet type="button" onClick={() => ref.current?.click()} disabled={!spaces.length} data-testid={`${testid}-add`}><Upload className="h-4 w-4" />Add room pictures</VvQuiet>
    {!spaces.length && <p className="text-xs text-ink/55">Add spaces first to tag room pictures.</p>}
  </div>;
}

function AddForm({ path, d, onDone, onClose }) {
  const [f, setF] = useState({ name: "", category: "", story: "" });
  const [hero, setHero] = useState(null);
  const [rows, setRows] = useState([]);
  const [busy, setBusy] = useState(false);
  const save = async () => {
    const fd = new FormData();
    fd.append("name", f.name);
    if (f.category) fd.append("category", f.category);
    if (f.story) fd.append("story", f.story);
    fd.append("hero", hero);
    rows.forEach((r) => { fd.append("rooms", r.file); fd.append("room_spaces", r.space); });
    setBusy(true);
    try { const r = await api.post(`${path}/indesigns`, fd); undoToast(`InDesign added: ${r.data.added.title}`, r.data.undo_id, onDone); onDone(); onClose(); } catch (e) { toast.error(errMsg(e)); } finally { setBusy(false); }
  };
  return <div className="space-y-4" data-testid="ind3-add-form">
    <label className="grid gap-1 text-sm font-semibold">Name<input value={f.name} onChange={(e) => setF({ ...f, name: e.target.value })} className={inp} maxLength={120} data-testid="ind3-add-name" /></label>
    <label className="grid gap-1 text-sm font-semibold">Category (optional)<select value={f.category} onChange={(e) => setF({ ...f, category: e.target.value })} className={inp} data-testid="ind3-add-category">
      <option value="">—</option>{d.categories.map((c) => <option key={c} value={c}>{c}</option>)}</select></label>
    <label className="grid gap-1 text-sm font-semibold">Story (optional)<textarea value={f.story} onChange={(e) => setF({ ...f, story: e.target.value })} maxLength={600} className="min-h-[80px] rounded-xl border border-ink/15 bg-white p-3 text-sm" data-testid="ind3-add-story" /></label>
    <label className="grid gap-1 text-sm font-semibold">Hero picture<input type="file" accept="image/jpeg,image/png,image/webp" onChange={(e) => setHero(e.target.files[0] || null)} className="text-sm" data-testid="ind3-add-hero" /></label>
    <div className="text-sm font-semibold">Room pictures (optional)</div>
    <RoomPicker spaces={d.spaces} rows={rows} setRows={setRows} testid="ind3-add-rooms" />
    <VvButton onClick={save} loading={busy} disabled={!f.name.trim() || !hero} data-testid="ind3-add-save">Add InDesign</VvButton>
  </div>;
}

function Card({ c, i, n, canMove, move, open }) {
  return <div className="group relative" data-testid={`ind3-card-${c.id}`}>
    <button type="button" onClick={() => open(c)} className="block w-full overflow-hidden rounded-2xl bg-white/70 text-left" data-testid={`ind3-open-${c.id}`}>
      <img src={media(c.asset_id, "card")} alt={c.title} className="aspect-[4/3] w-full object-cover" />
      <div className="space-y-0.5 p-3"><div className="truncate font-semibold">{c.title}</div>
        <div className="text-xs text-ink/55">{[c.category, c.label, `${c.rooms.length} room picture${c.rooms.length === 1 ? "" : "s"}`, c.hidden_units.length ? `hidden on ${c.hidden_units.length}` : null].filter(Boolean).join(" · ")}</div></div></button>
    {canMove && <div className="absolute right-2 top-2 flex gap-1 opacity-0 transition-opacity group-hover:opacity-100 focus-within:opacity-100">
      {i > 0 && <button type="button" onClick={() => move(i, -1)} className="flex h-9 w-9 items-center justify-center rounded-full bg-white/90" aria-label="Move left" data-testid={`ind3-left-${c.id}`}><ArrowLeft className="h-4 w-4" /></button>}
      {i < n - 1 && <button type="button" onClick={() => move(i, 1)} className="flex h-9 w-9 items-center justify-center rounded-full bg-white/90" aria-label="Move right" data-testid={`ind3-right-${c.id}`}><ArrowRight className="h-4 w-4" /></button>}</div>}
  </div>;
}

function Details({ c, d, onClose, onDone }) {
  const [f, setF] = useState({ title: c.title, category: c.category || "", story: c.story || "" });
  const [rows, setRows] = useState([]);
  const [busy, setBusy] = useState(false);
  const rep = useRef(null);
  const ed = d.can_edit && c.source === d.owner;
  const run = async (fn, ok) => { setBusy(true); try { const r = await fn(); if (ok) toast.success(ok); onDone(); return r; } catch (e) { toast.error(errMsg(e)); } finally { setBusy(false); } };
  const save = () => run(() => api.patch(`/vv/indesigns/${c.id}`, { title: f.title, category: f.category || null, story: f.story }), "Saved");
  const replace = (file) => { const fd = new FormData(); fd.append("file", file); run(() => api.post(`/vv/indesigns/${c.id}/replace`, fd), "Hero replaced").then(onClose); };
  const addRooms = () => { const fd = new FormData(); rows.forEach((r) => { fd.append("files", r.file); fd.append("spaces", d.spaces.find((s) => s.key === r.space)?.name || r.space); }); run(() => api.post(`/vv/indesigns/${c.id}/rooms`, fd), "Room pictures added").then(onClose); };
  const archive = async () => { const r = await run(() => api.post(`/vv/indesigns/${c.id}/archive`, { archived: true })); if (r) { undoToast(`Archived: ${c.title}`, r.data.undo_id, onDone); onClose(); } };
  const hide = (u, hidden) => run(() => api.post(`/vv/indesigns/${c.id}/hide`, { unit_ids: [u], hidden })).then(onClose);
  return <div className="space-y-5" data-testid="ind3-details">
    <img src={media(c.asset_id, "large")} alt={c.title} className="aspect-[4/3] w-full rounded-2xl object-cover" />
    {ed ? <div className="space-y-3">
      <input value={f.title} onChange={(e) => setF({ ...f, title: e.target.value })} className={inp} data-testid="ind3-edit-name" />
      <select value={f.category} onChange={(e) => setF({ ...f, category: e.target.value })} className={inp} data-testid="ind3-edit-category"><option value="">—</option>{d.categories.map((x) => <option key={x}>{x}</option>)}</select>
      <textarea value={f.story} onChange={(e) => setF({ ...f, story: e.target.value })} maxLength={600} className="min-h-[80px] w-full rounded-xl border border-ink/15 bg-white p-3 text-sm" data-testid="ind3-edit-story" />
      <div className="flex flex-wrap gap-2"><VvButton onClick={save} loading={busy} data-testid="ind3-edit-save">Save</VvButton>
        <input ref={rep} type="file" accept="image/jpeg,image/png,image/webp" className="hidden" onChange={(e) => e.target.files[0] && replace(e.target.files[0])} data-testid="ind3-replace-input" />
        <VvQuiet onClick={() => rep.current?.click()} data-testid="ind3-replace"><Upload className="h-4 w-4" />Replace hero</VvQuiet>
        <VvQuiet onClick={archive} data-testid="ind3-archive"><Archive className="h-4 w-4" />Archive</VvQuiet></div>
    </div> : <div><div className="font-serif text-2xl">{c.title}</div><p className="text-sm text-ink/65">{[c.category, c.label].filter(Boolean).join(" · ")}</p>{c.story && <p className="mt-2 text-sm">{c.story}</p>}</div>}
    <div className="space-y-2"><div className="text-sm font-semibold">Room pictures</div>
      {c.rooms.length ? <div className="grid grid-cols-3 gap-2">{c.rooms.map((r, i) => <figure key={r.asset_id + i} className="relative" data-testid={`ind3-room-${i}`}>
        <img src={media(r.asset_id, "thumb")} alt={r.space} className="aspect-[4/3] w-full rounded-lg object-cover" /><figcaption className="truncate text-xs text-ink/60">{r.space}</figcaption>
        {ed && <button type="button" onClick={() => run(() => api.delete(`/vv/indesigns/${c.id}/rooms/${i}`), "Removed").then(onClose)} className="absolute right-1 top-1 flex h-8 w-8 items-center justify-center rounded-full bg-white/90" aria-label="Remove room picture" data-testid={`ind3-room-remove-${i}`}><X className="h-3.5 w-3.5" /></button>}</figure>)}</div>
        : <p className="text-sm text-ink/55">Only the hero picture.</p>}
      {ed && <><RoomPicker spaces={d.spaces} rows={rows} setRows={setRows} testid="ind3-more-rooms" />{rows.length > 0 && <VvButton onClick={addRooms} loading={busy} data-testid="ind3-more-rooms-save">Save room pictures</VvButton>}</>}</div>
    {d.can_edit && d.flats.length > 0 && <div className="space-y-2"><div className="text-sm font-semibold">Show on flats</div>
      <div className="flex flex-wrap gap-1.5">{d.flats.map((u) => { const off = c.hidden_units.includes(u.id); return <button key={u.id} type="button" onClick={() => hide(u.id, !off)} aria-pressed={!off}
        className={cx("min-h-[40px] rounded-full px-3 text-xs font-semibold", off ? "bg-ink/5 text-ink/40 line-through" : "bg-ink text-white")} data-testid={`ind3-flat-${u.id}`}>{u.number}</button>; })}</div></div>}
  </div>;
}

export function InDesigns({ path, owner = "model", title = "InDesigns for this flat", stamp, onChange, collapsible }) {
  const [d, setD] = useState(null);
  const [add, setAdd] = useState(false);
  const [open, setOpen] = useState(null);
  const [show, setShow] = useState(!collapsible);
  const fetch = useCallback(() => api.get("/vv/ind3/settings").then((s) => (s.data.on ? api.get(`${path}/indesigns`).then((r) => setD({ ...r.data, owner })) : setD(null))).catch(() => {}), [path, owner]);  // IND4 step 0: OFF
  useEffect(() => { fetch(); }, [fetch, stamp]);
  useItemsChanged(fetch);
  const load = () => { fetch(); onChange && onChange(); };
  if (!d) return null;
  const own = d.items.filter((c) => c.source === owner);
  const move = (i, k) => { const ids = own.map((c) => c.id); [ids[i], ids[i + k]] = [ids[i + k], ids[i]]; api.put(`${path}/indesigns/order`, { ids }).then((r) => setD({ ...r.data, owner })).catch((e) => toast.error(errMsg(e))); };
  const restore = (c) => api.post(`/vv/indesigns/${c.id}/archive`, { archived: false }).then(() => { toast.success(`Restored: ${c.title}`); load(); }).catch((e) => toast.error(errMsg(e)));
  return <section className="glass mt-10 rounded-[24px] p-6" data-testid={`ind3-${owner}`}>
    <button type="button" onClick={() => collapsible && setShow(!show)} className="flex w-full items-center gap-3 text-left" data-testid={`ind3-${owner}-toggle`}>
      <span className="text-base font-semibold md:text-lg">{title}</span><span className="text-sm text-ink/45" data-testid={`ind3-${owner}-count`}>{d.count} / {d.max}</span>
      {collapsible && <ChevronDown className={cx("ml-auto h-5 w-5 text-ink/50 transition-transform", show && "rotate-180")} />}</button>
    {show && <div className="mt-4 space-y-4">
      <p className="text-sm text-ink/60">Shown first in the meeting's InDesign chapter as "Made for your flat"{owner !== "model" ? " on every flat below" : ""}. Up to {d.max} per flat, counting shared ones.</p>
      {d.can_edit && (d.count < d.max ? <VvButton onClick={() => setAdd(true)} data-testid={`ind3-${owner}-add`}><Upload className="h-4 w-4" />Add InDesign</VvButton>
        : <p className="text-sm font-semibold text-[#7A4B0B]" data-testid={`ind3-${owner}-limit`}>{d.max} InDesigns is the limit for a flat — hide or archive one first</p>)}
      {d.items.length ? <div className="grid grid-cols-2 gap-4 md:grid-cols-4">{d.items.map((c) => { const i = own.indexOf(c); return <Card key={c.id} c={c} i={i} n={own.length} canMove={d.can_edit && i >= 0} move={move} open={setOpen} />; })}</div>
        : <p className="text-sm text-ink/55" data-testid={`ind3-${owner}-empty`}>No InDesigns yet — the meeting shows the standard styles.</p>}
      {d.archived.length > 0 && <div className="space-y-2"><div className="text-sm font-semibold text-ink/60">Archived</div>
        {d.archived.map((c) => <div key={c.id} className="flex items-center gap-3 text-sm" data-testid={`ind3-archived-${c.id}`}><img src={media(c.asset_id, "thumb")} alt="" className="h-10 w-12 rounded-md object-cover" /><span className="flex-1 truncate">{c.title}</span>
          {d.can_edit && <VvQuiet onClick={() => restore(c)} data-testid={`ind3-restore-${c.id}`}><RotateCcw className="h-4 w-4" />Restore</VvQuiet>}</div>)}</div>}
    </div>}
    <Sheet open={add} onOpenChange={setAdd}><SheetContent className="w-full overflow-y-auto sm:max-w-lg"><SheetTitle>Add InDesign</SheetTitle><SheetDescription>JPG, PNG or WebP up to 25 MB.</SheetDescription>
      {add && <div className="mt-4"><AddForm path={path} d={d} onDone={load} onClose={() => setAdd(false)} /></div>}</SheetContent></Sheet>
    <Sheet open={!!open} onOpenChange={(o) => !o && setOpen(null)}><SheetContent className="w-full overflow-y-auto sm:max-w-lg"><SheetTitle>{open?.title}</SheetTitle><SheetDescription>{open?.label}</SheetDescription>
      {open && <div className="mt-4"><Details key={open.id + open.asset_id} c={open} d={d} onClose={() => setOpen(null)} onDone={load} /></div>}</SheetContent></Sheet>
  </section>;
}
