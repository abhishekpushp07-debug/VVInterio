import { useState } from "react";
import { toast } from "sonner";
import { AlertTriangle, Check, ExternalLink, Loader2, X } from "lucide-react";
import { api, BASE, errWithRef } from "../../lib/api";
import { CategorySelect, Palette, TagChips, emptyTags } from "./chips";

// HJ4 P1: checked pictures waiting to be saved — category (pre-guessed, required), tag chips, auto palette, optional title and brand.
export function newPicture(file, check) {
  return { key: `${file.name}-${file.size}-${Math.random().toString(36).slice(2, 7)}`, file, url: URL.createObjectURL(file), check,
    category: check.category || null, tags: emptyTags(), title: check.title || "", brand: "", keepNear: false, result: null };
}

function Result({ r }) {
  if (!r) return null;
  if (r.error) return <p className="text-xs text-red-700" data-testid="hj4-pic-error">{r.error}</p>;
  if (r.skipped) return <p className="flex items-center gap-1 text-xs text-ink/70" data-testid="hj4-pic-skipped">Already in Home Jewels ·
    <a href={`${BASE}${r.item?.large || r.item?.card}`} target="_blank" rel="noreferrer" className="inline-flex items-center gap-0.5 font-semibold underline" data-testid="hj4-pic-open">Open<ExternalLink className="h-3 w-3" /></a></p>;
  if (r.near) return <p className="flex items-center gap-1 text-xs text-amber-800" data-testid="hj4-pic-near"><AlertTriangle className="h-3.5 w-3.5" />Looks like a jewel already in Home Jewels</p>;
  return <p className="flex items-center gap-1 text-xs font-semibold text-emerald-800" data-testid="hj4-pic-added"><Check className="h-3.5 w-3.5" />
    Added · {r.added.status === "approved" ? "approved" : "ready for the Owner"}{r.small ? " · small picture" : ""}</p>;
}

function PictureCard({ p, i, cats, vocab, set, drop }) {
  const c = p.check;
  const done = p.result?.added || p.result?.skipped;
  return <article className={`glass grid gap-4 rounded-[22px] p-4 sm:grid-cols-[180px_1fr] ${done ? "opacity-70" : ""}`} data-testid={`hj4-pic-${i}`}>
    <div className="relative">
      <img src={p.url} alt={p.title || p.file.name} className="aspect-square w-full rounded-2xl bg-ink/5 object-cover" />
      {!done && <button type="button" onClick={drop} className="absolute right-2 top-2 flex h-8 w-8 items-center justify-center rounded-full bg-black/55 text-white" aria-label="Remove" data-testid={`hj4-pic-${i}-remove`}><X className="h-4 w-4" /></button>}
    </div>
    <div className="min-w-0 space-y-3">
      <div className="flex flex-wrap items-center gap-2 text-xs text-ink/55">
        <span className="truncate font-semibold text-ink" data-testid={`hj4-pic-${i}-name`}>{p.file.name}</span>
        <span>{c.width}×{c.height}</span>
        {c.small && <span className="rounded-full bg-amber-100 px-2 py-0.5 font-semibold text-amber-900" data-testid={`hj4-pic-${i}-small`}>Small picture — fine, but sharper is better</span>}
        <Palette colours={c.palette} testid={`hj4-pic-${i}-palette`} />
      </div>
      {c.duplicate && !p.result && <p className="flex items-center gap-1 text-xs text-ink/70" data-testid={`hj4-pic-${i}-dupe`}>Already in Home Jewels ·
        <a href={`${BASE}${c.duplicate_item?.large || c.duplicate_item?.card}`} target="_blank" rel="noreferrer" className="inline-flex items-center gap-0.5 font-semibold underline" data-testid={`hj4-pic-${i}-open`}>Open<ExternalLink className="h-3 w-3" /></a> · not added again</p>}
      {c.near && !p.result?.added && <label className="flex items-center gap-2 text-xs text-amber-800" data-testid={`hj4-pic-${i}-near`}>
        <input type="checkbox" checked={p.keepNear} onChange={(e) => set({ keepNear: e.target.checked })} data-testid={`hj4-pic-${i}-keep`} />Looks like one already in Home Jewels · Keep anyway</label>}
      <div className="grid gap-2 sm:grid-cols-[1fr_1fr_1fr]">
        <CategorySelect cats={cats} value={p.category} onChange={(v) => set({ category: v })} testid={`hj4-pic-${i}-category`} />
        <input value={p.title} onChange={(e) => set({ title: e.target.value })} maxLength={80} placeholder="Title (optional)" className="glass min-h-[40px] rounded-full px-4 text-sm" data-testid={`hj4-pic-${i}-title`} />
        <input value={p.brand} onChange={(e) => set({ brand: e.target.value })} maxLength={80} placeholder="Source or brand (optional)" className="glass min-h-[40px] rounded-full px-4 text-sm" data-testid={`hj4-pic-${i}-brand`} />
      </div>
      <TagChips vocab={vocab} tags={p.tags} onChange={(t) => set({ tags: t })} testid={`hj4-pic-${i}-tags`} />
      <Result r={p.result} />
    </div>
  </article>;
}

export function PictureList({ pics, setPics, cats, vocab, batch, onSaved }) {
  const [busy, setBusy] = useState(false);
  const todo = pics.filter((p) => !p.result?.added && !p.result?.skipped && !p.check.duplicate);
  const missing = todo.filter((p) => !p.category).length;
  const setAll = (category) => setPics((ps) => ps.map((p) => (p.result?.added ? p : { ...p, category })));
  const save = async () => {
    setBusy(true);
    let added = 0;
    for (const p of todo) {
      const fd = new FormData();
      fd.append("file", p.file); fd.append("category", p.category); fd.append("tags", JSON.stringify(p.tags));
      fd.append("title", p.title); fd.append("brand", p.brand); fd.append("batch", batch); fd.append("keep_near", p.keepNear ? "true" : "false");
      let result;
      try { result = (await api.post("/hj4/pictures", fd, { timeout: 120000 })).data; } catch (e) { result = { error: errWithRef(e, "Couldn't save this picture") }; }
      if (result.added) added += 1;
      setPics((ps) => ps.map((x) => (x.key === p.key ? { ...x, result } : x)));
    }
    setBusy(false);
    if (added) onSaved(added);
    else toast.message("Nothing new was added");
  };
  if (!pics.length) return null;
  return <section className="space-y-4" data-testid="hj4-pictures">
    <div className="flex flex-wrap items-center gap-3">
      <h3 className="font-serif text-2xl text-ink">Pictures</h3>
      <div className="w-56"><CategorySelect cats={cats} value={null} onChange={setAll} testid="hj4-set-all-category" /></div>
      <span className="text-xs text-ink/50">sets the category for all</span>
    </div>
    {pics.map((p, i) => <PictureCard key={p.key} p={p} i={i} cats={cats} vocab={vocab} set={(v) => setPics((ps) => ps.map((x) => (x.key === p.key ? { ...x, ...v } : x)))} drop={() => setPics((ps) => ps.filter((x) => x.key !== p.key))} />)}
    {todo.length > 0 && <div className="sticky bottom-4 z-20 flex flex-wrap items-center gap-3 rounded-full bg-ink px-5 py-3 text-white shadow-lg">
      <span className="text-sm" data-testid="hj4-save-summary">{todo.length} to save{missing ? ` · ${missing} need a category` : ""}</span>
      <button type="button" disabled={busy || missing > 0} onClick={save} className="ml-auto flex min-h-[44px] items-center gap-2 rounded-full bg-white px-5 text-sm font-semibold text-ink disabled:opacity-50" data-testid="hj4-save">
        {busy && <Loader2 className="h-4 w-4 animate-spin" />}Save {todo.length} to Home Jewels</button>
    </div>}
  </section>;
}
