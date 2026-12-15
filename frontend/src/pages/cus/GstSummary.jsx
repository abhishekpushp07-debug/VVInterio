import { useCallback, useEffect, useState } from "react";
import { Download, Package } from "lucide-react";
import { toast } from "sonner";
import { api, errMsg } from "../../lib/api";
import { QuietButton, Stat } from "../../components/glass";
import { inr } from "../../components/cus/Money";

const monthName = (m) => new Date(`${m}-01T00:00:00`).toLocaleDateString("en-IN", { month: "long", year: "numeric" });
const pct = (x) => (x.gst_pct == null ? "—" : `${x.gst_pct}%`);

const Lines = ({ rows, testid, cancelled }) => (
  <div className="overflow-x-auto rounded-2xl border border-sand bg-white/55" data-testid={testid}>
    <table className="w-full min-w-[760px] text-sm">
      <thead className="text-left text-[11px] uppercase tracking-[0.1em] text-ink/50">
        <tr>{["Receipt", "Date", "Family", "Amount", "Taxable", "GST %", "GST", "Mode", cancelled ? "Reason" : "Rule"].map((h) => <th key={h} className="px-3 py-2 font-semibold">{h}</th>)}</tr>
      </thead>
      <tbody>
        {rows.map((x) => (
          <tr key={x.id} className="border-t border-sand/70" data-testid={`gst-line-${x.receipt_no}`}>
            <td className="whitespace-nowrap px-3 py-2 font-semibold">{x.receipt_no}</td><td className="whitespace-nowrap px-3 py-2">{x.date}</td><td className="px-3 py-2">{x.family}</td>
            <td className="px-3 py-2">{inr(x.amount)}</td><td className="px-3 py-2">{x.taxable == null ? "—" : inr(x.taxable)}</td><td className="px-3 py-2">{pct(x)}</td>
            <td className="px-3 py-2">{x.gst == null ? "—" : inr(x.gst)}</td><td className="px-3 py-2">{x.mode}</td>
            <td className="px-3 py-2 text-ink/65">{cancelled ? x.cancel_reason : x.rule}</td>
          </tr>))}
      </tbody>
    </table>
  </div>
);

export function GstSummary() {
  const [month, setMonth] = useState("");
  const [d, setD] = useState(null);
  const [err, setErr] = useState("");
  const load = useCallback((m) => api.get("/cus3/gst", { params: m ? { month: m } : {} }).then((r) => { setD(r.data); setMonth(r.data.month); setErr(""); }).catch((e) => setErr(errMsg(e))), []);
  useEffect(() => { load(""); }, [load]);
  const [packing, setPacking] = useState(false);
  const any = !!d && d.receipts.length + d.cancelled.length > 0;
  const pack = async () => {
    setPacking(true);
    try {
      const r = await api.get("/cus4/pack.zip", { params: { month }, responseType: "blob" });
      const u = URL.createObjectURL(r.data); const a = document.createElement("a"); a.href = u; a.download = `VV-Accounts-${month}.zip`; a.click(); setTimeout(() => URL.revokeObjectURL(u), 2000);
    } catch (e) { toast.error(errMsg(e)); }
    setPacking(false);
  };
  const csv = async () => {
    try {
      const r = await api.get("/cus3/gst.csv", { params: { month }, responseType: "blob" });
      const u = URL.createObjectURL(r.data); const a = document.createElement("a"); a.href = u; a.download = `VV-GST-${month}.csv`; a.click(); setTimeout(() => URL.revokeObjectURL(u), 2000);
    } catch (e) { toast.error(errMsg(e)); }
  };
  if (err && !d) return <p className="glass rounded-2xl p-5 text-[#b3261e]" data-testid="gst-error">{err}</p>;
  if (!d) return <p className="text-ink/60" data-testid="gst-loading">Loading GST summary…</p>;
  const s = d.summary;
  return (
    <section className="space-y-5" data-testid="gst-summary">
      <div className="flex flex-wrap items-center gap-3">
        <label className="text-sm font-semibold text-ink/70">Month{" "}
          <select value={month} onChange={(e) => load(e.target.value)} data-testid="gst-month" className="glass ml-1 h-11 rounded-2xl px-3 text-sm text-ink">
            {d.months.map((m) => <option key={m} value={m}>{monthName(m)}</option>)}
          </select>
        </label>
        <QuietButton onClick={csv} data-testid="gst-csv-download"><Download className="h-4 w-4" />Download CSV</QuietButton>
        <QuietButton onClick={pack} disabled={!any || packing} data-testid="gst-pack-download"><Package className="h-4 w-4" />{packing ? "Preparing pack…" : "Download month pack"}</QuietButton>
        {!any && <span className="text-sm text-ink/60" data-testid="gst-pack-none">No receipts this month</span>}
      </div>
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <Stat label="Receipts" value={s.receipts} testid="gst-receipts" />
        <Stat label="Amount received" value={inr(s.received)} testid="gst-received" />
        <Stat label="Taxable value" value={inr(s.taxable)} testid="gst-taxable" />
        <Stat label="GST collected" value={inr(s.gst)} testid="gst-collected" />
      </div>
      <p className="text-sm text-ink/60" data-testid="gst-note">Taxable value and GST are totals of the {s.with_gst} receipt{s.with_gst === 1 ? "" : "s"} that carry GST, exactly as stored on each receipt.
        {s.old_rule ? ` ${s.old_rule} older receipt${s.old_rule === 1 ? " uses" : "s use"} the earlier GST-on-top rule.` : ""}</p>
      {d.receipts.length ? <Lines rows={d.receipts} testid="gst-lines" /> : <p className="glass rounded-2xl p-6 text-ink/60" data-testid="gst-empty">No receipts in {monthName(month)}.</p>}
      {d.cancelled.length > 0 && <><h2 className="pt-2 text-base font-semibold text-ink md:text-lg">Cancelled receipts (not counted)</h2><Lines rows={d.cancelled} testid="gst-cancelled" cancelled /></>}
    </section>
  );
}
