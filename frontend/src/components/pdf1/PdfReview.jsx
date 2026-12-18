import { useCallback, useEffect, useState } from "react";
import { Crop } from "lucide-react";
import { toast } from "sonner";
import { api, BASE, errMsg } from "../../lib/api";
import { PrimaryButton, Segmented } from "../glass";
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from "../ui/dialog";
import { TagSelects } from "../spec1/TagSelects";
import { CropDialog } from "./CropDialog";

function Tile({ c, sel, onSel, onCrop, ver }) {
  const added = c.status === "added";
  return <div className={`relative overflow-hidden rounded-2xl bg-white/70 ${sel ? "ring-2 ring-brass" : ""}`} data-testid={`pdf-cand-${c.id}`}>
    <img src={`${BASE}${c.thumb}?v=${ver}`} alt="" loading="lazy" className="aspect-square w-full object-contain bg-paper-2" />
    {!added && <input type="checkbox" checked={sel} onChange={(e) => onSel(e.target.checked)} className="absolute left-2 top-2 h-5 w-5" aria-label="Pick picture" data-testid={`pdf-cand-${c.id}-select`} />}
    <div className="flex items-center justify-between gap-1 px-2 py-1 text-[11px] text-ink/65">
      <span>{c.kind === "page" ? "Whole page" : `${c.w}×${c.h}`}{c.crop ? " · cropped" : ""}</span>
      {added ? <span className="font-semibold text-forest" data-testid={`pdf-cand-${c.id}-added`}>Added</span>
        : <button type="button" onClick={onCrop} className="rounded-full p-1 hover:bg-white" aria-label="Crop" data-testid={`pdf-cand-${c.id}-crop`}><Crop className="h-3.5 w-3.5" /></button>}
    </div>
    {c.reason && <div className="px-2 pb-2 text-[11px] text-ink/55" data-testid={`pdf-cand-${c.id}-reason`}>{c.reason}</div>}
  </div>;
}

// PDF1: the review set — grouped by page, select-all per page and overall, Filtered out (n), crop, bulk tags, Add N pictures
export function PdfReview({ jid, tags, onClose, onAdded }) {
  const [d, setD] = useState(null);
  const [view, setView] = useState("candidates");
  const [sel, setSel] = useState(new Set());
  const [t, setT] = useState({ category_id: "", room_id: "", level: "any" });
  const [crop, setCrop] = useState(null);
  const [ver, setVer] = useState(0);
  const [busy, setBusy] = useState(false);
  const load = useCallback(() => api.get(`/spec-pdf/jobs/${jid}`).then((r) => setD(r.data)).catch((e) => { toast.error(errMsg(e)); onClose(); }), [jid, onClose]);
  useEffect(() => { load(); }, [load]);
  const list = (g) => g[view];
  const open = (g) => list(g).filter((c) => c.status !== "added" && c.kind !== "page");  // whole-page images are picked one by one
  const all = d ? d.pages.flatMap(open) : [];
  const n = (k) => (d ? d.pages.reduce((s, g) => s + g[k].filter((c) => k === "filtered" || c.kind !== "page").length, 0) : 0);
  const pick = (cs, on) => setSel((s) => { const x = new Set(s); cs.forEach((c) => (on ? x.add(c.id) : x.delete(c.id))); return x; });
  const add = async () => {
    if (!t.category_id) return toast.error("Choose a category for the pictures");
    setBusy(true);
    try { const r = await api.post(`/spec-pdf/jobs/${jid}/add`, { ids: [...sel], ...t }); toast.success(`${r.data.items.length} picture${r.data.items.length === 1 ? "" : "s"} added`); setSel(new Set()); load(); onAdded(); }
    catch (e) { toast.error(errMsg(e)); } finally { setBusy(false); }
  };
  return <Dialog open onOpenChange={(o) => !o && onClose()}><DialogContent className="max-h-[92vh] max-w-6xl overflow-y-auto" data-testid="pdf-review">
    <DialogHeader><DialogTitle>{d ? d.job.title : "PDF"}</DialogTitle>
      <DialogDescription>{d ? `${d.job.pages} pages · ${d.job.counts?.candidates ?? 0} pictures · ${d.job.counts?.filtered ?? 0} filtered out · kept until ${(d.job.expires_at || "").slice(0, 10)}` : "Loading…"}</DialogDescription></DialogHeader>
    {d && <>
      <div className="sticky top-0 z-10 flex flex-wrap items-center gap-2 rounded-2xl bg-paper/95 p-3 shadow-sm" data-testid="pdf-review-bar">
        <Segmented value={view} onChange={(v) => { setView(v); setSel(new Set()); }} testid="pdf-review-view" options={[{ value: "candidates", label: `Pictures (${n("candidates")})` }, { value: "filtered", label: `Filtered out (${n("filtered")})` }]} />
        <label className="flex items-center gap-1 text-sm text-ink/70"><input type="checkbox" checked={all.length > 0 && all.every((c) => sel.has(c.id))} onChange={(e) => pick(all, e.target.checked)} className="h-4 w-4" data-testid="pdf-review-select-all" />Select all</label>
        <TagSelects tags={tags} value={t} onChange={(p) => setT({ ...t, ...p })} testid="pdf-review-tags" />
        <PrimaryButton onClick={add} loading={busy} disabled={!sel.size} data-testid="pdf-review-add">Add {sel.size} picture{sel.size === 1 ? "" : "s"}</PrimaryButton>
      </div>
      {d.job.expired && <p className="text-sm text-ink/60" data-testid="pdf-review-expired">This review set was kept for 30 days and has closed. The original PDF can still be downloaded.</p>}
      <div className="space-y-5">{d.pages.filter((g) => list(g).length).map((g) => <section key={g.page} data-testid={`pdf-page-${g.page}`}>
        <div className="mb-2 flex items-center gap-3"><span className="font-semibold text-ink">Page {g.page}</span>
          <label className="flex items-center gap-1 text-xs text-ink/60"><input type="checkbox" checked={open(g).length > 0 && open(g).every((c) => sel.has(c.id))} onChange={(e) => pick(open(g), e.target.checked)} data-testid={`pdf-page-${g.page}-select-all`} />Select page</label></div>
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-4 lg:grid-cols-6">{list(g).map((c) => <Tile key={c.id} c={c} ver={ver} sel={sel.has(c.id)} onSel={(on) => pick([c], on)} onCrop={() => setCrop(c)} />)}</div>
      </section>)}</div>
    </>}
    {crop && <CropDialog c={crop} onClose={() => setCrop(null)} onSaved={() => { setCrop(null); setVer((v) => v + 1); load(); }} />}
  </DialogContent></Dialog>;
}
