// HRT1 Heart + BOOK2 Summary on the phone: present2/HeartHub.jsx, BookDraft.jsx, VvSummary.jsx, ChooseHub ConfirmSheet.
// Same endpoints: /hrt1/{sid}/heart|remove|move|undo, /card1/{sid}/hub|confirm|versions, /book2/{sid}/book|draft.pdf, /book2/options/{fid}. No prices.
import { router } from "expo-router";
import { useCallback, useEffect, useRef, useState } from "react";
import { Pressable, Switch, Text, useWindowDimensions, View } from "react-native";

import { abs, api, ApiError, errMsg, errWithRef, mediaUrl } from "@/src/api";
import { AuthImage } from "@/src/AuthImage";
import { Reader } from "@/src/book/Book";
import { sharePdf } from "@/src/files";
import { makeStyles } from "@/src/theme";
import { useToast } from "@/src/toast";
import { Banner, Btn, F, Loading, Pill } from "@/src/ui";
import { Sheet } from "@/src/vv/parts";
import { ZoomViewer, type ViewItem } from "@/src/ZoomViewer";
import { DreamPanel } from "./dream";
import { ItemNote, useAskKeep } from "./notes2";
import { Chips, HomeExtras } from "@/src/home/HomeExtras";

const FAIL = "Couldn't save — try again";
const BOOK_FAIL = "Couldn't build the book — try again";
const CHIP: Record<string, [string, "pink" | "neutral" | "red"]> = { picked: ["♥", "pink"], default: ["Default", "neutral"], missing: ["Not chosen", "red"] };
const pic = (it: any) => (it.asset_id ? mediaUrl(it.asset_id, "card") : abs(it.img));
const plural = (n: number, w: string) => `${n} ${w}${n === 1 ? "" : "s"}`;
const LABEL: Record<string, string> = { home: "Your home", indesign: "InDesign hearts", rooms: "Each room", inspiration: "Inspiration", jewels: "Home Jewels", closing: "Closing", colours: "Colours", loved: "Loved", selections: "Selections" };

export function useHeart(sid: string) {
  const [d, setD] = useState<any>(null);
  const load = useCallback(() => api(`/hrt1/${sid}/heart`).then(setD).catch((e) => setD({ error: errMsg(e) })), [sid]);
  useEffect(() => { load(); }, [load]);
  return { d, setD, load };
}
// web hubChanged(): a Keep switch or a heart elsewhere refreshes every hub on screen (Final confirmation turns into vN+1)
const hubs = new Set<() => void>();
const hubChanged = () => hubs.forEach((f) => f());
function useHub(sid: string) {
  const [d, setD] = useState<any>(null);
  const load = useCallback(() => { setD(null); return api(`/card1/${sid}/hub`).then(setD).catch((e) => setD({ error: errWithRef(e, "Couldn't load Confirm") })); }, [sid]);
  useEffect(() => { load(); hubs.add(load); return () => { hubs.delete(load); }; }, [load]);
  return { d, setD, load };
}
const roomItems = (sp: any) => (sp.id === "whole" || !sp.looks ? sp.items || [] : [...sp.looks, ...(sp.pattern && sp.pattern.state !== "missing" ? [sp.pattern] : []), ...sp.patterns, ...sp.categories.flatMap((c: any) => c.items), ...sp.products, ...sp.picks, ...(sp.jewels || []), ...(sp.homes || [])]);

// MEET3: the "PDF in meeting" switch (default OFF) — OFF hides every book / draft / PDF / version download in the meeting
let pdfFlag: Promise<boolean> | null = null;
export const pdfInMeeting = () => (pdfFlag ||= api("/meet3/settings").then((r) => !!r.pdf_in_meeting).catch(() => { pdfFlag = null; return false; }));
function usePdfOn() { const [on, setOn] = useState(false); useEffect(() => { pdfInMeeting().then(setOn); }, []); return on; }
const confirmNow = (sid: string) => api(`/card1/${sid}/confirm`, { method: "POST", body: { anyway: true } }).then((r) => { setTimeout(() => hubs.forEach((f) => f()), 0); return r; });  // Heart Confirm = Summary's Final confirmation: one freeze, no PDF

export function Badge({ v }: { v: any }) {
  if (!v) return null;
  return <Pill label={v.changed ? `Changed since v${v.n}` : `v${v.n} confirmed`} tone={v.changed ? "amber" : "blue"} testID="hub-version-badge" />;
}

export function ConfirmSheet({ d, busy, onConfirm, onClose }: { d: any; busy: boolean; onConfirm: () => void; onClose: () => void }) {
  const s = useStyles();
  return <Sheet title={d.n_missing ? `${d.n_missing} still to choose` : "Confirm these choices?"} onClose={onClose} testID="hub-confirm-sheet">
    {d.n_missing > 0 && <View testID="hub-confirm-missing">{d.missing.map((m: any) => <Text key={`${m.space_id}-${m.category_id}`} style={s.body}>{m.space} · {m.category}</Text>)}</View>}
    {d.book_leaves_out?.length > 0 && <Text style={s.leave} testID="hub-confirm-leaves-out">This version will leave out: {d.book_leaves_out.join(", ")}</Text>}
    <Text style={s.small}>This saves version {(d.version?.n || 0) + 1}.</Text>
    <Btn label={busy ? "Confirming…" : d.n_missing ? "Confirm anyway" : "Confirm"} loading={busy} onPress={onConfirm} testID="hub-confirm-anyway" full />
    <Btn kind="quiet" label="Keep choosing" onPress={onClose} testID="hub-keep-choosing" full />
  </Sheet>;
}

// CONF2/CONF3 (ChooseHub.jsx ConfirmControl): exactly one of Checking… / Confirm · version N+1 / Confirmed · version N · Nothing new to confirm /
// the no-flat reason + Bring the flat (or Open profile) / the error with Ref + Retry. Never hidden, never silently disabled.
export function ConfirmControl({ sid, hub, load, onConfirmed, onLinkFlat, big, testID }: { sid: string; hub: any; load: () => void; onConfirmed?: (d: any) => void; onLinkFlat?: () => void; big?: boolean; testID: string }) {
  const toast = useToast();
  const [sheet, setSheet] = useState(false);
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState<{ ok?: string; err?: string } | null>(null);
  const line = (t: string, color = "#5B6676") => <Text style={{ fontFamily: F.sans, fontSize: 14, color, flexShrink: 1, maxWidth: "100%" }} accessibilityRole="text" testID={`${testID}-status`}>{t}</Text>;
  const wrap = (kids: React.ReactNode) => <View style={{ flexDirection: "row", flexWrap: "wrap", alignItems: "center", gap: 10, flexShrink: 1, maxWidth: "100%", justifyContent: big ? "center" : "flex-start" }} testID={`${testID}-row`}>{kids}</View>;
  const go = async () => {
    setBusy(true); setMsg(null);
    try { const r = await confirmNow(sid); setSheet(false); const t = r.confirm_note || `Confirmed · version ${r.version.n}`; setMsg({ ok: t }); toast(r.confirm_note || `v${r.version.n} confirmed`, "info"); onConfirmed?.(r); }
    catch (e) { setSheet(false); setMsg({ err: errWithRef(e, "Couldn't confirm") }); if (e instanceof ApiError && e.status === 409) load(); }
    finally { setBusy(false); }
  };
  if (!hub) return wrap(<Btn label="Checking…" disabled onPress={() => {}} testID={testID} />);
  if (hub.error) return wrap(<>{line(hub.error, "#A2384B")}<Btn label="Retry" onPress={load} testID={`${testID}-retry`} /></>);
  if (hub.no_flat) return wrap(<>{line(hub.reason || "Link the family's flat to this meeting to confirm")}
    {onLinkFlat ? <Btn label="Bring the flat" onPress={onLinkFlat} testID={`${testID}-link-flat`} />
      : <Btn label="Open profile" onPress={() => router.push((hub.family_id ? `/customers/${hub.family_id}` : "/customers") as any)} testID={`${testID}-link-flat`} />}</>);
  const done = hub.version && !hub.version.changed;
  return wrap(<>
    <Btn label={busy ? "Confirming…" : done ? `Confirmed · version ${hub.version.n}` : hub.version ? `Confirm · version ${hub.version.n + 1}` : "Confirm"} disabled={busy || !!done} loading={busy} onPress={() => setSheet(true)} testID={testID} />
    {done && !msg ? line("Nothing new to confirm") : null}
    {msg?.ok ? line(msg.ok, "#1E5B2E") : null}
    {msg?.err ? <>{line(msg.err, "#A2384B")}<Btn kind="quiet" label="Retry" onPress={go} testID={`${testID}-retry`} /></> : null}
    {sheet && <ConfirmSheet d={hub} busy={busy} onConfirm={go} onClose={() => setSheet(false)} />}
  </>);
}

function VvTools({ sid, hub, load, onConfirmed, canConfirm, name }: { sid: string; hub: any; load: () => void; onConfirmed: (d: any) => void; canConfirm: boolean; name?: string }) {
  const toast = useToast();
  const pdf = usePdfOn();
  if (hub && !hub.error && !hub.no_flat && !hub.vv) return null;
  const dl = () => sharePdf(`/card1/${sid}/versions/${hub.version.n}/pdf`, `${name || "Your selections"} v${hub.version.n}`).catch(() => toast(BOOK_FAIL, "error"));
  return <View style={{ flexDirection: "row", flexWrap: "wrap", gap: 8, alignItems: "center", alignSelf: "stretch", maxWidth: "100%" }} testID="heart-vv-tools">
    {hub?.version ? <Badge v={hub.version} /> : null}
    {pdf && hub?.version && <Btn kind="quiet" icon="download" label="Download book (PDF)" onPress={dl} testID="hub-download" />}
    {canConfirm && <ConfirmControl sid={sid} hub={hub} load={load} onConfirmed={onConfirmed} testID="hub-confirm" />}
  </View>;
}

function Tile({ it, name, t, a, go, onOpen }: { it: any; name: string; t: string; a: any; go?: (() => void) | null; onOpen: () => void }) {
  const s = useStyles();
  const [chip, tone] = CHIP[it.state] || CHIP.picked;
  const img = it.state !== "missing" ? pic(it) : null;
  const to = a.targets.filter((r: any) => r.id !== it.room_id);
  const whole = a.whole.includes(it.kind) && it.room_id;
  const acts = it.state === "picked" && !it.legacy && !it.favourite;
  return <View style={s.tile} testID={t}>
    <Pressable onPress={onOpen} disabled={!img} style={s.tileImg} accessibilityRole="button" accessibilityLabel={`Open ${it.title || name}`} testID={`${t}-open`}>
      {img ? <AuthImage uri={img} style={{ width: "100%", height: "100%" }} fit="contain" alt={it.title} lazy /> : <Text style={s.small}>Nothing yet</Text>}
      <View style={s.chip} pointerEvents="none"><Pill label={it.legacy ? "Earlier pick" : chip} tone={it.legacy ? "neutral" : tone} testID={`${t}-chip`} /></View>
    </Pressable>
    <Text style={s.eyebrow} numberOfLines={1}>{name}</Text>
    <Text style={s.body} numberOfLines={1} testID={`${t}-title`}>{it.state === "missing" ? "Not chosen" : it.title}</Text>
    {a.sid && it.state !== "missing" && <ItemNote sid={a.sid} c={{ key: it.key || it.id, title: it.title }} hearted step="heart" room={it.room_id || null} testID={`${t}-note`} />}
    {it.home && <HomeExtras it={it} t={t} openHome={a.openHome} />}
    <View style={s.acts}>
      {go && <Btn kind="plain" label={it.state === "missing" ? "Choose" : "Change"} onPress={go} testID={`${t}-${it.state === "missing" ? "choose" : "change"}`} style={s.link} />}
      {it.favourite && it.state === "picked" && <Text style={s.small} testID={`${t}-manage`}>Items &amp; swaps — open on the tablet</Text>}
      {acts && (to.length > 0 || whole) && <Btn kind="plain" icon="shuffle" label="Move" onPress={() => a.pickMove(it)} testID={`${t}-move`} style={s.link} />}
      {acts && <Btn kind="plain" icon="trash-2" label="Remove" disabled={it.locked} onPress={() => a.remove(it)} testID={`${t}-remove`} style={s.link} />}
    </View>
  </View>;
}

function Room({ sp, a, vv, onLayoutY, plan }: { sp: any; a: any; vv: boolean; onLayoutY: (id: string, y: number) => void; plan?: React.ReactNode }) {
  const s = useStyles();
  const { width } = useWindowDimensions();
  const cols = width >= 1100 ? 6 : width >= 700 ? 4 : 2;
  const rid = sp.id || "whole";
  const rows: [any, string, (() => void) | null][] = sp.id ? [
    ...sp.looks.map((it: any) => [it, "Look", null]),
    ...(sp.pattern ? [[sp.pattern, "Pattern", () => a.go("pattern", sp.id)]] : []), ...sp.patterns.map((it: any) => [it, "Pattern", null]),
    ...sp.categories.flatMap((c: any) => (c.items.length ? c.items : [{ state: "missing", title: c.name, id: null }]).map((it: any, i: number) => [it, c.name, i === 0 ? () => a.go("specific", sp.id, c.id) : null])),
    ...sp.products.map((it: any) => [it, it.label || "Product", null]), ...sp.picks.map((it: any) => [it, it.label || "Inspiration", null]),
    ...(sp.jewels || []).map((it: any) => [it, "Home Jewels", null]),  // HJ3 slot
    ...(sp.homes || []).map((it: any) => [it, "Home design", null]),  // HOME H5 REQ-3139
  ] : sp.items.map((it: any) => [it, it.label || "Whole home", null]);
  const list = rows.filter(([it]) => it.state !== "missing" && pic(it)).map(([it]) => it);
  return <View style={{ gap: 10 }} onLayout={(e) => onLayoutY(rid, e.nativeEvent.layout.y)} testID={`heart-room-${rid}`}>
    <View style={s.roomHead}><Text style={s.room}>{sp.name}</Text><Text style={s.count} testID={`heart-room-${rid}-count`}>{sp.n} ♥</Text>
      {vv && sp.to_choose > 0 && <Text style={s.small} testID={`heart-room-${rid}-to-choose`}>{sp.to_choose} to choose</Text>}
      {sp.id && a.jewels && <Btn kind="plain" label={`See Home Jewels for ${sp.name}`} onPress={() => a.jewels(sp.id)} testID={`heart-room-${rid}-jewels`} style={s.link} />}</View>
    {rows.length ? <View style={s.grid}>{rows.map(([it, name, go], i) => <View key={`${it.id || it.key || name}${i}`} style={{ width: `${100 / cols}%`, padding: 5 }}>
      <Tile it={it} name={name} t={`heart-${rid}-${i}`} a={a} go={vv ? go : null} onOpen={() => a.open(list, list.indexOf(it))} /></View>)}</View>
      : <Text style={s.small} testID={`heart-room-${rid}-empty`}>Nothing hearted here yet</Text>}
    {plan}
  </View>;
}

type HubProps = { sid: string; canConfirm: boolean; older: boolean; name?: string; onGo: (sub: string, space: string, cat?: string) => void; focus?: string | null; onScrollTo?: (y: number) => void; onJewels?: ((room: string) => void) | null };
export function HeartHub({ sid, canConfirm, older, name, onGo, focus, onScrollTo, onJewels, onReview, onOpenHome }: HubProps & { onReview?: () => void; onOpenHome?: (link: string) => void }) {
  const s = useStyles();
  const toast = useToast();
  const { d, setD, load: reload } = useHeart(sid);
  const hub = useHub(sid);
  const rp = useRoomPlan(sid, d?.n);
  const askKeep = useAskKeep(sid);  // SEL1: each room's plan under its hearts
  const [view, setView] = useState<{ list: ViewItem[]; i: number } | null>(null);
  const [move, setMove] = useState<any>(null);
  const [ask, setAsk] = useState<any>(null);
  const pos = useRef<{ top?: number; rooms: Record<string, number>; done: boolean }>({ rooms: {}, done: false });
  const tryScroll = () => { const p = pos.current; const y = focus ? p.rooms[focus] : undefined; if (p.done || p.top === undefined || y === undefined) return; p.done = true; onScrollTo?.(p.top + y); };
  if (!d) return <Loading testID="heart-loading" />;
  if (d.error) return <Banner tone="amber" text={d.error} testID="heart-error" />;
  const after = (r: any, msg: string) => {
    setD(r); hub.load();
    toast(msg, "info", { label: "Undo", onPress: () => api(`/hrt1/${sid}/undo`, { method: "POST", body: { undo_id: r.undo_id } }).then((x) => { setD(x); hub.load(); toast("Undone"); }).catch((e) => toast(errMsg(e, FAIL), "error")) });
  };
  const doMove = async (it: any, to: any, replace = false) => {
    try { after(await api(`/hrt1/${sid}/move`, { method: "POST", body: { id: it.id, room_id: to.id, replace } }), `Moved to ${to.name}`); }
    catch (e) { if ((e as ApiError).status === 409 && !replace) setAsk({ it, to, q: errMsg(e) }); else toast(FAIL, "error"); }
  };
  const a = {
    targets: d.targets || [], whole: d.kinds_whole || [],
    go: onGo,
    sid,
    jewels: onJewels,
    openHome: onOpenHome || null,  // HOME REQ-3067
    open: (list: any[], i: number) => { if (i >= 0) setView({ list: list.map((x) => ({ key: x.key || x.id, uri: x.asset_id ? mediaUrl(x.asset_id, "large") : abs(x.img), title: x.title, raw: x })), i }); },
    remove: async (it: any) => { try { after(await api(`/hrt1/${sid}/remove`, { method: "POST", body: { id: it.id } }), `Removed ${it.title}`); askKeep(it.key || it.id); } catch (e) { toast((e as ApiError).status === 409 ? errMsg(e) : FAIL, "error"); } },
    pickMove: setMove,
  };
  const at = (id: string, y: number) => { pos.current.rooms[id] = y; tryScroll(); };
  return <View style={{ gap: 22 }} onLayout={(e) => { pos.current.top = e.nativeEvent.layout.y; tryScroll(); }} testID="heart-hub">
    <View style={{ gap: 8 }}>
      <Text style={s.h1} testID="heart-heading">♥ Heart</Text>
      <Text style={s.body} testID="heart-top">{plural(d.n, "heart")}{d.vv ? ` · ${d.to_choose} to choose` : ""}</Text>
      <VvTools sid={sid} hub={hub.d} load={hub.load} onConfirmed={(r) => { hub.setD(r); onReview?.(); }} canConfirm={canConfirm} name={name} />
    </View>
    {older && <Banner tone="neutral" text="Items & swaps — open on the tablet" testID="heart-older-note" />}
    {!d.n && <Text style={s.empty} testID="heart-empty">No hearts yet — tap ♥ on anything you love</Text>}
    {d.rooms.filter((sp: any) => d.vv || sp.n).map((sp: any) => <Room key={sp.id} sp={sp} a={a} vv={d.vv} onLayoutY={at} plan={rp.plan ? <PlanStrip sid={sid} room={rp.plan.rooms?.find((r: any) => r.id === sp.id)} onChange={() => { rp.load(); hub.load(); }} /> : null} />)}
    {!d.vv && d.rooms.some((sp: any) => !sp.n) && <Text style={s.small} testID="heart-empty-rooms">Nothing hearted yet in {d.rooms.filter((sp: any) => !sp.n).map((sp: any) => sp.name).join(", ")}</Text>}
    {(d.whole.items.length > 0 || d.n === 0) && <Room sp={d.whole} a={a} vv={d.vv} onLayoutY={at} />}
    <DreamPanel sid={sid} onChanged={() => { reload(); rp.load(); hub.load(); }} />
    {view && <ZoomViewer items={view.list} index={view.i} onClose={() => setView(null)} testID="heart-viewer" />}
    {move && <Sheet title="Move to" sub={move.title} onClose={() => setMove(null)} testID="heart-move-sheet">
      {a.targets.filter((r: any) => r.id !== move.room_id).map((r: any) => <Btn key={r.id} kind="quiet" label={r.name} onPress={() => { const x = move; setMove(null); doMove(x, r); }} testID={`heart-move-to-${r.id}`} full />)}
      {a.whole.includes(move.kind) && move.room_id && <Btn kind="quiet" label="Whole home" onPress={() => { const x = move; setMove(null); doMove(x, { id: null, name: "Whole home" }); }} testID="heart-move-to-whole" full />}
    </Sheet>}
    {ask && <Sheet title={ask.q} sub={`${ask.it.title} moves to ${ask.to.name}; the current pick there leaves (Undo for 10 s).`} onClose={() => setAsk(null)} testID="heart-replace-dialog">
      <Btn label="Replace" onPress={() => { const x = ask; setAsk(null); doMove(x.it, x.to, true); }} testID="heart-replace-confirm" full />
      <Btn kind="quiet" label="Cancel" onPress={() => setAsk(null)} testID="heart-replace-cancel" full />
    </Sheet>}
  </View>;
}

// ---- SEL1 room plan + MEET3 "Products from the vibe" Keep switches (present2/BookDraft.jsx PlanList / VibeKeep) ----------------
const VIBE = ["vibe", "skipped"];
const TONE: Record<string, [string, string]> = { hearted: ["#A2384B", "#FFFFFF"], upload: ["#8A4F0E", "#FFFFFF"], swapped: ["#17628D", "#FFFFFF"], vibe: ["#3A332B", "#FFFFFF"], default: ["#FFFFFF", "#6B6459"], off: ["#EFE9E0", "#8A8276"], skipped: ["#EFE9E0", "#8A8276"] };
function useRoomPlan(sid: string, dep: unknown) {
  const [plan, setPlan] = useState<any>(null);
  const load = useCallback(() => api(`/roomplan/${sid}`).then(setPlan).catch(() => setPlan(null)), [sid]);
  useEffect(() => { load(); }, [load, dep]);
  return { plan, load };
}
function VibeKeep({ sid, room, p, onChange }: { sid: string; room: any; p: any; onChange: () => void }) {
  const s = useStyles();
  const toast = useToast();
  const keep = p.source === "vibe";
  const body = { room_id: room.id, category: p.category, item_ref: p.item_ref || "" };
  const done = () => { onChange(); hubChanged(); };
  const set = (on: boolean) => api(`/roomplan/${sid}/${on ? "tick" : "skip"}`, { method: "POST", body }).then(() => {
    done();
    toast(on ? `${p.title} kept` : `${p.title} rejected`, "info", { label: "Undo", onPress: () => api(`/roomplan/${sid}/${on ? "skip" : "tick"}`, { method: "POST", body }).then(done).catch((e) => toast(errMsg(e), "error")) });
  }).catch((e) => toast(errMsg(e) || FAIL, "error"));
  return <View style={s.planRow} testID={`summary-vibe-item-${room.id}-${p.category}`}>
    <View style={{ flex: 1, minWidth: 0 }}><Text style={s.small} numberOfLines={1} testID="summary-vibe-cat">{p.category_label || p.category}</Text>
      <Text style={[s.body, !keep && { color: "#8A8276", textDecorationLine: "line-through" }]} numberOfLines={2}>{p.title}</Text></View>
    {!keep && <Text style={s.rejected} testID="summary-vibe-rejected">Rejected</Text>}
    <Switch value={keep} onValueChange={set} accessibilityLabel={keep ? "Keep — on" : "Keep — off"} trackColor={{ true: "#1F1A14", false: "#D8D0C4" }} thumbColor="#FFFFFF" {...({ activeThumbColor: "#FFFFFF" } as object)} testID="summary-vibe-keep" />
  </View>;
}
function PlanStrip({ sid, room, onChange }: { sid: string; room: any; onChange: () => void }) {  // RoomPlan.jsx PlanStrip
  const s = useStyles();
  if (!room || (!room.products?.length && !room.vibe)) return null;
  const v = room.vibe;
  return <View style={s.strip} testID={`plan-room-${room.id}`}>
    {v?.planner === "vb1" ? <View style={s.vibeHead} testID={`plan-vibe-${room.id}`}>
      {v.asset_id ? <AuthImage uri={mediaUrl(v.asset_id)} style={s.vibePic} alt={v.title} /> : <View style={s.vibePic} />}
      <View style={{ flex: 1, minWidth: 0 }}><Text style={s.eyebrow}>{v.whole_home ? "Whole home vibe" : "This room's vibe"}</Text><Text style={s.vibeTitle} numberOfLines={1}>{v.title}</Text></View>
      {room.pattern ? <Text style={s.small} numberOfLines={1}>Pattern: {room.pattern.title}</Text> : null}</View>
      : <Text style={s.small}>Room plan{v ? ` · vibe: ${v.title}${v.whole_home ? " (Whole home)" : ""}` : ""}{room.pattern ? ` · pattern: ${room.pattern.title}` : ""}</Text>}
    <PlanList sid={sid} room={room} onChange={onChange} />
  </View>;
}
function PlanList({ sid, room, onChange }: { sid: string; room: any; onChange: () => void }) {
  const s = useStyles();
  if (!room?.products?.length) return null;
  const own = room.products.filter((p: any) => !VIBE.includes(p.source));
  const vibe = room.products.filter((p: any) => VIBE.includes(p.source));
  return <View style={{ gap: 8 }}>
    {own.length > 0 && <View style={{ gap: 6 }} testID={`book2-plan-${room.id}`}>{own.map((p: any, i: number) => <View key={i} style={s.planRow}>
      <View style={{ flex: 1, minWidth: 0 }}><Text style={s.small} numberOfLines={1} testID="book2-plan-cat">{p.category_label || p.category}</Text><Text style={[s.body, p.source === "off" && { color: "#8A8276", textDecorationLine: "line-through" }]} numberOfLines={2}>{p.title}</Text></View>
      <Text style={[s.tone, { backgroundColor: (TONE[p.source] || TONE.default)[0], color: (TONE[p.source] || TONE.default)[1] }]} testID="book2-plan-label">{p.label}</Text></View>)}</View>}
    {vibe.length > 0 && <View style={s.vibeBox} testID={`summary-vibe-${room.id}`}><Text style={s.eyebrow}>Products from the vibe</Text>
      {vibe.map((p: any, i: number) => <VibeKeep key={i} sid={sid} room={room} p={p} onChange={onChange} />)}</View>}
  </View>;
}

function FinalConfirm({ sid }: { sid: string }) {
  const hub = useHub(sid);
  if (hub.d && !hub.d.error && !hub.d.no_flat && !hub.d.vv) return null;
  return <View style={{ paddingTop: 8 }} testID="summary-final-row"><ConfirmControl sid={sid} hub={hub.d} load={hub.load} onConfirmed={hub.setD} big testID="summary-final-confirm" /></View>;
}

// ---- BOOK2 Summary -------------------------------------------------------------------------------
function YourChoices({ sid }: { sid: string }) {
  const s = useStyles();
  const { width } = useWindowDimensions();
  const { d } = useHeart(sid);
  const { plan, load } = useRoomPlan(sid, d);
  if (!d || d.error) return null;
  const rooms = [...d.rooms, ...(d.whole.items.length ? [{ ...d.whole, id: "whole" }] : [])];
  return <View style={{ gap: 12 }} testID="book2-choices">
    <View style={s.roomHead}><Text style={s.h2}>Your choices</Text><Text style={s.small} testID="book2-choices-top">{plural(d.n, "heart")}{d.vv ? ` · ${d.to_choose} to choose` : ""}</Text></View>
    <View style={s.grid}>{rooms.map((sp: any) => { const its = roomItems(sp); return <View key={sp.id} style={{ width: width >= 700 ? "50%" : "100%", padding: 5 }}>
      <View style={s.choice} testID={`book2-choices-room-${sp.id}`}>
        <View style={s.roomHead}><Text style={[s.room, { flex: 1 }]} numberOfLines={1}>{sp.name}</Text><Text style={s.count}>{sp.n} ♥</Text></View>
        <View style={{ flexDirection: "row", gap: 6 }}>{its.slice(0, 5).map((it: any, i: number) => <View key={i} style={s.thumb}>{(it.asset_id || it.img) ? <AuthImage uri={it.asset_id ? mediaUrl(it.asset_id, "thumb") : abs(it.img)} style={{ width: "100%", height: "100%" }} alt={it.title} lazy /> : null}</View>)}
          {its.length > 5 && <View style={[s.thumb, { alignItems: "center", justifyContent: "center" }]}><Text style={s.small}>+{its.length - 5}</Text></View>}
          {!its.length && <Text style={s.small}>Nothing hearted yet</Text>}</View>
        {sp.homes?.length > 0 && <View style={{ gap: 4 }} testID={`book2-choices-homes-${sp.id}`}>{sp.homes.map((h: any, i: number) => <View key={h.key || i} style={s.homeLine} testID={`book2-choices-home-${sp.id}-${i}`}>
          <Text style={s.small}>Home design</Text><Text style={[s.body, { flex: 1, minWidth: 0 }]} numberOfLines={1}>{h.title}</Text><Chips colours={h.home?.colours} max={6} /></View>)}</View>}
        <PlanList sid={sid} room={plan?.rooms?.find((r: any) => r.id === sp.id)} onChange={load} />
        {sp.missing?.length > 0 && <Text style={s.small} testID={`book2-choices-missing-${sp.id}`}>Still to choose: {sp.missing.map((m: any) => m.category).join(", ")}</Text>}
      </View></View>; })}</View>
    <FinalConfirm sid={sid} />
  </View>;
}

function BookOptions({ fid, unitId, onClose, onSaved }: { fid: string; unitId?: string; onClose: () => void; onSaved: () => void }) {
  const s = useStyles();
  const toast = useToast();
  const [o, setO] = useState<any>(null);
  const [busy, setBusy] = useState(false);
  useEffect(() => { let live = true; api(`/book2/options/${fid}`, { params: { unit_id: unitId } }).then((r) => live && setO((cur: any) => cur || r)).catch((e) => toast(errMsg(e), "error")); return () => { live = false; }; }, [fid, unitId]); // eslint-disable-line react-hooks/exhaustive-deps
  const save = async () => { setBusy(true); try { setO(await api(`/book2/options/${fid}`, { method: "PUT", body: { unit_id: o.unit_id, chapters: o.chapters, cover: o.cover } })); toast("Book options saved"); onSaved(); onClose(); } catch (e) { toast(errMsg(e), "error"); } finally { setBusy(false); } };
  return <Sheet title="Book options" sub="Chapters stay in their order; switch off what this family doesn't need." onClose={onClose} testID="book2-options">
    {!o ? <Loading /> : <>
      {Object.entries(o.chapters).map(([k, v]) => <View key={k} style={s.optRow}><Text style={s.body}>{LABEL[k] || k}</Text>
        <Switch value={!!v} onValueChange={(x) => setO({ ...o, chapters: { ...o.chapters, [k]: x } })} trackColor={{ true: "#1F1A14", false: "#D8D0C4" }} thumbColor="#FFFFFF" {...({ activeThumbColor: "#FFFFFF" } as object)} testID={`book2-opt-${k}`} /></View>)}
      {o.vv && <><Text style={s.h3}>Cover photo</Text><View style={s.grid}>
        <Pressable onPress={() => setO({ ...o, cover: null })} style={[s.cover, !o.cover && s.coverOn]} testID="book2-cover-auto"><Text style={s.small}>Automatic</Text></Pressable>
        {o.covers.map((c: any) => <Pressable key={c.asset_id} onPress={() => setO({ ...o, cover: c.asset_id })} style={[s.cover, o.cover === c.asset_id && s.coverOn]} accessibilityLabel={c.label} testID={`book2-cover-${c.asset_id}`}>
          <AuthImage uri={mediaUrl(c.asset_id, "thumb")} style={{ width: "100%", height: "100%" }} alt={c.label} /></Pressable>)}</View></>}
      <Btn label={busy ? "Saving…" : "Save"} loading={busy} onPress={save} testID="book2-options-save" full />
    </>}
  </Sheet>;
}

export function Summary3({ sid, fid, unitId, family, staff }: { sid: string; fid: string; unitId?: string; family?: string; staff: boolean }) {
  const s = useStyles();
  const toast = useToast();
  const hub = useHub(sid);
  const pdf = usePdfOn();
  const [book, setBook] = useState<any>(null);  // draft preview
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const [opts, setOpts] = useState(false);
  const [failed, setFailed] = useState(false);
  const [vbook, setVbook] = useState<any>(null);
  const n = hub.d?.version?.n;
  useEffect(() => { if (n) api(`/card1/${sid}/versions/${n}`).then(setVbook).catch(() => setVbook(null)); }, [sid, n]);
  const load = () => { setFailed(false); api(`/book2/${sid}/book`).then(setBook).catch(() => setFailed(true)); };
  const dl = async (path: string, name: string) => { setBusy(true); try { await sharePdf(path, name); } catch { toast(BOOK_FAIL, "error"); } finally { setBusy(false); } };
  if (!hub.d) return <Loading testID="vv-summary-loading" />;
  if (!pdf) return <View style={{ gap: 18 }} testID="vv-summary"><YourChoices sid={sid} /></View>;  // MEET3: no book / draft / PDF in the meeting while the switch is off
  return <View style={{ gap: 18 }} testID={n ? "vv-summary" : "vv-summary-pending"}>
    <YourChoices sid={sid} />
    <View style={{ flexDirection: "row", flexWrap: "wrap", gap: 8 }} testID="book2-draft">
      <Btn icon="book-open" label={open ? "Close preview" : "Preview book"} onPress={() => { setOpen(!open); if (!open && !book) load(); }} testID="book2-preview-btn" />
      <Btn kind="quiet" icon="download" label={busy ? "Making your draft…" : "Download draft PDF"} disabled={busy} onPress={() => dl(`/book2/${sid}/draft.pdf`, `${family || book?.family || "Your home"} draft book`)} testID="book2-draft-pdf-btn" />
      {staff && <Btn kind="plain" icon="sliders" label="Book options" onPress={() => setOpts(true)} testID="book2-options-btn" />}
    </View>
    {open && (failed ? <View style={{ gap: 8 }}><Banner tone="amber" text={BOOK_FAIL} testID="book2-preview-error" /><Btn kind="quiet" icon="refresh-cw" label="Try again" onPress={load} testID="book2-preview-retry" /></View>
      : book ? <Reader book={book} /> : <Loading testID="book2-preview-loading" />)}
    {!n ? <Text style={s.small} testID="vv-summary-pending-note">Confirm in Heart to make a version — until then the book is a Draft.</Text> : <>
      <View style={{ flexDirection: "row", flexWrap: "wrap", gap: 8, alignItems: "center" }}><Badge v={hub.d.version} />
        <Btn kind="quiet" icon="download" label="Download book (PDF)" disabled={busy} onPress={() => dl(`/card1/${sid}/versions/${n}/pdf`, `${vbook?.family || family || "Your selections"} v${n}`)} testID="vv-summary-download" />
        {(hub.d.versions || []).filter((v: any) => v.n !== n).map((v: any) => <Btn key={v.n} kind="plain" label={`v${v.n}`} onPress={() => dl(`/card1/${sid}/versions/${v.n}/pdf`, `${family || "Your selections"} v${v.n}`)} testID={`hub-version-${v.n}`} />)}</View>
      {vbook ? <Reader book={vbook} /> : <Loading />}
    </>}
    {opts && <BookOptions fid={fid} unitId={unitId} onClose={() => setOpts(false)} onSaved={() => { setBook(null); if (open) load(); }} />}
  </View>;
}

const useStyles = makeStyles((c) => ({
  h1: { fontFamily: F.serif, fontSize: 38, color: c.onSurface },
  h2: { fontFamily: F.serif, fontSize: 30, color: c.onSurface },
  h3: { fontFamily: F.semi, fontSize: 15, color: c.onSurface, marginTop: 8 },
  room: { fontFamily: F.serif, fontSize: 24, color: c.onSurface },
  roomHead: { flexDirection: "row", flexWrap: "wrap", alignItems: "baseline", gap: 10 },
  count: { fontFamily: F.semi, fontSize: 14, color: "#A2384B" },
  body: { fontFamily: F.sans, fontSize: 14, color: c.onSurface },
  small: { fontFamily: F.sans, fontSize: 12, color: c.muted },
  eyebrow: { fontFamily: F.semi, fontSize: 11, letterSpacing: 1.3, textTransform: "uppercase", color: c.muted, marginTop: 6 },
  empty: { fontFamily: F.sans, fontSize: 15, color: c.muted, textAlign: "center", padding: 24, borderWidth: 1, borderStyle: "dashed", borderColor: c.border, borderRadius: 22 },
  grid: { flexDirection: "row", flexWrap: "wrap", marginHorizontal: -5 },
  tile: { gap: 2 },
  tileImg: { width: "100%", aspectRatio: 4 / 3, borderRadius: 16, overflow: "hidden", backgroundColor: "#EFE9E0", alignItems: "center", justifyContent: "center" },
  chip: { position: "absolute", left: 8, top: 8 },
  acts: { flexDirection: "row", flexWrap: "wrap", alignItems: "center", gap: 2 },
  link: { paddingHorizontal: 6, minWidth: 44 },
  leave: { fontFamily: F.sans, fontSize: 14, color: c.onSurface, backgroundColor: "#F1E4D8", borderRadius: 16, padding: 10 },
  choice: { backgroundColor: c.surfaceSecondary, borderRadius: 22, padding: 14, gap: 8, borderWidth: 1, borderColor: c.border },
  thumb: { width: 52, height: 52, borderRadius: 12, overflow: "hidden", backgroundColor: "#EFE9E0" },
  homeLine: { flexDirection: "row", alignItems: "center", gap: 8 },
  optRow: { minHeight: 48, flexDirection: "row", alignItems: "center", justifyContent: "space-between", gap: 10 },
  cover: { width: "31%", margin: "1%", aspectRatio: 4 / 3, borderRadius: 14, overflow: "hidden", borderWidth: 2, borderColor: "transparent", backgroundColor: c.surfaceSecondary, alignItems: "center", justifyContent: "center" },
  coverOn: { borderColor: "#1F1A14" },
  planRow: { flexDirection: "row", alignItems: "center", gap: 8, minHeight: 44 },
  tone: { fontFamily: F.semi, fontSize: 10, borderRadius: 10, paddingHorizontal: 8, paddingVertical: 3, overflow: "hidden", maxWidth: 140 },
  rejected: { fontFamily: F.semi, fontSize: 10, color: "#A2384B", backgroundColor: "#F6E1E4", borderRadius: 10, paddingHorizontal: 8, paddingVertical: 3, overflow: "hidden" },
  strip: { gap: 8, borderRadius: 24, backgroundColor: "rgba(255,255,255,0.75)", borderWidth: 1, borderColor: "#EFE9E0", padding: 14 },
  vibeHead: { flexDirection: "row", alignItems: "center", gap: 10 },
  vibePic: { width: 44, height: 56, borderRadius: 8, backgroundColor: "#EFE9E0" },
  vibeTitle: { fontFamily: F.serif, fontSize: 18, color: "#1F2A37" },
  vibeBox: { backgroundColor: "#F3EEE6", borderRadius: 16, padding: 12, gap: 6 },
}));
