// NOTE1 on the phone (present2/notes/SummaryNotes + NumberedList): numbered Notes per room (room-plan order) + Whole home, then numbered
// Remarks. Each room saves on its own (Save · Next room), "Saved · <time>" / "Unsaved changes", Undo for 10 s; a failed save keeps the text.
// Editor: Return → the next point, Backspace on an empty point removes it, pasted lines → several points, ↑/↓ moves a point. Read only for the Estimator.
import { Feather } from "@expo/vector-icons";
import { useCallback, useEffect, useRef, useState } from "react";
import { Pressable, Text, TextInput, View } from "react-native";

import { api, errMsg } from "@/src/api";
import { makeStyles } from "@/src/theme";
import { useToast } from "@/src/toast";
import { Btn, F, Loading } from "@/src/ui";

export const AMOUNT = /₹|\binr\.?\s?\d|\brs\.?\s?\d|\d\s*\/-|\d\s*(?:lakhs?|lacs?|crores?|cr)\b/i;  // kept as typed; masked in the book
const clean = (t: string) => t.replace(/^\s*(?:[-*•–·]|\(?\d{1,3}[.)])\s+/, "").trim();
const tidy = (ps: string[]) => ps.map((p) => p.trim()).filter(Boolean);
const same = (a: string[], b: string[]) => JSON.stringify(tidy(a)) === JSON.stringify(tidy(b));
const time = (at?: string | null) => (at ? new Date(at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }) : "");
const ICON: [RegExp, React.ComponentProps<typeof Feather>["name"]][] = [[/wash|bath|toilet|powder/i, "droplet"], [/kitchen/i, "coffee"], [/balcon|terrace|deck/i, "sun"], [/foyer|entr|lobby/i, "log-in"],
  [/study|office/i, "book-open"], [/puja|pooja|mandir/i, "star"], [/dining/i, "grid"], [/bed|guest|kid|master|wardrobe/i, "moon"], [/living|drawing|family|lounge/i, "tv"], [/whole/i, "home"]];
const iconOf = (name: string) => (ICON.find(([rx]) => rx.test(name)) || [null, "edit-3"])[1] as React.ComponentProps<typeof Feather>["name"];
const drafts = new Map<string, string[]>();  // the typed text stays per room for this session (restored on return)

export function NumberedList({ points, onChange, readOnly, testID, placeholder = "Type a note — Return for the next one" }: { points: string[]; onChange: (p: string[]) => void; readOnly?: boolean; testID: string; placeholder?: string }) {
  const s = useStyles();
  const refs = useRef<any[]>([]);
  const want = useRef<number | null>(null);
  const list = points.length ? points : [""];
  useEffect(() => { if (want.current !== null) { refs.current[want.current]?.focus(); want.current = null; } });
  const edit = (i: number, t: string) => {
    if (!t.includes("\n")) { onChange(list.map((x, j) => (j === i ? t : x))); return; }
    const parts = t.split(/\r?\n/);  // Return or a paste of several lines → several points
    const more = parts.slice(1).map(clean);
    onChange([...list.slice(0, i), parts[0], ...(more.length ? more : [""]), ...list.slice(i + 1)]);
    want.current = i + Math.max(1, more.length);
  };
  const key = (i: number, k: string) => { if (k === "Backspace" && !list[i] && list.length > 1) { onChange(list.filter((_, j) => j !== i)); want.current = Math.max(0, i - 1); } };
  const move = (i: number, d: number) => { const j = i + d; if (j < 0 || j >= list.length) return; const n = [...list]; [n[i], n[j]] = [n[j], n[i]]; onChange(n); };
  return <View style={{ gap: 6 }} testID={testID}>
    {list.map((p, i) => <View key={i} style={{ gap: 2 }}>
      <View style={s.point}>
        <Text style={s.num}>{i + 1}.</Text>
        {readOnly ? <Text style={[s.input, { paddingVertical: 10 }]} testID={`${testID}-text-${i + 1}`}>{p}</Text>
          : <TextInput ref={(r) => { refs.current[i] = r; }} value={p} onChangeText={(t) => edit(i, t)} onKeyPress={(e) => key(i, e.nativeEvent.key)} multiline placeholder={i === 0 ? placeholder : ""} placeholderTextColor="#8A93A0"
            style={s.input} accessibilityLabel={`Point ${i + 1}`} testID={`${testID}-input-${i + 1}`} />}
        {!readOnly && list.length > 1 && <View style={s.moves}>
          <Pressable onPress={() => move(i, -1)} disabled={i === 0} style={[s.move, i === 0 && { opacity: 0.3 }]} accessibilityRole="button" accessibilityLabel={`Move point ${i + 1} up`} testID={`${testID}-up-${i + 1}`}><Feather name="chevron-up" size={16} color="#5B6676" /></Pressable>
          <Pressable onPress={() => move(i, 1)} disabled={i === list.length - 1} style={[s.move, i === list.length - 1 && { opacity: 0.3 }]} accessibilityRole="button" accessibilityLabel={`Move point ${i + 1} down`} testID={`${testID}-down-${i + 1}`}><Feather name="chevron-down" size={16} color="#5B6676" /></Pressable>
        </View>}
      </View>
      {AMOUNT.test(p) && <Text style={s.amount} testID={`${testID}-amount-${i + 1}`}>Amounts never print in the book or show on TV</Text>}
    </View>)}
  </View>;
}

function useSaver(sid: string, key: string, doc: any, onSaved: (k: string, d: any) => void) {
  const toast = useToast();
  const dk = `${sid}:${key}`;
  const [pts, setPtsRaw] = useState<string[]>(() => drafts.get(dk) || doc.points || []);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const base = useRef(doc.rev);
  const dirty = !same(pts, doc.points || []);
  const setPts = (p: string[]) => { setPtsRaw(p); if (same(p, doc.points || [])) drafts.delete(dk); else drafts.set(dk, p); };
  const save = useCallback(async () => {
    setBusy(true); setErr(null);
    try {
      const r = await api(`/note1/${sid}/${key}`, { method: "PUT", body: { points: tidy(pts), base_rev: base.current } });
      base.current = r.rev; drafts.delete(dk);
      onSaved(key, r);
      if (r.notice) toast(r.notice, "info");
      else toast(`Saved · ${time(r.at)}`, "info", { label: "Undo", onPress: () => api(`/note1/${sid}/undo`, { method: "POST", body: { undo_id: r.undo_id } }).then((u) => { setPtsRaw(u.points); onSaved(key, u); }).catch((e) => toast(errMsg(e, "Couldn't undo"), "error")) });
    } catch (e) { setErr(errMsg(e, "Couldn't save — try again")); } finally { setBusy(false); }
  }, [sid, key, pts, dk, onSaved, toast]);
  return { pts, setPts, dirty, busy, err, save };
}

function Section({ sid, room, open, onToggle, onNext, last, canEdit, onSaved }: { sid: string; room: any; open: boolean; onToggle: () => void; onNext: () => void; last: boolean; canEdit: boolean; onSaved: (k: string, d: any) => void }) {
  const s = useStyles();
  const v = useSaver(sid, room.id, room, onSaved);
  const n = tidy(v.pts).length;
  return <View style={s.section} testID={`note1-room-${room.id}`}>
    <Pressable onPress={onToggle} style={s.toggle} accessibilityRole="button" accessibilityState={{ expanded: open }} testID={`note1-room-toggle-${room.id}`}>
      <View style={s.icon}><Feather name={iconOf(room.name)} size={18} color="#1F2A37" /></View>
      <View style={{ flex: 1, minWidth: 0 }}>
        <Text style={s.room} numberOfLines={1}>{room.name}</Text>
        <Text style={s.small} testID={`note1-room-count-${room.id}`}>{n ? `${n} ${n === 1 ? "note" : "notes"}` : "No notes yet"}
          {v.dirty ? <Text style={s.dirty} testID={`note1-room-dirty-${room.id}`}> · ● Unsaved changes</Text> : room.at ? ` · Saved · ${time(room.at)}` : ""}</Text>
      </View>
      <Feather name={open ? "chevron-up" : "chevron-down"} size={20} color="#8A93A0" />
    </Pressable>
    {open && <View style={{ gap: 10, paddingBottom: 16 }}>
      <NumberedList points={v.pts} onChange={v.setPts} readOnly={!canEdit} testID={`note1-list-${room.id}`} />
      {v.err ? <Text style={s.err} accessibilityRole="alert" testID={`note1-error-${room.id}`}>{v.err} · your text is kept</Text> : null}
      {canEdit && <View style={s.row}>
        <Btn label={v.busy ? "Saving…" : "Save"} disabled={v.busy || !v.dirty} onPress={v.save} testID={`note1-save-${room.id}`} />
        {!last && <Btn kind="quiet" label="Next room" onPress={onNext} testID={`note1-next-${room.id}`} />}
      </View>}
    </View>}
  </View>;
}

function Remarks({ sid, doc, canEdit, onSaved }: { sid: string; doc: any; canEdit: boolean; onSaved: (k: string, d: any) => void }) {
  const s = useStyles();
  const v = useSaver(sid, "remarks", doc, onSaved);
  return <View style={[s.card, s.paper]} testID="note1-remarks">
    <View style={s.head}><View style={{ flex: 1 }}><Text style={s.eyebrow}>At the end</Text><Text style={s.title}>Remarks</Text></View>
      <Text style={s.small} testID="note1-remarks-status">{v.dirty ? "Unsaved changes" : doc.at ? `Saved · ${time(doc.at)}` : ""}</Text></View>
    {doc.legacy && !v.dirty ? <Text style={s.small} testID="note1-remarks-legacy">Point 1 is the earlier remark — it stays as it was.</Text> : null}
    <NumberedList points={v.pts} onChange={v.setPts} readOnly={!canEdit} testID="note1-remarks-list" placeholder="A remark for the whole project — Return for the next one" />
    {v.err ? <Text style={s.err} accessibilityRole="alert" testID="note1-remarks-error">{v.err} · your text is kept</Text> : null}
    {canEdit && <Btn label={v.busy ? "Saving…" : "Save remarks"} disabled={v.busy || !v.dirty} onPress={v.save} testID="note1-remarks-save" />}
  </View>;
}

export function SummaryNotes({ sid }: { sid: string }) {
  const s = useStyles();
  const [d, setD] = useState<any>(null);
  const [open, setOpen] = useState<string | null>(null);
  useEffect(() => { api(`/note1/${sid}`).then((r) => { setD(r); setOpen(r.rooms[0]?.id || null); }).catch((e) => setD({ error: errMsg(e, "Couldn't load notes") })); }, [sid]);
  const onSaved = useCallback((key: string, doc: any) => setD((x: any) => (key === "remarks" ? { ...x, remarks: { ...doc, legacy: false } } : { ...x, rooms: x.rooms.map((r: any) => (r.id === key ? { ...r, ...doc } : r)) })), []);
  if (!d) return <Loading testID="note1-loading" />;
  if (d.error) return <Text style={s.err} accessibilityRole="alert" testID="note1-load-error">{d.error}</Text>;
  return <View style={{ gap: 16 }} testID="note1-summary">
    <View style={s.card} testID="note1-notes">
      <Text style={s.eyebrow}>Notes</Text>
      <Text style={s.title}>Notes for each space</Text>
      {!d.can_edit && <Text style={s.small} testID="note1-readonly">Read only</Text>}
      <View>{d.rooms.map((r: any, i: number) => <Section key={r.id} sid={sid} room={r} open={open === r.id} onToggle={() => setOpen(open === r.id ? null : r.id)} last={i === d.rooms.length - 1}
        onNext={() => setOpen(d.rooms[i + 1]?.id || null)} canEdit={d.can_edit} onSaved={onSaved} />)}</View>
    </View>
    <Remarks sid={sid} doc={d.remarks} canEdit={d.can_edit} onSaved={onSaved} />
  </View>;
}

const useStyles = makeStyles((c) => ({
  card: { borderRadius: 28, backgroundColor: c.surfaceSecondary, borderWidth: 1, borderColor: c.border, padding: 18, gap: 8 },
  paper: { backgroundColor: "#FBF7EF", gap: 12 },
  head: { flexDirection: "row", alignItems: "flex-end", gap: 12 },
  eyebrow: { fontFamily: F.semi, fontSize: 11, letterSpacing: 2, textTransform: "uppercase", color: c.muted },
  title: { fontFamily: F.serif, fontSize: 28, color: c.onSurface },
  small: { fontFamily: F.sans, fontSize: 12, color: c.muted },
  dirty: { fontFamily: F.semi, fontSize: 12, color: "#8A4F0E" },
  err: { fontFamily: F.sans, fontSize: 14, color: "#A2384B" },
  section: { borderBottomWidth: 1, borderBottomColor: c.border },
  toggle: { flexDirection: "row", alignItems: "center", gap: 12, minHeight: 60 },
  icon: { width: 40, height: 40, borderRadius: 20, backgroundColor: "#EFE9E0", alignItems: "center", justifyContent: "center" },
  room: { fontFamily: F.serif, fontSize: 20, color: c.onSurface },
  row: { flexDirection: "row", flexWrap: "wrap", gap: 8 },
  point: { flexDirection: "row", alignItems: "flex-start", gap: 8, borderBottomWidth: 1, borderBottomColor: "#EFE9E0" },
  num: { width: 28, paddingTop: 11, fontFamily: F.serif, fontSize: 18, color: c.muted, textAlign: "right" },
  input: { flex: 1, minHeight: 44, fontFamily: F.sans, fontSize: 15, lineHeight: 21, color: c.onSurface, paddingVertical: 10 },
  moves: { flexDirection: "row" },
  move: { width: 44, height: 44, alignItems: "center", justifyContent: "center" },
  amount: { marginLeft: 36, fontFamily: F.sans, fontSize: 11, color: "#8A4F0E" },
}));
