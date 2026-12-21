// VVC1 / VVC2 on the phone: shared bits — Families | Customers tabs, sections, duplicate-phone notice,
// add customer, tower → flat picker with "Move here?", calm confirm. Mirrors pages/vv/custParts.jsx.
import { router } from "expo-router";
import { useEffect, useState, type ReactNode } from "react";
import { KeyboardAvoidingView, Modal, Platform, Pressable, ScrollView, Text, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { api, ApiError, errMsg } from "@/src/api";
import { makeStyles } from "@/src/theme";
import { useToast } from "@/src/toast";
import { Btn, F, IconBtn, Input, Seg } from "@/src/ui";

export const VV_ROLES = ["Owner", "Consultant", "Front desk", "Designer", "Estimator"];
export const canCustomers = (role?: string) => VV_ROLES.includes(role || "");
export const q = (pid?: string | null) => (pid ? `?project=${pid}` : "");
export const fieldsOf = (e: unknown) => Object.fromEntries(((e as ApiError)?.fields || []).map((f) => { const i = f.indexOf(":"); return i > 0 ? [f.slice(0, i), f.slice(i + 1)] : [f, "1"]; }));
export const when = (at: string) => new Date(at).toLocaleString("en-IN", { day: "numeric", month: "short", hour: "numeric", minute: "2-digit" });

export function StaffTabs({ active }: { active: "families" | "customers" }) {
  return <Seg value={active} onChange={(k) => k !== active && router.replace(k === "customers" ? "/customers" : "/families")} testID="staff-tabs"
    options={[{ value: "families", label: "Families" }, { value: "customers", label: "Families of Veena Vatika" }]} />;
}

export function Section({ title, right, children, testID }: { title: string; right?: ReactNode; children: ReactNode; testID: string }) {
  const s = useStyles();
  return <View style={s.card} testID={testID}><View style={s.head}><Text style={s.h2}>{title}</Text>{right}</View>{children}</View>;
}

export function Chip({ label, on, onPress, disabled, testID }: { label: string; on?: boolean; onPress?: () => void; disabled?: boolean; testID: string }) {
  const s = useStyles();
  return <Pressable onPress={onPress} disabled={disabled || !onPress} accessibilityRole="button" accessibilityState={{ selected: !!on }} style={[s.chip, on && s.chipOn]} testID={testID}>
    <Text style={[s.chipText, on && s.chipTextOn]} numberOfLines={1}>{label}</Text></Pressable>;
}

export function Duplicate({ dup, onOpen }: { dup: Record<string, string> | null; onOpen?: () => void }) {
  const s = useStyles();
  if (!dup) return null;
  return <View style={s.dup} testID="vv-dup-phone">
    <Text style={s.dupText}>This phone belongs to <Text style={{ fontFamily: F.bold }}>{dup.name}</Text> ({dup.place}). {dup.vv ? "" : "Ask the Owner to move it into Veena Vatika."}</Text>
    {dup.vv ? <Btn kind="quiet" label="Open" icon="arrow-right" onPress={() => { onOpen?.(); router.push(`/customers/${dup.existing}${q(dup.vv)}` as any); }} testID="vv-dup-open" /> : null}
  </View>;
}

export function Sheet({ title, sub, onClose, children, testID }: { title: string; sub?: string; onClose: () => void; children: ReactNode; testID: string }) {
  const s = useStyles();
  const insets = useSafeAreaInsets();
  return (
    <Modal visible transparent animationType="slide" onRequestClose={onClose} supportedOrientations={["portrait", "landscape"]}>
      <KeyboardAvoidingView behavior={Platform.OS === "ios" ? "padding" : "height"} style={s.backdrop}>
        <Pressable style={{ flex: 1 }} onPress={onClose} accessibilityLabel="Close" />
        <View style={[s.sheet, { paddingBottom: insets.bottom + 16 }]} testID={testID}>
          <View style={s.head}><View style={{ flex: 1 }}><Text style={s.title}>{title}</Text>{sub ? <Text style={s.muted}>{sub}</Text> : null}</View><IconBtn name="x" label="Close" onPress={onClose} testID={`${testID}-close`} /></View>
          <ScrollView keyboardShouldPersistTaps="handled" contentContainerStyle={{ gap: 10 }}>{children}</ScrollView>
        </View>
      </KeyboardAvoidingView>
    </Modal>
  );
}

// useAsk: "<flat> belongs to <family> — Move here?"
export function useAsk() {
  const [a, setA] = useState<{ text: string; res: (v: boolean) => void } | null>(null);
  const ask = (text: string) => new Promise<boolean>((res) => setA({ text, res }));
  const close = (v: boolean) => { a?.res(v); setA(null); };
  const node = a ? <Sheet title={a.text} sub="You can Undo right after." onClose={() => close(false)} testID="vv-ask">
    <View style={{ flexDirection: "row", gap: 8, flexWrap: "wrap" }}><Btn label="Move here" onPress={() => close(true)} testID="vv-ask-yes" /><Btn kind="quiet" label="Cancel" onPress={() => close(false)} testID="vv-ask-no" /></View>
  </Sheet> : null;
  return [ask, node] as const;
}

export async function connectFlat(fid: string, unit: { unit_id: string; name: string }, onDone: () => void, ask: (t: string) => Promise<boolean>, toast: ReturnType<typeof useToast>) {
  const post = (move: boolean) => api(`/vv/customers/${fid}/flats`, { method: "POST", body: { unit_id: unit.unit_id, move } });
  const done = (r: any) => {
    const u = r.undo; onDone();
    if (u?.kind === "move") toast(`${unit.name} moved here`, "info", { label: "Undo", onPress: () => api(`/vv/customers/${fid}/flats/${unit.unit_id}/undo-move`, { method: "POST", body: { back_to: u.from } }).then(onDone).catch((e) => toast(errMsg(e), "error")) });
    else toast(`${unit.name} connected`, "info", { label: "Undo", onPress: () => api(`/vv/customers/${fid}/flats/${unit.unit_id}/unlink`, { method: "POST" }).then(onDone).catch(() => {}) });
  };
  try { done(await post(false)); } catch (e) {
    const f = fieldsOf(e);
    if ((e as ApiError).code !== "flat_owned" || f.can_move !== "1") { toast(errMsg(e), "error"); return; }
    if (await ask(`${unit.name} belongs to ${f.name} — Move here?`)) { try { done(await post(true)); } catch (er) { toast(errMsg(er), "error"); } }
  }
}

export function FlatPicker({ pid, onClose, onPick }: { pid: string; onClose: () => void; onPick: (u: any) => void }) {
  const s = useStyles();
  const [towers, setTowers] = useState<any[]>([]);
  const [tower, setTower] = useState("");
  const [text, setText] = useState("");
  const [rows, setRows] = useState<any[] | null>(null);
  useEffect(() => { api(`/vv/projects/${pid}/flat-picker`, { params: { q: "__towers__" } }).then((r) => { setTowers(r.towers); setTower((t) => t || r.towers.find((x: any) => x.name === "Olive")?.id || r.towers[0]?.id || ""); }).catch(() => {}); }, [pid]);
  useEffect(() => { if (!tower) return undefined; const t = setTimeout(() => api(`/vv/projects/${pid}/flat-picker`, { params: { tower, q: text } }).then((r) => setRows(r.flats)).catch(() => setRows([])), 150); return () => clearTimeout(t); }, [pid, tower, text]);
  return <Sheet title="Connect a flat" sub="Pick the tower, then the flat. A flat has one owner family." onClose={onClose} testID="vv-flat-picker">
    <View style={s.wrap}>{towers.map((t) => <Chip key={t.id} label={t.name} on={tower === t.id} onPress={() => setTower(t.id)} testID={`vv-picker-tower-${t.name.toLowerCase()}`} />)}</View>
    <Input value={text} onChangeText={setText} placeholder="Flat code, e.g. 116" testID="vv-picker-search" autoCapitalize="none" />
    {(rows || []).map((u) => <Pressable key={u.unit_id} onPress={() => onPick(u)} style={s.row} accessibilityRole="button" testID={`vv-picker-flat-${u.code}`}>
      <Text style={s.rowName}>{u.name}</Text><Text style={s.muted} numberOfLines={1}>{u.owner ? u.owner.name : "No customer"}</Text></Pressable>)}
    {rows && !rows.length && <Text style={s.muted}>No flat with that code in this tower.</Text>}
  </Sheet>;
}

type Member = { name: string; relation: string; phone: string; email: string; primary: boolean };
export function AddCustomer({ pid, onClose, onSaved }: { pid: string; onClose: () => void; onSaved: (c: any) => void }) {
  const s = useStyles();
  const toast = useToast();
  const [name, setName] = useState("");
  const [mobile, setMobile] = useState("");
  const [members, setMembers] = useState<Member[]>([{ name: "", relation: "Self", phone: "", email: "", primary: true }]);
  const [dup, setDup] = useState<Record<string, string> | null>(null);
  const [busy, setBusy] = useState(false);
  const mem = (i: number, k: keyof Member, v: any) => setMembers((x) => x.map((m, j) => (j === i ? { ...m, [k]: v } : k === "primary" && v ? { ...m, primary: false } : m)));
  const save = async () => {
    setBusy(true); setDup(null);
    try { const r = await api(`/vv/projects/${pid}/customers`, { method: "POST", body: { name, mobile, members: members.filter((m) => m.name.trim()), move: false } }); toast(`${r.name} added`); onSaved(r); }
    catch (e) { if ((e as ApiError).code === "duplicate_phone") setDup(fieldsOf(e)); else toast(errMsg(e), "error"); }
    finally { setBusy(false); }
  };
  return <Sheet title="Add customer" sub="Family name and the primary phone are enough to start." onClose={onClose} testID="vv-add-customer">
    <Input label="Family name" value={name} onChangeText={setName} placeholder="Sharma" maxLength={80} testID="vv-add-name" />
    <Input label="Primary phone" value={mobile} onChangeText={setMobile} placeholder="10-digit mobile" keyboardType="phone-pad" testID="vv-add-mobile" />
    <Duplicate dup={dup} onOpen={onClose} />
    <Text style={s.label}>Members</Text>
    {members.map((m, i) => <View key={i} style={s.member} testID={`vv-add-member-${i}`}>
      <Input value={m.name} onChangeText={(v) => mem(i, "name", v)} placeholder="Name" testID={`vv-add-member-name-${i}`} />
      <Input value={m.relation} onChangeText={(v) => mem(i, "relation", v)} placeholder="Relation" testID={`vv-add-member-relation-${i}`} />
      <Input value={m.phone} onChangeText={(v) => mem(i, "phone", v)} placeholder="Phone (optional)" keyboardType="phone-pad" testID={`vv-add-member-phone-${i}`} />
      <Chip label={m.primary ? "Primary contact ✓" : "Make primary"} on={m.primary} onPress={() => mem(i, "primary", true)} testID={`vv-add-member-primary-${i}`} />
    </View>)}
    <Btn kind="quiet" icon="plus" label="Add member" onPress={() => setMembers([...members, { name: "", relation: "", phone: "", email: "", primary: false }])} testID="vv-add-member" />
    <Btn label="Save customer" loading={busy} disabled={!name.trim() || !mobile.trim()} onPress={save} testID="vv-add-save" full />
  </Sheet>;
}

const useStyles = makeStyles((c) => ({
  card: { backgroundColor: c.surfaceSecondary, borderRadius: 22, borderWidth: 1, borderColor: c.border, padding: 16, gap: 10 },
  head: { flexDirection: "row", alignItems: "center", gap: 8, justifyContent: "space-between", flexWrap: "wrap" },
  h2: { fontFamily: F.semi, fontSize: 17, color: c.onSurface },
  title: { fontFamily: F.serif, fontSize: 24, color: c.onSurface },
  muted: { fontFamily: F.sans, fontSize: 13, color: c.muted, flexShrink: 1 },
  label: { fontFamily: F.semi, fontSize: 14, color: c.onSurfaceSecondary },
  wrap: { flexDirection: "row", flexWrap: "wrap", gap: 8 },
  chip: { minHeight: 44, paddingHorizontal: 16, borderRadius: 22, justifyContent: "center", borderWidth: 1, borderColor: c.border, backgroundColor: c.surface },
  chipOn: { backgroundColor: "#A2384B", borderColor: "#A2384B" },
  chipText: { fontFamily: F.semi, fontSize: 14, color: c.onSurface },
  chipTextOn: { color: "#FFFFFF" },
  dup: { borderRadius: 16, borderWidth: 1, borderColor: "#E7B4B4", backgroundColor: "#FBEDEC", padding: 12, gap: 8 },
  dupText: { fontFamily: F.sans, fontSize: 14, color: "#7A1F1F" },
  backdrop: { flex: 1, backgroundColor: "rgba(31,26,20,0.4)" },
  sheet: { backgroundColor: c.surface, borderTopLeftRadius: 26, borderTopRightRadius: 26, padding: 20, gap: 10, width: "100%", maxWidth: 560, alignSelf: "center", maxHeight: "88%" },
  row: { minHeight: 52, borderRadius: 16, borderWidth: 1, borderColor: c.border, backgroundColor: c.surfaceSecondary, paddingHorizontal: 14, flexDirection: "row", alignItems: "center", justifyContent: "space-between", gap: 10 },
  rowName: { fontFamily: F.semi, fontSize: 15, color: c.onSurface },
  member: { borderRadius: 16, borderWidth: 1, borderColor: c.border, padding: 10, gap: 8 },
}));
