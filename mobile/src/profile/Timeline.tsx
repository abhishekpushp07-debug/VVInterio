import { useState } from "react";
import { Text, View } from "react-native";

import { api, errMsg } from "@/src/api";
import { moneyFree } from "@/src/format";
import { makeStyles } from "@/src/theme";
import { useToast } from "@/src/toast";
import { Banner, Btn, F, Input } from "@/src/ui";

type T = { ist: string; actor: string; text: string };

// Timeline + meeting note (POST /families/{fid}/notes, FM5 F5.3)
export function TimelineSection({ fid, unitId, timeline, money, onDone }: { fid: string; unitId?: string; timeline: T[]; money: boolean; onDone: () => void }) {
  const s = useStyles();
  const toast = useToast();
  const [t, setT] = useState("");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const add = async () => {
    if (!t.trim()) return;
    setBusy(true); setErr("");
    try { const r = await api(`/families/${fid}/notes`, { method: "POST", body: { text: t.trim(), unit_id: unitId || null } }); setT(""); toast(r.message); onDone(); }
    catch (e) { setErr(errMsg(e)); } finally { setBusy(false); }
  };
  const rows = [...timeline].reverse().filter((x) => money || moneyFree(x.text));
  return (
    <View style={{ gap: 12 }}>
      <Input testID="timeline-note-input" value={t} onChangeText={setT} placeholder="Add a meeting note to the timeline" multiline maxLength={2000} />
      {err ? <Banner tone="red" text={err} testID="timeline-note-error" /> : null}
      <Btn icon="plus" label="Add note" onPress={add} loading={busy} disabled={!t.trim()} testID="timeline-note-add" full />
      <View testID="family-timeline" style={{ gap: 10 }}>
        {rows.map((x, i) => (
          <View key={i} style={s.row} testID={`timeline-row-${i}`}>
            <Text style={s.when}>{x.ist}</Text>
            <Text style={s.text}><Text style={s.actor}>{x.actor}</Text> · {x.text}</Text>
          </View>
        ))}
      </View>
    </View>
  );
}

const useStyles = makeStyles((c) => ({
  row: { gap: 2, borderLeftWidth: 2, borderLeftColor: c.border, paddingLeft: 12 },
  when: { fontFamily: F.sans, fontSize: 12, color: c.muted },
  text: { fontFamily: F.sans, fontSize: 14, color: c.onSurfaceSecondary, lineHeight: 20 },
  actor: { fontFamily: F.bold, color: c.onSurface },
}));
