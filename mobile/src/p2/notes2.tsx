// NOTE2 on the phone (present2/notes/notes2.js, NotesButton, StepNotesPanel, ItemNote, StepNotesSummary): the meeting's step + item notes,
// loaded ONCE per meeting into a shared store. "Notes · N" opens a bottom sheet: numbered points (add / edit / delete / reorder), room chips +
// Whole home defaulting to the room in view (read when Notes is tapped), 30 points × 500 characters, "Not saved · Retry", 10 s Undo.
// Item notes on hearted items; Keep / Delete when a noted item is un-hearted; Summary "What the family said". Estimator: read only.
import { Feather } from "@expo/vector-icons";
import { useEffect, useState, useSyncExternalStore } from "react";
import { Pressable, ScrollView, Text, TextInput, View } from "react-native";

import { api, errWithRef } from "@/src/api";
import { useBackLevel } from "@/src/backstack";
import { makeStyles } from "@/src/theme";
import { useToast } from "@/src/toast";
import { Btn, F } from "@/src/ui";
import { Sheet } from "@/src/vv/parts";
import { NumberedList } from "./notes";

type St = { d: any; subs: Set<() => void>; p: Promise<void> | null };
const S: Record<string, St> = {};
const st = (sid: string) => (S[sid] ||= { d: null, subs: new Set(), p: null });
const emit = (sid: string) => st(sid).subs.forEach((f) => f());
const set = (sid: string, fn: (d: any) => any) => { const x = st(sid); x.d = fn(x.d || {}); emit(sid); };
export const ROOM_WISE = new Set(["home", "homesite", "pattern", "specific", "inspirational", "woa", "products", "jewels", "heart"]);
const INSP: Record<string, string> = { pattern: "pattern", specific: "specific", inspirational: "inspirational", woa: "woa" };
export const noteStep = (chapter?: string, sub?: string) => (({ flat: "home", home: "homesite", indesign: !sub || sub === "vibeboard" ? "vibe" : "indesign", inspiration: INSP[sub || ""] || "pattern", jewels: "jewels",
  customise: sub === "items" ? "products" : "heart", review: "summary", moodboards: "colours" } as Record<string, string>)[chapter || ""] || null);

export function load2(sid: string, force = false) {
  const x = st(sid);
  if (!x.p || force) x.p = api(`/note2/${sid}`).then((r) => { x.d = r; emit(sid); }).catch((e) => { x.d = { error: errWithRef(e, "Couldn't load notes") }; x.p = null; emit(sid); });
  return x.p;
}
export function useNotes2(sid?: string) {
  const x = st(sid || "-");
  const d = useSyncExternalStore((f) => { x.subs.add(f); return () => { x.subs.delete(f); }; }, () => x.d);
  useEffect(() => { if (sid) load2(sid); }, [sid]);
  return d;
}
async function saveStep(sid: string, step: string, room: string, points: string[]) {
  const r = await api(`/note2/${sid}/step`, { method: "PUT", body: { step, room, points } });
  set(sid, (d) => { const steps = { ...d.steps }; const k = `${step}|${room}`; if (r.points?.length) steps[k] = r; else delete steps[k]; return { ...d, steps }; });
  return r;
}
export async function saveItem(sid: string, key: string, text: string, meta: { title?: string; step?: string | null; room?: string | null } = {}) {
  const r = await api(`/note2/${sid}/item`, { method: "PUT", body: { key, text, title: (meta.title || "").slice(0, 160), step: meta.step, room: meta.room } });
  set(sid, (d) => { const items = { ...d.items }; if (r.text) items[key] = r; else delete items[key]; return { ...d, items }; });
  return r;
}
const undo2 = (sid: string, id: string) => api(`/note2/${sid}/undo`, { method: "POST", body: { undo_id: id } }).then(() => load2(sid, true));
function useUndoToast() {
  const toast = useToast();
  return (sid: string, r: any, msg: string) => toast(msg, "info", { label: "Undo", onPress: () => { undo2(sid, r.undo_id).catch((e) => toast(errWithRef(e, "Couldn't undo"), "error")); } });
}
const stepCount = (d: any, step: string) => Object.values<any>(d?.steps || {}).filter((x) => x.step === step).reduce((n, x) => n + (x.points?.length || 0), 0);
const tidy = (ps: string[]) => ps.map((p) => p.trim()).filter(Boolean);
const time = (at?: string) => (at ? new Date(at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }) : "");
const drafts: Record<string, string[]> = {};
// the room in view — set synchronously on a room tap (the web read it from the session focus, which could lag)
let roomNow: string | null = null;
export const setRoomInView = (id: string | null | undefined) => { roomNow = id || null; };
export const roomInView = () => roomNow;

// REQ-2796: un-hearting a noted item keeps the note and asks Keep / Delete
export function useAskKeep(sid: string) {
  const toast = useToast();
  const undo = useUndoToast();
  return (key: string) => {
    const n = st(sid).d?.items?.[key];
    if (!n) return;
    toast(`Keep the note on this item? “${n.text}”`, "info", { label: "Delete", onPress: () => { saveItem(sid, key, "").then((r) => undo(sid, r, "Note deleted")).catch((e) => toast(errWithRef(e, "Couldn't delete the note"), "error")); } });
  };
}

function Panel({ sid, step, room, roomWise, d, onClose }: { sid: string; step: string; room: string | null; roomWise: boolean; d: any; onClose: () => void }) {
  const s = useStyles();
  const undo = useUndoToast();
  const rooms: any[] = d?.rooms || [];
  const [rm, setRm] = useState(roomWise && room && rooms.some((r) => r.id === room) ? room : "whole");
  const key = `${sid}|${step}|${rm}`;
  const saved = d?.steps?.[`${step}|${rm}`];
  const lim = d?.limits || { len: 500, points: 30 };
  const [pts, setPtsState] = useState<string[]>(() => drafts[key] || saved?.points || []);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const setPts = (p: string[]) => { const n = p.slice(0, lim.points).map((x) => x.slice(0, lim.len)); drafts[key] = n; setPtsState(n); };
  const pick = (id: string) => { setRm(id); setErr(null); setPtsState(drafts[`${sid}|${step}|${id}`] || d?.steps?.[`${step}|${id}`]?.points || []); };
  const dirty = JSON.stringify(tidy(pts)) !== JSON.stringify(saved?.points || []);
  const save = async () => {
    setBusy(true); setErr(null);
    try { const r = await saveStep(sid, step, rm, tidy(pts)); delete drafts[key]; setPtsState(r.points || []); undo(sid, r, `Saved · ${time(r.at) || "removed"}`); }
    catch (e) { setErr(errWithRef(e, "Not saved")); } finally { setBusy(false); }
  };
  const items = Object.values<any>(d?.items || {}).filter((x) => x.step === step);
  return <Sheet title={`Notes · ${d?.labels?.[step] || "This step"}`} sub={d?.no_flat ? "Bring the flat first — notes are kept with the flat." : d?.can_edit ? `Up to ${lim.points} points · ${lim.len} characters each` : "Read only"} onClose={onClose} testID="note2-panel">
    <ScrollView style={{ maxHeight: 520 }} keyboardShouldPersistTaps="handled" contentContainerStyle={{ gap: 12 }}>
      {d?.error ? <Text style={s.err} accessibilityRole="alert" testID="note2-load-error">{d.error}</Text> : null}
      {roomWise && rooms.length > 1 && <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ gap: 6 }} testID="note2-rooms">
        {rooms.map((r) => { const n = d.steps?.[`${step}|${r.id}`]?.points?.length; const on = r.id === rm;
          return <Pressable key={r.id} onPress={() => pick(r.id)} accessibilityRole="button" accessibilityState={{ selected: on }} style={[s.chip, on && s.chipOn]} testID={`note2-room-${r.id}`}>
            <Text style={[s.chipText, on && { color: "#FFFFFF" }]}>{r.name}{n ? ` · ${n}` : ""}</Text></Pressable>; })}</ScrollView>}
      {d && !d.no_flat && !d.error && <>
        <NumberedList points={pts} onChange={setPts} readOnly={!d.can_edit} testID="note2-list" />
        {err ? <Text style={s.err} accessibilityRole="alert" testID="note2-error">Not saved · {err.replace(/^Not saved — ?/, "")} · your text is kept</Text> : null}
        {d.can_edit && <View style={s.row}>
          <Btn label={busy ? "Saving…" : err ? "Retry" : "Save notes"} disabled={busy || !dirty} onPress={save} testID="note2-save" />
          <Text style={s.small} testID="note2-status">{dirty ? "Unsaved changes" : saved?.at ? `Saved · ${time(saved.at)}` : ""}</Text></View>}
        {items.length > 0 && <View style={s.items} testID="note2-panel-items"><Text style={s.eyebrow}>On items</Text>
          {items.map((x) => <Text key={x.item_key} style={s.body}><Text style={s.bold}>{x.title || "Item"}</Text> — {x.text}</Text>)}</View>}
      </>}
    </ScrollView>
  </Sheet>;
}

// "Notes · N" — room is read at the moment of the tap (a function), so the panel always opens on the room in view
export function NotesButton({ sid, step, room }: { sid: string; step: string | null; room: () => string | null }) {
  const s = useStyles();
  const d = useNotes2(sid);
  const [open, setOpen] = useState<{ step: string; room: string | null } | null>(null);
  useBackLevel(!!open, () => setOpen(null));  // back closes the Notes sheet first
  if (!step) return null;
  const n = stepCount(d, step);
  return <>
    <Pressable onPress={() => setOpen({ step, room: room() })} accessibilityRole="button" accessibilityLabel={`Notes for this step${n ? ` · ${n}` : ""}`} style={s.btn} testID="note2-step-btn">
      <Feather name="edit-3" size={16} color="#1F2A37" /><Text style={s.btnText}>Notes</Text>{n > 0 && <Text style={s.count} testID="note2-step-count">{n}</Text>}</Pressable>
    {open && <Panel sid={sid} step={open.step} room={open.room} roomWise={ROOM_WISE.has(open.step)} d={d} onClose={() => setOpen(null)} />}
  </>;
}

// "Add note" on a hearted item + the note mark (Heart tiles, Home ♥ viewer)
export function ItemNote({ sid, c, hearted, step, room, dark, testID }: { sid: string; c: { key: string; title?: string }; hearted: boolean; step?: string | null; room?: string | null; dark?: boolean; testID?: string }) {
  const s = useStyles();
  const d = useNotes2(sid);
  const undo = useUndoToast();
  const [open, setOpen] = useState(false);
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  if (!d || d.error || d.no_flat) return null;
  const n = d.items?.[c.key];
  if ((!hearted && !n) || (!d.can_edit && !n)) return null;
  const tid = testID || `note2-item-${c.key.replace(/[^a-z0-9]+/gi, "-")}`;
  const go = async (t: string) => {
    setBusy(true); setErr(null);
    try { const r = await saveItem(sid, c.key, t, { title: c.title, step, room }); setOpen(false); undo(sid, r, t ? "Note saved" : "Note deleted"); }
    catch (e) { setErr(errWithRef(e, "Not saved")); } finally { setBusy(false); }
  };
  return <>
    <Pressable onPress={() => { setText(n?.text || ""); setErr(null); setOpen(true); }} accessibilityRole="button" accessibilityLabel={n ? `Note: ${n.text}` : "Add note"} style={[s.itemBtn, n && s.itemOn, dark && !n && s.itemDark]} testID={tid}>
      <Feather name="file-text" size={14} color={n ? "#7A4B0B" : dark ? "#FFFFFF" : "#17628D"} /><Text style={[s.itemText, n && { color: "#7A4B0B" }, dark && !n && { color: "#FFFFFF" }]} numberOfLines={1}>{n ? n.text : "Add note"}</Text></Pressable>
    {open && <Sheet title={c.title || "Item note"} sub={`Up to ${d.limits?.len || 500} characters`} onClose={() => setOpen(false)} testID={`${tid}-editor`}>
      <TextInput value={text} onChangeText={(t) => setText(t.slice(0, d.limits?.len || 500))} editable={d.can_edit} multiline placeholder="What did the family say about it?" placeholderTextColor="#8A93A0" style={s.input} testID={`${tid}-input`} />
      {err ? <Text style={s.err} accessibilityRole="alert" testID={`${tid}-error`}>Not saved · {err.replace(/^Not saved — ?/, "")}</Text> : null}
      {d.can_edit && <View style={s.row}>
        <Btn label={busy ? "Saving…" : err ? "Retry" : "Save note"} disabled={busy || text.trim() === (n?.text || "")} onPress={() => go(text.trim())} testID={`${tid}-save`} />
        {n && <Btn kind="quiet" label="Delete" onPress={() => go("")} testID={`${tid}-delete`} />}</View>}
    </Sheet>}
  </>;
}

export function StepNotesSummary({ sid }: { sid: string }) {  // "What the family said" — step › room, item notes beside their item
  const s = useStyles();
  const d = useNotes2(sid);
  if (!d?.rooms || d.error || d.no_flat) return null;
  const names: Record<string, string> = Object.fromEntries(d.rooms.map((r: any) => [r.id, r.name]));
  const ord: Record<string, number> = Object.fromEntries(d.rooms.map((r: any, i: number) => [r.id, i]));
  const steps = Object.keys(d.labels || {});
  const g: Record<string, Record<string, any>> = {};
  const cell = (stp: string, rm: string) => ((g[stp] ||= {})[rm] ||= { room: rm, name: names[rm] || (rm === "whole" ? "Whole home" : "Earlier room"), points: [], items: [] });
  Object.values<any>(d.steps || {}).forEach((x) => { cell(x.step, x.room || "whole").points = x.points; });
  Object.values<any>(d.items || {}).forEach((x) => cell(x.step || "heart", x.room || "whole").items.push({ key: x.item_key, title: x.title || "Item", text: x.text }));
  const gs = Object.entries(g).sort(([a], [b]) => steps.indexOf(a) - steps.indexOf(b));
  if (!gs.length) return null;
  return <View style={s.card} testID="note2-summary">
    <Text style={s.eyebrow}>Notes from every step</Text><Text style={s.title}>What the family said</Text>
    {gs.map(([stp, v]) => <View key={stp} style={{ gap: 6 }} testID={`note2-summary-${stp}`}>
      <Text style={s.step}>{d.labels?.[stp] || stp}</Text>
      {Object.values<any>(v).sort((a, b) => (ord[a.room] ?? 999) - (ord[b.room] ?? 999)).map((c) => <View key={c.room} style={{ gap: 2, paddingLeft: 8 }}>
        <Text style={s.bold}>{c.name}</Text>
        {c.points.map((p: string, i: number) => <Text key={i} style={s.body}>{i + 1}. {p}</Text>)}
        {c.items.map((x: any) => <Text key={x.key} style={s.body}><Text style={s.bold}>{x.title}</Text> — {x.text}</Text>)}
      </View>)}
    </View>)}
  </View>;
}

const useStyles = makeStyles((c) => ({
  btn: { flexDirection: "row", alignItems: "center", gap: 6, minHeight: 44, borderRadius: 999, borderWidth: 1, borderColor: c.border, backgroundColor: "rgba(255,255,255,0.8)", paddingHorizontal: 12 },
  btnText: { fontFamily: F.semi, fontSize: 13, color: c.onSurface },
  count: { fontFamily: F.semi, fontSize: 12, color: "#7A4B0B", backgroundColor: "#F4E3C7", borderRadius: 999, paddingHorizontal: 6, overflow: "hidden" },
  chip: { minHeight: 44, justifyContent: "center", borderRadius: 999, borderWidth: 1, borderColor: c.border, backgroundColor: c.surface, paddingHorizontal: 14 },
  chipOn: { backgroundColor: c.onSurface, borderColor: c.onSurface },
  chipText: { fontFamily: F.semi, fontSize: 12, color: c.onSurface },
  row: { flexDirection: "row", flexWrap: "wrap", alignItems: "center", gap: 10 },
  small: { fontFamily: F.sans, fontSize: 12, color: c.muted },
  err: { fontFamily: F.semi, fontSize: 13, color: "#A2384B" },
  items: { gap: 4, borderTopWidth: 1, borderTopColor: c.border, paddingTop: 10 },
  eyebrow: { fontFamily: F.semi, fontSize: 11, letterSpacing: 1.6, textTransform: "uppercase", color: c.muted },
  body: { fontFamily: F.sans, fontSize: 14, lineHeight: 20, color: c.onSurface },
  bold: { fontFamily: F.semi, fontSize: 14, color: c.onSurface },
  title: { fontFamily: F.serif, fontSize: 28, color: c.onSurface },
  step: { fontFamily: F.serif, fontSize: 20, color: c.onSurface, marginTop: 6 },
  card: { gap: 8, borderRadius: 28, borderWidth: 1, borderColor: c.border, backgroundColor: c.surfaceSecondary, padding: 18 },
  itemBtn: { flexDirection: "row", alignItems: "center", gap: 4, minHeight: 44, maxWidth: 220, alignSelf: "flex-start", borderRadius: 999, paddingHorizontal: 10 },
  itemOn: { backgroundColor: "#F4E3C7" },
  itemDark: { backgroundColor: "rgba(255,255,255,0.15)" },
  itemText: { fontFamily: F.semi, fontSize: 12, color: "#17628D", flexShrink: 1 },
  input: { minHeight: 110, borderRadius: 16, borderWidth: 1, borderColor: c.border, backgroundColor: c.surface, padding: 12, fontFamily: F.sans, fontSize: 15, color: c.onSurface, textAlignVertical: "top" },
}));
