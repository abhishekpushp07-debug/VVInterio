import { useCallback, useEffect, useMemo, useState } from "react";
import { toast } from "sonner";
import { api, errMsg } from "../lib/api";
import { Chip, GlassSearch, PageHead, PrimaryButton, Segmented, Stat } from "../components/glass";
import { Accordion, AccordionContent, AccordionItem, AccordionTrigger } from "../components/ui/accordion";
import { Dialog, DialogContent, DialogTitle } from "../components/ui/dialog";
import { Textarea } from "../components/ui/textarea";
import { Denied } from "./People";
import { cn } from "../lib/utils";

const TONE = { Pending: "soft", Active: "line", Blocked: "danger", Verified: "ok", Reopened: "brass" };

function EditPocket({ p, statuses, onClose, onSaved }) {
  const [status, setStatus] = useState(p?.status);
  const [note, setNote] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  useEffect(() => { setStatus(p?.status); setNote(p?.note || ""); setError(""); }, [p]);
  const save = async () => {
    setBusy(true); setError("");
    try { const { data } = await api.patch(`/ledger/${p.id}`, { status, note }, { params: { plan: p.id.startsWith("V") ? "v4" : "pdf" } }); toast.success(`${p.id} → ${data.status}`); onSaved(data); }
    catch (e) { setError(errMsg(e)); } finally { setBusy(false); }
  };
  return (
    <Dialog open={!!p} onOpenChange={(o) => !o && onClose()}>
      <DialogContent className="max-w-lg border-0 bg-paper p-7" data-testid="pocket-dialog">
        {p && <>
          <div className="font-mono text-xs text-brass">{p.id} · PDF p.{p.page}</div>
          <DialogTitle className="display text-2xl leading-snug">{p.title}</DialogTitle>
          <p className="text-sm text-ink/60">Pass: {p.pass}</p>
          <Segmented options={statuses} value={status} onChange={setStatus} testid="pocket-status" className="mt-2 flex w-full flex-wrap" />
          <Textarea value={note} onChange={(e) => setNote(e.target.value)} rows={4} data-testid="pocket-note-input"
            placeholder={status === "Verified" ? "Evidence: what was tested and the result" : status === "Blocked" ? "Reason and the missing input" : "Note (optional)"}
            className="glass rounded-2xl border-white/80" />
          {error && <div role="alert" className="rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-medium text-red-800" data-testid="pocket-error">{error}</div>}
          <PrimaryButton onClick={save} loading={busy} data-testid="pocket-save-btn">Save status</PrimaryButton>
          {p.history?.length > 0 && (
            <div className="max-h-40 space-y-1 overflow-y-auto border-t border-sand pt-3 text-xs text-ink/60">
              {p.history.slice().reverse().map((h, i) => <div key={i}>{h.from} → {h.to} · {h.by} · {h.note}</div>)}
            </div>
          )}
        </>}
      </DialogContent>
    </Dialog>
  );
}

export default function Ledger() {
  const [d, setD] = useState(null);
  const [denied, setDenied] = useState("");
  const [filter, setFilter] = useState("All");
  const [q, setQ] = useState("");
  const [edit, setEdit] = useState(null);
  const [plan, setPlan] = useState("pdf");
  const load = useCallback(() => api.get("/ledger", { params: { plan } }).then((r) => setD(r.data)).catch((e) => setDenied(errMsg(e))), [plan]);
  useEffect(() => { load(); }, [load]);
  const phases = useMemo(() => {
    if (!d) return [];
    const t = q.trim().toLowerCase();
    return d.phases.map((ph) => ({ ...ph, shown: ph.pockets.filter((p) => (filter === "All" || p.status === filter) && (!t || `${p.id} ${p.title} ${p.pass}`.toLowerCase().includes(t))) }))
      .filter((ph) => ph.shown.length);
  }, [d, filter, q]);
  if (denied) return <><PageHead eyebrow="Owner" title="Pocket ledger" /><Denied message={denied} testid="ledger-denied" /></>;
  if (!d) return <div className="h-96 animate-pulse rounded-3xl bg-paper-2" />;
  return (
    <div>
      <PageHead eyebrow={`Owner · ${d.total} pockets · ${d.phases.length} phases`} title="Pocket ledger" testid="ledger-title" />
      <Segmented value={plan} onChange={(x) => { setD(null); setPlan(x); }} testid="ledger-plan-tabs" options={[{ value: "pdf", label: "PDF ledger (800)" }, { value: "v4", label: "Master plan v4" }]} />
      <div className="mb-8 grid grid-cols-2 gap-3 md:grid-cols-5" data-testid="ledger-counts">
        {d.statuses.map((s) => <Stat key={s} label={s} value={d.counts[s]} testid={`ledger-count-${s.toLowerCase()}`} />)}
      </div>
      <div className="mb-8 flex flex-col gap-3 lg:flex-row lg:items-center">
        <GlassSearch value={q} onChange={setQ} placeholder="Search pocket ID, title or pass condition" testid="ledger-search" className="lg:flex-1" />
        <Segmented options={["All", ...d.statuses]} value={filter} onChange={setFilter} testid="ledger-filter" />
      </div>
      <Accordion type="multiple" defaultValue={["P01"]} className="space-y-3" data-testid="ledger-phases">
        {phases.map((ph) => (
          <AccordionItem key={ph.code} value={ph.code} className="rounded-2xl border border-sand bg-white/55 px-5" data-testid={`ledger-phase-${ph.code}`}>
            <AccordionTrigger className="min-h-[60px] hover:no-underline">
              <div className="flex flex-1 flex-wrap items-center gap-x-4 gap-y-1 text-left">
                <span className="font-mono text-xs text-brass">{ph.code}</span>
                <span className="font-serif text-xl text-forest">{ph.name}</span>
                <span className="flex flex-wrap gap-1">{Object.entries(ph.counts).map(([s, c]) => <Chip key={s} tone={TONE[s]}>{s} {c}</Chip>)}</span>
              </div>
            </AccordionTrigger>
            <AccordionContent>
              <div className="divide-y divide-sand">
                {ph.shown.map((p) => (
                  <button key={p.id} type="button" onClick={() => setEdit(p)} data-testid={`pocket-row-${p.id}`}
                    className="grid w-full grid-cols-[80px_1fr] gap-x-4 gap-y-1 py-3 text-left transition-colors hover:bg-white/60 md:grid-cols-[80px_1.2fr_1fr_60px_100px] md:items-center">
                    <span className="font-mono text-xs text-forest">{p.id}</span>
                    <span className="text-sm font-medium text-ink">{p.title}</span>
                    <span className="col-start-2 text-xs text-ink/55 md:col-start-auto">{p.pass}{p.note && <span className="block text-ink/70">— {p.note}</span>}</span>
                    <span className="col-start-2 font-mono text-[11px] text-ink/45 md:col-start-auto">p.{p.page}</span>
                    <span className={cn("col-start-2 md:col-start-auto")}><Chip tone={TONE[p.status]} data-testid={`pocket-status-${p.id}`}>{p.status}</Chip></span>
                  </button>
                ))}
              </div>
            </AccordionContent>
          </AccordionItem>
        ))}
      </Accordion>
      <EditPocket p={edit} statuses={d.statuses} onClose={() => setEdit(null)} onSaved={() => { setEdit(null); load(); }} />
    </div>
  );
}
