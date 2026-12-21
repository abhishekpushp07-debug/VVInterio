import { useEffect, useRef, useState } from "react";
import { ArrowLeft, Sparkles, Undo2 } from "lucide-react";
import { toast } from "sonner";
import { api, BASE, errWithRef } from "../../lib/api";

// DRM1 P10–P12 — the in-meeting review sheet of a PDF upload: page pictures with product boxes, each product's title / category / room, untick, box adjust + Undo.
const sel = "min-h-[36px] w-full rounded-lg bg-white px-2 text-sm text-ink ring-1 ring-ink/15 focus:outline-none focus:ring-2 focus:ring-[#5AB4E5]/50";

function Page({ g, pick, setPick, onBox }) {
  const ref = useRef(null);
  const [drag, setDrag] = useState(null);
  const at = (e) => { const r = ref.current.getBoundingClientRect(); return [Math.min(Math.max((e.clientX - r.left) / r.width, 0), 1), Math.min(Math.max((e.clientY - r.top) / r.height, 0), 1)]; };
  const drawing = pick && g.items.some((i) => i.id === pick);
  return <div ref={ref} className={`relative overflow-hidden rounded-xl bg-paper-2 ring-1 ring-ink/10 ${drawing ? "cursor-crosshair" : ""}`} data-testid={`drm1-review-page-${g.page}`}
    onPointerDown={(e) => { if (!drawing) return; e.preventDefault(); const p = at(e); setDrag([...p, ...p]); }}
    onPointerMove={(e) => drag && setDrag(([x, y]) => [x, y, ...at(e)])}
    onPointerUp={() => { if (!drag) return; const [a, b, c, d] = drag; setDrag(null); onBox(pick, [Math.min(a, c), Math.min(b, d), Math.max(a, c), Math.max(b, d)]); }}>
    {g.image ? <img src={`${BASE}${g.image}`} alt={`Page ${g.page}`} draggable={false} className="block w-full select-none" /> : <div className="aspect-[3/4]" />}
    {g.items.filter((i) => i.pbox).map((i) => <button key={i.id} type="button" onClick={(e) => { e.stopPropagation(); setPick(i.id); }} aria-label={`Select ${i.title || "product"}`}
      className={`absolute rounded-sm ring-2 transition-colors ${pick === i.id ? "bg-[#5AB4E5]/20 ring-[#5AB4E5]" : i.on ? "ring-ink/60" : "ring-ink/20"}`}
      style={{ left: `${i.pbox[0] * 100}%`, top: `${i.pbox[1] * 100}%`, width: `${(i.pbox[2] - i.pbox[0]) * 100}%`, height: `${(i.pbox[3] - i.pbox[1]) * 100}%` }} />)}
    {drag && <div className="pointer-events-none absolute border-2 border-dashed border-[#5AB4E5] bg-[#5AB4E5]/15" style={{ left: `${Math.min(drag[0], drag[2]) * 100}%`, top: `${Math.min(drag[1], drag[3]) * 100}%`, width: `${Math.abs(drag[2] - drag[0]) * 100}%`, height: `${Math.abs(drag[3] - drag[1]) * 100}%` }} />}
    <span className="absolute left-2 top-2 rounded-full bg-white/90 px-2 py-0.5 text-[11px] font-semibold text-ink">p.{g.page}</span>
  </div>;
}

function Item({ it, d, pick, setPick, save, undo }) {
  const [title, setTitle] = useState(it.title);
  useEffect(() => setTitle(it.title), [it.title]);
  const done = it.status === "added";
  return <li className={`grid grid-cols-[64px_1fr] gap-3 rounded-2xl p-3 ring-1 transition-colors ${pick === it.id ? "bg-[#5AB4E5]/10 ring-[#5AB4E5]" : "bg-white ring-ink/10"} ${!it.on && !done ? "opacity-60" : ""}`} data-testid={`drm1-review-item-${it.id}`}>
    <button type="button" onClick={() => setPick(pick === it.id ? null : it.id)} className="relative h-16 w-16 overflow-hidden rounded-lg bg-paper-2" aria-label="Adjust its box on the page" data-testid={`drm1-review-item-pick-${it.id}`}>
      <img src={`${BASE}${it.thumb}?v=${(it.pbox || []).join(",")}`} alt="" className="h-full w-full object-cover" /></button>
    <div className="min-w-0 space-y-2">
      <div className="flex items-center gap-2">
        {!done && <input type="checkbox" checked={it.on} onChange={(e) => save(it.id, { on: e.target.checked })} className="h-5 w-5 accent-[#1F1A14]" aria-label="Include this product" data-testid={`drm1-review-item-on-${it.id}`} />}
        <input value={title} disabled={done} onChange={(e) => setTitle(e.target.value)} onBlur={() => title !== it.title && save(it.id, { title })} maxLength={120} placeholder="Name"
          className="min-h-[36px] min-w-0 flex-1 rounded-lg bg-paper px-2.5 text-sm text-ink ring-1 ring-ink/10 focus:outline-none focus:ring-2 focus:ring-[#5AB4E5]/50" data-testid={`drm1-review-item-title-${it.id}`} />
        {it.review && <span className="shrink-0 rounded-full bg-[#8A4F0E]/12 px-2 py-0.5 text-[10px] font-semibold text-[#8A4F0E]" data-testid={`drm1-review-item-needs-${it.id}`}>Needs review</span>}
        {done && <span className="shrink-0 rounded-full bg-ink px-2 py-0.5 text-[10px] font-semibold text-white">Added</span>}
      </div>
      <div className="grid gap-2 sm:grid-cols-2">
        <select value={it.category || ""} disabled={done} onChange={(e) => save(it.id, { category: e.target.value })} className={sel} aria-label="Category" data-testid={`drm1-review-item-cat-${it.id}`}>
          <option value="">Choose a category…</option>{d.categories.map((c) => <option key={c.key} value={c.key}>{c.label}</option>)}</select>
        <select value={it.room_id} disabled={done} onChange={(e) => save(it.id, { room_id: e.target.value })} className={sel} aria-label="Room" data-testid={`drm1-review-item-room-${it.id}`}>
          {d.rooms.map((r) => <option key={r.id} value={r.id}>{r.name}</option>)}</select></div>
      {!it.category && it.on && !done && <p className="text-xs font-semibold text-[#8A4F0E]" data-testid={`drm1-review-item-pickcat-${it.id}`}>Pick a category to add</p>}
      {pick === it.id && !done && <p className="text-xs text-ink/65">Drag on the page to redraw its box{it.undo && <button type="button" onClick={() => undo(it.id)} className="ml-2 inline-flex items-center gap-1 font-semibold text-ink underline-offset-2 hover:underline" data-testid={`drm1-review-item-undo-${it.id}`}><Undo2 className="h-3 w-3" />Undo box</button>}</p>}
    </div>
  </li>;
}

export function DreamReview({ sid, upload, onClose, onAdded }) {
  const [d, setD] = useState(null);
  const [pick, setPick] = useState(null);
  const [busy, setBusy] = useState(false);
  const load = () => api.get(`/drm1/${sid}/uploads/${upload.id}/review`).then((r) => setD(r.data)).catch((e) => setD({ error: errWithRef(e, "Couldn't open the review sheet") }));
  useEffect(() => { load(); }, [upload.id]);  // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => { const k = (e) => e.key === "Escape" && onClose(); window.addEventListener("keydown", k); return () => window.removeEventListener("keydown", k); }, [onClose]);
  const patchItem = (it) => setD((x) => ({ ...x, pages: x.pages.map((g) => ({ ...g, items: g.items.map((y) => (y.id === it.id ? it : y)) })) }));
  const save = (id, body) => api.patch(`/drm1/${sid}/candidates/${id}`, body).then((r) => patchItem(r.data)).catch((e) => toast.error(errWithRef(e, "Couldn't save that change")));
  const onBox = (id, box) => api.post(`/drm1/${sid}/candidates/${id}/box`, { box }).then((r) => { patchItem(r.data); toast("Box changed", { action: { label: "Undo", onClick: () => undo(id) } }); }).catch((e) => toast.error(errWithRef(e, "Couldn't change the box")));
  const undo = (id) => api.post(`/drm1/${sid}/candidates/${id}/box/undo`).then((r) => patchItem(r.data)).catch((e) => toast.error(errWithRef(e, "Couldn't undo")));
  const items = d?.pages?.flatMap((g) => g.items) || [];
  const chosen = items.filter((i) => i.on && i.status !== "added" && i.category);
  const add = async () => {
    setBusy(true);
    try {
      const r = await api.post(`/drm1/${sid}/uploads/${upload.id}/add`, { ids: chosen.map((i) => i.id) });
      toast.success(`Added ${r.data.added.length} ${r.data.added.length === 1 ? "product" : "products"}`, { description: "In their rooms and in World of Aesthetics" });
      if (r.data.refused.length) toast(`${r.data.refused.length} not added`, { description: r.data.refused[0].reason });
      onAdded?.(); load();
    } catch (e) { toast.error(errWithRef(e, "Couldn't add the products")); } finally { setBusy(false); }
  };
  const ai = async () => {
    try { await api.post(`/drm1/${sid}/uploads/${upload.id}/ai`); toast("Reading with AI…", { description: "Results appear here as pages finish" }); } catch (e) { toast.error(errWithRef(e, "Couldn't start Read with AI")); }
  };
  return <div className="fixed inset-0 z-[40] overflow-y-auto bg-paper" role="dialog" aria-modal="true" aria-label={`Review ${upload.caption}`} data-testid="drm1-review">
    <header className="sticky top-0 z-10 flex flex-wrap items-center justify-between gap-3 border-b border-ink/10 bg-paper/90 px-4 py-3 backdrop-blur-xl sm:px-8">
      <button type="button" onClick={onClose} className="inline-flex min-h-[44px] items-center gap-2 rounded-full px-3 text-sm font-semibold text-ink hover:bg-paper-2" data-testid="drm1-review-back"><ArrowLeft className="h-4 w-4" />Back</button>
      <div className="min-w-0 flex-1"><p className="truncate font-serif text-xl text-ink">{upload.caption}</p><p className="text-xs text-ink/60">{items.length} products found · {upload.room}</p></div>
      <div className="flex items-center gap-2">
        {d?.ai?.switch_on && d.ai.estimate && <button type="button" onClick={ai} className="inline-flex min-h-[44px] items-center gap-2 rounded-full px-4 text-sm font-semibold text-ink ring-1 ring-ink/20 hover:bg-paper-2" data-testid="drm1-review-ai">
          <Sparkles className="h-4 w-4" />Read with AI · ~${d.ai.estimate.dollars} (cap ${d.ai.estimate.cap.toFixed(2)})</button>}
        <button type="button" disabled={!chosen.length || busy} onClick={add} className="min-h-[44px] rounded-full bg-ink px-6 text-sm font-semibold text-white disabled:opacity-35" data-testid="drm1-review-add">Add {chosen.length} {chosen.length === 1 ? "product" : "products"}</button>
      </div>
    </header>
    {!d && <div className="mx-auto max-w-[1400px] p-8"><div className="h-96 animate-pulse rounded-3xl bg-paper-2" data-testid="drm1-review-loading" /></div>}
    {d?.error && <p className="p-10 text-center text-sm text-[#A2384B]" role="alert" data-testid="drm1-review-error">{d.error}</p>}
    {d?.pages && <div className="mx-auto max-w-[1400px] space-y-10 px-4 py-6 sm:px-8">
      {d.message && <p className="rounded-2xl bg-[#8A4F0E]/10 px-4 py-3 text-sm text-[#5C340A]" role="status" data-testid="drm1-review-message">{d.message}</p>}
      {d.pages.map((g) => <section key={g.page} className="grid gap-5 lg:grid-cols-[minmax(0,420px)_1fr]">
        <Page g={g} pick={pick} setPick={setPick} onBox={onBox} />
        <ul className="space-y-2.5">{g.items.map((it) => <Item key={it.id} it={it} d={d} pick={pick} setPick={setPick} save={save} undo={undo} />)}
          {!g.items.length && <li className="rounded-2xl bg-white p-4 text-sm text-ink/60 ring-1 ring-ink/10">No products on this page</li>}</ul>
      </section>)}
    </div>}
  </div>;
}
