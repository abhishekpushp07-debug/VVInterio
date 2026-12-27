// PRE1 InDesign sub-tabs + PRE3/PRE4 Inspiration (Pattern · Specific · Inspirational · World of Aesthetics) on the phone.
// Mirrors present2/InDesignShell, cards/CardGrid, InspirationShell and InspoBrowse: same endpoints and params.
import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { Feather } from "@expo/vector-icons";
import { Pressable, ScrollView, Text, TextInput, View } from "react-native";

import { api, errMsg } from "@/src/api";
import { Crumbs, useBackLevel } from "@/src/backstack";
import { setRoomInView } from "./notes2";
import { filterCats } from "@/src/catsearch";
import { makeStyles } from "@/src/theme";
import { Btn, F, Loading, Seg, ToggleRow } from "@/src/ui";
import { useToast } from "@/src/toast";
import { CardList, Sheet, useCardHearts, type Card } from "./cards";
import { HomeBoards } from "./homeboards";
import { VibeBoard } from "./vibe";

export const SUBS = [["designs", "Designs"], ["inspiration", "Inspiration"], ["vibe", "Home Vibe"], ["rooms", "Room by Room"], ["colours", "Colours"]];
export const TABS = [["pattern", "Pattern"], ["specific", "Specific"], ["inspirational", "Inspirational"], ["woa", "World of Aesthetics"]];
const FIRST = 12;
const opts = (x: string[][]) => x.map(([value, label]) => ({ value, label }));

function Msg({ text, testID }: { text: string; testID: string }) {
  const s = useStyles();
  return <Text style={s.muted} testID={testID}>{text}</Text>;
}

// IND2 — one ♥ → this flat's rooms + Whole home, one tap saves; the last room is remembered for the meeting; Undo for 10 s
const WHOLE = "whole";
const lastRoom = new Map<string, string>();
const BATH = ["bath", "bathroom", "toilet", "washroom", "ensuite", "powder", "wc"];
const GROUPS = [["living", "lounge", "hall", "drawing"], ["dining"], ["kitchen"], ["master", "primary"], ["kids", "kid", "child", "children", "guest"], ["balcony", "balconies", "terrace", "deck"], ["study", "office"], ["puja", "pooja", "prayer", "mandir"], BATH];
const WEAK = new Set(["room", "rooms", "the", "bed", "bedroom", "and", "area", "s"]);
const toks = (n?: string) => new Set((n || "").toLowerCase().replace(/['’]s\b/g, " ").match(/[a-z0-9]+/g) || []);
export function matchSpace(spaces: any[], name?: string): string | null {  // same matcher as present2/RoomHeart.jsx
  if (!name) return null;
  const t = toks(name);
  const isBath = (x: string) => BATH.some((w) => toks(x).has(w));
  const list = isBath(name) ? spaces.filter((x) => isBath(x.name)) : spaces;
  const exact = list.find((x) => (x.name || "").toLowerCase() === name.toLowerCase());
  if (exact) return exact.id;
  const strong = [...t].filter((w) => !WEAK.has(w));
  const shared = list.find((x) => strong.some((w) => toks(x.name).has(w)));
  if (shared) return shared.id;
  const g = GROUPS.filter((ws) => ws.some((w) => t.has(w)));
  return list.find((x) => g.some((ws) => ws.some((w) => toks(x.name).has(w))))?.id || null;
}

function RoomPicker({ sid, c, spaces, saved, onDone, onClose }: { sid: string; c: Card; spaces: any[]; saved?: { rooms: (string | null)[]; chip: string }; onDone: (h: any) => void; onClose: () => void }) {
  const toast = useToast();
  const [busy, setBusy] = useState(false);
  const own = c.room_id && spaces.some((x) => x.id === c.room_id) ? c.room_id : matchSpace(spaces, c.details?.room);
  const pre = c.kind === "vibe" ? WHOLE : own || lastRoom.get(sid) || spaces[0]?.id || WHOLE;
  const on = (id: string) => !!saved && (saved.rooms.includes(null) ? id === WHOLE : saved.rooms.includes(id));
  const undo = (id: string) => api(`/card1/${sid}/undo`, { method: "POST", body: { undo_id: id } }).then((u) => onDone(u.hearts)).catch(() => toast("Couldn't undo — try again", "error"));
  const pick = async (room: string) => {
    setBusy(true);
    try {
      const r = await api(`/card1/${sid}/heart`, { method: "POST", body: { key: c.key, kind: c.kind, title: (c.title || "").slice(0, 120), asset_id: c.asset_id, img: c.img, source: c.source || "InDesign", ...(room === WHOLE ? { whole: true } : { rooms: [room] }) } });
      lastRoom.set(sid, room); onDone(r.hearts); onClose();
      toast(`♥ ${r.hearts[c.key]?.chip || "Saved"}`, "info", { label: "Undo", onPress: () => undo(r.undo_id) });
    } catch { toast("Couldn't save — try again", "error"); } finally { setBusy(false); }
  };
  const remove = async () => { setBusy(true); try { const r = await api(`/card1/${sid}/unheart`, { method: "POST", body: { key: c.key } }); onDone(r.hearts); onClose(); toast("♥ removed", "info", { label: "Undo", onPress: () => undo(r.undo_id) }); } catch { toast("Couldn't save — try again", "error"); } finally { setBusy(false); } };
  const tid = `heart-${c.key.replace(/[^a-z0-9]+/gi, "-")}`;
  const Opt = ({ id, name }: { id: string; name: string }) => <Btn kind={id === pre ? "primary" : "quiet"} icon={on(id) ? "heart" : undefined} label={name} disabled={busy} onPress={() => pick(id)} testID={`${tid}-room-${id}`} full />;
  return <Sheet title="♥ for which room?" onClose={onClose} testID={`${tid}-picker`}>
    <ScrollView style={{ maxHeight: 360 }} contentContainerStyle={{ gap: 8 }}>{spaces.map((x) => <Opt key={x.id} id={x.id} name={x.name} />)}</ScrollView>
    <Opt id={WHOLE} name="Whole home" />
    {saved && <Btn kind="plain" label="Remove ♥" disabled={busy} onPress={remove} testID={`${tid}-remove`} full />}
  </Sheet>;
}

// /card1/{sid}/cards/{tab}?room=
function CardTab({ sid, tab, classic, fid, unitId }: { sid: string; tab: string; classic?: boolean; fid?: string; unitId?: string }) {
  const [pick, setPick] = useState<Card | null>(null);
  const [legacy, setLegacy] = useState<Record<string, string>>({});  // IND2: an earlier Love shows ♥, Maybe as a tag (read only)
  useEffect(() => { if (classic && tab === "designs" && fid) api(`/families/${fid}/indesign`, { params: { unit_id: unitId } }).then((r) => setLegacy(Object.fromEntries((r.styles || []).filter((x: any) => x.reaction === "love" || x.reaction === "maybe").map((x: any) => [`design:${x.style_id}`, x.reaction])))).catch(() => {}); }, [classic, tab, fid, unitId]);
  const [room, setRoom] = useState<string | null>(null);
  const [d, setD] = useState<any>(null);
  const h = useCardHearts(sid);
  useEffect(() => {
    setD(null);
    api(`/card1/${sid}/cards/${tab}`, { params: { room: room || undefined } }).then((r) => { setD(r); h.setHearts(r.hearts); }).catch((e) => setD({ cards: [], spaces: [], message: errMsg(e) }));
  }, [sid, tab, room]); // eslint-disable-line react-hooks/exhaustive-deps
  if (!d) return <Loading testID={`cards-loading-${tab}`} />;
  return (
    <View style={{ gap: 12 }} testID={`cards-${tab}`}>
      {tab === "rooms" && d.spaces.length > 0 && <Seg value={room || d.room} onChange={setRoom} testID="cards-room" options={d.spaces.map((x: any) => ({ value: x.id, label: x.name }))} />}
      {d.message ? <Msg text={d.message} testID={`cards-message-${tab}`} /> : !d.cards.length ? <Msg text="Nothing here yet." testID={`cards-empty-${tab}`} /> : null}
      <CardList cards={d.cards} hearts={h.hearts} spaces={d.spaces} current={tab === "rooms" ? room || d.room : undefined} onSave={h.save} onRemove={h.remove} testID={`cards-grid-${tab}`}
        onHeartDirect={classic ? (c) => setPick(tab === "rooms" ? { ...c, room_id: c.room_id || room || d.room } : c) : undefined} legacy={legacy} />
      {pick && <RoomPicker sid={sid} c={pick} spaces={d.spaces} saved={h.hearts[pick.key]} onDone={h.setHearts} onClose={() => setPick(null)} />}
    </View>
  );
}

const VB = ["vibeboard", "World of Vibes"];  // IND4 label
const HOME = ["home", "Home ♥"];  // IND4: the flat's own boards — only when it has some, opened first  // VB1: the only InDesign sub-tab unless the Owner brings the old ones back (/vb1/settings legacy_tabs)
export function InDesign({ sid, sub, onSub, fid, unitId, patch }: { sid: string; sub?: string; onSub: (k: string) => void; fid?: string; unitId?: string; patch?: (b: Record<string, unknown>) => void }) {
  const [legacy, setLegacy] = useState<boolean | null>(null);
  const [home, setHome] = useState<any[] | null>(null);
  useEffect(() => { api("/vb1/settings").then((r) => setLegacy(!!r.legacy_tabs)).catch(() => setLegacy(false)); }, []);
  useEffect(() => { if (fid && unitId) api(`/vv/families/${fid}/home-boards`, { params: { unit_id: unitId } }).then((r) => setHome((r.spaces || []).filter((x: any) => x.boards?.length))).catch(() => setHome([])); else setHome([]); }, [fid, unitId]);
  const subs = [...(home?.length ? [HOME] : []), VB, ...(legacy ? SUBS : [])];
  const [want, setTab] = useState<string | null>(sub && sub !== "vibeboard" ? sub : null);
  const first = home?.length ? "home" : "vibeboard";
  const tab = want && subs.some(([k]) => k === want) ? want : first;
  useEffect(() => { if (legacy !== null && home !== null && sub !== tab) onSub(tab); }, [legacy, home]); // eslint-disable-line react-hooks/exhaustive-deps -- a stale sub-tab → the meeting / TV move with it
  const [view, setView] = useState<string | null>(null);  // IND2: classic (one ♥ → room) by default, or the card grid (Studio setting)
  useEffect(() => { api("/studio/settings/indesign-view").then((r) => setView(r.view)).catch(() => setView("classic")); }, []);
  if (legacy === null || home === null) return <Loading testID="p2-indesign-loading" />;
  return (
    <View style={{ gap: 14 }} testID="p2-indesign">
      {subs.length > 1 && <Seg value={tab} onChange={(k) => { setTab(k); onSub(k); }} testID="p2-sub" options={opts(subs)} />}
      {tab === "home" && home?.length ? <HomeBoards sid={sid} spaces={home} patch={patch} />
        : tab === "vibeboard" ? <View testID="p2-vibeboard"><VibeBoard sid={sid} patch={patch} /></View>
        : view ? <CardTab key={tab} sid={sid} tab={tab} classic={view === "classic"} fid={fid} unitId={unitId} /> : <Loading />}
    </View>
  );
}

// /card1/{sid}/inspo?space= — Pattern and Specific
function useInspo(sid: string, init?: string | null) {
  const [space, setSpace] = useState<string | null>(init || null);
  const [d, setD] = useState<any>(null);
  const load = useCallback((sp?: string | null) => api(`/card1/${sid}/inspo`, { params: { space: sp || undefined } }).then(setD).catch((e) => setD({ vv: false, error: errMsg(e) })), [sid]);
  useEffect(() => { load(space); }, [load, space]);
  return { d, setD, space: space || d?.space?.id, setSpace, load };
}

function Chips({ d, cur, onPick, mode }: { d: any; cur: string; onPick: (id: string) => void; mode: string }) {
  return <Seg value={cur} onChange={onPick} testID={`p3-chips-${mode}`} options={d.spaces.map((c: any) => ({ value: c.id,
    label: `${c.name}${mode === "pattern" ? (c.pattern ? "  ✓" : c.default_pattern ? "  Default" : "") : `  ${c.chosen}/${c.categories}`}` }))} />;
}

function PatternView({ sid, init }: { sid: string; init?: string | null }) {
  const { d, setD, space, setSpace, load } = useInspo(sid, init);
  const [auto, setAuto] = useState(true);
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const h = useCardHearts(sid, {}, () => load(space));
  useEffect(() => { if (d?.hearts) h.setHearts(d.hearts); }, [d]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => () => { if (timer.current) clearTimeout(timer.current); }, []);
  if (!d) return <Loading testID="p3-loading" />;
  if (!d.vv) return <Msg text={d.error || "Patterns appear when the flat has a VV model."} testID="p3-no-vv" />;
  const love = async (c: Card) => {
    if (h.hearts[c.key]) return h.remove(c);
    await h.save(c, { rooms: [space], whole: false });
    const i = d.spaces.findIndex((x: any) => x.id === space);
    if (auto && i < d.spaces.length - 1) timer.current = setTimeout(() => setSpace(d.spaces[i + 1].id), 600);  // Auto-advance
  };
  return (
    <View style={{ gap: 12 }} testID="p3-pattern">
      <Chips d={d} cur={space} onPick={setSpace} mode="pattern" />
      <ToggleRow label="Auto-advance" value={auto} onChange={setAuto} testID="p3-auto-toggle" />
      {!d.space.patterns.length ? <Msg text="Nothing here yet" testID="p3-empty" />
        : <CardList cards={d.space.patterns} hearts={h.hearts} spaces={d.all_spaces || d.spaces} current={space} onSave={h.save} onRemove={h.remove}
          onHeartDirect={(c) => { love(c).catch((e) => setD((x: any) => ({ ...x, err: errMsg(e) }))); }} testID="p3-pattern-grid" kind="pattern" />}
    </View>
  );
}

function CatRow({ r, h, only, spaces, space }: { r: any; h: ReturnType<typeof useCardHearts>; only: boolean; spaces: any[]; space: string }) {
  const s = useStyles();
  const [open, setOpen] = useState(true);
  const [all, setAll] = useState(false);
  const list = r.cards.filter((c: Card) => !only || h.hearts[c.key]);
  const n = list.filter((c: Card) => h.hearts[c.key]).length;
  return (
    <View style={{ gap: 8 }} testID={`p3-row-${r.id}`}>
      <Btn kind="plain" icon={open ? "chevron-down" : "chevron-right"} label={`${r.name} · ${n ? `${n} chosen` : "Default"}${r.allow_several ? " · several" : ""}`} onPress={() => setOpen(!open)} testID={`p3-row-toggle-${r.id}`} style={s.rowHead} />
      {open && <CardList cards={all ? list : list.slice(0, FIRST)} hearts={h.hearts} spaces={spaces} current={space} onSave={h.save} onRemove={h.remove} testID={`p3-row-grid-${r.id}`} />}
      {open && !all && list.length > FIRST && <Btn kind="quiet" label={`Show all (${list.length})`} onPress={() => setAll(true)} testID={`p3-row-all-${r.id}`} />}
    </View>
  );
}

// INSP6 REQ-2542: Specific uses the WoA category bar (sticky under the chapter bar); rows and their order unchanged
function SpecBar({ rows, only, hearts, refs }: { rows: any[]; only: boolean; hearts: Record<string, unknown>; refs: React.MutableRefObject<Record<string, any>> }) {
  const sc = useContext(ScrollCtx);
  const items = rows.map((r: any) => ({ id: r.id, name: r.name, count: r.cards.filter((c: Card) => !only || hearts[c.key]).length }));
  const sig = items.map((x) => `${x.id}:${x.count}`).join("|");
  useEffect(() => {
    if (!sc || !items.length) return undefined;
    sc.setSticky(<CatBar prefix="p3" items={items} onPick={(id) => sc.scrollToView(refs.current[id])} />);
    return () => sc.setSticky(null);
  }, [sc, sig]); // eslint-disable-line react-hooks/exhaustive-deps
  return null;
}

function SpecificView({ sid, init, cat }: { sid: string; init?: string | null; cat?: string | null }) {
  const s = useStyles();
  const { d, space, setSpace, load } = useInspo(sid, init);
  const [only, setOnly] = useState(false);
  const refs = useRef<Record<string, any>>({});
  const h = useCardHearts(sid, {}, () => load(space));
  useEffect(() => { if (d?.hearts) h.setHearts(d.hearts); }, [d]); // eslint-disable-line react-hooks/exhaustive-deps
  if (!d) return <Loading testID="p3-loading" />;
  if (!d.vv) return <Msg text={d.error || "Specific pictures appear when the flat has a VV model."} testID="p3-no-vv" />;
  const sp = d.spaces.find((x: any) => x.id === space);
  const rows = cat ? [...d.space.categories].sort((a: any, b: any) => (a.id === cat ? -1 : b.id === cat ? 1 : 0)) : d.space.categories;
  return (
    <View style={{ gap: 12 }} testID="p3-specific">
      <Chips d={d} cur={space} onPick={setSpace} mode="specific" />
      <SpecBar rows={d.space.categories} only={only} hearts={h.hearts} refs={refs} />
      {sp && <Text style={s.progress} testID="p3-progress">{sp.chosen}/{sp.categories} chosen in {sp.name}</Text>}
      <ToggleRow label="Hearted only" value={only} onChange={setOnly} testID="p3-hearted-only-toggle" />
      {!rows.length ? <Msg text="Nothing here yet" testID="p3-empty" /> : rows.map((r: any) => <View key={`${space}-${r.id}`} ref={(v) => { refs.current[r.id] = v; }}><CatRow r={r} h={h} only={only} spaces={d.all_spaces || d.spaces} space={space} /></View>)}
    </View>
  );
}

// INSP6: the WoA horizontal category bar (shared with Specific), the category search (names + synonyms) and "No category matches"
export function CatBar({ items, active, onPick, prefix }: { items: { id: string; name: string; count?: number }[]; active?: string | null; onPick: (id: string) => void; prefix: string }) {
  const s = useStyles();
  return <ScrollView horizontal showsHorizontalScrollIndicator={false} keyboardShouldPersistTaps="handled" contentContainerStyle={{ gap: 8, paddingRight: 12 }} testID={`${prefix}-cats`}>
    {items.map((x) => { const on = active === x.id; return <Pressable key={x.id} onPress={() => onPick(x.id)} accessibilityRole="button" accessibilityState={{ selected: on }} style={[s.cat, on && s.catOn]} testID={`${prefix}-cat-${x.id}`}>
      <Text style={[s.catText, on && { color: "#FFFFFF" }]} numberOfLines={1}>{x.name}</Text>{x.count != null && <Text style={[s.catN, on && { color: "rgba(255,255,255,0.7)" }]}>{x.count}</Text>}</Pressable>; })}
  </ScrollView>;
}

function CatSearch({ q, setQ }: { q: string; setQ: (q: string) => void }) {
  const s = useStyles();
  return <View style={s.search}>
    <Feather name="search" size={16} color="#8A93A0" />
    <TextInput value={q} onChangeText={setQ} placeholder="Find a category — sofa, TV unit, almirah…" placeholderTextColor="#8A93A0" accessibilityLabel="Find a category" style={s.input} autoCorrect={false} autoCapitalize="none" testID="p4-cat-search" />
    {q ? <Pressable onPress={() => setQ("")} accessibilityRole="button" accessibilityLabel="Clear" style={{ width: 44, height: 44, alignItems: "center", justifyContent: "center" }} testID="p4-cat-search-clear"><Feather name="x" size={18} color="#5B6676" /></Pressable> : null}
  </View>;
}

// INSP5: the meeting screen gives a sticky slot under the chapter bar and scrolls a view to the top
export const ScrollCtx = createContext<{ setSticky: (n: ReactNode | null) => void; scrollToView: (v: any) => void } | null>(null);

// PRE4 /card1/{sid}/{inspirational|woa}?room&category(&group for Show all) — rooms, the INSP6 sticky category bar (a chip jumps to its row;
// with a category filter on it stays a filter), WoA category search with synonyms, main items first (server order; search re-orders)
function Browse({ sid, tab }: { sid: string; tab: string }) {
  const s = useStyles();
  const [room, setRoom] = useState("");
  const [cat, setCat] = useState("");
  const [q, setQ] = useState("");
  const [d, setD] = useState<any>(null);
  const [full, setFull] = useState<Record<string, Card[]>>({});
  const h = useCardHearts(sid);
  const sc = useContext(ScrollCtx);
  const refs = useRef<Record<string, any>>({});
  const seq = useRef(0);
  useEffect(() => {
    const n = ++seq.current;  // REQ-1947: only the newest room / category answer is shown
    setD(null); setFull({});
    api(`/card1/${sid}/${tab}`, { params: { room: room || undefined, category: cat || undefined } }).then((r) => { if (n === seq.current) { setD(r); h.setHearts(r.hearts || {}); } })
      .catch((e) => { if (n === seq.current) setD({ groups: [], rooms: [], categories: [], message: errMsg(e) }); });
  }, [sid, tab, room, cat]); // eslint-disable-line react-hooks/exhaustive-deps
  const groups = useMemo<any[]>(() => (tab === "woa" && q ? filterCats(d?.groups || [], q) : d?.groups || []), [d, q, tab]);
  const catList = useMemo<any[]>(() => (tab === "woa" && q ? filterCats(d?.categories || [], q) : d?.categories || []), [d, q, tab]);
  const jump = (id: string) => { if (cat || !groups.some((g) => g.id === id)) { setCat(cat === id ? "" : id); return; } sc?.scrollToView(refs.current[id]); };
  const sig = `${catList.map((x) => x.id).join("|")}#${cat}`;
  useBackLevel(!!room, () => setRoom(""));  // LIVE2: back steps out of a room, then a category
  useBackLevel(!!cat, () => setCat(""));
  useEffect(() => {
    if (!sc || !catList.length) return undefined;
    sc.setSticky(<CatBar prefix="p4" items={catList} active={cat || null} onPick={jump} />);
    return () => sc.setSticky(null);
  }, [sc, sig, groups]); // eslint-disable-line react-hooks/exhaustive-deps
  const all = (g: any) => api(`/card1/${sid}/${tab}`, { params: { room: room || undefined, category: cat || undefined, group: g.id } })
    .then((r) => setFull((x) => ({ ...x, [g.id]: r.groups?.find((y: any) => y.id === g.id)?.cards || r.groups?.[0]?.cards || [] }))).catch(() => {});
  if (!d) return <Loading testID={`p4-loading-${tab}`} />;
  const cats = (d.flat_categories || []).map((x: any) => x.name || x);
  const ideas = q ? `${groups.reduce((n: number, g: any) => n + g.count, 0)} ideas in ${groups.length} ${groups.length === 1 ? "category" : "categories"}` : `${d.total ?? 0} ${d.total === 1 ? "idea" : "ideas"}`;
  return (
    <View style={{ gap: 12 }} testID={`p4-${tab}`}>
      {!!(room || cat) && !!d && <Crumbs testID="p4-crumbs" onBack={() => (cat ? setCat("") : setRoom(""))} items={[
        { label: "Inspiration", onPress: () => { setCat(""); setRoom(""); } },
        { label: tab === "woa" ? "World of Aesthetics" : "Inspirational", onPress: () => { setCat(""); setRoom(""); } },
        ...(room ? [{ label: d.rooms?.find((x: any) => x.id === room)?.name || "Room", onPress: () => setCat("") }] : []),
        ...(cat ? [{ label: d.categories?.find((x: any) => x.id === cat)?.name || "Category" }] : [])]} />}
      {tab === "woa" && <CatSearch q={q} setQ={setQ} />}
      <Seg value={room} onChange={(r) => { setRoomInView(r); setRoom(r); }} testID={`p4-room-${tab}`} options={[{ value: "", label: "All rooms" }, ...(d.rooms || []).map((r: any) => ({ value: r.id, label: `${r.name} ${r.count ?? ""}`.trim() }))]} />
      {!sc && catList.length > 0 && <CatBar prefix="p4" items={catList} active={cat || null} onPick={jump} />}
      {cat ? <Btn kind="plain" icon="x" label="All categories" onPress={() => setCat("")} testID="p4-cat-all" /> : null}
      <Text style={s.count} testID="p4-count">{ideas}</Text>
      {d.message ? <Msg text={d.message} testID={`p4-message-${tab}`} /> : null}
      {q && !groups.length ? <View style={s.noCat} testID="p4-cat-nomatch"><Text style={s.progress}>No category matches &apos;{q}&apos;</Text><Btn label="Clear" onPress={() => setQ("")} testID="p4-cat-nomatch-clear" /></View>
        : !groups.length && !d.message ? <Msg text="No items in this category yet" testID="p4-empty" /> : null}
      {groups.map((g: any) => {
        const cards = full[g.id] || g.cards;
        return (
          <View key={g.id} ref={(v) => { refs.current[g.id] = v; }} style={{ gap: 8 }} testID={`p4-row-${g.id}`}>
            <Pressable onPress={() => !cat && setCat(g.id)} disabled={!!cat} accessibilityRole="button" accessibilityLabel={`Open ${g.name}`} style={{ minHeight: 44, justifyContent: "center", alignSelf: "flex-start" }} testID={`p4-open-${g.id}`}>
              <Text style={s.groupTitle}>{g.name} <Text style={s.groupN}>{g.count}</Text>{!cat ? <Text style={s.groupN}>  ›</Text> : null}</Text></Pressable>
            <CardList cards={cards} hearts={h.hearts} spaces={d.all_spaces || []} current={room || null} cats={cats} onSave={h.save} onRemove={h.remove} testID={`p4-grid-${g.id}`} />
            {!full[g.id] && g.count > g.cards.length && <Btn kind="quiet" label={`Show all (${g.count})`} onPress={() => all(g)} testID={`p4-all-${g.id}`} />}
          </View>
        );
      })}
    </View>
  );
}

export function Inspiration({ sid, init, onSub }: { sid: string; init?: { sub?: string; space?: string | null; cat?: string | null }; onSub: (k: string, space?: string | null) => void }) {
  const [tab, setTab] = useState(TABS.some(([k]) => k === init?.sub) ? init!.sub! : "pattern");
  useEffect(() => { api(`/card1/${sid}/inspirational`, { params: { warm: true } }).catch(() => {}); }, [sid]);  // PRE4: Inspirational opens fast
  // LIVE2: the section tabs stay sticky under the chapter bar; a section's category bar stacks under them
  const outer = useContext(ScrollCtx);
  const [bar, setBar] = useState<ReactNode | null>(null);
  const inner = useMemo(() => (outer ? { setSticky: setBar, scrollToView: outer.scrollToView } : null), [outer]);
  const tabs = <Seg value={tab} onChange={(k) => { setTab(k); setBar(null); onSub(k); }} testID="p3-tabs" options={opts(TABS)} />;
  useEffect(() => {
    if (!outer) return undefined;
    outer.setSticky(<View style={{ gap: 6 }}>{tabs}{bar}</View>);
    return () => outer.setSticky(null);
  }, [outer, tab, bar]); // eslint-disable-line react-hooks/exhaustive-deps
  return (
    <ScrollCtx.Provider value={inner}>
    <View style={{ gap: 14 }} testID="p3-inspiration">
      {!outer && tabs}
      {tab === "pattern" && <PatternView sid={sid} init={init?.space} />}
      {tab === "specific" && <SpecificView sid={sid} init={init?.space} cat={init?.cat} />}
      {(tab === "inspirational" || tab === "woa") && <Browse key={tab} sid={sid} tab={tab} />}
    </View>
    </ScrollCtx.Provider>
  );
}

const useStyles = makeStyles((c) => ({
  muted: { fontFamily: F.sans, fontSize: 14, color: c.muted, paddingVertical: 12 },
  progress: { fontFamily: F.semi, fontSize: 14, color: c.onSurfaceSecondary },
  rowHead: { alignSelf: "flex-start", paddingHorizontal: 4 },
  cat: { flexDirection: "row", alignItems: "center", gap: 6, minHeight: 44, borderRadius: 999, borderWidth: 1, borderColor: c.border, backgroundColor: c.surfaceSecondary, paddingHorizontal: 14 },
  catOn: { backgroundColor: c.onSurface, borderColor: c.onSurface },
  catText: { fontFamily: F.semi, fontSize: 13, color: c.onSurface },
  catN: { fontFamily: F.sans, fontSize: 12, color: c.muted },
  search: { flexDirection: "row", alignItems: "center", gap: 8, minHeight: 48, borderRadius: 999, borderWidth: 1, borderColor: c.border, backgroundColor: c.surfaceSecondary, paddingLeft: 16, paddingRight: 4 },
  input: { flex: 1, minHeight: 44, fontFamily: F.sans, fontSize: 15, color: c.onSurface },
  noCat: { flexDirection: "row", flexWrap: "wrap", alignItems: "center", gap: 12, borderWidth: 1, borderStyle: "dashed", borderColor: c.border, borderRadius: 18, padding: 18 },
  count: { fontFamily: F.sans, fontSize: 12, color: c.muted },
  groupTitle: { fontFamily: F.serif, fontSize: 24, color: c.onSurface },
  groupN: { fontFamily: F.sans, fontSize: 13, color: c.muted },
}));
