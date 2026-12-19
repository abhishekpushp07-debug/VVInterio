import { useCallback, useEffect, useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { FileText } from "lucide-react";
import { toast } from "sonner";
import { api, errMsg } from "../../lib/api";
import { VvQuiet, cx } from "./kit";

/* PDF2: drop / pick a catalogue PDF onto a space's patterns, a product category, or a space ("Sort into categories") → its review page */
export function PdfDrop({ mid, target, spaceId, catId = "", label = "From PDF", testid }) {
  const ref = useRef();
  const nav = useNavigate();
  const [busy, setBusy] = useState(false);
  const [over, setOver] = useState(false);
  const send = async (f) => {
    if (!f) return;
    setBusy(true);
    const fd = new FormData();
    fd.append("file", f); fd.append("target", target); fd.append("space_id", spaceId); fd.append("cat_id", catId);
    try { const r = await api.post(`/vv/models/${mid}/pdfs`, fd); toast.success(`${r.data.name} queued — ${r.data.pages} pages`); nav(`/vv/pdfs/${r.data.id}`); }
    catch (e) { toast.error(errMsg(e)); } finally { setBusy(false); if (ref.current) ref.current.value = ""; }
  };
  const drop = (e) => { e.preventDefault(); setOver(false); send(e.dataTransfer.files[0]); };
  return <span onDragOver={(e) => { e.preventDefault(); setOver(true); }} onDragLeave={() => setOver(false)} onDrop={drop} className={cx("inline-flex rounded-full", over && "ring-2 ring-[var(--vv-red,#9b1c2c)]")}>
    <input ref={ref} type="file" accept="application/pdf,.pdf" className="hidden" onChange={(e) => send(e.target.files[0])} data-testid={`${testid}-file`} />
    <VvQuiet onClick={() => ref.current.click()} disabled={busy} className="min-h-[36px] px-3 text-xs" data-testid={testid}><FileText className="h-3.5 w-3.5" />{busy ? "Uploading…" : label}</VvQuiet>
  </span>;
}

/* The model's catalogue PDFs: progress while read, then Review */
export function ModelPdfs({ mid }) {
  const [rows, setRows] = useState(null);
  const [ocr, setOcr] = useState(null);
  const load = useCallback(() => api.get(`/vv/models/${mid}/pdfs`).then((r) => { setRows(r.data.pdfs); setOcr(r.data.ocr); }).catch(() => setRows([])), [mid]);
  useEffect(() => { load(); }, [load]);
  useEffect(() => {
    if (!rows?.some((p) => ["queued", "running"].includes(p.status))) return undefined;
    const t = setTimeout(load, 2000);
    return () => clearTimeout(t);
  }, [rows, load]);
  if (!rows?.length) return null;
  return <section className="glass rounded-[24px] p-6" data-testid="vv-model-pdfs">
    <div className="mb-3 flex flex-wrap items-baseline gap-3"><h2 className="text-base font-semibold md:text-lg">Catalogue PDFs</h2>
      {ocr && <span className="rounded-full border border-forest/15 px-2.5 py-0.5 text-[11px] font-semibold text-ink/65" title="Reads words on scanned pages" data-testid="vv-model-pdf-ocr">{ocr}</span>}</div>
    <div className="divide-y divide-forest/10">{rows.map((p) => <div key={p.id} className="flex flex-wrap items-center gap-x-4 gap-y-1 py-2.5 text-sm" data-testid={`vv-model-pdf-${p.id}`}>
      <span className="min-w-0 flex-1 truncate font-semibold">{p.name}</span>
      <span className="text-xs text-ink/50">{p.into}</span>
      <span className="text-xs font-semibold" data-testid={`vv-model-pdf-status-${p.id}`}>{p.status === "done" ? `${p.counts?.candidates ?? 0} pictures` : p.status === "failed" ? "Stopped" : p.progress}</span>
      <Link to={`/vv/pdfs/${p.id}`} className="vv-text text-xs font-semibold underline-offset-2 hover:underline" data-testid={`vv-model-pdf-review-${p.id}`}>Review</Link>
    </div>)}</div>
  </section>;
}
