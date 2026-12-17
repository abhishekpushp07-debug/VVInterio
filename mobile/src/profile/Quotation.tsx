import { useEffect, useState } from "react";
import { Text, View } from "react-native";

import { api, errMsg } from "@/src/api";
import { inr } from "@/src/format";
import { Card, Eyebrow, Loading, Pill, Seg } from "@/src/ui";
import { useStyles } from "./Money";

const UNIT: Record<string, string> = { sqft: "sq ft", rft: "rft", nos: "nos" };

// components/cus/Quotation.jsx, read on the phone (Owner / Consultant / Estimator only — the caller checks the role)
export function QuoteSection({ fid }: { fid: string }) {
  const s = useStyles();
  const [list, setList] = useState<any[] | { error: string } | null>(null);
  const [cur, setCur] = useState<string>("");
  useEffect(() => {
    api(`/families/${fid}/quotations`).then((r) => { setList(r.quotations); setCur(r.quotations[0]?.id || ""); }).catch((e) => setList({ error: errMsg(e) }));
  }, [fid]);
  if (!list) return <Loading />;
  if (!Array.isArray(list)) return <Text style={s.muted} testID="quote-error">{list.error}</Text>;
  if (!list.length) return <Card testID="quote-none"><Text style={s.muted}>No quotation yet. Quotations are made on the web.</Text></Card>;
  const q = list.find((x) => x.id === cur) || list[0];
  const rooms = [...new Set(q.lines.map((x: any) => x.room))] as string[];
  return (
    <View style={{ gap: 12 }} testID="quote-section">
      <Seg value={q.id} onChange={setCur} testID="quote-versions" options={list.map((x) => ({ value: x.id, label: `${x.number} v${x.version} · ${x.status === "sent" ? "Sent" : "Draft"}` }))} />
      <Card testID="quote-card">
        <Text style={s.statBig} testID="quote-number">{q.number} v{q.version}</Text>
        <Text style={s.muted}>{q.design} · {q.level_label} · Flat {q.flat}</Text>
        {q.frozen && <Pill tone="blue" label={`Sent ${new Date(q.sent_at).toLocaleDateString("en-IN")} · frozen`} testID="quote-frozen" />}
        {rooms.map((r) => (
          <View key={r} style={{ gap: 4 }}>
            <Eyebrow>{r}</Eyebrow>
            {q.lines.filter((x: any) => x.room === r).map((x: any) => (
              <View key={x.id} style={s.line} testID={`quote-line-${x.id}`}>
                <View style={{ flex: 1, minWidth: 160 }}><Text style={s.lineName}>{x.item}</Text><Text style={s.muted}>{x.qty} {UNIT[x.basis] || x.basis} × {inr(x.rate)}</Text></View>
                <Text style={s.lineVal} testID={`quote-amount-${x.id}`}>{inr(x.amount)}</Text>
              </View>
            ))}
          </View>
        ))}
        <View testID="quote-totals" style={{ gap: 4 }}>
          <View style={s.line}><Text style={[s.muted, { flex: 1 }]}>Subtotal</Text><Text style={s.lineVal} testID="quote-subtotal">{inr(q.subtotal)}</Text></View>
          <View style={s.line}><Text style={[s.muted, { flex: 1 }]}>Discount</Text><Text style={s.lineVal} testID="quote-discount">{inr(q.discount)}</Text></View>
          <View style={s.line}><Text style={[s.muted, { flex: 1 }]}>GST {q.gst_pct}% (after discount)</Text><Text style={s.lineVal} testID="quote-gst">{inr(q.gst)}</Text></View>
          <View style={s.line}><Text style={[s.lineName, { flex: 1 }]}>Total</Text><Text style={s.statBig} testID="quote-total">{inr(q.total)}</Text></View>
        </View>
      </Card>
    </View>
  );
}
