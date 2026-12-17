import { useEffect, useState } from "react";
import { Text, View } from "react-native";

import { api, errMsg } from "@/src/api";
import { inr } from "@/src/format";
import { makeStyles } from "@/src/theme";
import { Card, Eyebrow, F, Loading, Pill } from "@/src/ui";

// components/cus/Money.jsx PaymentsSection + AgreementSection, read on the phone (Owner / Consultant only — the caller checks the role)
const Stat = ({ label, value, testID, big }: { label: string; value: string; testID: string; big?: boolean }) => {
  const s = useStyles();
  return <View style={s.stat}><Text style={s.statLabel}>{label}</Text><Text style={big ? s.statBig : s.statVal} testID={testID}>{value}</Text></View>;
};

export function MoneySection({ fid }: { fid: string }) {
  const s = useStyles();
  const [v, setV] = useState<any>(null);
  useEffect(() => { api(`/cus2/families/${fid}/money`).then(setV).catch((e) => setV({ error: errMsg(e) })); }, [fid]);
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
      {v.payments.slice().reverse().map((p: any) => (
        <Card key={p.id} testID={`payment-${p.receipt_no}`}>
          <View style={s.line}>
            <Text style={s.mono}>{p.receipt_no}</Text>
            <Text style={[s.amount, p.status === "Cancelled" && s.strike]}>{inr(p.amount)}</Text>
            <Pill tone={p.status === "Cancelled" ? "neutral" : "blue"} label={p.status} testID={`payment-status-${p.receipt_no}`} />
          </View>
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
