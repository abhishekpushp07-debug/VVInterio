import { useCallback, useEffect, useMemo, useState } from "react";
import { useParams } from "react-router-dom";
import { toast } from "sonner";
import { api, errMsg } from "../../lib/api";
import { CropDialog } from "../../components/pdf1/CropDialog";
import { AiPanel, CategoryInput, EditDialog, PdfCard } from "./pdfParts";
import { PageView } from "./pdfPage";
import { VvButton, VvQuiet, VvShell, cx } from "./kit";

const open = (c) => c.status !== "added";

function Toolbar({ d, sel, setSel, all, products, reload, review, setReview }) {
  const [from, setFrom] = useState("");
  const [to, setTo] = useState("");
  const [space, setSpace] = useState(d.job.space_id);
  const [cat, setCat] = useState("");
  const [busy, setBusy] = useState(false);
  const ids = [...sel];
  const range = () => setSel(new Set(all.filter((c) => c.page >= Number(from || 0) && c.page <= Number(to || 9999)).map((c) => c.id)));
  const byCat = (k) => setSel(new Set(all.filter((c) => c.pick.category === k).map((c) => c.id)));
  const assign = async (body) => { try { const r = await api.post(`/vv/pdfs/${d.job.id}/assign`, { ids, ...body }); toast.success(`${r.data.updated} updated`); reload(); } catch (e) { toast.error(errMsg(e)); } };
  const add = async () => {
    if (busy) return;
    setBusy(true);
    try {
      const r = await api.post(`/vv/pdfs/${d.job.id}/add`, { ids });
      if (r.data.added) toast.success(`${r.data.added} added as ${r.data.as}`);
      if (r.data.limit_message) toast.error(r.data.limit_message);  // IND4
      const why = {};
      r.data.refused.forEach((x) => { why[x.reason] = (why[x.reason] || 0) + 1; });
      Object.entries(why).forEach(([k, n]) => toast.error(`${n} not added: ${k}`));
      setSel(new Set()); reload();
    } catch (e) { toast.error(errMsg(e)); } finally { setBusy(false); }
  };
  return <div className="glass z-20 mb-6 space-y-3 rounded-[22px] p-4 md:sticky md:top-2" data-testid="pdf2-toolbar">
    <div className="flex flex-wrap items-center gap-2">
      <VvQuiet onClick={() => setSel(new Set(all.map((c) => c.id)))} className="min-h-[36px] px-3 text-xs" data-testid="pdf2-select-all">Select all ({all.length})</VvQuiet>
      <span className="flex items-center gap-1 text-xs font-semibold text-ink/60">Pages
        <input value={from} onChange={(e) => setFrom(e.target.value)} type="number" min="1" placeholder="from" className="h-9 w-16 rounded-xl border border-forest/20 bg-white/70 px-2" data-testid="pdf2-range-from" />–
        <input value={to} onChange={(e) => setTo(e.target.value)} type="number" min="1" placeholder="to" className="h-9 w-16 rounded-xl border border-forest/20 bg-white/70 px-2" data-testid="pdf2-range-to" />
        <VvQuiet onClick={range} className="min-h-[36px] px-3 text-xs" data-testid="pdf2-range-select">Select</VvQuiet></span>
      {sel.size > 0 && <VvQuiet onClick={() => setSel(new Set())} className="min-h-[36px] px-3 text-xs" data-testid="pdf2-select-none">Clear</VvQuiet>}
      <button onClick={() => setReview(!review)} className="vv-chip rounded-full px-3 py-1.5 text-xs font-semibold" data-on={review} data-testid="pdf2-needs-review">Needs review ({all.filter((c) => c.review).length})</button>
    </div>
    {products && !!d.by_category?.length && <div className="flex flex-wrap gap-1.5" data-testid="pdf2-by-category">{d.by_category.map((x) => <button key={x.category} onClick={() => byCat(x.category)}
      className="vv-chip rounded-full px-3 py-1 text-xs font-semibold" data-on={all.filter((c) => c.pick.category === x.category).every((c) => sel.has(c.id))} data-testid={`pdf2-by-${x.category}`}>{x.category} {x.n}</button>)}</div>}
    <div className="flex flex-wrap items-center gap-2">
      <span className="text-xs font-semibold" data-testid="pdf2-selected">{sel.size} selected</span>
      <select value={space} onChange={(e) => setSpace(e.target.value)} className="glass h-10 rounded-2xl px-3 text-sm" data-testid="pdf2-bulk-space">{d.spaces.map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}</select>
      {products && <CategoryInput value={cat} onChange={setCat} space={d.spaces.find((s) => s.id === space)} testid="pdf2-bulk-category" />}
      <VvQuiet onClick={() => assign({ space_id: space, ...(products && cat ? { category: cat } : {}) })} disabled={!sel.size} className="min-h-[40px] px-3 text-xs" data-testid="pdf2-bulk-apply">Set for {sel.size}</VvQuiet>
      {all.some((c) => c.ai) && <VvQuiet onClick={() => assign({ use_ai: true })} disabled={!sel.size} className="min-h-[40px] px-3 text-xs" data-testid="pdf2-bulk-ai">Use AI suggestions</VvQuiet>}
      <VvButton onClick={add} disabled={!sel.size || busy} className="ml-auto" data-testid="pdf2-add">{busy ? `Adding ${sel.size}…` : `Add ${sel.size} as ${products ? "products" : d.job.target === "boards" ? "boards" : "patterns"}`}</VvButton>
    </div>
  </div>;
}

export default function VvPdf() {
  const { jid } = useParams();
  const [d, setD] = useState(null);
  const [sel, setSel] = useState(new Set());
  const [crop, setCrop] = useState(null);
  const [edit, setEdit] = useState(null);
  const [ver, setVer] = useState(0);
  const [err, setErr] = useState(null);
  const [review, setReview] = useState(false);
  const [shown, setShown] = useState(new Set());
  const load = useCallback(() => api.get(`/vv/pdfs/${jid}`).then((r) => { setD(r.data); setErr(null); }).catch((e) => setErr(errMsg(e))), [jid]);
  useEffect(() => { load(); }, [load]);
  useEffect(() => {
    if (!d || (["done", "failed"].includes(d.job.status) && d.job.ai?.status !== "running")) return undefined;
    const t = setTimeout(load, 1500);
    return () => clearTimeout(t);
  }, [d, load]);
  const pick1 = (c) => c.kind === "embedded" || (d?.job?.target === "boards" && c.kind === "page");  // IND4: boards can be whole pages too
  const all = useMemo(() => (d?.pages || []).flatMap((g) => g.candidates).filter((c) => open(c) && pick1(c)), [d]);  // eslint-disable-line react-hooks/exhaustive-deps
  if (!d) return err ? <VvShell title="Catalogue PDF" back="/vv" testid="pdf2-review"><p className="glass rounded-[22px] p-6 text-sm font-semibold" data-testid="pdf2-no-access">{err}</p></VvShell> : null;
  const products = !["patterns", "boards"].includes(d.job.target);
  const pick = (id) => setSel((s) => { const n = new Set(s); n.has(id) ? n.delete(id) : n.add(id); return n; });
  const accept = async (c) => { try { await api.post(`/vv/pdfs/${jid}/assign`, { ids: [c.id], use_ai: true }); load(); } catch (e) { toast.error(errMsg(e)); } };
  const j = d.job;
  return <VvShell title={j.name} sub={`${d.model.name} · into ${j.into}`} back={`/vv/models/${d.model.id}`} testid="pdf2-review" right={j.status === "done" && <AiPanel jid={jid} state={j.ai} onChange={load} />}>
    {j.status !== "done" && <div className="glass rounded-[22px] p-6" data-testid="pdf2-progress">
      <p className="text-sm font-semibold">{j.status === "failed" ? j.error : j.status === "queued" ? "Waiting for the reader…" : j.progress}</p>
      <div className="mt-3 h-2 overflow-hidden rounded-full bg-forest/10"><div className="vv-btn h-full transition-[width] duration-500" style={{ width: `${Math.round(100 * (j.page || 0) / (j.pages || 1))}%` }} /></div>
    </div>}
    {d.ocr && <p className="-mt-2 mb-3 text-[11px] font-semibold text-ink/55" data-testid="pdf2-ocr-engine">{d.ocr}{d.ocr_used ? ` · used on ${d.ocr_used} page${d.ocr_used === 1 ? "" : "s"}` : ""}</p>}
    {j.status === "done" && <>
      <Toolbar d={d} sel={sel} setSel={setSel} all={all} products={products} reload={load} review={review} setReview={setReview} />
      <div className="space-y-8">{d.pages.filter((g) => !review || g.candidates.some((c) => c.kind === "embedded" && c.review && open(c))).map((g) => { const pics = g.candidates.filter((c) => pick1(c) && (!review || c.review)); const side = shown.has(g.page); return <section key={g.page} data-testid={`pdf2-page-${g.page}`}>
        <div className="mb-2.5 flex flex-wrap items-baseline gap-2"><h3 className="text-sm font-semibold">p. {g.page}</h3>
          {g.heading && <span className="text-xs text-ink/55">{g.heading}</span>}{g.index && <span className="vv-tint rounded-full border px-2 py-0.5 text-[10px] font-semibold">Index page</span>}
          {!g.has_text && <span className="rounded-full bg-amber-100 px-2 py-0.5 text-[10px] font-semibold text-amber-900">No text — AI can read it</span>}
          <span className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${g.status === "read" ? "bg-emerald-100 text-emerald-900" : "bg-red-100 text-red-900"}`} data-testid={`pdf2-page-status-${g.page}`}>{g.status === "read" ? `Read · ${g.photos} picture${g.photos === 1 ? "" : "s"}` : `Needs review${g.photos ? ` · ${g.photos} picture${g.photos === 1 ? "" : "s"}` : ""}`}</span>
          <button onClick={() => api.post(`/vv/pdfs/${jid}/pages/${g.page}/reread`).then((r) => { toast.success(`Page ${g.page} read again · ${r.data.photos} picture${r.data.photos === 1 ? "" : "s"}`); load(); }).catch((e) => toast.error(errMsg(e)))} className="ml-auto rounded-full border border-forest/15 px-2.5 py-0.5 text-[11px] font-semibold text-ink/70 hover:bg-white" data-testid={`pdf2-reread-${g.page}`}>Re-read page</button>
          {g.candidates.some((c) => c.kind === "page") && <button onClick={() => setShown((s) => { const n = new Set(s); n.has(g.page) ? n.delete(g.page) : n.add(g.page); return n; })} className="rounded-full border border-forest/15 px-2.5 py-0.5 text-[11px] font-semibold text-ink/70 hover:bg-white" data-testid={`pdf2-show-page-${g.page}`}>{side ? "Hide page" : "Show page"}</button>}</div>
        <div className={side ? "grid items-start gap-4 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.3fr)]" : ""}>
          {side && <PageView g={g} cands={pics.filter(open)} onSaved={() => { setVer((v) => v + 1); load(); }} />}
          <div className={cx("grid grid-cols-2 gap-3", side ? "sm:grid-cols-3" : "sm:grid-cols-4 lg:grid-cols-6")}>{pics.map((c) => <PdfCard key={c.id} c={c} n={side && c.pbox && open(c) ? pics.filter((x) => x.pbox && open(x)).indexOf(c) + 1 : null} products={products} on={sel.has(c.id)} onPick={pick} onCrop={setCrop} onEdit={setEdit} onAccept={accept} ver={ver} reload={() => { setVer((v) => v + 1); load(); }} />)}</div>
        </div>
        {!!g.filtered.length && <details className="mt-2 text-xs text-ink/50" data-testid={`pdf2-filtered-${g.page}`}><summary className="cursor-pointer">Filtered out ({g.filtered.length})</summary>
          <ul className="mt-1 list-disc pl-5">{g.filtered.map((c) => <li key={c.id}>{c.reason}</li>)}</ul></details>}
      </section>; })}</div>
      {!all.length && <p className={cx("text-sm text-ink/50")} data-testid="pdf2-all-added">Every picture is added or filtered.</p>}
    </>}
    {crop && <CropDialog c={crop} onClose={() => setCrop(null)} onSaved={() => { setCrop(null); setVer((v) => v + 1); load(); }} />}
    {edit && <EditDialog c={edit} spaces={d.spaces} products={products} onClose={() => setEdit(null)} onSaved={() => { setEdit(null); load(); }} />}
  </VvShell>;
}
