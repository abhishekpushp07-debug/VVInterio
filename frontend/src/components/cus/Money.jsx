import { useCallback, useEffect, useRef, useState } from "react";
import { Ban, Download, FilePlus2, Plus, Receipt, Send, Trash2, Upload } from "lucide-react";
import { toast } from "sonner";
import { api, errMsg } from "../../lib/api";
import { PrimaryButton, QuietButton } from "../glass";
import { StatusPill } from "../kit";
import { PhoneHint, ShareReceipt, ThankYouPrompt, WaReminder } from "./WhatsApp";

const card = "glass rounded-[26px] p-5";
const inp = "glass mt-1 block h-12 w-full rounded-2xl px-3 text-base text-ink";
export const inr = (p) => { const n = Math.round(p || 0); const neg = n < 0; const a = Math.abs(n); const r = Math.floor(a / 100); const ps = a % 100;
  let s = String(r); if (s.length > 3) { const head = s.slice(0, -3); s = `${head.replace(/\B(?=(\d{2})+(?!\d))/g, ",")},${s.slice(-3)}`; }
  return `${neg ? "−" : ""}₹${s}${ps ? `.${String(ps).padStart(2, "0")}` : ""}`; };
const rs = (p) => (p == null ? "" : String(p / 100));
const toP = (x) => (x === "" || x == null || isNaN(Number(x)) ? null : Math.round(Number((Number(x) * 100).toFixed(4))));
const clean = (v) => v.replace(/[^\d.]/g, "");
const L = ({ label, children, className = "" }) => <label className={`block text-sm font-semibold text-ink/70 ${className}`}>{label}{children}</label>;
const openPdf = async (url, name) => { try { const r = await api.get(url, { responseType: "blob" }); const u = URL.createObjectURL(r.data); const a = document.createElement("a"); a.href = u; a.target = "_blank"; a.rel = "noopener"; if (name) a.download = name; a.click(); setTimeout(() => URL.revokeObjectURL(u), 60000); } catch (e) { toast.error(errMsg(e)); } };

// GST % ⇄ amount: typing one fills the other; the last one typed is sent (amount wins when typed).
// inclusive (payments): the amount received already contains GST — ₹94,400 @ 18% → GST ₹14,400
function useGst(base, d, inclusive = false) {
  const mode = d?.gst == null ? null : d.gst_mode || (d.gst_pct != null ? "pct" : "amt");
  const [g, setG] = useState({ pct: d?.gst_pct != null ? String(d.gst_pct) : "", amt: d?.gst != null ? rs(d.gst) : "", src: mode });
  const fromPct = (b, pct) => String(Math.round(inclusive ? (b * Number(pct)) / (100 + Number(pct)) : (b * Number(pct)) / 100) / 100);
  const fromAmt = (b, a) => { const t = inclusive ? b - toP(a) : b; return t > 0 ? String(Math.round((toP(a) * 10000) / t) / 100) : ""; };
  useEffect(() => {  // a % keeps following the base; a typed amount stays fixed
    const b = toP(base);
    setG((x) => (x.src === "pct" && b != null ? { ...x, amt: fromPct(b, x.pct) } : x.src === "amt" && b ? { ...x, pct: fromAmt(b, x.amt) } : x));
  }, [base]);  // eslint-disable-line react-hooks/exhaustive-deps
  const setPct = (v) => { v = clean(v); const b = toP(base); setG({ pct: v, amt: v === "" ? "" : b != null ? fromPct(b, v) : g.amt, src: v === "" ? null : "pct" }); };
  const setAmt = (v) => { v = clean(v); const b = toP(base); setG({ amt: v, pct: v === "" ? "" : b ? fromAmt(b, v) : g.pct, src: v === "" ? null : "amt" }); };
  const body = g.src === "amt" ? { gst: Number(g.amt) } : g.src === "pct" ? { gst_pct: Number(g.pct) } : {};
  return { g, setPct, setAmt, body, gstP: g.src ? toP(g.amt) || 0 : null };
}

function GstFields({ gst, testid }) {
  return <div className="flex gap-2"><L label="GST %" className="w-28"><input inputMode="decimal" value={gst.g.pct} onChange={(e) => gst.setPct(e.target.value)} placeholder="—" className={inp} data-testid={`${testid}-gst-pct`} /></L>
    <L label="GST amount (₹)" className="w-40"><input inputMode="decimal" value={gst.g.amt} onChange={(e) => gst.setAmt(e.target.value)} placeholder="—" className={inp} data-testid={`${testid}-gst-amt`} /></L></div>;
}

function DealForm({ fid, v, homes, onSaved, onCancel }) {
  const d = v.deal;
  const [val, setVal] = useState(rs(d?.value));
  const [disc, setDisc] = useState(rs(d?.discount));
  const [scope, setScope] = useState(d?.scope || "");
  const [unit, setUnit] = useState(d?.unit_id || homes[0]?.unit_id || "");
  const [ms, setMs] = useState((d?.milestones || v.default_milestones).map((m) => ({ name: m.name, pct: m.pct ?? "", amount: m.pct == null && m.amount != null ? rs(m.amount) : "", due: m.due || "" })));
  const base = String(((toP(val) || 0) - (toP(disc) || 0)) / 100);
  const gst = useGst(base, d);
  const total = (toP(base) || 0) + (gst.gstP || 0);
  const planSum = ms.reduce((t, m) => t + (m.amount !== "" ? toP(m.amount) || 0 : Math.round(total * (Number(m.pct) || 0) / 100)), 0);
  const [busy, setBusy] = useState(false);
  const save = async () => {
    setBusy(true);
    try {
      const r = await api.put(`/cus2/families/${fid}/deal`, { unit_id: unit || null, scope, value: Number(val || 0), discount: disc === "" ? null : Number(disc), ...gst.body,
        milestones: ms.filter((m) => m.name.trim()).map((m) => ({ name: m.name, pct: m.amount === "" && m.pct !== "" ? Number(m.pct) : null, amount: m.amount !== "" ? Number(m.amount) : null, due: m.due || null })) });
      toast.success("Deal saved"); onSaved(r.data);
    } catch (e) { toast.error(errMsg(e)); } finally { setBusy(false); }
  };
  const setM = (i, k, x) => setMs(ms.map((m, j) => (j === i ? { ...m, [k]: x, ...(k === "pct" ? { amount: "" } : k === "amount" ? { pct: "" } : {}) } : m)));
  return <div className={`${card} space-y-4`} data-testid="deal-form">
    <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
      {homes.length > 1 && <L label="Home"><select value={unit} onChange={(e) => setUnit(e.target.value)} className={inp} data-testid="deal-home">{homes.map((h) => <option key={h.unit_id} value={h.unit_id}>{h.label}</option>)}</select></L>}
      <L label="Deal value (₹)"><input inputMode="decimal" value={val} onChange={(e) => setVal(clean(e.target.value))} className={inp} data-testid="deal-value" /></L>
      <L label="Discount (₹, optional)"><input inputMode="decimal" value={disc} onChange={(e) => setDisc(clean(e.target.value))} placeholder="—" className={inp} data-testid="deal-discount" /></L>
      <GstFields gst={gst} testid="deal" /></div>
    <div className="rounded-2xl bg-sky-50/70 px-4 py-3 text-ink" data-testid="deal-total-preview">{gst.g.src ? `GST ${inr(gst.gstP)}` : "No GST"} · <b>Total {inr(total)}</b></div>
    <L label="Scope (chosen design + level; edit freely)"><textarea value={scope} onChange={(e) => setScope(e.target.value)} className="glass mt-1 min-h-[80px] w-full rounded-2xl p-3 text-sm" data-testid="deal-scope" /></L>
    <div className="space-y-2"><div className="eyebrow">Payment plan</div>
      {ms.map((m, i) => <div key={i} className="flex flex-wrap items-end gap-2" data-testid={`deal-mile-${i}`}>
        <L label="Milestone" className="min-w-[160px] flex-1"><input value={m.name} onChange={(e) => setM(i, "name", e.target.value)} className={inp} data-testid={`deal-mile-${i}-name`} /></L>
        <L label="%" className="w-20"><input inputMode="decimal" value={m.pct} onChange={(e) => setM(i, "pct", clean(e.target.value))} className={inp} data-testid={`deal-mile-${i}-pct`} /></L>
        <L label="or ₹" className="w-32"><input inputMode="decimal" value={m.amount} onChange={(e) => setM(i, "amount", clean(e.target.value))} className={inp} data-testid={`deal-mile-${i}-amt`} /></L>
        <L label="Due (optional)" className="w-44"><input type="date" value={m.due} onChange={(e) => setM(i, "due", e.target.value)} className={inp} data-testid={`deal-mile-${i}-due`} /></L>
        <button type="button" onClick={() => setMs(ms.filter((_, j) => j !== i))} className="inline-flex h-12 w-12 items-center justify-center rounded-full text-ink/55 hover:bg-white" aria-label="Remove milestone" data-testid={`deal-mile-${i}-remove`}><Trash2 className="h-4 w-4" /></button></div>)}
      <QuietButton onClick={() => setMs([...ms, { name: "", pct: "", amount: "", due: "" }])} className="min-h-[44px]" data-testid="deal-mile-add"><Plus className="h-4 w-4" />Add milestone</QuietButton>
      {planSum !== total && <p className="text-sm font-semibold text-amber-900" data-testid="deal-plan-mismatch">Plan adds up to {inr(planSum)} of {inr(total)}</p>}</div>
    <div className="flex gap-2"><PrimaryButton onClick={save} loading={busy} data-testid="deal-save">Save deal</PrimaryButton>{onCancel && <QuietButton onClick={onCancel} data-testid="deal-cancel">Cancel</QuietButton>}</div>
  </div>;
}

function PayForm({ fid, v, me, onDone, onCancel }) {
  const open = v.deal.milestones.find((m) => m.due_left > 0);
  const [p, setP] = useState({ date: new Date().toLocaleDateString("en-CA", { timeZone: "Asia/Kolkata" }), amount: open ? rs(open.due_left) : "", mode: "UPI", reference: "", received_by: me || "", milestone_id: open?.id || "", note: "" });
  const gst = useGst(p.amount, null, true);
  const [ask, setAsk] = useState(null);
  const [busy, setBusy] = useState(false);
  const save = async (extra = false) => {
    setBusy(true);
    try { const r = await api.post(`/cus2/families/${fid}/payments`, { ...p, amount: Number(p.amount || 0), milestone_id: p.milestone_id || null, ...gst.body, extra }); toast.success(r.data.message); onDone(r.data); }
    catch (e) { if (e.response?.status === 409 && e.response?.data?.error?.code === "over") setAsk(errMsg(e)); else toast.error(errMsg(e)); } finally { setBusy(false); }
  };
  return <div className={`${card} space-y-3`} data-testid="pay-form">
    <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
      <L label="Date"><input type="date" value={p.date} onChange={(e) => setP({ ...p, date: e.target.value })} className={inp} data-testid="pay-date" /></L>
      <L label="Amount (₹)"><input inputMode="decimal" value={p.amount} onChange={(e) => setP({ ...p, amount: clean(e.target.value) })} className={inp} data-testid="pay-amount" /></L>
      <L label="Mode"><select value={p.mode} onChange={(e) => setP({ ...p, mode: e.target.value })} className={inp} data-testid="pay-mode">{v.modes.map((m) => <option key={m}>{m}</option>)}</select></L>
      <L label="Reference"><input value={p.reference} onChange={(e) => setP({ ...p, reference: e.target.value })} placeholder="UTR / cheque no." className={inp} data-testid="pay-ref" /></L>
      <L label="Received by"><input value={p.received_by} onChange={(e) => setP({ ...p, received_by: e.target.value })} className={inp} data-testid="pay-by" /></L>
      <L label="Milestone"><select value={p.milestone_id} onChange={(e) => setP({ ...p, milestone_id: e.target.value })} className={inp} data-testid="pay-milestone"><option value="">— none —</option>{v.deal.milestones.map((m) => <option key={m.id} value={m.id}>{m.name}</option>)}</select></L>
      <GstFields gst={gst} testid="pay" /></div>
    {gst.g.src && <p className="text-sm text-ink/70" data-testid="pay-gst-split">GST is inside the amount: taxable {inr((toP(p.amount) || 0) - (gst.gstP || 0))} + GST {inr(gst.gstP)}</p>}
    <L label="Note"><input value={p.note} onChange={(e) => setP({ ...p, note: e.target.value })} className={inp} data-testid="pay-note" /></L>
    {ask && <div className="space-y-2 rounded-2xl bg-amber-50 p-4" role="dialog" data-testid="pay-over-ask"><p className="font-semibold text-ink">{ask}</p>
      <div className="flex gap-2"><PrimaryButton onClick={() => save(true)} data-testid="pay-over-yes">Record as advance / extra</PrimaryButton><QuietButton onClick={() => setAsk(null)} data-testid="pay-over-no">Change the amount</QuietButton></div></div>}
    <div className="flex gap-2"><PrimaryButton onClick={() => save(false)} loading={busy} data-testid="pay-save">Record payment</PrimaryButton><QuietButton onClick={onCancel} data-testid="pay-cancel">Cancel</QuietButton></div>
  </div>;
}

const LABEL = { value: "Deal value", discount: "Discount", gst: "GST", gst_pct: "GST %", total: "Total", scope: "Scope", unit_id: "Home", "payment plan": "Payment plan" };
const D = ({ label, value, testid, strong }) => <div><div className="text-xs text-ink/55">{label}</div><div className={`${strong ? "font-serif text-2xl" : "font-semibold"} text-ink`} data-testid={testid}>{value}</div></div>;

// one copy of the money data shared by Payments and Agreement, so saving the deal refreshes both
export function useMoney(fid, onChange) {
  const [v, setV] = useState(null);
  const load = useCallback(() => api.get(`/cus2/families/${fid}/money`).then((r) => setV(r.data)).catch((e) => setV({ error: errMsg(e) })), [fid]);
  useEffect(() => { load(); }, [load]);
  // after a money action: refresh the shared data and tell the profile (its Timeline updates without a reload)
  return { v, setV: (x) => { setV(x); onChange && onChange(); }, load: () => load().then(() => onChange && onChange()) };
}

export function PaymentsSection({ money, homes, fid, me }) {
  const { v, setV } = money;
  const [mode, setMode] = useState(null);
  const [wa, setWa] = useState({ ok: false, reminders: {} });
  const [thanks, setThanks] = useState(null);
  const loadWa = useCallback(() => api.get(`/cus4/families/${fid}/whatsapp`).then((r) => setWa(r.data)).catch(() => setWa({ ok: false, reminders: {} })), [fid]);
  useEffect(() => { loadWa(); }, [loadWa]);
  const logged = () => { money.load(); loadWa(); };
  if (!v) return <div className="lg-skeleton h-32 rounded-3xl" />;
  if (v.error) return <p className="text-sm text-ink/60" data-testid="money-no-access">{v.error}</p>;
  const d = v.deal;
  const cancel = async (p) => { const reason = window.prompt(`Cancel receipt ${p.receipt_no}? Give the reason`); if (!reason) return; try { setV((await api.post(`/cus2/payments/${p.id}/cancel`, { reason })).data); toast.success(`Receipt ${p.receipt_no} cancelled`); } catch (e) { toast.error(errMsg(e)); } };
  if (!d || mode === "deal") return <DealForm fid={fid} v={v} homes={homes} onSaved={(x) => { setV(x); setMode(null); }} onCancel={d ? () => setMode(null) : null} />;
  return <div className="space-y-4">
    <div className={`${card} space-y-4`} data-testid="deal-card">
      <div className="flex flex-wrap items-start gap-4"><div className="eyebrow">Deal</div><QuietButton onClick={() => setMode("deal")} className="ml-auto min-h-[44px]" data-testid="deal-edit">Edit deal</QuietButton></div>
      <div className="grid gap-4 sm:grid-cols-3 lg:grid-cols-6">
        <D label="Deal value" value={inr(d.value)} testid="deal-value-show" /><D label="Discount" value={d.discount ? `− ${inr(d.discount)}` : "—"} testid="deal-discount-show" />
        <D label="GST" value={d.gst != null ? `${inr(d.gst)}${d.gst_pct != null ? ` (${d.gst_pct}%)` : ""}` : "No GST"} testid="deal-gst-show" /><D label="Total" value={inr(d.total)} testid="deal-total" strong />
        <D label="Paid" value={inr(v.paid)} testid="deal-paid" strong /><D label="Balance due" value={inr(v.balance)} testid="deal-balance" strong /></div>
      {d.scope && <p className="whitespace-pre-line text-sm text-ink/70" data-testid="deal-scope-show">{d.scope}</p>}
      <table className="w-full text-sm" data-testid="deal-plan"><thead className="text-left text-[11px] uppercase tracking-[0.14em] text-ink/55"><tr><th className="py-1">Milestone</th><th>Due date</th><th className="text-right">Amount</th><th className="text-right">Paid</th><th className="text-right">Due</th><th /></tr></thead>
        <tbody>{d.milestones.map((m) => <tr key={m.id} className="border-t border-white/70" data-testid={`plan-row-${m.name}`}><td className="py-2 font-semibold">{m.name}{m.pct != null ? <span className="font-normal text-ink/55"> · {m.pct}%</span> : ""}</td><td>{m.due || "—"}</td><td className="text-right">{inr(m.amount)}</td><td className="text-right">{inr(m.paid)}</td>
          <td className="text-right">{m.overdue ? <StatusPill tone="amber" data-testid={`plan-overdue-${m.name}`}>Overdue {inr(m.due_left)}</StatusPill> : inr(m.due_left)}</td>
          <td className="pl-2 text-right">{m.due_left > 0 && <WaReminder fid={fid} milestoneId={m.id} ok={wa.ok} onLogged={logged} label="Remind" last={wa.reminders?.[m.id]} testid={`plan-wa-${m.name}`} />}</td></tr>)}</tbody></table>
      {d.plan_sum !== d.total && <p className="text-sm font-semibold text-amber-900" data-testid="deal-plan-mismatch-show">Plan adds up to {inr(d.plan_sum)} of {inr(d.total)}</p>}
      {d.history?.length > 0 && <details className="text-xs text-ink/60" data-testid="deal-history"><summary className="min-h-[44px] cursor-pointer py-3 font-semibold">Deal history ({d.history.length})</summary>
        {d.history.slice().reverse().map((h, i) => <p key={i}>{h.at.slice(0, 16).replace("T", " ")} · {h.by} · {h.changes.map((c) => { const f = (x) => (typeof x === "number" && !["gst_pct", "payment plan"].includes(c.field) ? inr(x) : x ?? "—"); return `${LABEL[c.field] || c.field}: ${f(c.old)} → ${f(c.new)}`; }).join(" · ")}</p>)}</details>}
    </div>
    {thanks && <ThankYouPrompt p={thanks} ok={wa.ok} onLogged={logged} onClose={() => setThanks(null)} />}
    <PhoneHint missing={wa.ok && wa.phone_missing} />
    {mode === "pay" ? <PayForm fid={fid} v={v} me={me} onDone={(x) => { setV(x); setMode(null); const p = (x.payments || []).find((q) => q.id === x.id); if (p && p.status === "Received") setThanks(p); }} onCancel={() => setMode(null)} />
      : <PrimaryButton onClick={() => setMode("pay")} data-testid="pay-add"><Plus className="h-4 w-4" />Record payment</PrimaryButton>}
    <div className="space-y-2" data-testid="payments-list">{v.payments.slice().reverse().map((p) => <div key={p.id} className={`glass flex flex-wrap items-center gap-3 rounded-2xl px-4 py-3 ${p.status === "Cancelled" ? "bg-white/40 text-ink/75" : ""}`} data-testid={`payment-${p.receipt_no}`}>
      <Receipt className="h-4 w-4 text-sky-700" /><span className="font-mono text-xs text-ink/70">{p.receipt_no}</span><span className={`font-semibold ${p.status === "Cancelled" ? "line-through" : ""}`}>{inr(p.amount)}</span>
      <span className="text-xs text-ink/60">{p.date} · {p.mode}{p.reference ? ` · ${p.reference}` : ""}{p.milestone ? ` · ${p.milestone}` : ""}{p.gst != null ? ` · GST ${inr(p.gst)}${p.gst_rule === "inclusive" ? " included" : ""}` : ""}{p.extra ? " · advance / extra" : ""}</span>
      <StatusPill tone={p.status === "Cancelled" ? "neutral" : "sky"} data-testid={`payment-status-${p.receipt_no}`}>{p.status}</StatusPill>{p.cancel_reason && <span className="text-xs text-ink/55">({p.cancel_reason})</span>}
      <div className="ml-auto flex flex-wrap gap-2"><QuietButton onClick={() => openPdf(`/cus2/payments/${p.id}/receipt.pdf`, `${p.receipt_no}.pdf`)} className="min-h-[44px]" data-testid={`receipt-pdf-${p.receipt_no}`}><Download className="h-4 w-4" />Receipt</QuietButton>
        {p.status === "Received" && <ShareReceipt p={p} ok={wa.ok} onLogged={logged} />}
        {p.status === "Received" && <QuietButton onClick={() => cancel(p)} className="min-h-[44px]" data-testid={`payment-cancel-${p.receipt_no}`}><Ban className="h-4 w-4" />Cancel</QuietButton>}</div></div>)}
      {!v.payments.length && <p className="text-sm text-ink/55" data-testid="payments-empty">No payments yet.</p>}</div>
  </div>;
}

export function AgreementSection({ money, fid, onDocs }) {
  const { v, load } = money;
  const [edit, setEdit] = useState(null);
  const file = useRef(null);
  const [busy, setBusy] = useState(false);
  if (!v) return <div className="lg-skeleton h-24 rounded-3xl" />;
  if (v.error) return <p className="text-sm text-ink/60">{v.error}</p>;
  const ags = v.agreements;
  const cur = ags[ags.length - 1];
  const act = async (fn, msg) => { setBusy(true); try { await fn(); if (msg) toast.success(msg); await load(); } catch (e) { toast.error(errMsg(e)); } finally { setBusy(false); } };
  const make = () => act(async () => { const r = await api.post(`/cus2/families/${fid}/agreements`); setEdit({ scope: r.data.scope, timeline: r.data.timeline, extra_terms: r.data.extra_terms }); }, null);
  const upload = (f) => act(async () => { const fd = new FormData(); fd.append("file", f); await api.post(`/cus2/agreements/${cur.id}/signed`, fd); onDocs && onDocs(); }, "Signed copy saved · agreement locked");
  if (!v.deal) return <p className={`${card} text-ink/70`} data-testid="agreement-need-deal">Save the deal first — the agreement is filled in from it.</p>;
  return <div className="space-y-3">
    {(!cur || (cur.status !== "Draft" && cur.deal_changed)) && <PrimaryButton onClick={make} loading={busy} data-testid="agreement-make"><FilePlus2 className="h-4 w-4" />{cur ? `Make version ${cur.v + 1}` : "Make agreement"}</PrimaryButton>}
    {cur && cur.status !== "Draft" && cur.deal_changed && <p className="text-sm text-amber-900" data-testid="agreement-deal-changed">The deal changed after version {cur.v} was sent.</p>}
    {cur?.status === "Draft" && <div className={`${card} space-y-3`} data-testid="agreement-draft">
      <div className="flex flex-wrap items-center gap-2"><div className="font-serif text-2xl text-ink">Version {cur.v}</div><StatusPill tone="amber">Draft</StatusPill></div>
      {["scope", "timeline", "extra_terms"].map((k) => <L key={k} label={{ scope: "Scope", timeline: "Timeline", extra_terms: "Extra terms" }[k]}><textarea value={(edit || cur)[k] || ""} onChange={(e) => setEdit({ ...(edit || cur), [k]: e.target.value })} className="glass mt-1 min-h-[80px] w-full rounded-2xl p-3 text-sm" data-testid={`agreement-${k}`} /></L>)}
      <div className="flex flex-wrap gap-2"><QuietButton onClick={() => act(() => api.patch(`/cus2/agreements/${cur.id}`, { scope: (edit || cur).scope, timeline: (edit || cur).timeline, extra_terms: (edit || cur).extra_terms }), "Draft saved")} className="min-h-[44px]" data-testid="agreement-save">Save draft</QuietButton>
        <QuietButton onClick={() => openPdf(`/cus2/agreements/${cur.id}/pdf`)} className="min-h-[44px]" data-testid="agreement-preview"><Download className="h-4 w-4" />Preview PDF</QuietButton>
        <PrimaryButton onClick={() => act(async () => { if (edit) await api.patch(`/cus2/agreements/${cur.id}`, { scope: edit.scope, timeline: edit.timeline, extra_terms: edit.extra_terms }); await api.post(`/cus2/agreements/${cur.id}/send`); setEdit(null); }, `Version ${cur.v} sent · PDF frozen`)} loading={busy} data-testid="agreement-send"><Send className="h-4 w-4" />Mark sent</PrimaryButton></div></div>}
    {cur?.status === "Sent" && <div className={`${card} flex flex-wrap items-center gap-3`} data-testid="agreement-sent"><input ref={file} type="file" hidden accept=".pdf,image/*" onChange={(e) => e.target.files[0] && upload(e.target.files[0])} data-testid="agreement-signed-input" />
      <span className="text-ink">Version {cur.v} was sent {cur.sent_at?.slice(0, 10)}.</span><PrimaryButton onClick={() => file.current?.click()} loading={busy} data-testid="agreement-upload-signed"><Upload className="h-4 w-4" />Upload signed copy</PrimaryButton></div>}
    <div className="space-y-2" data-testid="agreement-versions">{ags.slice().reverse().map((a) => <div key={a.id} className="glass flex flex-wrap items-center gap-3 rounded-2xl px-4 py-3" data-testid={`agreement-v${a.v}`}>
      <span className="font-semibold text-ink">Version {a.v}</span><StatusPill tone={a.status === "Signed" ? "sky" : a.status === "Sent" ? "pink" : "amber"} data-testid={`agreement-status-v${a.v}`}>{a.status}{a.signed_at ? ` · ${a.signed_at}` : ""}</StatusPill>{a.locked && <span className="text-xs text-ink/55">Locked</span>}
      {a.status !== "Draft" && <QuietButton onClick={() => openPdf(`/cus2/agreements/${a.id}/pdf`, `agreement-v${a.v}.pdf`)} className="ml-auto min-h-[44px]" data-testid={`agreement-pdf-v${a.v}`}><Download className="h-4 w-4" />PDF</QuietButton>}</div>)}</div>
  </div>;
}
