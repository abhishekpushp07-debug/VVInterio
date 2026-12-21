import { useCallback, useEffect, useRef, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { Plus, Search, UserPlus } from "lucide-react";
import { toast } from "sonner";
import { api, errMsg } from "../../lib/api";
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "../../components/ui/dialog";
import { VvQuiet, VvShell, cx } from "./kit";
import { AddCustomer, VvTabs, q as qs, useAsk } from "./custParts";

// VVC1 REQ-2075: VV → Customers — search name / phone / flat code, filter tower + stage, Add customer, Owner: Move a family into VV.
function Row({ c, pid }) {
  return <Link to={`/vv/customers/${c.id}${qs(pid)}`} className="vv-card flex border border-forest/10 bg-white/80 min-h-[64px] flex-wrap items-center justify-between gap-3 rounded-2xl px-5 py-3" data-testid={`vv-customer-${c.id}`}>
    <div className="min-w-0"><div className="truncate font-semibold">{c.name}</div><div className="text-xs text-ink/55">{c.phone} · {c.members} member{c.members === 1 ? "" : "s"}</div></div>
    <div className="flex flex-wrap items-center gap-2">
      {c.flats.map((f) => <span key={f.unit_id} className="rounded-full border border-forest/15 bg-white/70 px-2.5 py-1 text-xs font-semibold">{f.name}</span>)}
      {c.due && <span className={`rounded-full px-2.5 py-1 text-xs font-bold text-white ${c.due === "Overdue" ? "bg-red-700" : "bg-amber-700"}`} title={c.next?.note} data-testid={`vv-customer-due-${c.id}`}>{c.due}</span>}
      <span className="vv-tint rounded-full border px-2.5 py-1 text-xs font-semibold" data-testid={`vv-customer-stage-${c.id}`}>{c.stage}</span>
    </div>
  </Link>;
}

function Adopt({ pid, open, onClose, onDone }) {
  const [t, setT] = useState("");
  const [rows, setRows] = useState([]);
  useEffect(() => { const x = setTimeout(() => t.trim().length > 1 ? api.get(`/vv/projects/${pid}/adoptable`, { params: { q: t } }).then((r) => setRows(r.data.families)) : setRows([]), 200); return () => clearTimeout(x); }, [t, pid]);
  const go = async (f) => {
    try {
      const r = await api.post(`/vv/projects/${pid}/customers/adopt`, { family_id: f.id });
      toast.success(r.data.message, { duration: 10000, action: { label: "Undo", onClick: () => api.post(`/vv/customers/${f.id}/unadopt`).then(() => { toast.success(`${f.name} is back in Families`); onDone(); }) } });
      onClose(); onDone();
    } catch (e) { toast.error(errMsg(e)); }
  };
  return <Dialog open={open} onOpenChange={(o) => !o && onClose()}>
    <DialogContent className="vv max-w-lg" data-testid="vv-adopt">
      <DialogTitle className="display text-2xl">Move a family into Veena Vatika</DialogTitle>
      <DialogDescription>Only its project changes — members, flats and history stay as they are.</DialogDescription>
      <input value={t} onChange={(e) => setT(e.target.value)} placeholder="Name, phone or ref" className="glass min-h-[44px] w-full rounded-full px-4 text-base" data-testid="vv-adopt-search" />
      <ul className="max-h-[46vh] space-y-1.5 overflow-y-auto">{rows.map((f) => <li key={f.id}><button onClick={() => go(f)} className="flex min-h-[48px] w-full items-center justify-between gap-3 rounded-2xl border border-forest/10 bg-white/70 px-4 text-left hover:bg-white" data-testid={`vv-adopt-${f.id}`}>
        <span className="font-semibold">{f.name}</span><span className="text-xs text-ink/55">{f.phone}{f.flats.length ? ` · ${f.flats.join(", ")}` : ""}</span></button></li>)}</ul>
    </DialogContent>
  </Dialog>;
}

export default function VvCustomers() {
  const [sp, setSp] = useSearchParams();
  const pid0 = sp.get("project");
  const nav = useNavigate();
  const [d, setD] = useState(null);
  const [err, setErr] = useState("");
  const [text, setText] = useState("");
  const [tower, setTower] = useState("");
  const [stage, setStage] = useState("");
  const [adopt, setAdopt] = useState(false);
  const [more, setMore] = useState(50);
  const seq = useRef(0);
  const [ask, askNode] = useAsk();
  const unit = sp.get("unit") ? { unit_id: sp.get("unit"), name: sp.get("flat") || "this flat" } : null;
  const load = useCallback(() => { const n = ++seq.current; return api.get("/vv/customers", { params: { project: pid0 || undefined, q: text || undefined, tower: tower || undefined, stage: stage || undefined } })
    .then((r) => { if (n === seq.current) { setD(r.data); setMore(50); } }).catch((e) => setErr(errMsg(e))); }, [pid0, text, tower, stage]);  // only the newest answer counts
  useEffect(() => { const t = setTimeout(load, text ? 200 : 0); return () => clearTimeout(t); }, [load, text]);
  if (err) return <p className="glass rounded-[22px] p-6 text-ink/70" data-testid="vv-no-access">{err}</p>;
  if (!d) return null;
  const pid = d.project.id;
  const exportCsv = async () => { try { const r = await api.get("/vv/customers.csv", { params: { project: pid }, responseType: "blob" }); const a = document.createElement("a"); a.href = URL.createObjectURL(r.data); a.download = (r.headers["content-disposition"] || "").match(/filename="([^"]+)"/)?.[1] || "veena-vatika-customers.csv"; a.click(); toast.success("Customers exported"); } catch (e) { toast.error(errMsg(e)); } };
  const closeAdd = () => { sp.delete("add"); sp.delete("unit"); sp.delete("flat"); setSp(sp); };
  return <VvShell title="Families of Veena Vatika" sub={`${d.total} famil${d.total === 1 ? "y" : "ies"} in ${d.project.name}`} back={d.towers_access ? `/vv${qs(pid0)}` : undefined} viewOnly={!d.can_edit} testid="vv-customers"
    right={<div className="flex flex-wrap gap-2">{d.can_move && <button onClick={exportCsv} className="flex min-h-[44px] items-center gap-2 rounded-full bg-white/15 px-4 text-sm font-semibold text-white hover:bg-white/25" data-testid="vv-customers-export">Export CSV</button>}
      {d.is_owner && <button onClick={() => setAdopt(true)} className="flex min-h-[44px] items-center gap-2 rounded-full bg-white/15 px-4 text-sm font-semibold text-white hover:bg-white/25" data-testid="vv-adopt-open"><UserPlus className="h-4 w-4" />Move a family in</button>}
      {d.can_edit && <button onClick={() => { sp.set("add", "1"); setSp(sp); }} className="flex min-h-[44px] items-center gap-2 rounded-full bg-white px-5 text-sm font-semibold text-[var(--vv-red)]" data-testid="vv-add-customer-open"><Plus className="h-4 w-4" />Add family</button>}</div>}>
    <VvTabs pid={pid0} active="customers" towers={d.towers_access} />
    <div className="mb-4 flex flex-wrap items-center gap-3">
      <div className="glass flex min-h-[44px] min-w-[220px] flex-1 items-center gap-2 rounded-full px-4"><Search className="h-4 w-4 text-ink/40" /><input value={text} onChange={(e) => setText(e.target.value)} placeholder="Name, phone or flat" className="flex-1 bg-transparent text-base outline-none" aria-label="Search families" data-testid="vv-customers-search" /></div>
      <select value={tower} onChange={(e) => setTower(e.target.value)} className="glass min-h-[44px] rounded-full px-4 text-sm font-semibold" data-testid="vv-customers-tower"><option value="">All towers</option>{d.towers.map((t) => <option key={t.id} value={t.id}>{t.name}</option>)}</select>
    </div>
    <div className="mb-6 flex flex-wrap gap-2" data-testid="vv-customers-stages">
      <button onClick={() => setStage("")} className="vv-chip min-h-[44px] rounded-full px-4 text-sm font-semibold" data-on={!stage} data-testid="vv-stage-all">All</button>
      {d.stages.map((s) => <button key={s} onClick={() => setStage(stage === s ? "" : s)} className="vv-chip min-h-[44px] rounded-full px-4 text-sm font-semibold" data-on={stage === s} data-testid={`vv-stage-${s.toLowerCase().replace(/ /g, "-")}`}>{s} · {d.counts[s]}</button>)}
    </div>
    <p className="mb-3 text-xs font-semibold text-ink/55" data-testid="vv-customers-shown">{d.shown} shown</p>
    <div className={cx("grid gap-2")} data-testid="vv-customers-list">{d.customers.slice(0, more).map((c) => <Row key={c.id} c={c} pid={pid0} />)}</div>
    {d.shown > more && <VvQuiet onClick={() => setMore(more + 100)} className="mt-3 min-h-[44px]" data-testid="vv-customers-more">Show more ({d.shown - more} left)</VvQuiet>}
    {!d.shown && <div className="glass rounded-2xl p-6 text-sm text-ink/60" data-testid="vv-customers-empty">No families match. {d.can_edit && <VvQuiet onClick={() => { sp.set("add", "1"); setSp(sp); }}>Add family</VvQuiet>}</div>}
    <AddCustomer pid={pid} open={sp.get("add") === "1"} unit={unit} ask={ask} onClose={closeAdd} onSaved={(c) => nav(`/vv/customers/${c.id}${qs(pid0)}`)} />
    <Adopt pid={pid} open={adopt} onClose={() => setAdopt(false)} onDone={load} />
    {askNode}
  </VvShell>;
}
