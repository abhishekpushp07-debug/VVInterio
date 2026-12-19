import { useEffect, useRef, useState } from "react";
import { Archive, Info, RotateCcw } from "lucide-react";
import { toast } from "sonner";
import { ItemActions } from "./fix1Parts";
import { api, errMsg, media } from "../../lib/api";
import { Sheet, SheetContent, SheetTitle, SheetDescription } from "../../components/ui/sheet";
import { Switch } from "../../components/ui/switch";
import { VvButton, VvQuiet, cx } from "./kit";
import { UsedIn } from "./copy1";
import { plural } from "../../components/TrashButton";

const STEP = 24;
const field = "glass min-h-[44px] rounded-2xl px-4 text-sm text-ink";

function Card({ c, owner, picking, picked, onPick, open }) {
  return <div><div className={cx("group relative aspect-square overflow-hidden rounded-2xl bg-paper-2 [content-visibility:auto]", picked && "ring-2 ring-[var(--vv-red,#9b1c2c)]")} data-testid={`vv-product-${c.id}`}>
    <img src={media(c.asset_id, "thumb")} alt={c.name || "Product"} loading="lazy" decoding="async" className="h-full w-full object-cover transition-transform duration-500 group-hover:scale-[1.03]" />
    {picking && c.source === owner && <button onClick={() => onPick(c.id)} className="absolute inset-0" aria-label="Select" data-testid={`vv-product-check-${c.id}`}>
      <span className={cx("absolute left-2 top-2 grid h-6 w-6 place-items-center rounded-full border-2 border-white text-[11px] font-bold text-white shadow", picked ? "vv-btn" : "bg-black/25")}>{picked ? "✓" : ""}</span></button>}
    {c.default && <span className="vv-btn absolute bottom-2 left-2 whitespace-nowrap rounded-full px-2 py-0.5 text-[10px] font-semibold !shadow-none" data-testid={`vv-product-default-${c.id}`}>{c.first ? "First product" : "In walkthrough"}</span>}
    {c.source !== owner && <span className={cx("absolute left-2 max-w-[calc(100%-1rem)] truncate whitespace-nowrap rounded-full bg-white/90 px-1.5 py-0.5 text-[10px] font-semibold text-ink/70", c.default ? "top-2 max-w-[calc(100%-3.25rem)]" : "bottom-2")} data-testid={`vv-product-source-${c.id}`}>{c.label}</span>}
    {!picking && <button onClick={() => open(c)} className="absolute right-2 top-2 grid h-8 w-8 place-items-center rounded-full bg-white/90 text-ink/70 shadow-sm transition-transform hover:scale-105" aria-label="Details" data-testid={`vv-product-info-${c.id}`}><Info className="h-4 w-4" /></button>}
  </div>
    {!picking && c.source === owner && <ItemActions c={c} kind="product" open={open} />}</div>;
}

/* Image-only cards that render in steps of 24 as you scroll (100 per category stays quick) */
export function ProductGrid({ items, owner = "model", picking, picked, onPick, open }) {
  const [n, setN] = useState(STEP);
  const end = useRef();
  useEffect(() => {
    if (n >= items.length || !end.current) return undefined;
    const io = new IntersectionObserver((e) => e[0].isIntersecting && setN((x) => x + STEP), { rootMargin: "400px" });
    io.observe(end.current);
    return () => io.disconnect();
  }, [n, items.length]);
  return <div className="grid grid-cols-3 gap-2.5 sm:grid-cols-5 xl:grid-cols-6">
    {items.slice(0, n).map((c) => <Card key={c.id} c={c} owner={owner} picking={picking} picked={picked?.has(c.id)} onPick={onPick} open={open} />)}
    {n < items.length && <div ref={end} className="col-span-full h-6" data-testid="vv-product-more" />}
  </div>;
}

export function ArchivedProducts({ items, canEdit, onDone }) {
  const [show, setShow] = useState(false);
  if (!items?.length) return null;
  const restore = async (c) => { try { await api.post(`/vv/products/${c.id}/archive`, { archived: false }); toast.success("Restored"); onDone(); } catch (e) { toast.error(errMsg(e)); } };
  return <div className="mt-3">
    <button onClick={() => setShow(!show)} className="text-xs font-semibold text-ink/50" data-testid="vv-prod-archived-toggle">Archived ({items.length})</button>
    {show && <div className="mt-2 flex flex-wrap gap-2">{items.map((c) => <div key={c.id} className="relative h-20 w-20 overflow-hidden rounded-xl opacity-70" data-testid={`vv-prod-archived-${c.id}`}>
      <img src={media(c.asset_id, "thumb")} alt="" loading="lazy" className="h-full w-full object-cover grayscale" />
      {canEdit && <button onClick={() => restore(c)} className="absolute inset-x-1 bottom-1 flex items-center justify-center gap-1 rounded-full bg-white/95 py-0.5 text-[10px] font-semibold" data-testid={`vv-prod-restore-${c.id}`}><RotateCcw className="h-3 w-3" />Restore</button>}
    </div>)}</div>}
  </div>;
}

const num = (v) => (v === "" || v === null || v === undefined ? null : Number(v));
const SIZE = [["w", "W"], ["d", "D"], ["h", "H"]];

export function BulkBar({ ids, onDone, onCancel }) {
  const [v, setV] = useState({ material: "", finish: "", notes: "", w: "", d: "", h: "" });
  const set = (k) => (e) => setV({ ...v, [k]: e.target.value });
  const apply = async () => {
    const body = Object.fromEntries(Object.entries(v).filter(([, x]) => String(x).trim() !== "").map(([k, x]) => [k, ["w", "d", "h"].includes(k) ? num(x) : x]));
    if (!Object.keys(body).length) { toast.error("Fill at least one field"); return; }
    try { await api.post("/vv/products/bulk", { ids: [...ids], set: body }); toast.success(`${plural(ids.size, "product")} updated`); onDone(); } catch (e) { toast.error(errMsg(e)); }
  };
  return <div className="vv-tint mb-3 grid gap-2 rounded-2xl border p-3 sm:grid-cols-[repeat(6,minmax(0,1fr))_auto]" data-testid="vv-bulk-bar">
    {["material", "finish", "notes"].map((k) => <input key={k} value={v[k]} onChange={set(k)} placeholder={k[0].toUpperCase() + k.slice(1)} className={field} data-testid={`vv-bulk-${k}`} />)}
    {SIZE.map(([k, l]) => <input key={k} value={v[k]} onChange={set(k)} type="number" min="0" placeholder={`${l} cm`} className={field} data-testid={`vv-bulk-${k}`} />)}
    <div className="flex gap-2"><VvButton onClick={apply} disabled={!ids.size} data-testid="vv-bulk-apply">Apply to {ids.size}</VvButton><VvQuiet onClick={onCancel} data-testid="vv-bulk-cancel">Cancel</VvQuiet></div>
  </div>;
}

export function ProductSheet({ c, cat, space, flats, canEdit, owner = "model", onMark, onClose, onDone }) {
  const shared = c.source !== owner;
  const [v, setV] = useState({ name: c.name, w: c.w ?? "", d: c.d ?? "", h: c.h ?? "", material: c.material, finish: c.finish, notes: c.notes, brand: c.brand });
  const [hidden, setHidden] = useState(new Set(c.hidden_units));
  const ref = useRef();
  const set = (k) => (e) => setV({ ...v, [k]: e.target.value });
  const run = async (fn, ok) => { try { await fn(); if (ok) toast.success(ok); onDone(); } catch (e) { toast.error(errMsg(e)); } };
  const save = (e) => { e.preventDefault(); run(() => api.patch(`/vv/products/${c.id}`, { ...v, w: num(v.w), d: num(v.d), h: num(v.h) }), "Saved"); };
  const flip = (u, on) => run(() => api.post(`/vv/products/${c.id}/hide`, { unit_ids: [u.id], hidden: !on }).then(() => setHidden((s) => { const n = new Set(s); on ? n.delete(u.id) : n.add(u.id); return n; })));
  const replace = (f) => { if (!f) return; const fd = new FormData(); fd.append("file", f); run(() => api.post(`/vv/products/${c.id}/replace`, fd), "Picture replaced"); };
  const edit = canEdit && !shared;
  return <Sheet open onOpenChange={(o) => !o && onClose()}>
    <SheetContent className="vv w-full overflow-y-auto sm:max-w-md" data-testid="vv-product-sheet">
      <img src={media(c.asset_id, "card")} alt="" className="mb-4 mt-6 aspect-[4/3] w-full rounded-2xl object-cover" data-testid="vv-product-sheet-img" />
      <SheetTitle className="text-base font-semibold" data-testid="vv-product-sheet-title">{c.name || cat?.name}</SheetTitle>
      <SheetDescription data-testid="vv-product-sheet-meta">{[space?.name, cat?.name, c.label].filter(Boolean).join(" · ")}</SheetDescription>
      {c.from_pdf && <p className="mt-1 text-xs font-semibold text-ink/55" data-testid="vv-product-from-pdf">From {c.from_pdf}</p>}
      <UsedIn id={c.id} canEdit={canEdit} onMoved={onDone} />
      {c.size_ft && <p className="mt-3 text-sm font-semibold" data-testid="vv-product-size-ft">{[c.w, c.d, c.h].map((x) => x ?? "–").join(" × ")} cm · {c.size_ft}</p>}
      {shared && <p className="vv-tint mt-4 rounded-2xl border px-4 py-3 text-xs font-semibold" data-testid="vv-product-shared-note">{c.label} — edit it on the {c.source === "tower" ? "tower page" : "project page"}</p>}
      {edit ? <form className="mt-4 grid gap-3" onSubmit={save}>
        <input value={v.name} onChange={set("name")} placeholder="Name, e.g. Aria 3-seater" maxLength={120} className={field} data-testid="vv-product-name" />
        <div className="grid grid-cols-3 gap-2">{SIZE.map(([k, l]) => <label key={k} className="text-[11px] font-semibold text-ink/55">{l} cm
          <input value={v[k]} onChange={set(k)} type="number" min="0" step="0.1" className={cx(field, "mt-1 w-full")} data-testid={`vv-product-${k}`} /></label>)}</div>
        <div className="grid grid-cols-2 gap-2">{[["material", "Material"], ["finish", "Finish"]].map(([k, l]) => <label key={k} className="text-[11px] font-semibold text-ink/55">{l}
          <input value={v[k]} onChange={set(k)} maxLength={80} className={cx(field, "mt-1 w-full")} data-testid={`vv-product-${k}`} /></label>)}</div>
        <label className="text-[11px] font-semibold text-ink/55">Notes<textarea value={v.notes} onChange={set("notes")} rows={3} maxLength={1000} className="glass mt-1 w-full rounded-2xl p-4 text-sm text-ink" data-testid="vv-product-notes" /></label>
        <label className="text-[11px] font-semibold text-ink/55">Brand / source (optional)<input value={v.brand} onChange={set("brand")} maxLength={120} className={cx(field, "mt-1 w-full")} data-testid="vv-product-brand" /></label>
        <VvButton type="submit" className="justify-self-start" data-testid="vv-product-save">Save</VvButton>
      </form> : <dl className="mt-4 grid grid-cols-[auto_1fr] gap-x-4 gap-y-1.5 text-sm" data-testid="vv-product-ro">
        {[["Material", c.material], ["Finish", c.finish], ["Notes", c.notes], ["Source", c.brand]].filter(([, x]) => x).flatMap(([k, x]) => [<dt key={k} className="text-ink/50">{k}</dt>, <dd key={`${k}v`}>{x}</dd>])}
        {![c.material, c.finish, c.notes, c.brand, c.size_ft].some(Boolean) && <p className="col-span-2 text-ink/45" data-testid="vv-product-ro-empty">No details yet</p>}
      </dl>}
      {canEdit && <div className="mt-6 space-y-4 border-t border-forest/10 pt-5">
        {onMark && <label className="flex items-center justify-between text-sm font-semibold">In walkthrough<Switch checked={c.default && !c.first} onCheckedChange={(on) => run(() => onMark(on ? c.id : null))} data-testid="vv-product-default-switch" /></label>}
        {!shared && <div className="flex flex-wrap gap-2">
          <input ref={ref} type="file" accept="image/jpeg,image/png,image/webp" className="hidden" onChange={(e) => replace(e.target.files[0])} data-testid="vv-product-replace-file" />
          <VvQuiet onClick={() => ref.current.click()} data-testid="vv-product-replace">Replace picture</VvQuiet>
          <VvQuiet onClick={() => run(() => api.post(`/vv/products/${c.id}/archive`, { archived: true }), "Archived").then(onClose)} data-testid="vv-product-archive"><Archive className="h-4 w-4" />Archive</VvQuiet>
        </div>}
        {!!flats?.length && <div><div className="mb-2 text-xs font-semibold text-ink/55">Show on flats</div>
          <div className="flex flex-wrap gap-1.5">{flats.map((u) => <button key={u.id} onClick={() => flip(u, hidden.has(u.id))} data-on={!hidden.has(u.id)} className="vv-chip rounded-full px-3 py-1 text-xs font-semibold" data-testid={`vv-product-flat-${u.number}`}>{u.number}</button>)}</div></div>}
      </div>}
    </SheetContent>
  </Sheet>;
}
