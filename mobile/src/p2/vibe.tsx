// VB1/VB2/VBL1 Vibe Board on the phone (present2/vibe/*): hero "N vibes", search + colour/room/style chips, grouped rows
// ("N looks" on a grouped card, Show All per row), Show All of every look (paged, the next page warmed), board detail with the
// look switcher, rooms in this vibe and room products, "Use this vibe" → For which room? (CARD1 board heart, 10 s Undo). No prices.
// Phone: after a save the full-screen overlays close so the Undo toast (which sits under a Modal) is reachable.
import { Feather } from "@expo/vector-icons";
import { LinearGradient } from "expo-linear-gradient";
import { memo, useCallback, useEffect, useMemo, useState } from "react";
import { FlatList, Modal, Pressable, ScrollView, Text, TextInput, View, useWindowDimensions } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { abs, api, errMsg } from "@/src/api";
import { AuthImage, prefetch } from "@/src/AuthImage";
import { makeStyles } from "@/src/theme";
import { useToast } from "@/src/toast";
import { Btn, F, IconBtn, Loading } from "@/src/ui";
import { Crumbs, useBackLevel } from "@/src/backstack";
import { Sheet } from "@/src/vv/parts";
import { sized } from "./cards";

type V = any;
type Filt = { q: string; colour: string | null; room: string | null; style: string | null };
const NONE: Filt = { q: "", colour: null, room: null, style: null };
const thumb = (u?: string | null, w = 480) => sized(abs(u || null), w);
export const FAM_HEX: Record<string, string> = { burgundy: "#6B1F2E", red: "#B3261E", terracotta: "#C0643F", rust: "#C8642A", mustard: "#D4A537", beige: "#D8C3A0", cream: "#F1E8D4", white: "#FAFAF7",
  grey: "#9B9B95", charcoal: "#2B2B2B", sage: "#9AA483", green: "#3E7B4F", teal: "#2D7D7A", blue: "#3F6FB5", navy: "#1F2E4D", pink: "#E7B7B5", purple: "#6E4B8C", brown: "#7A5232" };

// ---- VibeFilters.matches (same words, same rules) ----
const cache = new WeakMap<object, string>();
const words = (v: V) => { if (!cache.has(v)) cache.set(v, [v.title, v.style, v.code, v.story, ...(v.mood_words || []), ...(v.room_kinds || []), ...(v.colour_families || []), ...(v.palette || []).map((p: any) => p.name)].filter(Boolean).join(" ").toLowerCase()); return cache.get(v)!; };
export function matches(v: V, f: Filt, skip?: string) {
  if (f.q && !f.q.toLowerCase().split(/\s+/).filter(Boolean).every((t) => words(v).includes(t))) return false;
  if (skip !== "colour" && f.colour && !(v.colour_families || []).includes(f.colour)) return false;
  if (skip !== "room" && f.room && !(v.room_kinds || []).includes(f.room)) return false;
  if (skip !== "style" && f.style && !(f.style === "whole" ? v.whole_home : v.family === f.style)) return false;
  return true;
}
const colourOfQuery = (q: string, chips: any[]) => { const t = (q || "").toLowerCase().split(/\s+/).filter((x) => x.length > 2); return (chips || []).find((c) => t.some((w) => c.key === w || c.label.toLowerCase().split(/[\s/]+/).includes(w)))?.key || null; };
const slug = (k: string) => k.replace(/\s+/g, "-").toLowerCase();

// ---- useVibeState (which room uses which board) ----
function useVibeState(sid: string) {
  const [st, setSt] = useState<any>({ spaces: [], use: {}, colours: {} });
  const load = useCallback(() => api(`/vb1/${sid}/state`).then(setSt).catch(() => {}), [sid]);
  useEffect(() => { load(); }, [load]);
  const inUse = useCallback((v: V) => {
    const codes = new Set([v.code, ...(v.boards || []).map((b: any) => b.code)]);
    const names = Object.entries<any>(v.colours_only ? st.colours || {} : st.use || {}).filter(([, u]) => codes.has(u.code) || (v.board_codes || []).includes(u.code) || (v.look_codes || []).some((c: string) => u.code === c || u.code.startsWith(`${c}@`)))
      .map(([k]) => (k === "whole" ? "Whole home" : st.spaces.find((x: any) => x.id === k)?.name)).filter(Boolean);
    return names.length ? (names.length > 2 ? `${names[0]} +${names.length - 1}` : names.join(" · ")) : null;
  }, [st]);
  return { st, load, inUse };
}

function Swatch({ palette, h = 6 }: { palette?: any[]; h?: number }) {
  return <View style={{ flexDirection: "row", height: h, borderRadius: h, overflow: "hidden" }}>{(palette || []).map((p, i) => <View key={i} style={{ flex: 1, backgroundColor: p.hex }} />)}</View>;
}

const VibeCard = memo(function VibeCard({ v, use, onOpen, width, testID, eager }: { v: V; use: string | null; onOpen: () => void; width: number | `${number}%`; testID: string; eager?: boolean }) {
  const s = useStyles();
  return <View style={{ width }} testID={testID}>
    <Pressable onPress={onOpen} style={s.card} accessibilityRole="button" accessibilityLabel={`Open ${v.title}`} testID={`${testID}-open`}>
      {v.colours_only ? <View style={{ flex: 1 }}>{(v.palette || []).map((p: any, i: number) => <View key={i} style={{ flex: 1, backgroundColor: p.hex }} />)}</View>
        : <AuthImage uri={thumb(v.thumb_url)} style={s.fill} alt={v.title} lazy={!eager} testID={`${testID}-img`} />}
      <LinearGradient colors={["transparent", "rgba(0,0,0,0.58)"]} style={s.shade} pointerEvents="none" />
      {use ? <View style={s.useTag} pointerEvents="none"><Feather name="check" size={12} color="#1F2A37" /><Text style={s.tagText} numberOfLines={1} testID={`${testID}-in-use`}>{use}</Text></View>
        : v.whole_home ? <View style={[s.useTag, s.darkTag]} pointerEvents="none"><Feather name="home" size={12} color="#FFFFFF" /><Text style={[s.tagText, { color: "#FFFFFF" }]}>{v.rooms?.length} rooms</Text></View> : null}
      {v.looks > 1 && <View style={s.looks} pointerEvents="none"><Text style={s.tagText} testID={`${testID}-looks`}>{v.looks} looks</Text></View>}
      <View style={s.cardText} pointerEvents="none">
        <Text style={s.cardTitle} numberOfLines={2}>{v.title}</Text>
        {!v.colours_only && v.style && v.style !== v.title ? <Text style={s.cardStyle} numberOfLines={1}>{v.style}</Text> : null}
      </View>
    </Pressable>
    {!v.colours_only && <View style={{ marginTop: 10 }}><Swatch palette={v.palette} /></View>}
  </View>;
});

function Row({ r, inUse, onOpen, onAll, cardW }: { r: any; inUse: (v: V) => string | null; onOpen: (v: V) => void; onAll: () => void; cardW: number }) {
  const s = useStyles();
  return <View style={{ gap: 12 }} testID={`vb-row-${r.key}`}>
    <View style={s.rowHead}>
      <Text style={s.rowTitle} numberOfLines={1}>{r.name} <Text style={s.small}>{r.count}</Text></Text>
      <Btn kind="plain" label="Show All" onPress={onAll} testID={`vb-row-all-${r.key}`} />
    </View>
    <FlatList horizontal data={r.boards} keyExtractor={(v: V) => v.code} showsHorizontalScrollIndicator={false} contentContainerStyle={{ gap: 16, paddingRight: 16 }}
      initialNumToRender={3} maxToRenderPerBatch={3} windowSize={3} removeClippedSubviews testID={`vb-row-scroller-${r.key}`}
      renderItem={({ item }) => <VibeCard v={item} use={inUse(item)} onOpen={() => onOpen(item)} width={cardW} testID={`vb-card-${r.key}-${item.code}`} />} />
  </View>;
}

function ChipRow({ name, k, chips, f, set, all }: { name: string; k: "colour" | "room" | "style"; chips: any[]; f: Filt; set: (f: Filt) => void; all: V[] }) {
  const s = useStyles();
  const lit = k === "colour" ? colourOfQuery(f.q, chips) : null;
  const list = useMemo(() => chips.map((c) => ({ ...c, n: all.filter((v) => matches(v, f, k) && (k === "colour" ? (v.colour_families || []).includes(c.key) : k === "room" ? (v.room_kinds || []).includes(c.key) : c.key === "whole" ? v.whole_home : v.family === c.key)).length }))
    .filter((c) => c.n || f[k] === c.key), [chips, f, all, k]);
  if (!list.length) return null;
  return <View style={s.chipRow} testID={`vb-chips-${k}`}>
    <Text style={s.chipName}>{name}</Text>
    <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ gap: 8, paddingRight: 16 }}>
      {list.map((c) => { const on = f[k] === c.key || lit === c.key; return <Pressable key={c.key} onPress={() => set({ ...f, [k]: f[k] === c.key ? null : c.key })} accessibilityRole="button" accessibilityState={{ selected: on }}
        style={[s.chip, on && s.chipOn]} testID={`vb-chip-${k}-${slug(c.key)}`}>
        {k === "colour" && <View style={[s.dot, { backgroundColor: FAM_HEX[c.key] || "#999" }]} />}
        <Text style={[s.chipText, on && { color: "#FFFFFF" }]}>{c.label}</Text><Text style={[s.chipN, on && { color: "rgba(255,255,255,0.7)" }]}>{c.n}</Text></Pressable>; })}
    </ScrollView>
  </View>;
}

function Filters({ chips, f, set, all, shown }: { chips: any; f: Filt; set: (f: Filt) => void; all: V[]; shown: number }) {
  const s = useStyles();
  const active = f.q || f.colour || f.room || f.style;
  return <View style={{ gap: 10 }} testID="vb-filters">
    <View style={s.search}>
      <Feather name="search" size={16} color="#8A93A0" />
      <TextInput value={f.q} onChangeText={(q) => set({ ...f, q })} placeholder="Search by name, style, colour or code" placeholderTextColor="#8A93A0" accessibilityLabel="Search vibes" style={s.input} autoCorrect={false} autoCapitalize="none" testID="vb-search" />
      {f.q ? <IconBtn name="x" label="Clear search" onPress={() => set({ ...f, q: "" })} testID="vb-search-clear" /> : null}
    </View>
    {active ? <View style={s.rowHead}><Text style={s.body} testID="vb-filter-count">{shown} {shown === 1 ? "vibe" : "vibes"}</Text><Btn kind="plain" label="Clear all" onPress={() => set(NONE)} testID="vb-clear-all" /></View> : null}
    <ChipRow name="Colour" k="colour" chips={chips.colour || []} f={f} set={set} all={all} />
    <ChipRow name="Room" k="room" chips={chips.room || []} f={f} set={set} all={all} />
    <ChipRow name="Style" k="style" chips={chips.style || []} f={f} set={set} all={all} />
  </View>;
}

function Overlay({ children, testID, onClose }: { children: React.ReactNode; testID: string; onClose: () => void }) {
  const s = useStyles();
  const insets = useSafeAreaInsets();
  return <Modal visible animationType="slide" onRequestClose={onClose} supportedOrientations={["portrait", "landscape"]}>
    <View style={[s.overlay, { paddingTop: insets.top, paddingBottom: insets.bottom }]} testID={testID}>{children}</View>
  </Modal>;
}

// ---- ShowAll: 10 a page on a phone (2 columns), 12 on a tablet (3); the next page's pictures are warmed ----
function ShowAll({ row, inUse, onOpen, onUse, onClose, onPage }: { row: any; inUse: (v: V) => string | null; onOpen: (v: V) => void; onUse: (v: V) => void; onClose: () => void; onPage: (p: number) => void }) {
  const s = useStyles();
  const { width } = useWindowDimensions();
  const cols = width >= 768 ? 3 : 2;
  const per = cols === 3 ? 12 : 10;
  const [page, setPage] = useState(0);
  const pages = Math.max(1, Math.ceil(row.boards.length / per));
  const list = row.boards.slice(page * per, page * per + per);
  const go = (d: number) => setPage((p) => Math.min(pages - 1, Math.max(0, p + d)));
  useEffect(() => { setPage(0); }, [row.key, row.boards.length]);
  useEffect(() => { const t = setTimeout(() => { onPage(page); for (const n of [page + 1, page - 1]) row.boards.slice(n * per, n * per + per).forEach((v: V) => v.thumb_url && prefetch(thumb(v.thumb_url))); }, 120); return () => clearTimeout(t); }, [page, per]); // eslint-disable-line react-hooks/exhaustive-deps
  const cw = (width - 32 - (cols - 1) * 12) / cols;
  useBackLevel(true, onClose);  // LIVE2: back closes Show All
  return <Overlay testID="vb-showall" onClose={onClose}>
    <View style={s.bar}>
      <View style={{ flex: 1, minWidth: 0, paddingLeft: 4 }}><Crumbs testID="vb-showall-crumbs" onBack={onClose} items={[{ label: "Vibe Board", onPress: onClose }, { label: row.name }]} /></View>
      <View style={s.pager}>
        <Text style={s.small} testID="vb-showall-page">{page + 1} / {pages}</Text>
        <IconBtn name="chevron-left" label="Previous page" onPress={() => go(-1)} testID="vb-showall-prev" />
        <IconBtn name="chevron-right" label="Next page" onPress={() => go(1)} testID="vb-showall-next" />
      </View>
    </View>
    <ScrollView key={page} contentContainerStyle={{ padding: 16, gap: 12 }}>
      <Text style={s.rowTitle} numberOfLines={1} testID="vb-showall-title">{row.name}</Text>
      <View style={s.grid} testID="vb-showall-grid">{list.map((v: V) => <View key={v.code} style={{ width: cw, gap: 8 }}>
        <VibeCard v={v} use={inUse(v)} onOpen={() => onOpen(v)} width="100%" testID={`vb-showall-card-${v.code}`} eager />
        <View style={{ flexDirection: "row", gap: 8 }}>
          <Pressable onPress={() => onUse(v)} style={s.useBtn} accessibilityRole="button" testID={`vb-showall-use-${v.code}`}><Text style={s.useText} numberOfLines={1}>{v.colours_only ? "Use these colours" : "Use this vibe"}</Text></Pressable>
          <Pressable onPress={() => onUse(v)} style={s.heart} accessibilityRole="button" accessibilityLabel="Heart this vibe" testID={`vb-showall-heart-${v.code}`}><Feather name="heart" size={18} color={inUse(v) ? "#A2384B" : "#1F2A37"} /></Pressable>
        </View>
      </View>)}</View>
    </ScrollView>
  </Overlay>;
}

// ---- BoardDetail: the board as stored, swatches, looks of this vibe, rooms in this vibe, In this board / Also in this vibe ----
const byCat = (list: any[]) => list.reduce((a: Record<string, number>, p) => { const k = p.category_label || "More pieces"; a[k] = (a[k] || 0) + 1; return a; }, {});
const tint = (palette: any[], i = 0) => { const l = (palette || []).map((p) => p.hex).filter(Boolean); return l.length ? l[(i + 1) % l.length] : "#C9BFAE"; };

function ProductTile({ p, palette, i, w, testID }: { p: any; palette: any[]; i: number; w: number; testID: string }) {
  const s = useStyles();
  const url = p.asset_id ? abs(`/api/media/${p.asset_id}/card`) : null;
  const colour = tint(palette, i);
  const caption = p.kind === "seen" ? "Seen in this board" : p.lookalike || !url ? "From the vibe" : "In this board";
  return <View style={{ width: w }} testID={testID}>
    <Text style={s.eyebrow} numberOfLines={1}>{p.category_label || "More pieces"}</Text>
    <View style={[s.tile, { width: w, height: w }]}>
      {!url ? <View style={[s.fill, s.center, { backgroundColor: `${colour}29` }]} testID={`${testID}-name-tile`}><Feather name="box" size={36} color={colour} /></View>
        : <AuthImage uri={sized(url, 480)} style={s.fill} alt={p.name} lazy />}
    </View>
    <Text style={s.tileName} numberOfLines={2}>{p.name}</Text>
    <Text style={s.small}>{caption}</Text>
  </View>;
}

function Group({ title, note, list, palette, testID }: { title: string; note?: string | null; list: any[]; palette: any[]; testID: string }) {
  const s = useStyles();
  const { width } = useWindowDimensions();
  if (!list?.length) return null;
  const cols = width >= 768 ? 3 : 2;
  const w = Math.floor((Math.min(width, 1100) - 32 - (cols - 1) * 14) / cols);
  return <View style={{ gap: 12, marginTop: 20 }} testID={testID}>
    <View style={s.groupHead}><Text style={s.groupTitle}>{title}</Text><Text style={s.small}>{list.length} pieces · {Object.keys(byCat(list)).length} categories</Text></View>
    {note ? <Text style={s.small}>{note}</Text> : null}
    <View style={[s.grid, { gap: 14 }]}>{list.map((p, n) => <ProductTile key={`${p.kind}-${p.key || p.name}-${n}`} p={p} palette={palette} i={n} w={w} testID={`${testID}-tile-${n + 1}`} />)}</View>
  </View>;
}

function Pick({ on, label, img, onPress, testID }: { on: boolean; label: string; img?: string; onPress: () => void; testID: string }) {
  const s = useStyles();
  return <Pressable onPress={onPress} accessibilityRole="button" accessibilityState={{ selected: on }} style={[s.look, on && s.chipOn]} testID={testID}>
    {img ? <AuthImage uri={thumb(img, 480)} style={s.lookPic} alt="" /> : null}<Text style={[s.chipText, on && { color: "#FFFFFF" }]} numberOfLines={1}>{label}</Text></Pressable>;
}

function BoardDetail({ code, inUse, onUse, onClose, onBoard, from }: { code: string; inUse: (v: V) => string | null; onUse: (v: V, board: any) => void; onClose: () => void; onBoard: (c: string) => void; from?: string }) {
  useBackLevel(true, onClose);  // LIVE2: back closes the board detail (then Show All)
  const s = useStyles();
  const toast = useToast();
  const { width } = useWindowDimensions();
  const [cur, setCur] = useState(code);
  const [d, setD] = useState<any>(null);
  useEffect(() => {
    setD(null);
    api(`/vb1/boards/${cur}`).then((r) => { setD(r); onBoard(r.board?.code || cur); })
      .catch((e) => { if (e?.status === 404 && e?.code === "vibe_removed") { toast("This vibe was removed", "info"); onClose(); } else setD({ error: errMsg(e) }); });
  }, [cur]); // eslint-disable-line react-hooks/exhaustive-deps
  const v = d?.vibe;
  const picH = Math.min(width >= 768 ? 620 : 460, (Math.min(width, 900) - 32) * 1.25);
  return <Overlay testID="vb-detail" onClose={onClose}>
    <View style={s.bar}>
      <View style={{ flex: 1, minWidth: 0, paddingLeft: 4 }}><Crumbs testID="vb-detail-crumbs" onBack={onClose} items={[{ label: "Vibe Board", onPress: onClose }, ...(from ? [{ label: from, onPress: onClose }] : []), { label: d?.vibe?.title || "Board" }]} /></View>
      {v && <Btn label={v.colours_only ? "Use these colours" : "Use this vibe"} onPress={() => onUse(v, d.board)} testID="vb-detail-use" />}
    </View>
    {!d && <Loading testID="vb-detail-loading" />}
    {d?.error && <Text style={s.err} accessibilityRole="alert" testID="vb-detail-error">Couldn&apos;t load this board — try again. {d.error}</Text>}
    {v && <ScrollView contentContainerStyle={{ padding: 16, paddingBottom: 40, gap: 14, maxWidth: 1100, width: "100%", alignSelf: "center" }}>
      {v.colours_only ? <View style={[s.picBox, { height: picH }]} testID="vb-detail-palette">{v.palette.map((p: any, i: number) => <View key={i} style={[s.palRow, { backgroundColor: p.hex }]}>
        <Text style={s.palText}>{p.name}</Text><Text style={s.palText}>{p.hex}</Text></View>)}</View>
        : <View style={[s.picBox, { height: picH }]}><AuthImage uri={abs(d.board.large_url)} style={s.fill} fit="contain" alt={v.title} testID="vb-detail-picture" /></View>}
      <Text style={s.eyebrow} testID="vb-detail-style">{v.style}{d.board.room && !v.colours_only ? ` · ${d.board.room}` : ""}</Text>
      <Text style={[s.title, width >= 768 && { fontSize: 44, lineHeight: 48 }]} testID="vb-detail-title">{v.title}</Text>
      {v.story ? <Text style={s.body}>{v.story}</Text> : null}
      <View style={{ gap: 6 }} testID="vb-detail-swatches"><Swatch palette={v.palette} h={10} />
        <View style={s.wrap}>{v.palette.map((p: any, i: number) => <Text key={i} style={s.small}>{p.name || p.hex}</Text>)}</View></View>
      {d.looks?.length > 1 && <View style={{ gap: 8 }} testID="vb-detail-looks"><Text style={s.eyebrow}>{d.looks.length} looks of this vibe</Text>
        <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ gap: 8 }}>{d.looks.map((lk: any, i: number) => <Pick key={lk.code} on={!!lk.on} label={lk.label} img={lk.thumb_url} onPress={() => setCur(lk.code)} testID={`vb-detail-look-${i}`} />)}</ScrollView></View>}
      {inUse(v) ? <Text style={s.inUse} testID="vb-detail-in-use">In use · {inUse(v)}</Text> : null}
      {d.boards?.length > 1 && <View style={{ gap: 8 }}><Text style={s.eyebrow}>Rooms in this vibe</Text>
        <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ gap: 8 }} testID="vb-detail-rooms">{d.boards.map((b: any) => <Pick key={b.code} on={b.code === d.board.code} label={b.room} img={b.thumb_url} onPress={() => setCur(b.code)} testID={`vb-detail-room-${b.code}`} />)}</ScrollView></View>}
      {v.colours_only && <Text style={s.small} testID="vb-detail-colours-only">Colours only — a palette adds no products.</Text>}
      {d.empty ? <Text style={s.emptyBox} testID="vb-detail-empty">{d.empty}</Text> : null}
      <Group title="In this board" list={d.in_board} palette={v.palette} testID="vb-in-board" />
      <Group title="Also in this vibe" list={d.also} palette={v.palette} testID="vb-also" note={d.flag_note || null} />
    </ScrollView>}
  </Overlay>;
}

// ---- UsePicker: For which room? This flat's rooms + Whole home; an earlier vibe is replaced, with Undo ----
function UsePicker({ sid, v, board, st, onDone, onClose, onSaved }: { sid: string; v: V; board: any; st: any; onDone: () => void; onClose: () => void; onSaved: (t: string) => void }) {
  const s = useStyles();
  const toast = useToast();
  const [whole, setWhole] = useState(false);
  const [rooms, setRooms] = useState<Set<string>>(new Set());
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const flip = (id: string) => { setWhole(false); setRooms((r) => { const n = new Set(r); if (n.has(id)) n.delete(id); else n.add(id); return n; }); };
  const now = (id: string) => (v.colours_only ? st.colours?.[id] : st.use?.[id])?.title;
  const save = async () => {
    setBusy(true); setErr(null);
    try {
      const pal = v.colours_only;
      const r = await api(`/card1/${sid}/heart`, { method: "POST", body: { key: `${pal ? "colour" : "board"}:${board.code}`, kind: pal ? "colour" : "board", title: v.title, asset_id: pal ? null : board.asset_id || v.asset_id,
        rooms: whole ? [] : [...rooms], whole, look: !pal, source: "Vibe Board", planner: "vb1" } });
      const where = whole ? "Your whole home" : st.spaces.filter((x: any) => rooms.has(x.id)).map((x: any) => x.name).join(", ");
      onSaved(`${where} now uses ${v.title}`);
      toast(`${where} now uses ${v.title}${r.replaced?.length ? ` · replaces ${r.replaced.join(", ")}` : ""}`, "info",
        { label: "Undo", onPress: () => api(`/card1/${sid}/undo`, { method: "POST", body: { undo_id: r.undo_id } }).then(onDone).catch((e) => toast(errMsg(e), "error")) });
      onDone(); onClose();
    } catch (e) { setErr(`Couldn't save — try again. ${errMsg(e)}`); } finally { setBusy(false); }
  };
  const Opt = ({ id, name, sub, on, onPress }: { id: string; name: string; sub: string; on: boolean; onPress: () => void }) => <Pressable onPress={onPress} accessibilityRole="button" accessibilityState={{ selected: on }} style={[s.opt, on && s.chipOn]} testID={`vb-use-${id}`}>
    <View style={{ flex: 1 }}><Text style={[s.optName, on && { color: "#FFFFFF" }]}>{name}</Text><Text style={[s.small, on && { color: "rgba(255,255,255,0.75)" }]} numberOfLines={1}>{sub}</Text></View>
    {on && <Feather name="check" size={20} color="#FFFFFF" />}</Pressable>;
  return <Sheet title="For which room?" sub={v.title} onClose={onClose} testID="vb-use-picker">
    <ScrollView style={{ maxHeight: 420 }} contentContainerStyle={{ gap: 8 }}>
      <Opt id="whole" name="Whole home" sub={now("whole") ? `Now: ${now("whole")}` : "Every room takes the pieces that fit it"} on={whole} onPress={() => { setWhole(!whole); setRooms(new Set()); }} />
      {st.spaces.map((x: any) => <Opt key={x.id} id={`room-${x.id}`} name={x.name} on={rooms.has(x.id)} onPress={() => flip(x.id)} sub={now(x.id) ? `Now: ${now(x.id)}` : now("whole") ? `Whole home: ${now("whole")}` : "No vibe yet"} />)}
    </ScrollView>
    {err ? <Text style={s.err} accessibilityRole="alert" testID="vb-use-error">{err}</Text> : null}
    <Btn label={busy ? "Saving…" : "Use this vibe"} disabled={busy || (!whole && !rooms.size)} onPress={save} testID="vb-use-save" full />
  </Sheet>;
}

let last: any = null;
export function VibeBoard({ sid, patch }: { sid: string; patch?: (b: Record<string, unknown>) => void }) {
  const s = useStyles();
  const { width } = useWindowDimensions();
  const cardW = width >= 768 ? 300 : Math.min(340, Math.round(width * 0.78));
  const [d, setD] = useState<any>(last);
  const [f, setF] = useState<Filt>(NONE);
  const [all, setAll] = useState<any>(null);
  const [open, setOpen] = useState<string | null>(null);
  const [use, setUse] = useState<{ v: V; board: any } | null>(null);
  const { st, load, inUse } = useVibeState(sid);
  useEffect(() => { api("/vb1/boards").then((r) => { last = r; setD(r); }).catch((e) => setD((x: any) => x || { error: errMsg(e) })); }, []);
  const tv = useCallback((focus: Record<string, unknown>) => patch?.({ focus: { vb1: focus } }), [patch]);
  const codesOf = useMemo(() => Object.fromEntries([...(d?.every || []), ...(d?.sections || []).flatMap((x: any) => x.boards)].map((v: V) => [v.code, v])), [d]);
  const every = useMemo<V[]>(() => d?.every || Object.values(codesOf), [d, codesOf]);
  const shown = useMemo(() => every.filter((v) => matches(v, f)), [every, f]);
  const rows = useMemo(() => (d?.sections || []).map((x: any) => { const b = x.boards.filter((v: V) => matches(v, f)); return { ...x, boards: b, count: b.length }; }).filter((x: any) => x.count), [d, f]);
  const openBoard = useCallback((v: V) => { setOpen(v.code); tv({ board: v.code }); }, [tv]);
  if (!d) return <Loading testID="vb-loading" />;
  if (d.error) return <Text style={s.err} accessibilityRole="alert" testID="vb-error">Couldn&apos;t load the Vibe Board — try again. {d.error}</Text>;
  const everything = { key: "all", name: f.q || f.colour || f.room || f.style ? "Matching vibes" : "All vibes", boards: shown, count: shown.length };
  return <View style={{ gap: 22 }} testID="vb-board">
    <View style={s.hero} testID="vb-hero">
      <Text style={s.eyebrow}>Vibe Board</Text>
      <Text style={[s.title, width >= 768 && { fontSize: 48, lineHeight: 52 }]}>Find your home&apos;s vibe</Text>
      <Text style={s.body}>Open a board to see the pieces in it, then use it for one room or the whole home. Anything you heart takes the board&apos;s place in that room only.</Text>
      <Text style={s.small} testID="vb-count">{d.looks_total ?? d.count} vibes</Text>
    </View>
    <Filters chips={d.chips || {}} f={f} set={setF} all={every} shown={shown.length} />
    <Btn label={`Show All ${shown.length}`} disabled={!shown.length} onPress={() => { setAll(everything); tv({ row: "all", page: 0 }); }} testID="vb-show-all-everything" />
    {!rows.length && <Text style={s.emptyBox} testID="vb-no-match">No vibes match — try another colour, room or word.</Text>}
    {rows.map((r: any) => <Row key={r.key} r={r} inUse={inUse} onOpen={openBoard} cardW={cardW} onAll={() => { setAll(r); tv({ row: r.key, page: 0 }); }} />)}
    {all && <ShowAll row={all} inUse={inUse} onOpen={openBoard} onUse={(v) => setUse({ v, board: { code: v.code, asset_id: v.asset_id } })} onClose={() => { setAll(null); tv({}); }} onPage={(p) => tv({ row: all.key, page: p })} />}
    {open && <BoardDetail code={open} from={all?.name} inUse={(v) => inUse(codesOf[v.code] ? { ...v, ...codesOf[v.code] } : v)} onUse={(v, board) => setUse({ v, board })} onBoard={(c) => tv({ board: c })}
      onClose={() => { setOpen(null); tv(all ? { row: all.key } : {}); }} />}
    {use && <UsePicker sid={sid} v={use.v} board={use.board} st={st} onDone={load} onClose={() => setUse(null)} onSaved={(text) => { setOpen(null); setAll(null); tv({ board: use.board.code, toast: text }); }} />}
  </View>;
}

const useStyles = makeStyles((c) => ({
  hero: { gap: 8, paddingBottom: 18, borderBottomWidth: 1, borderBottomColor: c.border },
  eyebrow: { fontFamily: F.semi, fontSize: 11, letterSpacing: 2, textTransform: "uppercase", color: c.muted },
  title: { fontFamily: F.serif, fontSize: 34, lineHeight: 38, color: c.onSurface },
  body: { fontFamily: F.sans, fontSize: 15, lineHeight: 22, color: c.muted },
  small: { fontFamily: F.sans, fontSize: 12, color: c.muted },
  err: { fontFamily: F.sans, fontSize: 14, color: "#A2384B", padding: 16 },
  emptyBox: { fontFamily: F.sans, fontSize: 14, color: c.muted, textAlign: "center", borderWidth: 1, borderStyle: "dashed", borderColor: c.border, borderRadius: 18, padding: 24 },
  rowHead: { flexDirection: "row", alignItems: "center", justifyContent: "space-between", gap: 12 },
  rowTitle: { flex: 1, fontFamily: F.serif, fontSize: 26, color: c.onSurface },
  card: { width: "100%", aspectRatio: 4 / 5, borderRadius: 24, overflow: "hidden", backgroundColor: "#EEE9E1" },
  fill: { width: "100%", height: "100%" },
  center: { alignItems: "center", justifyContent: "center" },
  shade: { position: "absolute", left: 0, right: 0, bottom: 0, height: "50%" },
  useTag: { position: "absolute", left: 10, top: 10, maxWidth: "62%", flexDirection: "row", alignItems: "center", gap: 4, backgroundColor: "rgba(255,255,255,0.92)", borderRadius: 999, paddingHorizontal: 10, paddingVertical: 4 },
  darkTag: { backgroundColor: "rgba(0,0,0,0.38)" },
  looks: { position: "absolute", right: 10, top: 10, backgroundColor: "rgba(255,255,255,0.88)", borderRadius: 999, paddingHorizontal: 10, paddingVertical: 4 },
  tagText: { fontFamily: F.semi, fontSize: 11, color: c.onSurface },
  cardText: { position: "absolute", left: 14, right: 14, bottom: 14 },
  cardTitle: { fontFamily: F.serif, fontSize: 24, lineHeight: 27, color: "#FFFFFF" },
  cardStyle: { fontFamily: F.sans, fontSize: 12, color: "rgba(255,255,255,0.82)", marginTop: 2 },
  search: { flexDirection: "row", alignItems: "center", gap: 8, minHeight: 48, borderRadius: 999, borderWidth: 1, borderColor: c.border, backgroundColor: c.surfaceSecondary, paddingLeft: 16, paddingRight: 4 },
  input: { flex: 1, minHeight: 44, fontFamily: F.sans, fontSize: 15, color: c.onSurface },
  chipRow: { flexDirection: "row", alignItems: "center", gap: 10 },
  chipName: { width: 54, fontFamily: F.semi, fontSize: 10, letterSpacing: 1.6, textTransform: "uppercase", color: c.muted },
  chip: { flexDirection: "row", alignItems: "center", gap: 6, minHeight: 44, borderRadius: 999, borderWidth: 1, borderColor: c.border, backgroundColor: c.surfaceSecondary, paddingHorizontal: 14 },
  chipOn: { backgroundColor: c.onSurface, borderColor: c.onSurface },
  chipText: { fontFamily: F.sans, fontSize: 13, color: c.onSurface },
  chipN: { fontFamily: F.sans, fontSize: 11, color: c.muted },
  dot: { width: 12, height: 12, borderRadius: 6, borderWidth: 1, borderColor: "rgba(0,0,0,0.1)" },
  overlay: { flex: 1, backgroundColor: c.surface },
  bar: { flexDirection: "row", alignItems: "center", justifyContent: "space-between", gap: 8, paddingHorizontal: 8, paddingVertical: 6, borderBottomWidth: 1, borderBottomColor: c.border },
  pager: { flexDirection: "row", alignItems: "center", gap: 4 },
  grid: { flexDirection: "row", flexWrap: "wrap", gap: 12 },
  useBtn: { flex: 1, minHeight: 44, borderRadius: 999, backgroundColor: c.onSurface, alignItems: "center", justifyContent: "center", paddingHorizontal: 10 },
  useText: { fontFamily: F.semi, fontSize: 13, color: "#FFFFFF" },
  heart: { width: 44, height: 44, borderRadius: 22, borderWidth: 1, borderColor: c.border, backgroundColor: c.surfaceSecondary, alignItems: "center", justifyContent: "center" },
  picBox: { width: "100%", borderRadius: 28, overflow: "hidden", backgroundColor: "#EEE9E1" },
  palRow: { flex: 1, flexDirection: "row", alignItems: "flex-end", justifyContent: "space-between", paddingHorizontal: 18, paddingBottom: 8 },
  palText: { fontFamily: F.semi, fontSize: 13, color: "rgba(255,255,255,0.92)" },
  wrap: { flexDirection: "row", flexWrap: "wrap", columnGap: 14, rowGap: 4 },
  look: { flexDirection: "row", alignItems: "center", gap: 8, minHeight: 48, borderRadius: 999, borderWidth: 1, borderColor: c.border, backgroundColor: c.surfaceSecondary, paddingLeft: 4, paddingRight: 16, maxWidth: 260 },
  lookPic: { width: 38, height: 38, borderRadius: 19 },
  inUse: { alignSelf: "flex-start", fontFamily: F.semi, fontSize: 12, color: c.onSurface, backgroundColor: "#EFE9E0", borderRadius: 999, paddingHorizontal: 12, paddingVertical: 5 },
  groupHead: { flexDirection: "row", alignItems: "baseline", justifyContent: "space-between", flexWrap: "wrap", gap: 8, borderBottomWidth: 1, borderBottomColor: c.border, paddingBottom: 8 },
  groupTitle: { fontFamily: F.serif, fontSize: 24, color: c.onSurface },
  tile: { borderRadius: 18, overflow: "hidden", backgroundColor: "#EEE9E1", marginTop: 4 },
  tileName: { fontFamily: F.semi, fontSize: 13, lineHeight: 17, color: c.onSurface, marginTop: 8, minHeight: 34 },
  opt: { flexDirection: "row", alignItems: "center", gap: 12, minHeight: 60, borderRadius: 18, borderWidth: 1, borderColor: c.border, backgroundColor: c.surfaceSecondary, paddingHorizontal: 16 },
  optName: { fontFamily: F.semi, fontSize: 15, color: c.onSurface },
}));
