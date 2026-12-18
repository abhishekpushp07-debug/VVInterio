import { useCallback, useEffect, useState } from "react";
import { Download, FileText } from "lucide-react";
import { toast } from "sonner";
import { api, BASE, errMsg } from "../../lib/api";
import { QuietButton } from "../glass";
import { PdfReview } from "./PdfReview";

const STATUS = { queued: "Waiting to start", running: "Processing", done: "Ready to review", failed: "Stopped" };

// PDF1: "PDFs on this place" — live progress while a job runs, then Review; anyone on staff can download the original
export function PdfList({ kind, id, tags, canEdit, bump, onAdded, testid }) {
  const [rows, setRows] = useState(null);
  const [open, setOpen] = useState(null);
  const load = useCallback(() => api.get(`/spec-pdf/${kind}/${id}`).then((r) => setRows(r.data.pdfs)).catch(() => setRows([])), [kind, id]);
  useEffect(() => { load(); }, [load, bump]);
  const busy = rows?.some((j) => j.status === "queued" || j.status === "running");
  useEffect(() => { if (!busy) return undefined; const t = setInterval(load, 2000); return () => clearInterval(t); }, [busy, load]);
  const close = useCallback(() => setOpen(null), []);
  if (!rows?.length) return null;
  return <div className="space-y-2" data-testid={testid}>
    <div className="text-sm font-semibold text-ink/70">PDFs on this place</div>
    <ul className="space-y-2">{rows.map((j) => <li key={j.id} className="flex flex-wrap items-center gap-3 rounded-2xl bg-white/60 px-3 py-2" data-testid={`${testid}-${j.id}`}>
      <FileText className="h-5 w-5 text-brass" />
      <div className="min-w-[180px] flex-1">
        <div className="truncate text-sm font-semibold text-ink">{j.name}</div>
        <div className="text-xs text-ink/60" data-testid={`${testid}-${j.id}-status`}>{STATUS[j.status]}{j.status === "running" || j.status === "queued" ? ` · ${j.progress}` : ""}
          {j.status === "done" && j.counts ? ` · ${j.counts.candidates} pictures · ${j.counts.filtered} filtered out` : ""}{j.error ? ` · ${j.error}` : ""}{j.expired ? " · review closed" : ""}</div>
        {(j.status === "running" || j.status === "queued") && <div className="mt-1 h-1.5 overflow-hidden rounded-full bg-ink/10"><div className="h-full bg-brass transition-[width] duration-500" style={{ width: `${(100 * (j.page || 0)) / j.pages}%` }} data-testid={`${testid}-${j.id}-progress`} /></div>}
      </div>
      <a href={`${BASE}${j.download}`} className="inline-flex items-center gap-1 text-xs font-semibold text-ink/70 underline" data-testid={`${testid}-${j.id}-download`}><Download className="h-3.5 w-3.5" />Download</a>
      {canEdit && j.status === "failed" && <QuietButton onClick={() => api.post(`/spec-pdf/jobs/${j.id}/retry`).then(load).catch((e) => toast.error(errMsg(e)))} data-testid={`${testid}-${j.id}-retry`}>Run again</QuietButton>}
      {canEdit && j.status === "done" && !j.expired && <QuietButton onClick={() => setOpen(j.id)} data-testid={`${testid}-${j.id}-review`}>Review</QuietButton>}
    </li>)}</ul>
    {open && <PdfReview jid={open} tags={tags} onClose={close} onAdded={() => { load(); onAdded(); }} />}
  </div>;
}
