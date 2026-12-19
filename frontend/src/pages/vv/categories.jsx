import { useState } from "react";
import { ArrowDown, ArrowUp, CheckSquare, Plus, Trash2 } from "lucide-react";
import { toast } from "sonner";
import { api, errMsg } from "../../lib/api";
import { AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent, AlertDialogDescription, AlertDialogFooter, AlertDialogTitle } from "../../components/ui/alert-dialog";
import { Switch } from "../../components/ui/switch";
import { AddPictures } from "./patterns";
import { PdfDrop } from "./pdfDrop";
import { ArchivedProducts, BulkBar, ProductGrid, ProductSheet } from "./productParts";
import { InlineName, VvButton, VvQuiet, cx } from "./kit";
import { plural } from "../../components/TrashButton";

/* "Add product categories": the space's suggestions as toggles (on) + "Add another" */
export function AddCategories({ suggestions, existing, onAdd, testid }) {
  const have = new Set(existing.map((x) => x.toLowerCase()));
  const [open, setOpen] = useState(false);
  const [list, setList] = useState([]);
  const [on, setOn] = useState(new Set());
  const [extra, setExtra] = useState("");
  const start = () => { const s = suggestions.filter((x) => !have.has(x.toLowerCase())); setList(s); setOn(new Set(s)); setOpen(true); };
  const more = (e) => { e.preventDefault(); const n = extra.trim(); if (!n) return; if (!list.includes(n)) setList([...list, n]); setOn(new Set([...on, n])); setExtra(""); };
  const save = async () => { if (await onAdd(list.filter((x) => on.has(x)))) setOpen(false); };
  if (!open) return <VvQuiet onClick={start} className="min-h-[36px] px-3 text-xs" data-testid={testid}><Plus className="h-3.5 w-3.5" />Add product categories</VvQuiet>;
  return <div className="glass w-full rounded-2xl p-4" data-testid={`${testid}-panel`}>
    <div className="flex flex-wrap gap-1.5">{list.map((x) => <button key={x} onClick={() => setOn((s) => { const n = new Set(s); n.has(x) ? n.delete(x) : n.add(x); return n; })} data-on={on.has(x)}
      className="vv-chip rounded-full px-3 py-1.5 text-xs font-semibold" data-testid={`${testid}-chip-${x}`}>{x}</button>)}</div>
    <form onSubmit={more} className="mt-3 flex gap-2"><input value={extra} onChange={(e) => setExtra(e.target.value)} maxLength={60} placeholder="Add another, e.g. Trophy cabinet"
      className="glass min-h-[40px] min-w-0 flex-1 rounded-2xl px-4 text-sm text-ink" data-testid={`${testid}-other`} /><VvQuiet type="submit" data-testid={`${testid}-other-add`}>Add</VvQuiet></form>
    <div className="mt-3 flex gap-2"><VvButton onClick={save} disabled={!on.size} data-testid={`${testid}-save`}>Add {on.size || ""}</VvButton><VvQuiet onClick={() => setOpen(false)} data-testid={`${testid}-cancel`}>Cancel</VvQuiet></div>
  </div>;
}

function Head({ c, i, n, canEdit, onMove, reload, onPick, picking, pdf }) {
  const [ask, setAsk] = useState(false);
  const patch = async (body, ok) => { try { await api.patch(`/vv/categories/${c.id}`, body); toast.success(ok); reload(); return true; } catch (e) { toast.error(errMsg(e)); return false; } };
  const remove = async () => { try { const r = await api.delete(`/vv/categories/${c.id}`); toast.success(`${r.data.removed} removed — Undo in Recent changes`); reload(); } catch (e) { toast.error(errMsg(e)); } };
  const t = c.name;
  return <div className="mb-2.5 flex flex-wrap items-center gap-x-3 gap-y-2">
    <InlineName value={c.name} canEdit={canEdit} onSave={(name) => patch({ name }, "Renamed")} className="text-sm font-semibold" testid={`vv-prod-cat-${t}`} />
    <span className={cx("text-xs font-semibold", c.count < c.min ? "vv-text" : "text-ink/45")} data-testid={`vv-prod-cat-count-${t}`}>{c.count} / {c.max}</span>
    {c.allow_several && !canEdit && <span className="rounded-full bg-white/70 px-2 py-0.5 text-[10px] font-semibold" data-testid={`vv-prod-several-badge-${t}`}>Allow several</span>}
    {canEdit && <span className="ml-auto flex flex-wrap items-center gap-1.5">
      <label className="mr-1 flex items-center gap-1.5 text-[11px] font-semibold text-ink/60">Allow several<Switch checked={c.allow_several} onCheckedChange={(v) => patch({ allow_several: v }, v ? "Allow several on" : "Allow several off")} data-testid={`vv-prod-several-${t}`} /></label>
      <button disabled={!i} onClick={() => onMove(-1)} className="grid h-8 w-8 place-items-center rounded-full bg-white/70 disabled:opacity-30" aria-label="Move up" data-testid={`vv-prod-up-${t}`}><ArrowUp className="h-3.5 w-3.5" /></button>
      <button disabled={i === n - 1} onClick={() => onMove(1)} className="grid h-8 w-8 place-items-center rounded-full bg-white/70 disabled:opacity-30" aria-label="Move down" data-testid={`vv-prod-down-${t}`}><ArrowDown className="h-3.5 w-3.5" /></button>
      {c.count > 0 && <VvQuiet onClick={onPick} className={cx("min-h-[36px] px-3 text-xs", picking && "vv-tab-on")} data-testid={`vv-prod-select-${t}`}><CheckSquare className="h-3.5 w-3.5" />{picking ? "Done" : "Select"}</VvQuiet>}
      {c.count < c.max && pdf && <PdfDrop mid={pdf.mid} target="products" spaceId={pdf.spaceId} catId={c.id} testid={`vv-prod-pdf-${t}`} />}
      {c.count < c.max && <AddPictures path={`/vv/categories/${c.id}/products`} onDone={reload} testid={`vv-prod-upload-${t}`} label="Add products" />}
      <button onClick={() => setAsk(true)} className="grid h-8 w-8 place-items-center rounded-full bg-white/70 text-ink/60" aria-label="Remove category" data-testid={`vv-prod-remove-${t}`}><Trash2 className="h-3.5 w-3.5" /></button>
    </span>}
    <AlertDialog open={ask} onOpenChange={setAsk}><AlertDialogContent className="vv" data-testid="vv-prod-remove-dialog">
      <AlertDialogTitle>Remove {c.name}{c.count ? ` and its ${plural(c.count, "product")}` : ""}?</AlertDialogTitle>
      <AlertDialogDescription>{c.count ? "The products are archived; Undo in Recent changes for 30 days." : "You can undo this in Recent changes."}</AlertDialogDescription>
      <AlertDialogFooter><AlertDialogCancel data-testid="vv-prod-remove-cancel">Keep</AlertDialogCancel><AlertDialogAction onClick={remove} data-testid="vv-prod-remove-confirm">Remove</AlertDialogAction></AlertDialogFooter>
    </AlertDialogContent></AlertDialog>
  </div>;
}

/* One category: header (rename, count, Allow several, order, select, add, remove), bulk bar, lazy grid, archived, details sheet */
export function CategoryBlock({ c, i, n, canEdit, owner = "model", space, flats, onMove, reload, pdf }) {
  const [picking, setPicking] = useState(false);
  const [picked, setPicked] = useState(new Set());
  const [open, setOpen] = useState(null);
  const pick = (id) => setPicked((s) => { const x = new Set(s); x.has(id) ? x.delete(id) : x.add(id); return x; });
  const own = c.items.filter((x) => x.source === owner);
  const stop = () => { setPicking(false); setPicked(new Set()); };
  const cur = open && (c.items.find((x) => x.id === open.id) || open);
  return <div id={`vv-target-cat-${c.id}`} className="rounded-2xl border border-forest/10 bg-white/40 p-4" data-testid={`vv-prod-block-${c.name}`}>
    <Head c={c} i={i} n={n} canEdit={canEdit} onMove={onMove} reload={reload} pdf={pdf} picking={picking} onPick={() => (picking ? stop() : setPicking(true))} />
    {picking && <BulkBar ids={new Set([...picked].filter((id) => own.some((x) => x.id === id)))} onCancel={stop} onDone={() => { stop(); reload(); }} />}
    {c.items.length ? <ProductGrid items={c.items} owner={owner} picking={picking} picked={picked} onPick={pick} open={setOpen} /> : <p className="text-xs text-ink/40">No products yet — min {c.min}</p>}
    <ArchivedProducts items={c.archived} canEdit={canEdit} onDone={reload} />
    {cur && <ProductSheet key={cur.id + cur.asset_id} c={cur} cat={c} space={space} flats={flats} canEdit={canEdit} owner={owner}
      onMark={owner === "model" ? (iid) => api.put(`/vv/categories/${c.id}/default`, { item_id: iid }) : null} onClose={() => setOpen(null)} onDone={reload} />}
  </div>;
}

export async function saveOrder(cats, i, d, reload) {
  const ids = cats.map((x) => x.id);
  const j = i + d;
  if (j < 0 || j >= ids.length) return;
  [ids[i], ids[j]] = [ids[j], ids[i]];
  try { await api.put("/vv/categories/order", { ids }); reload(); } catch (e) { toast.error(errMsg(e)); }
}
