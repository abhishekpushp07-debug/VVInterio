import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { AlertTriangle, ChevronRight } from "lucide-react";
import { api, errMsg } from "../../lib/api";
import { GlassSearch, PageHead, Segmented, Stat } from "../../components/glass";
import { inr } from "../../components/cus/Money";
import { GstSummary } from "./GstSummary";
import { PhoneHint, WaReminder } from "../../components/cus/WhatsApp";

const FILTERS = [{ value: "all", label: "All" }, { value: "overdue", label: "Overdue" }, { value: "due_7", label: "Due in 7 days" }, { value: "fully_paid", label: "Fully paid" }];
const SORTS = { balance: ["Balance (high first)", (a, b) => b.balance - a.balance], overdue: ["Overdue (high first)", (a, b) => b.overdue - a.overdue],
  next: ["Next due date", (a, b) => (a.next?.due || "9999").localeCompare(b.next?.due || "9999")], name: ["Name", (a, b) => (a.name || "").localeCompare(b.name || "")] };
const fmtDate = (d) => (d ? new Date(`${d}T00:00:00`).toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric" }) : "No date");

const Totals = ({ t }) => (
  <div className="grid grid-cols-2 gap-3 lg:grid-cols-5" data-testid="collections-totals">
    <Stat label="Total deals" value={inr(t.deals)} testid="collections-total-deals" />
    <Stat label="Collected" value={inr(t.collected)} testid="collections-total-collected" />
    <Stat label="Balance due" value={inr(t.balance)} testid="collections-total-balance" />
    <Stat label="Overdue" value={inr(t.overdue)} tone={t.overdue ? "text-[#b3261e]" : undefined} testid="collections-total-overdue" />
    <Stat label="Collected this month" value={inr(t.month)} testid="collections-total-month" />
    <p className="col-span-2 text-sm text-ink/60 lg:col-span-5" data-testid="collections-scope-note">These totals cover current families with a deal. The GST summary counts every receipt in the month, including archived families.</p>
  </div>
);

const NextDue = ({ n }) => (n ? <span>{n.name} · {fmtDate(n.due)} · {inr(n.amount)}</span> : <span className="text-ink/50">Nothing due</span>);

function Row({ r, open }) {
  const remind = r.overdue > 0 || r.due_7;
  return (
    <div className="flex flex-col gap-2 lg:flex-row lg:items-center">
    <button type="button" onClick={open} data-testid={`collections-row-${r.ref || r.family_id}`}
      className="glass flex w-full min-h-[64px] flex-col gap-2 rounded-2xl px-4 py-3 text-left transition-colors hover:bg-white/70 lg:grid lg:grid-cols-[1.6fr_1fr_1fr_1fr_1.8fr_auto] lg:items-center lg:gap-4">
      <div><div className="font-semibold text-ink">{r.name}</div><div className="text-xs text-ink/55">{r.ref}</div></div>
      <div className="text-sm"><span className="text-ink/55 lg:hidden">Total </span>{inr(r.total)}</div>
      <div className="text-sm"><span className="text-ink/55 lg:hidden">Paid </span>{inr(r.paid)}</div>
      <div className="text-sm font-semibold" data-testid={`collections-balance-${r.ref || r.family_id}`}><span className="font-normal text-ink/55 lg:hidden">Balance </span>{inr(r.balance)}</div>
      <div className="text-sm"><span className="text-ink/55 lg:hidden">Next due </span><NextDue n={r.next} />
        {r.overdue > 0 && <span className="ml-2 inline-flex items-center gap-1 rounded-full bg-[#fdecea] px-2 py-0.5 text-xs font-semibold text-[#b3261e]" data-testid={`collections-overdue-${r.ref || r.family_id}`}><AlertTriangle className="h-3 w-3" />Overdue {inr(r.overdue)}</span>}
        {r.fully_paid && <span className="ml-2 rounded-full bg-sand/60 px-2 py-0.5 text-xs font-semibold text-ink/70">Fully paid</span>}
      </div>
      <ChevronRight className="hidden h-5 w-5 text-ink/40 lg:block" />
    </button>
    {remind && <div className="shrink-0 lg:w-[190px]"><WaReminder fid={r.family_id} ok={r.mobile_ok} last={r.last_reminded} testid={`collections-wa-${r.ref || r.family_id}`} /></div>}
    </div>
  );
}

function CollectionsList({ data }) {
  const nav = useNavigate();
  const [filter, setFilter] = useState("all");
  const [q, setQ] = useState("");
  const [sort, setSort] = useState("balance");
  const rows = useMemo(() => {
    const s = q.trim().toLowerCase();
    return data.rows.filter((r) => (filter === "all" || (filter === "overdue" ? r.overdue > 0 : r[filter])) && (!s || `${r.name} ${r.ref}`.toLowerCase().includes(s))).sort(SORTS[sort][1]);
  }, [data, filter, q, sort]);
  return (
    <section className="mt-8 space-y-4" data-testid="collections-list">
      <PhoneHint missing={data.phone_missing} />
      <div className="flex flex-wrap items-center gap-3">
        <Segmented options={FILTERS.map((f) => ({ ...f, label: `${f.label} (${data.counts[f.value]})` }))} value={filter} onChange={setFilter} testid="collections-filter" />
        <GlassSearch value={q} onChange={setQ} placeholder="Search name or reference" testid="collections-search" className="min-w-[220px] flex-1" />
        <label className="text-sm font-semibold text-ink/70">Sort{" "}
          <select value={sort} onChange={(e) => setSort(e.target.value)} data-testid="collections-sort" className="glass ml-1 h-11 rounded-2xl px-3 text-sm text-ink">
            {Object.entries(SORTS).map(([k, [label]]) => <option key={k} value={k}>{label}</option>)}
          </select>
        </label>
      </div>
      <div className="hidden grid-cols-[1.6fr_1fr_1fr_1fr_1.8fr_auto] gap-4 px-4 text-[11px] font-semibold uppercase tracking-[0.1em] text-ink/50 lg:grid">
        <span>Family</span><span>Total</span><span>Paid</span><span>Balance</span><span>Next due</span><span />
      </div>
      {rows.length ? rows.map((r) => <Row key={r.family_id} r={r} open={() => nav(`/families/${r.family_id}#payments`)} />)
        : <p className="glass rounded-2xl p-6 text-ink/60" data-testid="collections-empty">{data.rows.length ? "No family matches this view." : "No deals yet. Collections appear here once a family has a deal."}</p>}
    </section>
  );
}

export default function Collections() {
  const [tab, setTab] = useState("collections");
  const [data, setData] = useState(null);
  const [err, setErr] = useState("");
  useEffect(() => { api.get("/cus3/collections").then((r) => setData(r.data)).catch((e) => setErr(e?.response?.status === 403 ? "Collections and the GST summary are for the owner and consultants." : errMsg(e))); }, []);
  return (
    <div className="mx-auto max-w-7xl" data-testid="collections-page">
      <PageHead eyebrow="Money" title="Collections" testid="collections-head">
        {!err && <Segmented options={[{ value: "collections", label: "Collections" }, { value: "gst", label: "GST summary" }]} value={tab} onChange={setTab} testid="collections-tab" />}
      </PageHead>
      {err && <p className="glass rounded-2xl p-5 text-[#b3261e]" data-testid="collections-error">{err}</p>}
      {tab === "collections" && data && <><Totals t={data.totals} /><CollectionsList data={data} /></>}
      {tab === "collections" && !data && !err && <p className="text-ink/60" data-testid="collections-loading">Loading collections…</p>}
      {tab === "gst" && !err && <GstSummary />}
    </div>
  );
}
