import { useEffect, useMemo, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { ArrowLeft, BellRing, ChevronRight, MessageCircle, Phone } from "lucide-react";
import { toast } from "sonner";
import { api, errMsg } from "../../lib/api";
import { useAuth } from "../../lib/auth";
import { GlassSearch, PageHead, Segmented } from "../../components/glass";
import { inr } from "../../components/cus/Money";
import { QuotationSection } from "../../components/cus/Quotation";
import { openWa } from "../../components/cus/WhatsApp";
import { FollowNotes } from "../../components/cus/FollowNotes";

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

// FOL1: follow-ups (Owner / Consultant), India time; nothing is sent automatically
const day = (d) => new Date(`${d}T12:00:00+05:30`).toLocaleDateString("en-IN", { weekday: "short", day: "numeric", month: "short", timeZone: "Asia/Kolkata" });
const GROUP_NOTE = { callback_today: (x) => (x.overdue ? `Call-back was due ${day(x.callback_on)}` : "Call back today"), waiting: (x) => `Call back on ${day(x.callback_on)}`, opened_today: (x) => `Opened ${when(x.opened_at)}`, expiring: (x) => `Link${x.link_version !== x.version ? ` (v${x.link_version})` : ""} expires ${when(x.expires_at)} · not opened`, silent: (x) => `Sent ${when(x.sent_at)}${x.last_link_at ? ` · last link ${when(x.last_link_at)}` : ""}` };

function FollowItem({ g, x, go, extra, reload }) {
  return <li className="space-y-2 rounded-xl bg-white/60 p-3 text-sm" data-testid={`fu-${g}-${x.number}`}>
    <button type="button" onClick={go} className="block min-h-[44px] w-full text-left" data-testid={`fu-open-${g}-${x.number}`}>
      <span className="font-semibold text-ink">{x.number} · v{x.version}</span> <span className="text-ink/80">{x.family}{x.flat ? ` · Flat ${x.flat}` : ""}</span>
      <span className="block text-xs text-ink/60" data-testid={`fu-when-${g}-${x.number}`}>{GROUP_NOTE[g](x)}</span></button>
    <div className="flex flex-wrap gap-2">{x.tel && <a href={`tel:${x.tel}`} className="inline-flex min-h-[44px] items-center gap-1 rounded-full bg-white/80 px-4 text-sm font-semibold text-ink" data-testid={`fu-call-${g}-${x.number}`}><Phone className="h-4 w-4" />Call</a>}
    {extra}</div>
    <FollowNotes x={x} g={g} onSaved={reload} /></li>;
}

function FollowUps({ nav }) {
  const [d, setD] = useState(null);
  const [all, setAll] = useState({});
  const load = () => api.get("/quotations/follow-ups").then((r) => setD(r.data)).catch((e) => setD({ error: errMsg(e) }));
  useEffect(() => { load(); }, []); // eslint-disable-line react-hooks/exhaustive-deps
  // F1.2: a fresh 7-day link for the same sent version through the POL1 link flow; the old link keeps working until its own expiry
  const resend = async (x) => { if (await openWa(`/quotations/${x.quotation_id}/links`, {})) { toast.success("New 7-day link opened in WhatsApp"); load(); } };
  const btn = (x, g) => <button type="button" onClick={() => resend(x)} className="inline-flex min-h-[44px] items-center gap-1 rounded-full bg-ink px-4 text-sm font-semibold text-white" data-testid={`fu-resend-${g}-${x.number}`}><MessageCircle className="h-4 w-4" />Resend</button>;
  if (!d) return <div className="h-24 lg-skeleton rounded-3xl" />;
  if (d.error) return <p className="text-sm text-ink/60" data-testid="fu-error">{d.error}</p>;
  const group = (g) => <div key={g.id} className={`space-y-2 ${g.id === "callback_today" && g.items.length ? "rounded-2xl bg-amber-50/80 p-3" : ""}`} data-testid={`fu-group-${g.id}`}>
    {g.label && <p className="text-sm font-semibold text-ink">{g.label} <span className="text-ink/60" data-testid={`fu-count-${g.id}`}>({g.items.length})</span></p>}
    {g.items.length ? <ul className={`gap-2 ${g.id === "callback_today" ? "grid md:grid-cols-2 lg:grid-cols-3" : "space-y-2"}`}>{g.items.slice(0, all[g.id] ? undefined : 3).map((x) => <FollowItem key={`${x.number}-${x.link_id || ""}`} g={g.id} x={x} go={() => nav(`/studio/quotations/${x.quotation_id}`)} extra={!["opened_today", "waiting"].includes(g.id) && btn(x, g.id)} reload={load} />)}
      {g.items.length > 3 && !all[g.id] && <li><button type="button" onClick={() => setAll((o) => ({ ...o, [g.id]: true }))} className="min-h-[44px] text-sm font-semibold text-ink/70" data-testid={`fu-more-${g.id}`}>Show all {g.items.length}</button></li>}</ul>
      : <p className="text-xs text-ink/55" data-testid={`fu-empty-${g.id}`}>{g.id === "waiting" ? "No call-backs booked." : "Nothing here today."}</p>}</div>;
  return <section className="glass space-y-4 rounded-[26px] p-5" data-testid="fu-panel">
    <h2 className="flex flex-wrap items-baseline gap-x-3 font-serif text-2xl text-ink"><span className="inline-flex items-center gap-2"><BellRing className="h-5 w-5" />Follow-ups</span><span className="basis-full font-sans text-sm text-ink/60 sm:basis-auto">India time · nothing is sent for you</span></h2>
    {d.groups.filter((g) => g.id === "callback_today").map(group)}
    <div className="grid gap-4 lg:grid-cols-3">{d.groups.filter((g) => !["callback_today", "waiting"].includes(g.id)).map(group)}</div>
    {d.groups.filter((g) => g.id === "waiting").map((g) => <details key={g.id} className="rounded-2xl bg-white/40 p-3" data-testid="fu-waiting">
      <summary className="min-h-[44px] cursor-pointer content-center text-sm font-semibold text-ink" data-testid="fu-waiting-toggle">{g.label} <span className="text-ink/60" data-testid="fu-count-waiting">({g.items.length})</span></summary>{group({ ...g, label: null })}</details>)}
  </section>;
}

export default function Quotations() {
  const [d, setD] = useState(null);
  const [q, setQ] = useState("");
  const [st, setSt] = useState("");
  const nav = useNavigate();
  const { user } = useAuth();
  useEffect(() => { api.get("/quotations").then((r) => setD(r.data)).catch((e) => setD({ error: errMsg(e) })); }, []);
  const rows = useMemo(() => (d?.quotations || []).filter((x) => (!st || x.status === st) && (!q.trim() || `${x.number} ${x.family} ${x.flat}`.toLowerCase().includes(q.trim().toLowerCase()))), [d, q, st]);
  return <div className="space-y-6" data-testid="quotes-page">
    <PageHead eyebrow="Studio" title="Quotations" testid="quotes-head">Every quotation, newest first. Open one to check rates and lines; sent versions stay frozen.</PageHead>
    {["Owner", "Consultant"].includes(user?.role) && <FollowUps nav={nav} />}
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
