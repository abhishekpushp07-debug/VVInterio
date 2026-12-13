import { useCallback, useEffect, useState } from "react";
import { toast } from "sonner";
import { Check, Printer, Sparkles, X } from "lucide-react";
import { api, errMsg, BASE } from "../../lib/api";
import { PageHead, PrimaryButton, QuietButton, Segmented } from "../../components/glass";
import { StatusPill } from "../../components/kit";
import { EditorialCollage, LEVEL } from "./Collage";

const Progress = ({ j, onRun }) => {
  const c = j.counts;
  return <div className="glass flex flex-wrap items-center gap-4 rounded-[26px] p-4" data-testid="editorial-job">
    <div className="text-sm text-ink"><b data-testid="editorial-count-ready">{c.ready}</b> of {c.total} generated · <b data-testid="editorial-count-approved">{c.approved}</b> approved · <span data-testid="editorial-count-pending">{c.pending}</span> pending · <span data-testid="editorial-count-failed">{c.failed}</span> failed</div>
    <div className="h-2 min-w-[160px] flex-1 overflow-hidden rounded-full bg-white/70"><div className="h-full bg-sky" style={{ width: `${(100 * c.ready) / Math.max(1, c.total)}%` }} /></div>
    <StatusPill tone={j.running ? "pink" : "sky"} data-testid="editorial-job-state">{j.running ? "Generating…" : "Idle"}</StatusPill>
    <PrimaryButton onClick={onRun} disabled={j.running || !(c.pending + c.failed)} data-testid="editorial-generate-btn"><Sparkles className="h-4 w-4" />{c.pending + c.failed ? "Generate / resume" : "All generated"}</PrimaryButton>
    <span className="text-xs text-ink/50">Model {j.model} · images stay private until approved</span></div>;
};

function Board({ code, back, onChanged }) {
  const [b, setB] = useState(null);
  const load = useCallback(() => api.get(`/moodboards/${code}`).then((r) => setB(r.data)), [code]);
  useEffect(() => { load(); }, [load]);
  const busy = b?.images?.some((x) => x.status === "generating");
  useEffect(() => { if (!busy) return undefined; const t = setInterval(load, 6000); return () => clearInterval(t); }, [busy, load]);
  if (!b) return <div className="h-96 animate-pulse rounded-3xl bg-paper-2" />;
  const act = async (fn, ok) => { try { await fn(); toast.success(ok); load(); onChanged(); } catch (e) { toast.error(errMsg(e)); } };
  const review = (im) => <div className="absolute right-1.5 top-1.5 flex gap-1">
    <button type="button" aria-label="Approve" onClick={() => act(() => api.patch(`/editorial/${code}/images/${im.slot}`, { approved: true }), "Image approved")} className={`flex h-7 w-7 items-center justify-center rounded-full ${im.approved === true ? "bg-sky text-white" : "bg-white/90 text-ink"}`} data-testid={`img-approve-${im.slot}`}><Check className="h-4 w-4" /></button>
    <button type="button" aria-label="Reject" onClick={() => act(() => api.patch(`/editorial/${code}/images/${im.slot}`, { approved: false }), "Image rejected")} className={`flex h-7 w-7 items-center justify-center rounded-full ${im.approved === false ? "bg-rose-400 text-white" : "bg-white/90 text-ink"}`} data-testid={`img-reject-${im.slot}`}><X className="h-4 w-4" /></button></div>;
  const retry = (slot) => act(() => api.post(`/editorial/${code}/images/${slot}/retry`), "Regenerating — the new image appears in about a minute");
  return <div className="space-y-4" data-testid="editorial-board-admin">
    <div className="flex flex-wrap gap-2"><QuietButton onClick={back} data-testid="editorial-back">All editorial boards</QuietButton>
      <PrimaryButton onClick={() => act(() => api.post(`/editorial/${code}/approve`), "Board images approved")} data-testid="editorial-approve-all"><Check className="h-4 w-4" />Approve all generated</PrimaryButton>
      <QuietButton onClick={() => window.open(`${BASE}/api/editorial/${code}/card.pdf`, "_blank")} data-testid="editorial-print-card"><Printer className="h-4 w-4" />Print board card</QuietButton></div>
    <EditorialCollage b={b} review={review} onRetry={retry} /></div>;
}

export default function EditorialAdmin() {
  const [j, setJ] = useState(null);
  const [g, setG] = useState(null);
  const [lv, setLv] = useState("");
  const [open, setOpen] = useState(null);
  const load = useCallback(() => { api.get("/editorial/job").then((r) => setJ(r.data)); api.get("/moodboards", { params: { type: "editorial", level: lv || undefined } }).then((r) => setG(r.data)); }, [lv]);
  useEffect(() => { load(); const t = setInterval(() => api.get("/editorial/job").then((r) => setJ(r.data)), 8000); return () => clearInterval(t); }, [load]);
  const run = async () => { try { await api.post("/editorial/generate"); toast.success("Image job started"); load(); } catch (e) { toast.error(errMsg(e)); } };
  if (!j || !g) return <div className="h-96 animate-pulse rounded-[30px] bg-paper-2" />;
  return <div className="space-y-6" data-testid="editorial-admin">
    <PageHead eyebrow="Designer · AI concept imagery" title="Editorial boards" testid="editorial-head">24 editorial boards. Every image is labelled “AI concept — VV Interio” and stays private until a designer approves it.</PageHead>
    <Progress j={j} onRun={run} />
    {open ? <Board code={open} back={() => { setOpen(null); load(); }} onChanged={() => api.get("/editorial/job").then((r) => setJ(r.data))} /> : <>
      <Segmented value={lv} onChange={setLv} testid="editorial-level" options={[{ value: "", label: "All" }, { value: "minimal", label: "Minimal" }, { value: "modern", label: "Modern" }, { value: "royal", label: "Luxe" }]} />
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">{g.boards.map((b) => {
        const n = b.images.filter((x) => x.status === "ready").length;
        return <button type="button" key={b.code} onClick={() => setOpen(b.code)} className="glass overflow-hidden rounded-2xl text-left" data-testid={`editorial-admin-board-${b.code}`}>
          <div className="flex h-10">{b.roles.map((r) => <span key={r.hex} className="flex-1" style={{ background: r.hex }} />)}</div>
          <div className="p-3"><div className="font-serif text-xl leading-tight">{b.name}</div><div className="text-[11px] text-ink/55">{LEVEL[b.level]} · {n}/{b.images.length} approved</div></div></button>;
      })}</div></>}
  </div>;
}
