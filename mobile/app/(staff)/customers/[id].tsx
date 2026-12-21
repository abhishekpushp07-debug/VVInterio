// VVC1 + VVC2 on the phone: a customer's profile — Present for one flat, phone, stage, next step, members, flats,
// meetings, hearts by room, book versions (PDF share), notes & contact log, attachments. View-only roles: masked phones, no edits.
import { router, useFocusEffect, useLocalSearchParams } from "expo-router";
import { useCallback, useState, type ReactNode } from "react";
import { canMoney, canQuote, useAuth } from "@/src/auth";
import { DocsSection } from "@/src/profile/Documents";
import { MeasureSection } from "@/src/profile/Measurements";
import { MoneySection } from "@/src/profile/Money";
import { QuoteSection } from "@/src/profile/Quotation";
import { TimelineSection } from "@/src/profile/Timeline";
import { ConfirmedSelections } from "@/src/vv/confirmed";
import { Pressable, ScrollView, Text, View } from "react-native";

import { api, ApiError, errMsg } from "@/src/api";
import { openFile } from "@/src/files";
import { Screen, TopBar } from "@/src/screen";
import { makeStyles } from "@/src/theme";
import { useToast } from "@/src/toast";
import { Banner, Btn, F, IconBtn, Input, Loading } from "@/src/ui";
import { Chip, connectFlat, Duplicate, fieldsOf, FlatPicker, q as qs, Section, Sheet, useAsk, when } from "@/src/vv/parts";

const useGet = (url: string, tick: number) => {
  const [d, setD] = useState<any>(null);
  useFocusEffect(useCallback(() => { api(url).then(setD).catch(() => setD({})); }, [url, tick])); // eslint-disable-line react-hooks/exhaustive-deps
  return d;
};

function PresentBtn({ c }: { c: any }) {
  const toast = useToast();
  const [choose, setChoose] = useState(false);
  const [busy, setBusy] = useState(false);
  const go = async (unit: string) => {
    setBusy(true);
    try { const m = await api(`/vv/customers/${c.id}/present`, { method: "POST", body: { unit_id: unit } }); router.push(`/present/${m.id}`); }
    catch (e) { toast(errMsg(e), "error"); } finally { setBusy(false); }
  };
  const tap = () => (!c.flats.length ? toast("Connect a flat first — a meeting is always for one flat", "error") : c.flats.length > 1 ? setChoose(true) : go(c.flats[0].unit_id));
  return <>
    <Btn icon="monitor" label="Present" loading={busy} onPress={tap} testID="vv-cust-present" />
    {choose && <Sheet title="Which flat?" sub="The meeting shows only this flat's model." onClose={() => setChoose(false)} testID="vv-present-choose">
      {c.flats.map((f: any) => <Btn key={f.unit_id} label={`${f.name}${f.model ? ` · ${f.model}` : ""}`} onPress={() => { setChoose(false); go(f.unit_id); }} testID={`vv-present-flat-${f.unit_id}`} full />)}
    </Sheet>}
  </>;
}

function Members({ c, save }: { c: any; save: (b: any) => Promise<boolean> }) {
  const [rows, setRows] = useState<any[]>(c.members);
  const [dirty, setDirty] = useState(false);
  const set = (i: number, k: string, v: any) => { setDirty(true); setRows((r) => r.map((m, j) => (j === i ? { ...m, [k]: v } : k === "primary" && v ? { ...m, primary: false } : m))); };
  return <Section title="Members" testID="vv-cust-members">
    <Text style={{ fontFamily: F.sans, fontSize: 13, color: "#6B6459" }} testID="vv-cust-primary">Primary: {c.primary?.name} · {c.primary?.phone || c.phone}</Text>
    {rows.map((m, i) => <View key={i} style={{ gap: 6, borderTopWidth: i ? 1 : 0, borderTopColor: "#E6DFD3", paddingTop: i ? 10 : 0 }} testID={`vv-cust-member-${i}`}>
      {["name", "relation", "phone", "email"].map((k) => <Input key={k} value={m[k] || ""} editable={c.can_edit} onChangeText={(v) => set(i, k, v)} placeholder={k[0].toUpperCase() + k.slice(1)} testID={`vv-cust-member-${k}-${i}`} />)}
      <Chip label={m.primary ? "Primary ✓" : "Primary"} on={!!m.primary} onPress={c.can_edit ? () => set(i, "primary", true) : undefined} testID={`vv-cust-member-primary-${i}`} />
    </View>)}
    {c.can_edit && <View style={{ flexDirection: "row", gap: 8, flexWrap: "wrap" }}>
      <Btn kind="quiet" icon="plus" label="Add member" onPress={() => { setDirty(true); setRows([...rows, { name: "", relation: "", phone: "", email: "", primary: false }]); }} testID="vv-cust-member-add" />
      {dirty && <Btn label="Save members" onPress={async () => { if (await save({ members: rows.filter((m) => m.name.trim()).map((m) => ({ ...m, primary: !!m.primary })) })) setDirty(false); }} testID="vv-cust-members-save" />}
    </View>}
  </Section>;
}

function Log({ c, reload }: { c: any; reload: () => void }) {
  const toast = useToast();
  const [kind, setKind] = useState("note");
  const [text, setText] = useState("");
  const add = async () => { try { await api(`/vv/customers/${c.id}/log`, { method: "POST", body: { kind, text } }); setText(""); toast("Saved"); reload(); } catch (e) { toast(errMsg(e), "error"); } };
  return <Section title="Notes & contact log" testID="vv-cust-log">
    {c.can_edit && <View style={{ gap: 8 }}>
      <View style={{ flexDirection: "row", flexWrap: "wrap", gap: 8 }}>{Object.entries(c.log_kinds).map(([k, v]) => <Chip key={k} label={String(v)} on={kind === k} onPress={() => setKind(k)} testID={`vv-cust-log-kind-${k}`} />)}</View>
      <Input value={text} onChangeText={setText} multiline maxLength={2000} placeholder="What happened?" testID="vv-cust-log-text" />
      <Btn label="Add" disabled={!text.trim()} onPress={add} testID="vv-cust-log-save" />
    </View>}
    {c.log.map((l: any) => <View key={l.id} testID={`vv-cust-log-${l.id}`}><Text style={{ fontFamily: F.semi, fontSize: 12, color: "#6B6459" }}>{c.log_kinds[l.kind]} · {l.by} · {when(l.at)}</Text><Text style={{ fontFamily: F.sans, fontSize: 14, color: "#1F1A14" }}>{l.text}</Text></View>)}
    {!c.log.length && <Text style={{ fontFamily: F.sans, color: "#8A8276" }}>Nothing yet.</Text>}
  </Section>;
}

function Fold({ id, n, title, open, onToggle, children }: { id: string; n: number; title: string; open: boolean; onToggle: () => void; children: ReactNode }) {
  const s = useStyles();
  return <View style={s.fold} testID={`fold-${id}`}>
    <Pressable onPress={onToggle} style={s.foldHead} accessibilityRole="button" accessibilityState={{ expanded: open }} testID={`fold-${id}-toggle`}>
      <Text style={s.foldN}>{n}</Text><Text style={s.foldTitle}>{title}</Text><Text style={s.foldN}>{open ? "−" : "+"}</Text></Pressable>
    {open && <View style={{ paddingTop: 10 }}>{children}</View>}
  </View>;
}

export default function Customer() {
  const s = useStyles();
  const toast = useToast();
  const { id, project } = useLocalSearchParams<{ id: string; project?: string }>();
  const [c, setC] = useState<any>(null);
  const [err, setErr] = useState("");
  const [mobile, setMobile] = useState("");
  const [dup, setDup] = useState<Record<string, string> | null>(null);
  const [pick, setPick] = useState(false);
  const [tick, setTick] = useState(0);
  const [next, setNext] = useState({ date: "", note: "" });
  const [ask, askNode] = useAsk();
  const { user } = useAuth();
  const [openF, setOpenF] = useState("overview");
  const [fam, setFam] = useState<any>(null);  // VVC3: the same record's Families sections (/families/{id})
  const [homes, setHomes] = useState<any[]>([]);
  const loadFam = useCallback(() => { api(`/families/${id}`).then(setFam).catch(() => setFam(null)); api(`/cus/families/${id}/homes`).then((h) => setHomes(h.homes)).catch(() => setHomes([])); }, [id]);
  useFocusEffect(useCallback(() => { loadFam(); }, [loadFam]));
  const load = useCallback(() => api(`/vv/customers/${id}`).then((r) => { setC(r); setMobile(r.phone); setNext({ date: r.next?.date || "", note: r.next?.note || "" }); setTick((n) => n + 1); }).catch((e) => setErr(errMsg(e))), [id]);
  useFocusEffect(useCallback(() => { load(); }, [load]));
  const meetings = useGet(`/vv/customers/${id}/meetings`, tick);
  const hearts = useGet(`/vv/customers/${id}/hearts`, tick);
    const back = () => (router.canGoBack() ? router.back() : router.replace(`/customers${qs(project)}` as any));
  if (err) return <Screen testID="vv-customer"><TopBar title="Customer" back /><View style={{ padding: 16 }}><Banner tone="neutral" text={err} testID="vv-no-access" /></View></Screen>;
  if (!c) return <Screen testID="vv-customer"><Loading /></Screen>;
  const save = async (body: any) => { setDup(null); try { const r = await api(`/vv/customers/${id}`, { method: "PATCH", body }); setC(r); toast("Saved"); return true; } catch (e) { if ((e as ApiError).code === "duplicate_phone") setDup(fieldsOf(e)); else toast(errMsg(e), "error"); return false; } };
  const stage = async (x: string) => { try { setC(await api(`/vv/customers/${id}/stage`, { method: "POST", body: { stage: x } })); toast(`Stage → ${x}`); } catch (e) { toast(errMsg(e), "error"); } };
  const saveNext = () => api(`/vv/customers/${id}/next`, { method: "POST", body: { date: next.date || null, note: next.note } }).then(() => { toast(next.date ? "Next step saved" : "Next step cleared"); load(); }).catch((e) => toast(errMsg(e), "error"));
  const unlink = async (f: any) => { try { await api(`/vv/customers/${id}/flats/${f.unit_id}/unlink`, { method: "POST" }); load(); toast(`Unlinked ${f.name}`, "info", { label: "Undo", onPress: () => connectFlat(id, f, load, ask, toast) }); } catch (e) { toast(errMsg(e), "error"); } };
  const fold = (id: string, n: number, title: string, body: ReactNode) => <Fold key={id} id={id} n={n} title={title} open={openF === id} onToggle={() => setOpenF(openF === id ? "" : id)}>{body}</Fold>;
  const money = canMoney(user?.role);
  const folds = [  // VVC3: the web's order — Overview, Home & rooms, Confirmed selections, Measurement, Quotation, Deal & payments + Agreement, Documents, Visits & log, Timeline
    fold("overview", 1, "Overview", <View style={s.col}>
    <Section title="Primary phone" testID="vv-cust-phone">
      <Input value={mobile} editable={c.can_edit} onChangeText={setMobile} keyboardType="phone-pad" testID="vv-cust-mobile" />
      {c.can_edit && mobile !== c.phone && <Btn label="Save phone" onPress={() => save({ mobile })} testID="vv-cust-mobile-save" />}
      <Duplicate dup={dup} />
    </Section>
    <Section title="Stage" testID="vv-cust-stage">
      <View style={s.wrap}>{c.stages.map((x: string) => <Chip key={x} label={x} on={c.stage === x} onPress={c.can_edit ? () => stage(x) : undefined} testID={`vv-cust-stage-${x.toLowerCase().replace(/ /g, "-")}`} />)}</View>
      {[...c.stage_log].reverse().slice(0, 4).map((l: any, i: number) => <Text key={i} style={s.small}>{l.from ? `${l.from} → ${l.stage}` : l.stage} · {l.by} · {when(l.at)}</Text>)}
    </Section>
    <Section title="Next step" right={c.next?.due ? <Text style={[s.due, c.next.due === "Overdue" && { backgroundColor: "#B42318" }]} testID="vv-cust-next-due">{c.next.due}</Text> : undefined} testID="vv-cust-next">
      <Input value={next.date} editable={c.can_edit} onChangeText={(v) => setNext({ ...next, date: v })} placeholder="Date (YYYY-MM-DD)" testID="vv-cust-next-date" />
      <Input value={next.note} editable={c.can_edit} onChangeText={(v) => setNext({ ...next, note: v })} maxLength={200} placeholder="Call about the 3D plan" testID="vv-cust-next-note" />
      {c.can_edit && <Btn label="Save" onPress={saveNext} testID="vv-cust-next-save" />}
    </Section>
    <Members key={tick} c={c} save={save} />
    </View>),
    fold("home", 2, "Home & rooms", <View style={s.col}>
    <Section title="Flats" right={c.can_edit ? <Btn kind="quiet" icon="plus" label="Connect flat" onPress={() => setPick(true)} testID="vv-cust-connect-flat" /> : undefined} testID="vv-cust-flats">
      <View style={s.wrap}>{c.flats.map((f: any) => <View key={f.unit_id} style={s.flat} testID={`vv-cust-flat-${f.unit_id}`}><Text style={s.flatText}>{f.name}</Text>
        {c.can_edit && <IconBtn name="link-2" label={`Unlink ${f.name}`} onPress={() => unlink(f)} testID={`vv-cust-unlink-${f.unit_id}`} />}</View>)}</View>
      {!c.flats.length && <Text style={s.small}>No flat yet.</Text>}
    </Section>
    </View>),
    fold("selections", 3, "Confirmed selections", <View style={s.col}><ConfirmedSelections fid={id} />
    <Section title="Meetings" testID="vv-cust-meetings">
      {(meetings?.meetings || []).map((m: any) => <Text key={m.id} style={s.item} testID={`vv-cust-meeting-${m.id}`}><Text style={{ fontFamily: F.bold }}>{when(m.at)}</Text> · {m.flat || "—"} · {m.by} · {m.open ? "open now" : `${m.minutes || 1} min`} · reached {m.furthest}</Text>)}
      {meetings && !meetings.meetings?.length && <Text style={s.small}>No meetings yet.</Text>}
    </Section>
    <Section title="Hearts" testID="vv-cust-hearts">
      {(hearts?.flats || []).map((f: any) => <View key={f.unit_id} style={{ gap: 6 }} testID={`vv-cust-hearts-${f.unit_id}`}><Text style={s.item}>{f.flat} · {f.total} ♥</Text>
        <View style={s.wrap}>{f.rooms.map((r: any) => <Text key={r.room} style={s.tag}>{r.room} · {r.count}</Text>)}</View></View>)}
      {hearts && !hearts.flats?.length && <Text style={s.small}>Connect a flat to see hearts.</Text>}
    </Section>
    </View>),
    fam && fold("measure", 4, "Measurement", <MeasureSection fid={id} homes={homes} reloadHomes={loadFam} focusKey={0} />),
    fam && canQuote(user?.role) && fold("quote", 5, "Quotation", <QuoteSection fid={id} />),
    fam && money && fold("payments", 6, "Deal & payments · Agreement", <MoneySection fid={id} canPay me={user?.name} />),
    fam && fold("docs", 8, "Documents", <View style={s.col}><DocsSection fid={id} />
    <Section title="Attachments" testID="vv-cust-files">
      {c.files.map((x: any) => <View key={x.id} style={s.line} testID={`vv-cust-file-${x.id}`}><Text style={[s.item, { flex: 1 }]} numberOfLines={1}>{x.name} · {Math.max(1, Math.round(x.size / 1024))} KB</Text>
        <Btn kind="quiet" icon="file-text" label="Open" onPress={() => openFile(`/vv/customers/${id}/files/${x.id}`, x.name).catch((e) => toast(errMsg(e), "error"))} testID={`vv-cust-file-open-${x.id}`} /></View>)}
      {!c.files.length && <Text style={s.small}>No attachments.</Text>}
    </Section>
    </View>),
    fold("visits", 9, "Visits & log", <View style={s.col}>
    <Log c={c} reload={load} />
    </View>),
    fam && fold("timeline", 10, "Timeline", <TimelineSection fid={id} unitId={homes[0]?.unit_id} timeline={fam.timeline || []} money={money} onDone={loadFam} />),
  ];
  return (
    <Screen testID="vv-customer">
      <View style={s.bar} testID="vv-customer-bar">
        <IconBtn name="chevron-left" label="Back to Families of Veena Vatika" onPress={back} testID="vv-customer-back" />
        <View style={{ flex: 1, minWidth: 0 }}><Text style={s.title} numberOfLines={2} testID="vv-cust-name">{c.family_name}</Text><Text style={s.small} numberOfLines={1}>{c.ref} · {c.project?.name}{c.archived ? " · Archived" : ""}</Text></View>
        {c.can_present && <PresentBtn c={c} />}
      </View>
      <ScrollView contentContainerStyle={s.body} keyboardShouldPersistTaps="handled">
        {!c.can_edit && <Banner tone="neutral" text="View only" testID="vv-view-only" />}
        {folds}
      </ScrollView>
      {pick && <FlatPicker pid={c.project.id} onClose={() => setPick(false)} onPick={(u) => { setPick(false); connectFlat(id, u, load, ask, toast); }} />}
      {askNode}
    </Screen>
  );
}

const useStyles = makeStyles((c) => ({
  fold: { borderBottomWidth: 1, borderBottomColor: c.divider, paddingBottom: 10 },
  foldHead: { minHeight: 52, flexDirection: "row", alignItems: "center", gap: 12 },
  foldN: { fontFamily: F.semi, fontSize: 14, color: c.muted, minWidth: 18 },
  foldTitle: { flex: 1, fontFamily: F.serif, fontSize: 22, color: c.onSurface },
  bar: { flexDirection: "row", alignItems: "center", gap: 8, paddingHorizontal: 12, paddingVertical: 8, borderBottomWidth: 1, borderBottomColor: c.divider },
  title: { fontFamily: F.serif, fontSize: 20, color: c.onSurface },
  body: { padding: 16, gap: 14, paddingBottom: 64, width: "100%", maxWidth: 1200, alignSelf: "center" },
  col: { flex: 1, gap: 14, minWidth: 0 },
  wrap: { flexDirection: "row", flexWrap: "wrap", gap: 8 },
  small: { fontFamily: F.sans, fontSize: 12, color: c.muted },
  item: { fontFamily: F.sans, fontSize: 14, color: c.onSurface },
  tag: { fontFamily: F.sans, fontSize: 12, color: c.onSurface, borderWidth: 1, borderColor: c.border, borderRadius: 14, paddingHorizontal: 10, paddingVertical: 4 },
  line: { flexDirection: "row", alignItems: "center", gap: 8 },
  flat: { flexDirection: "row", alignItems: "center", borderRadius: 22, borderWidth: 1, borderColor: c.border, paddingLeft: 14, backgroundColor: c.surface },
  flatText: { fontFamily: F.semi, fontSize: 14, color: c.onSurface },
  due: { fontFamily: F.bold, fontSize: 12, color: "#FFFFFF", backgroundColor: "#B45309", borderRadius: 12, paddingHorizontal: 10, paddingVertical: 4, overflow: "hidden" },
}));
