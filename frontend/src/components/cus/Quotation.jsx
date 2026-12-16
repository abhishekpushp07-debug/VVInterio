import { useCallback, useEffect, useState } from "react";
import { Check, Download, FilePlus2, HandCoins, Send } from "lucide-react";
import { toast } from "sonner";
import { api, errMsg } from "../../lib/api";
import { PrimaryButton, QuietButton } from "../glass";
import { inr } from "./Money";

// COST1: the family's itemised quotation (sales roles only). A sent version is frozen; an edit to it starts the next version.
const UNIT = { sqft: "sq ft", rft: "rft", nos: "nos" };
const card = "glass rounded-[26px] p-5";

function Line({ x, q, canRate, onSave }) {
  const [qty, setQty] = useState(String(x.qty));
  useEffect(() => setQty(String(x.qty)), [x.qty]);
  const saveQty = () => { if (Number(qty) !== x.qty && qty !== "") onSave(x.id, { qty: Number(qty) }); };
  const rate = () => {
    const v = window.prompt(`New rate for ${x.item} (₹ per ${UNIT[x.basis]})`, String(x.rate / 100));
    if (v == null) return;
    const why = window.prompt("Why this rate? (kept with the quotation)", "");
    if (why != null) onSave(x.id, { rate: Number(v), reason: why });
  };
  return <tr className="border-t border-ink/5 align-top" data-testid={`quote-line-${x.id}`}>
    <td className="py-2 pr-2"><div className="font-semibold text-ink">{x.item}</div><div className="text-xs text-ink/60">{x.category} · {x.spec}</div>
      {x.note && <span className="mt-1 inline-block rounded-full bg-amber-100 px-2 py-0.5 text-[11px] font-semibold text-amber-900" data-testid={`quote-note-${x.id}`}>{x.note}</span>}
      {x.kind === "retained" && <span className="mt-1 inline-block rounded-full bg-white/70 px-2 py-0.5 text-[11px] font-semibold">Keeping their own</span>}
      {x.rate_reason && <div className="text-[11px] text-ink/60" data-testid={`quote-rate-reason-${x.id}`}>Rate changed: {x.rate_reason}</div>}</td>
    <td className="py-2 pr-2 text-right"><input value={qty} onChange={(e) => setQty(e.target.value.replace(/[^\d.]/g, ""))} onBlur={saveQty} inputMode="decimal" aria-label={`Quantity for ${x.item}`}
      className="h-11 w-20 rounded-xl border border-white/70 bg-white/70 px-2 text-right tabular-nums" data-testid={`quote-qty-${x.id}`} /> <span className="text-xs text-ink/60">{UNIT[x.basis]}</span></td>
    <td className="py-2 pr-2 text-right tabular-nums">{canRate && x.kind !== "retained" ? <button type="button" onClick={rate} className="min-h-[44px] underline decoration-dotted" data-testid={`quote-rate-${x.id}`}>{inr(x.rate)}</button> : <span data-testid={`quote-rate-${x.id}`}>{inr(x.rate)}</span>}</td>
    <td className="py-2 text-right font-semibold tabular-nums" data-testid={`quote-amount-${x.id}`}>{inr(x.amount)}</td></tr>;
}

function Totals({ q, onDiscount }) {
  const [d, setD] = useState(String(q.discount / 100));
  useEffect(() => setD(String(q.discount / 100)), [q.discount]);
  const row = (k, v, t) => <div className="flex justify-between gap-4" data-testid={t}><span className="text-ink/70">{k}</span><span className="tabular-nums">{v}</span></div>;
  return <div className="ml-auto w-full max-w-sm space-y-1.5 text-sm" data-testid="quote-totals">
    {row("Subtotal", inr(q.subtotal), "quote-subtotal")}
    <div className="flex items-center justify-between gap-4"><span className="text-ink/70">Discount (₹)</span>
      <input value={d} onChange={(e) => setD(e.target.value.replace(/[^\d.]/g, ""))} onBlur={() => Number(d) * 100 !== q.discount && onDiscount(Number(d || 0))} inputMode="decimal"
        className="h-11 w-32 rounded-xl border border-white/70 bg-white/70 px-2 text-right tabular-nums" data-testid="quote-discount" /></div>
    {row(`GST ${q.gst_pct}% (after discount)`, inr(q.gst), "quote-gst")}
    <div className="flex justify-between gap-4 border-t border-ink/10 pt-2 text-base font-semibold" data-testid="quote-total"><span>Total</span><span className="tabular-nums">{inr(q.total)}</span></div></div>;
}

export function QuotationSection({ fid, role, onChange }) {
  const [list, setList] = useState(null);
  const [cur, setCur] = useState(null);
  const load = useCallback((keep) => api.get(`/families/${fid}/quotations`).then((r) => { setList(r.data.quotations); setCur((c) => r.data.quotations.find((x) => x.id === (keep || c?.id)) || r.data.quotations[0] || null); }).catch((e) => setList({ error: errMsg(e) })), [fid]);
  useEffect(() => { load(); }, [load]);
  const act = async (fn, msg) => { try { const r = await fn(); if (msg) toast.success(msg); await load(r.data.id); onChange && onChange(); } catch (e) { toast.error(errMsg(e)); } };
  const make = () => act(() => api.post(`/families/${fid}/quotations`, {}), "Quotation made");
  const edit = (lid, body) => act(() => api.patch(`/quotations/${cur.id}/lines/${lid}`, body), cur.frozen ? "Saved as a new version" : null);
  const disc = (v) => act(() => api.patch(`/quotations/${cur.id}`, { discount: v }), cur.frozen ? "Saved as a new version" : null);
  const pdf = async () => { try { const r = await api.get(`/quotations/${cur.id}/pdf`, { responseType: "blob" }); const u = URL.createObjectURL(r.data); const a = document.createElement("a"); a.href = u; a.download = `${cur.number}-v${cur.version}.pdf`; a.click(); setTimeout(() => URL.revokeObjectURL(u), 4000); } catch (e) { toast.error(errMsg(e)); } };
  const useDeal = async () => {
    const go = (confirm) => api.post(`/quotations/${cur.id}/use-as-deal`, { confirm });
    try { await go(false); } catch (e) {
      if (e?.response?.status !== 409) return toast.error(errMsg(e));
      if (!window.confirm(errMsg(e))) return;
      try { await go(true); } catch (e2) { return toast.error(errMsg(e2)); }
    }
    toast.success("Deal value updated from this quotation"); await load(cur.id); onChange && onChange();
  };
  const send = () => act(() => api.post(`/quotations/${cur.id}/send`), "Sent — this version is now frozen");
  if (!list) return <div className="h-40 lg-skeleton rounded-3xl" />;
  if (list.error) return <p className="text-sm text-ink/60" data-testid="quote-error">{list.error}</p>;
  const rooms = cur ? [...new Set(cur.lines.map((x) => x.room))] : [];
  return <div className="space-y-4" data-testid="quote-section">
    <div className="flex flex-wrap items-center gap-2">
      {list.map((x) => <button key={x.id} type="button" onClick={() => setCur(x)} className={`min-h-[44px] rounded-full px-4 text-sm font-semibold ${cur?.id === x.id ? "bg-ink text-white" : "bg-white/70"}`} data-testid={`quote-version-${x.number}-v${x.version}`}>
        {x.number} v{x.version} · {x.status === "sent" ? "Sent" : "Draft"}</button>)}
      <QuietButton onClick={make} data-testid="quote-make"><FilePlus2 className="h-4 w-4" />{list.length ? "Make a fresh quotation" : "Make quotation"}</QuietButton></div>
    {cur && <div className={`${card} space-y-4`} data-testid="quote-card">
      <div className="flex flex-wrap items-baseline gap-3"><h3 className="font-serif text-2xl" data-testid="quote-number">{cur.number} v{cur.version}</h3>
        <span className="text-sm text-ink/70">{cur.design} · {cur.level_label} · Flat {cur.flat}</span>
        {cur.frozen && <span className="rounded-full bg-emerald-100 px-3 py-1 text-xs font-semibold text-emerald-900" data-testid="quote-frozen"><Check className="mr-1 inline h-3 w-3" />Sent {new Date(cur.sent_at).toLocaleDateString("en-IN")} · frozen</span>}</div>
      {cur.frozen && <p className="text-xs text-ink/60">Changing a line or the discount saves a new version; this sent one stays as it was.</p>}
      <div className="overflow-x-auto"><table className="w-full min-w-[640px] text-sm"><thead><tr className="text-left text-[11px] uppercase tracking-[0.14em] text-ink/60"><th className="py-2">Item</th><th className="py-2 text-right">Quantity</th><th className="py-2 text-right">Rate</th><th className="py-2 text-right">Amount</th></tr></thead>
        {rooms.map((r) => <tbody key={r} data-testid={`quote-room-${r.replace(/\W+/g, "-").toLowerCase()}`}><tr><td colSpan={4} className="pt-4 font-serif text-lg text-ink">{r}</td></tr>
          {cur.lines.filter((x) => x.room === r).map((x) => <Line key={x.id} x={x} q={cur} canRate={["Owner", "Estimator"].includes(role)} onSave={edit} />)}</tbody>)}</table></div>
      <Totals q={cur} onDiscount={disc} />
      <div className="flex flex-wrap gap-2">{!cur.frozen && <PrimaryButton onClick={send} data-testid="quote-send"><Send className="h-4 w-4" />Send (freeze this version)</PrimaryButton>}
        <QuietButton onClick={pdf} data-testid="quote-pdf"><Download className="h-4 w-4" />Download PDF</QuietButton>
        {["Owner", "Consultant"].includes(role) && <QuietButton onClick={useDeal} data-testid="quote-use-deal"><HandCoins className="h-4 w-4" />Use as deal value</QuietButton>}
        {cur.used_as_deal_at && <span className="self-center text-xs text-ink/60" data-testid="quote-used-deal">Used as the deal value {new Date(cur.used_as_deal_at).toLocaleDateString("en-IN")}</span>}</div>
    </div>}
  </div>;
}
