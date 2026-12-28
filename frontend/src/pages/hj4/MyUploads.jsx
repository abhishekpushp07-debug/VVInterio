import { useCallback, useEffect, useState } from "react";
import { toast } from "sonner";
import { Pencil, RotateCcw, Search, Undo2 } from "lucide-react";
import { ItemActions } from "../../components/edit1/ItemActions";
import { api, BASE, errWithRef } from "../../lib/api";
import { CategorySelect, TagChips, emptyTags } from "./chips";

// HJ4 P3: My uploads — search, edit category + tags, Undo this upload / Restore per batch (files are never deleted).
const when = (iso) => new Date(iso).toLocaleString("en-IN", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });

function Editor({ it, cats, vocab, onDone }) {
  const t = it.tags || {};
  const [cat, setCat] = useState(it.category);
  const [tags, setTags] = useState({ ...emptyTags(), room: t.room || [], style: t.style || null, material: t.material || [], placement: t.placement || null, size: t.size || null });
  const save = () => api.patch(`/hj4/items/${it.id}`, { category: cat, tags }).then(() => { toast.success("Saved — the meeting shows it now"); onDone(); }, (e) => toast.error(errWithRef(e, "Couldn't save")));
  return <div className="space-y-3 rounded-2xl bg-white/70 p-3" data-testid={`hj4-edit-${it.id}`}>
    <CategorySelect cats={cats} value={cat} onChange={setCat} testid={`hj4-edit-${it.id}-category`} />
    <TagChips vocab={vocab} tags={tags} onChange={setTags} testid={`hj4-edit-${it.id}-tags`} />
    <button type="button" onClick={save} disabled={!cat} className="min-h-[40px] rounded-full bg-ink px-5 text-sm font-semibold text-white disabled:opacity-40" data-testid={`hj4-edit-${it.id}-save`}>Save</button>
  </div>;
}

export function MyUploads({ cats, vocab, bump }) {
  const [q, setQ] = useState("");
  const [d, setD] = useState(null);
  const [edit, setEdit] = useState(null);
  const load = useCallback(() => api.get("/hj4/uploads", { params: { q } }).then((r) => setD(r.data)).catch(() => {}), [q]);
  useEffect(() => { const t = setTimeout(load, 250); return () => clearTimeout(t); }, [load, bump]);
  const act = (b, what) => api.post(`/hj4/batches/${b.batch}/${what}`).then((r) => { toast.success(r.data.message); load(); }, (e) => toast.error(errWithRef(e, "Couldn't change this upload")));
  const name = (k) => cats.find((c) => c.key === k)?.name || k;
  return <section className="space-y-4" data-testid="hj4-my-uploads">
    <div className="flex flex-wrap items-center gap-3"><h3 className="font-serif text-2xl text-ink">My uploads</h3>
      <label className="glass ml-auto flex min-h-[40px] w-full items-center gap-2 rounded-full px-4 sm:w-72"><Search className="h-4 w-4 text-ink/40" />
        <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search title, brand or category" className="w-full bg-transparent text-sm outline-none" data-testid="hj4-search" /></label></div>
    {d?.batches?.length > 0 && <ul className="space-y-2" data-testid="hj4-batches">
      {d.batches.map((b) => <li key={b.batch} className="glass flex flex-wrap items-center gap-3 rounded-2xl px-4 py-2 text-sm" data-testid={`hj4-batch-${b.batch}`}>
        <span className="text-ink/70">{when(b.at)} · {b.by} · {b.n} {b.n === 1 ? "jewel" : "jewels"}{b.undone ? ` · ${b.undone} undone` : ""}</span>
        {b.undone < b.n && <button type="button" onClick={() => act(b, "undo")} className="ml-auto flex min-h-[36px] items-center gap-1 rounded-full px-3 text-xs font-semibold ring-1 ring-ink/15" data-testid={`hj4-batch-${b.batch}-undo`}><Undo2 className="h-3.5 w-3.5" />Undo this upload</button>}
        {b.undone > 0 && <button type="button" onClick={() => act(b, "restore")} className={`${b.undone < b.n ? "" : "ml-auto"} flex min-h-[36px] items-center gap-1 rounded-full px-3 text-xs font-semibold ring-1 ring-ink/15`} data-testid={`hj4-batch-${b.batch}-restore`}><RotateCcw className="h-3.5 w-3.5" />Restore</button>}
      </li>)}</ul>}
    {d && !d.items.length && <p className="text-sm text-ink/55" data-testid="hj4-uploads-empty">{q ? "No uploads match" : "Nothing uploaded yet"}</p>}
    <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-5" data-testid="hj4-upload-grid">
      {(d?.items || []).map((it) => <div key={it.id} className={`glass space-y-2 rounded-2xl p-2 ${it.undone ? "opacity-50" : ""}`} data-testid={`hj4-upload-${it.id}`}>
        <img src={`${BASE}${it.card}`} alt={it.jewel_title || it.title} className="aspect-square w-full rounded-xl bg-ink/5 object-cover" loading="lazy" />
        <div className="px-1 text-xs"><b className="line-clamp-1 text-ink">{it.jewel_title || it.title}</b>
          <span className="text-ink/55">{name(it.category)} · {it.undone ? "undone" : it.status === "approved" ? "approved" : it.status}</span></div>
        {!it.undone && <ItemActions canEdit name={it.jewel_title || it.title || "this jewel"} testid={`hj4-upload-${it.id}`} usage={`/vv/usage/jewel/${it.id}`}
          btnClass="flex min-h-[36px] items-center gap-1 px-1 text-xs font-semibold text-ink/60" onEdit={() => setEdit(edit === it.id ? null : it.id)}
          onDelete={() => api.post(`/hj4/items/${it.id}/delete`).then((r) => { load(); return r; })} onUndo={() => api.post(`/hj4/items/${it.id}/restore`).then(load)} />}
        {it.undone?.one && <button type="button" onClick={() => api.post(`/hj4/items/${it.id}/restore`).then(() => { toast.success("Restored"); load(); }, (e) => toast.error(errWithRef(e, "Couldn't restore")))} className="flex min-h-[36px] items-center gap-1 px-1 text-xs font-semibold text-ink/60" data-testid={`hj4-upload-${it.id}-restore`}><RotateCcw className="h-3.5 w-3.5" />Restore</button>}
        {edit === it.id && <Editor it={it} cats={cats} vocab={vocab} onDone={() => { setEdit(null); load(); }} />}
      </div>)}
    </div>
  </section>;
}
