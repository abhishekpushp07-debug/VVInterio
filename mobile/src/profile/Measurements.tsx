import { router } from "expo-router";
import { useCallback, useEffect, useState } from "react";
import { Text, View } from "react-native";

import { api, errMsg } from "@/src/api";
import { ftin } from "@/src/format";
import { makeStyles } from "@/src/theme";
import { useToast } from "@/src/toast";
import { Btn, Card, F, Loading, Pill } from "@/src/ui";
import type { Home } from "./Home";

type MRoom = { room_id: string; name: string; L: number; W: number; H?: number; plan_L: number; plan_W: number; dL?: number; dW?: number };
type M = { id: string; date: string; measured_by: string; home: string; created_by: string; applied_at?: string; rooms: MRoom[]; notes?: string; photos?: string[] };

const diff = (x?: number) => (x == null ? "" : Math.abs(x) < 0.01 ? "same" : `${x > 0 ? "+" : "−"}${ftin(Math.abs(x))}`);

// components/cus/ProfileSections.jsx Measurements (list + "Use these sizes"); the form is its own screen
export function MeasureSection({ fid, homes, reloadHomes, focusKey }: { fid: string; homes: Home[]; reloadHomes: () => void; focusKey: number }) {
  const s = useStyles();
  const toast = useToast();
  const [rows, setRows] = useState<M[] | null>(null);
  const load = useCallback(() => api(`/cus/families/${fid}/measurements`).then((r) => setRows(r.measurements)).catch(() => setRows([])), [fid]);
  useEffect(() => { load(); }, [load, focusKey]);
  const use = async (m: M) => {
    try { const r = await api(`/cus/measurements/${m.id}/apply`, { method: "POST" }); toast(r.message); load(); reloadHomes(); } catch (e) { toast(errMsg(e), "error"); }
  };
  return (
    <View style={{ gap: 12 }}>
      {homes.length ? <Btn icon="maximize" label="Add site measurement" onPress={() => router.push(`/families/${fid}/measure`)} testID="measure-add" full />
        : <Text style={s.muted}>Add their home first.</Text>}
      {!rows ? <Loading /> : rows.map((m) => (
        <Card key={m.id} testID={`measure-${m.id}`}>
          <Text style={s.title}>{m.date} · {m.measured_by}</Text>
          <Text style={s.muted}>{m.home} · saved by {m.created_by}{m.photos?.length ? ` · ${m.photos.length} photo${m.photos.length > 1 ? "s" : ""}` : ""}</Text>
          {m.applied_at && <Pill label="Sizes in use" tone="blue" testID={`measure-applied-${m.id}`} />}
          {m.rooms.map((r) => (
            <View key={r.room_id} style={s.room}>
              <Text style={s.roomName}>{r.name}</Text>
              <Text style={s.val}>{ftin(r.L)} × {ftin(r.W)}{r.H ? ` × ${ftin(r.H)}` : ""}</Text>
              <Text style={s.muted}>plan {ftin(r.plan_L)} × {ftin(r.plan_W)}</Text>
              <Text style={s.diff} testID={`measure-diff-${m.id}-${r.room_id}`}>{diff(r.dL)} × {diff(r.dW)}</Text>
            </View>
          ))}
          {m.notes ? <Text style={s.notes}>{m.notes}</Text> : null}
          <Btn kind="quiet" label="Use these sizes" onPress={() => use(m)} testID={`measure-use-${m.id}`} />
        </Card>
      ))}
      {rows && !rows.length && <Text style={s.muted} testID="measure-empty">No site measurement yet.</Text>}
    </View>
  );
}

const useStyles = makeStyles((c) => ({
  title: { fontFamily: F.semi, fontSize: 16, color: c.onSurface },
  muted: { fontFamily: F.sans, fontSize: 13, color: c.muted },
  room: { borderTopWidth: 1, borderTopColor: c.divider, paddingTop: 6, gap: 2 },
  roomName: { fontFamily: F.semi, fontSize: 14, color: c.onSurface },
  val: { fontFamily: F.sans, fontSize: 14, color: c.onSurface },
  diff: { fontFamily: F.semi, fontSize: 13, color: c.warning },
  notes: { fontFamily: F.sans, fontSize: 14, color: c.onSurfaceSecondary },
}));
