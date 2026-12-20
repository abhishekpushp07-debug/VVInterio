import { Dialog, DialogContent, DialogDescription, DialogTitle } from "../../components/ui/dialog";
import { BASE } from "../../lib/api";

// HJ1 — small pieces of the Home Jewels studio page.
export const pill = "glass inline-flex min-h-[40px] items-center gap-1.5 rounded-full px-4 text-xs font-semibold transition-transform hover:-translate-y-px disabled:opacity-40";
export const dark = "inline-flex min-h-[40px] items-center gap-1.5 rounded-full bg-ink px-4 text-xs font-semibold text-white transition-transform hover:-translate-y-px disabled:opacity-40";
export const STATUSES = ["ready", "approved", "held", "rejected"];

export function Categories({ cats, pick }) {
  return <div className="glass overflow-hidden rounded-2xl" data-testid="hj-categories">
    <div className="grid grid-cols-[1fr_repeat(4,64px)] gap-2 border-b border-ink/10 px-4 py-2 text-[11px] font-semibold uppercase tracking-wide text-ink/50">
      <span>Category</span>{STATUSES.map((s) => <span key={s} className="text-right">{s}</span>)}</div>
    {cats.map((c) => <button key={c.key} disabled={!!c.excluded} onClick={() => pick(c.key)} data-testid={`hj-cat-${c.key}`}
      className="grid w-full grid-cols-[1fr_repeat(4,64px)] items-center gap-2 border-b border-ink/5 px-4 py-2.5 text-left text-sm transition-colors hover:bg-ink/5 disabled:hover:bg-transparent">
      <span className={c.excluded ? "text-ink/40" : "font-medium"}>{c.name}
        {c.excluded && <span className="ml-2 rounded-full bg-amber-100 px-2 py-0.5 text-[11px] font-semibold text-amber-900" data-testid={`hj-excluded-${c.key}`} title={c.excluded}>Excluded · {c.excluded}</span>}</span>
      {STATUSES.map((s) => <span key={s} className={`text-right tabular-nums ${s === "ready" && !c.excluded && c.ready < 20 ? "text-red-700" : ""}`} data-testid={`hj-cat-${c.key}-${s}`}>{c.excluded ? "—" : c[s]}</span>)}
    </button>)}
  </div>;
}

export function Report({ rep }) {
  const r = rep?.totals;
  if (!r?.candidates) return <p className="text-sm text-ink/50" data-testid="hj-report-empty">No run yet.</p>;
  const row = (k, v, id) => <div key={k} className="flex justify-between border-b border-ink/5 py-1.5 text-sm" data-testid={id}><span>{k}</span><span className="tabular-nums font-semibold">{v}</span></div>;
  return <div className="grid gap-6 md:grid-cols-3" data-testid="hj-report">
    <div className="glass rounded-2xl p-5"><div className="eyebrow mb-3">All runs ({r.runs}) · last {rep.run?.state}</div>
      {row("Candidates", r.candidates, "hj-report-candidates")}
      {Object.entries(r.by_source || {}).map(([k, v]) => row(`· ${k}`, v, `hj-report-source-${k}`))}
      {row("Tags done", `${r.tagged ?? 0} · Check tags ${r.check_tags ?? 0}`, "hj-report-tagged")}
      {row("AI spend", `₹${rep.spent_inr} of ₹${rep.cap_inr}`, "hj-report-spend")}
      {rep.run?.report?.stopped && <p className="mt-2 text-xs text-red-700">{rep.run.report.stopped}</p>}</div>
    <div className="glass rounded-2xl p-5"><div className="eyebrow mb-3">Rejected by reason</div>
      {Object.entries(r.rejects || {}).sort((a, b) => b[1] - a[1]).map(([k, v]) => row(rep.reasons[k] || k, v, `hj-report-reject-${k}`))}</div>
    <div className="glass rounded-2xl p-5"><div className="eyebrow mb-3">Ready or approved per category</div>
      {Object.entries(r.ready || {}).sort((a, b) => a[1] - b[1]).map(([k, v]) => row(k, v, `hj-report-ready-${k}`))}</div>
  </div>;
}

export function Details({ item, onClose }) {
  return <Dialog open onOpenChange={(o) => !o && onClose()}><DialogContent className="max-w-3xl" data-testid="hj-details">
    <DialogTitle>{item.title || "Home Jewel"}</DialogTitle>
    <DialogDescription>{item.width}×{item.height} · fit {item.fit_score} · beauty {item.beauty}/10</DialogDescription>
    <img src={`${BASE}${item.large}`} alt={item.title} className="max-h-[55vh] w-full rounded-xl object-contain" />
    <dl className="grid grid-cols-[110px_1fr] gap-x-3 gap-y-1 text-sm">
      <dt className="text-ink/50">Source</dt><dd data-testid="hj-detail-source">{item.source}</dd>
      <dt className="text-ink/50">Source URL</dt><dd className="truncate"><a href={item.source_url} target="_blank" rel="noreferrer" className="underline" data-testid="hj-detail-url">{item.source_url}</a></dd>
      <dt className="text-ink/50">Author</dt><dd data-testid="hj-detail-author">{item.author || "—"}</dd>
      <dt className="text-ink/50">Licence</dt><dd data-testid="hj-detail-licence">{item.licence?.label || item.licence}</dd>
      <dt className="text-ink/50">Credit</dt><dd data-testid="hj-detail-credit">{item.credit?.text || [item.credit?.name, item.credit?.source].filter(Boolean).join(" · ") || "—"}</dd>
      {item.ai?.reason && <><dt className="text-ink/50">AI check</dt><dd>{item.ai.reason}</dd></>}
    </dl>
  </DialogContent></Dialog>;
}
