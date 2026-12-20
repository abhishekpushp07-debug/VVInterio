import { useEffect, useState } from "react";
import { toast } from "sonner";
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "../../components/ui/dialog";
import { api, BASE, errMsg } from "../../lib/api";
import { TAGS, sel, undoToast } from "./curate";

// HJ2 — one Home Jewel: 7 tags (with confidence and an editor), palette, title + description, credit, history, similar items.
const MULTI = ["room", "material"];
const show = (v) => (Array.isArray(v) ? v.join(", ") : v) || "—";

function TagRow({ item, k, vocab, after }) {
  const conf = item.tag_conf?.[k];
  const save = async (v) => {
    try { const { data } = await api.post("/hj2/tags", { ids: [item.id], set: { [k]: MULTI.includes(k) ? [v] : v } }); after(); undoToast(data, after); } catch (e) { toast.error(errMsg(e)); }
  };
  return <><dt className="text-ink/50">{k}</dt>
    <dd className="flex items-center gap-2" data-testid={`hj-tag-${k}`}>
      <span>{show(item.tags?.[k])}</span>
      {conf != null && <span className={`rounded-full px-1.5 text-[10px] ${conf < 0.6 ? "bg-amber-100 text-amber-900" : "bg-ink/5 text-ink/50"}`} data-testid={`hj-conf-${k}`}>{conf.toFixed(2)}</span>}
      <select value="" onChange={(e) => e.target.value && save(e.target.value)} className={`${sel} ml-auto min-h-[30px] px-2 text-[11px]`} data-testid={`hj-edit-${k}`}>
        <option value="">Change…</option>{(vocab?.[k] || []).map((v) => <option key={v}>{v}</option>)}</select>
    </dd></>;
}

export function Jewel({ id, vocab, onClose, onChange }) {
  const [d, setD] = useState(null);
  const [cur, setCur] = useState(id);
  const load = () => api.get(`/hj2/items/${cur}`).then((r) => setD(r.data)).catch((e) => toast.error(errMsg(e)));
  useEffect(() => { load(); }, [cur]); // eslint-disable-line react-hooks/exhaustive-deps
  const after = () => { load(); onChange(); };
  const i = d?.item;
  return <Dialog open onOpenChange={(o) => !o && onClose()}><DialogContent className="max-h-[92vh] max-w-4xl overflow-y-auto" data-testid="hj-details">
    <DialogTitle data-testid="hj-detail-title">{i?.jewel_title || i?.category || "Home Jewel"}</DialogTitle>
    <DialogDescription data-testid="hj-detail-description">{i?.description || "Not described yet"}</DialogDescription>
    {i && <div className="grid gap-5 md:grid-cols-[1.2fr_1fr]">
      <div>
        <img src={`${BASE}${i.large}`} alt={i.jewel_title || i.category} className="max-h-[48vh] w-full rounded-xl object-contain" />
        <div className="mt-2 flex gap-1" data-testid="hj-palette">{(i.tags?.palette || []).map((p) => <span key={p.hex} title={`${p.name} ${Math.round(p.share * 100)}%`} className="h-7 flex-1 rounded-md ring-1 ring-ink/10" style={{ background: p.hex, flexGrow: p.share }} />)}</div>
        <p className="mt-1 text-[11px] text-ink/50">{(i.tags?.palette || []).map((p) => p.name).join(" · ")}</p>
      </div>
      <dl className="grid grid-cols-[84px_1fr] content-start gap-x-3 gap-y-1.5 text-sm">
        <dt className="text-ink/50">status</dt><dd data-testid="hj-detail-status">{i.status}{i.approved_by && ` · by ${i.approved_by}`}</dd>
        <dt className="text-ink/50">category</dt><dd data-testid="hj-tag-category">{i.category}{i.tag_conf?.category != null && <span className="ml-2 text-[10px] text-ink/50">{i.tag_conf.category.toFixed(2)}</span>}</dd>
        {TAGS.map((k) => <TagRow key={k} item={i} k={k} vocab={vocab} after={after} />)}
        <dt className="text-ink/50">credit</dt><dd data-testid="hj-detail-credit">{i.author || "—"} · {i.licence?.label || i.licence} · <a href={i.source_url} target="_blank" rel="noreferrer" className="underline" data-testid="hj-detail-url">{i.source}</a></dd>
      </dl>
    </div>}
    {d && <section><div className="eyebrow mb-2">Similar</div>
      <div className="grid grid-cols-4 gap-2 sm:grid-cols-8" data-testid="hj-similar">{d.similar.map((s) => <button key={s.id} onClick={() => setCur(s.id)} data-testid={`hj-similar-${s.id}`}><img src={`${BASE}${s.thumb}`} alt={s.jewel_title || s.category} className="aspect-square w-full rounded-lg object-cover" /></button>)}</div></section>}
    {d && <section><div className="eyebrow mb-2">History</div>
      <ul className="text-xs text-ink/70" data-testid="hj-history">{d.history.length ? d.history.map((h) => <li key={h.id} className="border-b border-ink/5 py-1">{new Date(h.at).toLocaleString()} · <b>{h.actor}</b> · {h.action}{h.changes ? ` · ${Object.entries(h.changes).map(([k, v]) => `${k}: ${show(v)}`).join(", ")}` : ""}</li>) : <li>No changes yet.</li>}</ul></section>}
  </DialogContent></Dialog>;
}
