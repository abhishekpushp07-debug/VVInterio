import { useCallback, useEffect, useState } from "react";
import { Text, View } from "react-native";

import { api, ApiError, errMsg } from "@/src/api";
import { openFile } from "@/src/files";
import { useToast } from "@/src/toast";
import { Chip } from "@/src/vv/parts";
import { inr } from "@/src/format";
import { makeStyles } from "@/src/theme";
import { Btn, Card, Eyebrow, F, Input, Loading, Pill } from "@/src/ui";

// components/cus/Money.jsx PaymentsSection + AgreementSection, read on the phone (Owner / Consultant only — the caller checks the role)
const Stat = ({ label, value, testID, big }: { label: string; value: string; testID: string; big?: boolean }) => {
  const s = useStyles();
  return <View style={s.stat}><Text style={s.statLabel}>{label}</Text><Text style={big ? s.statBig : s.statVal} testID={testID}>{value}</Text></View>;
};

// VVC3: Record payment (Owner / Consultant) — same body as the web PayForm; GST % is inside the amount
function PayForm({ fid, v, me, onDone, onCancel }: { fid: string; v: any; me?: string; onDone: () => void; onCancel: () => void }) {
  const toast = useToast();
  const open = v.deal?.milestones?.find((m: any) => m.due_left > 0);
  const [p, setP] = useState({ date: new Date().toLocaleDateString("en-CA", { timeZone: "Asia/Kolkata" }), amount: open ? String(open.due_left) : "", mode: "UPI", reference: "", received_by: me || "", milestone_id: open?.id || "", note: "" });
  const [pct, setPct] = useState("");
  const [ask, setAsk] = useState("");
  const [busy, setBusy] = useState(false);
  const save = async (extra = false) => {
    setBusy(true);
    try { const r = await api(`/cus2/families/${fid}/payments`, { method: "POST", body: { ...p, amount: Number(p.amount || 0), milestone_id: p.milestone_id || null, ...(pct ? { gst_pct: Number(pct) } : {}), extra } }); toast(r.message || "Payment recorded"); onDone(); }
    catch (e) { if ((e as ApiError).status === 409 && (e as ApiError).code === "over") setAsk(errMsg(e)); else toast(errMsg(e), "error"); } finally { setBusy(false); }
  };
  const row = { flexDirection: "row" as const, flexWrap: "wrap" as const, gap: 8 };
  return <Card testID="pay-form">
    <Input label="Date" value={p.date} onChangeText={(x) => setP({ ...p, date: x })} placeholder="YYYY-MM-DD" testID="pay-date" />
    <Input label="Amount (₹)" value={p.amount} onChangeText={(x) => setP({ ...p, amount: x.replace(/[^0-9.]/g, "") })} keyboardType="decimal-pad" testID="pay-amount" />
    <View style={row}>{(v.modes || []).map((m: string) => <Chip key={m} label={m} on={p.mode === m} onPress={() => setP({ ...p, mode: m })} testID={`pay-mode-${m}`} />)}</View>
    <Input label="Reference" value={p.reference} onChangeText={(x) => setP({ ...p, reference: x })} placeholder="UTR / cheque no." testID="pay-ref" />
    <Input label="Received by" value={p.received_by} onChangeText={(x) => setP({ ...p, received_by: x })} testID="pay-by" />
    {v.deal?.milestones?.length > 0 && <View style={row}><Chip label="— none —" on={!p.milestone_id} onPress={() => setP({ ...p, milestone_id: "" })} testID="pay-milestone-none" />
      {v.deal.milestones.map((m: any) => <Chip key={m.id} label={m.name} on={p.milestone_id === m.id} onPress={() => setP({ ...p, milestone_id: m.id })} testID={`pay-milestone-${m.id}`} />)}</View>}
    <Input label="GST % (inside the amount)" value={pct} onChangeText={(x) => setPct(x.replace(/[^0-9.]/g, ""))} keyboardType="decimal-pad" placeholder="e.g. 18" testID="pay-gst-pct" />
    <Input label="Note" value={p.note} onChangeText={(x) => setP({ ...p, note: x })} testID="pay-note" />
    {ask ? <View style={{ gap: 8 }} testID="pay-over-ask"><Text style={{ fontFamily: F.semi }}>{ask}</Text>
      <View style={row}><Btn label="Record as advance / extra" onPress={() => save(true)} testID="pay-over-yes" /><Btn kind="quiet" label="Change the amount" onPress={() => setAsk("")} testID="pay-over-no" /></View></View> : null}
    <View style={row}><Btn label="Record payment" loading={busy} disabled={!Number(p.amount)} onPress={() => save(false)} testID="pay-save" /><Btn kind="quiet" label="Cancel" onPress={onCancel} testID="pay-cancel" /></View>
  </Card>;
}

export function MoneySection({ fid, canPay, me }: { fid: string; canPay?: boolean; me?: string }) {
  const s = useStyles();
  const toast = useToast();
  const [v, setV] = useState<any>(null);
  const [pay, setPay] = useState(false);
  const load = useCallback(() => api(`/cus2/families/${fid}/money`).then(setV).catch((e) => setV({ error: errMsg(e) })), [fid]);
  useEffect(() => { load(); }, [load]);
  if (!v) return <Loading />;
  if (v.error) return <Text style={s.muted} testID="money-no-access">{v.error}</Text>;
  const d = v.deal;
  return (
    <View style={{ gap: 12 }}>
      {!d ? <Card testID="deal-none"><Text style={s.muted}>No deal saved yet. The deal is set up on the web.</Text></Card> : (
        <Card testID="deal-card">
          <Eyebrow>Deal</Eyebrow>
          <View style={s.grid}>
            <Stat label="Deal value" value={inr(d.value)} testID="deal-value-show" />
            <Stat label="Discount" value={d.discount ? `− ${inr(d.discount)}` : "—"} testID="deal-discount-show" />
            <Stat label="GST" value={d.gst != null ? `${inr(d.gst)}${d.gst_pct != null ? ` (${d.gst_pct}%)` : ""}` : "No GST"} testID="deal-gst-show" />
            <Stat label="Total" value={inr(d.total)} testID="deal-total" big />
            <Stat label="Paid" value={inr(v.paid)} testID="deal-paid" big />
            <Stat label="Balance due" value={inr(v.balance)} testID="deal-balance" big />
          </View>
          {d.scope ? <Text style={s.body} testID="deal-scope-show">{d.scope}</Text> : null}
          {d.milestones.map((m: any) => (
            <View key={m.id} style={s.line} testID={`plan-row-${m.name}`}>
              <View style={{ flex: 1 }}><Text style={s.lineName}>{m.name}{m.pct != null ? ` · ${m.pct}%` : ""}</Text><Text style={s.muted}>Due {m.due || "—"} · paid {inr(m.paid)} of {inr(m.amount)}</Text></View>
              {m.overdue ? <Pill tone="amber" label={`Overdue ${inr(m.due_left)}`} testID={`plan-overdue-${m.name}`} /> : <Text style={s.lineVal}>{inr(m.due_left)}</Text>}
            </View>
          ))}
          {d.plan_sum !== d.total && d.milestones.length > 0 && <Text style={s.warn} testID="deal-plan-mismatch-show">Plan adds up to {inr(d.plan_sum)} of {inr(d.total)}</Text>}
        </Card>
      )}
      <Eyebrow>Payments</Eyebrow>
      {canPay && d && (pay ? <PayForm fid={fid} v={v} me={me} onDone={() => { setPay(false); load(); }} onCancel={() => setPay(false)} />
        : <Btn icon="plus" label="Add payment" onPress={() => setPay(true)} testID="pay-add" />)}
      {v.payments.slice().reverse().map((p: any) => (
        <Card key={p.id} testID={`payment-${p.receipt_no}`}>
          <View style={s.line}>
            <Text style={s.mono}>{p.receipt_no}</Text>
            <Text style={[s.amount, p.status === "Cancelled" && s.strike]}>{inr(p.amount)}</Text>
            <Pill tone={p.status === "Cancelled" ? "neutral" : "blue"} label={p.status} testID={`payment-status-${p.receipt_no}`} />
          </View>
          <Btn kind="quiet" icon="file-text" label="Receipt" onPress={() => openFile(`/cus2/payments/${p.id}/receipt.pdf`, `${p.receipt_no}.pdf`).catch((e) => toast(errMsg(e), "error"))} testID={`receipt-${p.receipt_no}`} />
          <Text style={s.muted}>{p.date} · {p.mode}{p.reference ? ` · ${p.reference}` : ""}{p.milestone ? ` · ${p.milestone}` : ""}{p.gst != null ? ` · GST ${inr(p.gst)}${p.gst_rule === "inclusive" ? " included" : ""}` : ""}{p.extra ? " · advance / extra" : ""}</Text>
        </Card>
      ))}
      {!v.payments.length && <Text style={s.muted} testID="payments-empty">No payments yet.</Text>}
      {v.agreements?.length > 0 && <Eyebrow>Agreement</Eyebrow>}
      {(v.agreements || []).slice().reverse().map((a: any) => (
        <View key={a.id} style={s.line} testID={`agreement-v${a.v}`}>
          <Text style={s.lineName}>Version {a.v}</Text>
          <Pill tone={a.status === "Signed" ? "blue" : "amber"} label={`${a.status}${a.signed_at ? ` · ${a.signed_at}` : ""}`} />
        </View>
      ))}
    </View>
  );
}

export const useStyles = makeStyles((c) => ({
  muted: { fontFamily: F.sans, fontSize: 13, color: c.muted },
  body: { fontFamily: F.sans, fontSize: 14, color: c.onSurfaceSecondary },
  grid: { flexDirection: "row", flexWrap: "wrap", rowGap: 12 },
  stat: { width: "50%", paddingRight: 8 },
  statLabel: { fontFamily: F.sans, fontSize: 12, color: c.muted },
  statVal: { fontFamily: F.semi, fontSize: 15, color: c.onSurface },
  statBig: { fontFamily: F.serif, fontSize: 24, color: c.onSurface },
  line: { flexDirection: "row", alignItems: "center", gap: 8, minHeight: 44, flexWrap: "wrap" },
  lineName: { fontFamily: F.semi, fontSize: 14, color: c.onSurface },
  lineVal: { fontFamily: F.semi, fontSize: 14, color: c.onSurface },
  warn: { fontFamily: F.semi, fontSize: 13, color: c.warning },
  mono: { fontFamily: F.mono, fontSize: 12, color: c.brassText },
  amount: { fontFamily: F.semi, fontSize: 16, color: c.onSurface, flex: 1 },
  strike: { textDecorationLine: "line-through", color: c.muted },
}));
