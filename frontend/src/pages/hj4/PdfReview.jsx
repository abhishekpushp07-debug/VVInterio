import { useEffect, useState } from "react";
import { toast } from "sonner";
import { FileText, Loader2, RotateCcw, Sparkles } from "lucide-react";
import { api, BASE, errWithRef } from "../../lib/api";
import { CategorySelect } from "./chips";

// HJ4 P2: a catalogue PDF → the shared free reader in the background → review grid (suggested category + title, ticked when confident) → Add N.
export function PdfCard({ job, cats, i, onAdded }) {
  const [s, setS] = useState({ status: "reading", page: 0, pages: job.pages });
  const [rows, setRows] = useState(null);
  const [busy, setBusy] = useState(false);
  const [done, setDone] = useState(null);
  useEffect(() => {
    if (s.status !== "reading") return undefined;
    const t = setInterval(() => api.get(`/hj4/pdfs/${job.job_id}`).then((r) => {
      setS(r.data);
      if (r.data.items) setRows(r.data.items.map((x) => ({ ...x, on: x.on && !x.small && x.status !== "added" })));
    }).catch(() => {}), 2000);
    return () => clearInterval(t);
  }, [s.status, job.job_id]);
  const set = (id, v) => setRows((rs) => rs.map((r) => (r.id === id ? { ...r, ...v } : r)));
  const picked = (rows || []).filter((r) => r.on);
  const retry = () => api.post(`/hj4/pdfs/${job.job_id}/retry`).then(() => setS({ status: "reading", page: 0, pages: s.pages }), (e) => toast.error(errWithRef(e, "Couldn't retry")));
  const ai = () => api.post(`/hj4/pdfs/${job.job_id}/ai`).then(() => { toast.message("Reading with AI — stops before $0.50"); setS({ ...s, status: "reading" }); }, (e) => toast.error(errWithRef(e, "AI read isn't available")));
  const add = async () => {
    setBusy(true);
    try {
      const { data } = await api.post(`/hj4/pdfs/${job.job_id}/add`, { items: picked.map((r) => ({ id: r.id, category: r.category, title: r.title || "", tags: {} })) });
      setDone(data);
      data.added.forEach((a) => set(rows.find((r) => r.id === (a.origin?.candidate))?.id, { status: "added", on: false }));
      if (data.added.length) onAdded(data.added.length, data.batch);
    } catch (e) { toast.error(errWithRef(e, "Couldn't add these")); }
    setBusy(false);
  };
  const pct = s.pages ? Math.round((100 * (s.page || 0)) / s.pages) : 0;
  return <section className="glass space-y-4 rounded-[22px] p-5" data-testid={`hj4-pdf-${i}`}>
    <div className="flex flex-wrap items-center gap-3"><FileText className="h-5 w-5 text-ink/50" /><b className="truncate text-ink">{job.name}</b>
      <span className="text-xs text-ink/50">{s.pages} {s.pages === 1 ? "page" : "pages"}</span></div>
    {s.status === "reading" && <div data-testid={`hj4-pdf-${i}-reading`}><div className="h-2 overflow-hidden rounded-full bg-ink/10"><div className="h-full bg-ink transition-[width] duration-500" style={{ width: `${Math.max(pct, 4)}%` }} /></div>
      <p className="mt-2 flex items-center gap-2 text-xs text-ink/60"><Loader2 className="h-3.5 w-3.5 animate-spin" />Reading page {s.page || 0} of {s.pages} — scanned pages are read too</p></div>}
    {s.status === "failed" && <div className="flex flex-wrap items-center gap-3" data-testid={`hj4-pdf-${i}-failed`}><p className="text-sm text-red-700">{s.message}</p>
      <button type="button" onClick={retry} className="flex min-h-[40px] items-center gap-1.5 rounded-full bg-ink px-4 text-sm font-semibold text-white" data-testid={`hj4-pdf-${i}-retry`}><RotateCcw className="h-4 w-4" />Retry</button></div>}
    {s.status === "review" && rows && <>
      {!rows.length && <p className="text-sm text-ink/60">{s.message}</p>}
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4" data-testid={`hj4-pdf-${i}-grid`}>
        {rows.map((r, n) => <div key={r.id} className={`space-y-2 rounded-2xl p-2 ring-1 ${r.on ? "bg-white ring-ink/30" : "bg-white/50 ring-ink/10"}`} data-testid={`hj4-pdf-${i}-item-${n}`}>
          <label className="relative block cursor-pointer">
            <img src={`${BASE}${r.thumb}`} alt={r.title || `Page ${r.page}`} className="aspect-square w-full rounded-xl bg-ink/5 object-cover" loading="lazy" />
            <input type="checkbox" checked={r.on} disabled={r.status === "added" || r.small} onChange={(e) => set(r.id, { on: e.target.checked })} className="absolute left-2 top-2 h-5 w-5" data-testid={`hj4-pdf-${i}-item-${n}-tick`} />
            <span className="absolute bottom-2 left-2 rounded-full bg-black/55 px-2 py-0.5 text-[10px] text-white">p{r.page}{r.status === "added" ? " · added" : r.small ? " · too small" : ""}</span>
          </label>
          <input value={r.title || ""} onChange={(e) => set(r.id, { title: e.target.value })} maxLength={80} placeholder="Title" className="w-full rounded-full bg-ink/5 px-3 py-1.5 text-xs" data-testid={`hj4-pdf-${i}-item-${n}-title`} />
          <CategorySelect cats={cats} value={r.category} onChange={(v) => set(r.id, { category: v, on: !!v && !r.small })} testid={`hj4-pdf-${i}-item-${n}-category`} />
        </div>)}
      </div>
      <div className="flex flex-wrap items-center gap-3">
        <button type="button" disabled={busy || !picked.length || picked.some((r) => !r.category)} onClick={add} className="flex min-h-[44px] items-center gap-2 rounded-full bg-ink px-5 text-sm font-semibold text-white disabled:opacity-40" data-testid={`hj4-pdf-${i}-add`}>
          {busy && <Loader2 className="h-4 w-4 animate-spin" />}Add {picked.length} to Home Jewels</button>
        <button type="button" onClick={ai} className="flex min-h-[40px] items-center gap-1.5 rounded-full px-4 text-xs font-semibold text-ink/60 ring-1 ring-ink/15" data-testid={`hj4-pdf-${i}-ai`}><Sparkles className="h-3.5 w-3.5" />Read with AI (stops before $0.50)</button>
        {done && <span className="text-xs text-ink/60" data-testid={`hj4-pdf-${i}-result`}>Added {done.added.length}{done.refused.length ? ` · ${done.refused.length} skipped (${[...new Set(done.refused.map((x) => x.reason))].join(", ")})` : ""}</span>}
      </div></>}
  </section>;
}
