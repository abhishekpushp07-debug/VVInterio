import { useEffect, useMemo, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { ArrowLeft, ChevronRight } from "lucide-react";
import { api, errMsg } from "../../lib/api";
import { useAuth } from "../../lib/auth";
import { GlassSearch, PageHead, Segmented } from "../../components/glass";
import { inr } from "../../components/cus/Money";
import { QuotationSection } from "../../components/cus/Quotation";

// POL2 P2.1: Studio → Quotations for Owner / Consultant / Estimator. Family name and flat only: no deal, payment or receipt data.
const STATUS = [{ value: "", label: "All" }, { value: "Draft", label: "Draft" }, { value: "Sent", label: "Sent" }, { value: "Used as deal", label: "Used as deal" }];
const TONE = { Draft: "bg-white/80 text-ink", Sent: "bg-emerald-100 text-emerald-900", "Used as deal": "bg-sky-100 text-sky-900" };
export const when = (iso) => new Date(iso).toLocaleString("en-IN", { day: "numeric", month: "short", hour: "numeric", minute: "2-digit", timeZone: "Asia/Kolkata" });
export const opened = (o) => (o.links ? (o.opened_at ? `Opened ${when(o.opened_at)}` : "Not opened yet") : "No link sent");

function Row({ x, go }) {
  return <button type="button" onClick={go} className="glass grid w-full grid-cols-2 items-center gap-2 rounded-2xl p-4 text-left text-sm transition-transform hover:-translate-y-0.5 md:grid-cols-[150px_1fr_110px_120px_130px_150px_20px]" data-testid={`quotes-row-${x.number}`}>
    <span className="font-semibold text-ink" data-testid={`quotes-number-${x.number}`}>{x.number} · v{x.version}</span>
    <span className="min-w-0"><span className="block truncate font-semibold text-ink">{x.family}</span>{x.flat && <span className="block text-xs text-ink/60">Flat {x.flat}</span>}</span>
    <span><span className={`rounded-full px-2.5 py-1 text-xs font-semibold ${TONE[x.status]}`} data-testid={`quotes-status-${x.number}`}>{x.status}</span></span>
    <span className="tabular-nums font-semibold" data-testid={`quotes-total-${x.number}`}>{inr(x.total)}</span>
    <span className="text-xs text-ink/60">{x.design}</span>
    <span className={`text-xs ${x.opened_at ? "font-semibold text-emerald-800" : "text-ink/60"}`} data-testid={`quotes-opened-${x.number}`}>{opened(x)}</span>
    <ChevronRight className="hidden h-4 w-4 text-ink/40 md:block" /></button>;
}

export default function Quotations() {
  const [d, setD] = useState(null);
  const [q, setQ] = useState("");
  const [st, setSt] = useState("");
  const nav = useNavigate();
  useEffect(() => { api.get("/quotations").then((r) => setD(r.data)).catch((e) => setD({ error: errMsg(e) })); }, []);
  const rows = useMemo(() => (d?.quotations || []).filter((x) => (!st || x.status === st) && (!q.trim() || `${x.number} ${x.family} ${x.flat}`.toLowerCase().includes(q.trim().toLowerCase()))), [d, q, st]);
  return <div className="space-y-6" data-testid="quotes-page">
    <PageHead eyebrow="Studio" title="Quotations" testid="quotes-head">Every quotation, newest first. Open one to check rates and lines; sent versions stay frozen.</PageHead>
    <div className="flex flex-wrap items-center gap-3"><Segmented options={STATUS} value={st} onChange={setSt} testid="quotes-filter" />
      <GlassSearch value={q} onChange={setQ} placeholder="Number, family or flat" testid="quotes-search" className="min-w-[240px] flex-1" /></div>
    {!d ? <div className="h-40 lg-skeleton rounded-3xl" /> : d.error ? <p className="text-sm text-ink/60" data-testid="quotes-error">{d.error}</p> : <>
      <p className="text-sm text-ink/60" data-testid="quotes-count">{rows.length} of {d.quotations.length} quotations</p>
      <div className="space-y-2">{rows.map((x) => <Row key={x.number} x={x} go={() => nav(`/studio/quotations/${x.id}`)} />)}</div>
      {!rows.length && <p className="text-sm text-ink/60" data-testid="quotes-empty">No quotations here.</p>}</>}
  </div>;
}

export function QuotationPage() {
  const { qid } = useParams();
  const { user } = useAuth();
  const [h, setH] = useState(null);
  useEffect(() => { api.get(`/quotations/${qid}/versions`).then((r) => setH(r.data)).catch((e) => setH({ error: errMsg(e) })); }, [qid]);
  return <div className="space-y-6" data-testid="quote-page">
    <Link to="/studio/quotations" className="inline-flex min-h-[44px] items-center gap-2 text-sm font-semibold text-ink/70" data-testid="quote-back"><ArrowLeft className="h-4 w-4" />All quotations</Link>
    {h?.error ? <p className="text-sm text-ink/60" data-testid="quote-page-error">{h.error}</p> : h && <>
      <PageHead eyebrow={`Quotation ${h.number}`} title={h.family} testid="quote-page-head">{h.flat ? `Flat ${h.flat}` : ""}</PageHead>
      <QuotationSection seed={qid} role={user?.role} /></>}
  </div>;
}
