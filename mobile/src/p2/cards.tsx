// CARD1 on the phone: universal image card (ⓘ details + ♥), heart bottom sheet, full-screen viewer.
// Same calls and payloads as frontend/src/present2/cards (POST /card1/{sid}/heart | unheart | undo). No prices anywhere.
import { Feather } from "@expo/vector-icons";
import { useCallback, useState } from "react";
import { Modal, PixelRatio, Pressable, ScrollView, Switch, Text, View, useWindowDimensions } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { abs, api, errMsg } from "@/src/api";
import { AuthImage } from "@/src/AuthImage";
import { makeStyles } from "@/src/theme";
import { useToast } from "@/src/toast";
import { Btn, F, IconBtn } from "@/src/ui";
import { ZoomViewer, type ViewItem } from "@/src/ZoomViewer";

export type Card = { key: string; kind: string; title: string; img?: string; large?: string; asset_id?: string; room_id?: string | null; details?: Record<string, string>;
  show_default?: boolean; category_id?: string; category_name?: string; needs_category?: boolean; allow_several?: boolean; look_ok?: boolean; source?: string };
export type Hearts = Record<string, { rooms: (string | null)[]; chip: string }>;
export type Space = { id: string; name: string };
const WHOLE = ["design", "poster", "vibe", "colour"];
const FIELDS: [string, string][] = [["name", "Name"], ["category", "Category"], ["brand", "Brand"], ["size", "Size"], ["material", "Material"], ["finish", "Finish"], ["notes", "Notes"], ["room", "Room"], ["source", "Source"]];

// hearts + undo for one view; `after` refreshes counts (progress / chips)
export function useCardHearts(sid: string, initial: Hearts = {}, after?: () => void) {
  const toast = useToast();
  const [hearts, setHearts] = useState<Hearts>(initial);
  const undo = useCallback((undo_id: string) => api(`/card1/${sid}/undo`, { method: "POST", body: { undo_id } })
    .then((u) => { setHearts(u.hearts); after?.(); }).catch((e) => toast(errMsg(e), "error")), [sid, toast, after]);
  const save = async (c: Card, sel: Record<string, unknown>) => {
    const r = await api(`/card1/${sid}/heart`, { method: "POST", body: { key: c.key, kind: c.kind, title: c.title, asset_id: c.asset_id, img: c.large || c.img, source: c.source, category_id: c.category_id, allow_several: c.allow_several, ...sel } });
    setHearts(r.hearts); after?.();
    if (r.replaced?.length) toast("Replaced · Undo", "info", { label: "Undo", onPress: () => undo(r.undo_id) });
    return r;
  };
  const remove = async (c: Card) => {
    const r = await api(`/card1/${sid}/unheart`, { method: "POST", body: { key: c.key } });
    setHearts(r.hearts); after?.();
    toast("Removed · Undo", "info", { label: "Undo", onPress: () => undo(r.undo_id) });
  };
  return { hearts, setHearts, save, remove };
}

export const chipOf = (hearts: Hearts, used?: Set<string | null>) => (c: Card) =>
  (hearts[c.key] ? `♥ ${hearts[c.key].chip}` : c.show_default && !used?.has(c.room_id || null) ? "Default" : null);

// INSP5: a right-sized card copy from the media route (?w=480|960)
export const sized = (url: string | null, w: number) => (url && /\/api\/media\/[^/?]+\/card/.test(url) ? `${url}${url.includes("?") ? "&" : "?"}w=${w}` : url);

export function CardTile({ c, chip, hearted, onOpen, onInfo, onHeart, testID, w = 480, tag }: { c: Card; chip: string | null; hearted: boolean; onOpen: () => void; onInfo: () => void; onHeart: () => void; testID: string; w?: number; tag?: string | null }) {
  const s = useStyles();
  return (
    <View style={s.card} testID={testID}>
      <Pressable onPress={onOpen} accessibilityRole="button" accessibilityLabel={`Open ${c.title}`} testID={`${testID}-open`}>
        <AuthImage uri={sized(abs(c.img), w)} style={s.img} fit="contain" alt={c.title} lazy />
      </Pressable>
      {chip ? <View style={[s.chip, chip === "Default" && s.chipDefault]} pointerEvents="none"><Text style={s.chipText} numberOfLines={1} testID={`${testID}-chip`}>{chip}</Text></View> : null}
      <View style={s.bar}>
        {tag ? <Text style={s.tag} testID={`${testID}-maybe`}>{tag}</Text> : null}
        <Pressable onPress={onInfo} style={s.round} accessibilityRole="button" accessibilityLabel="View details" testID={`${testID}-info`}><Feather name="info" size={18} color="#1F2A37" /></Pressable>
        <Pressable onPress={onHeart} style={[s.round, hearted && s.roundOn]} accessibilityRole="button" accessibilityLabel={hearted ? "Hearted" : "Heart"} testID={`${testID}-heart`}>
          <Feather name="heart" size={18} color={hearted ? "#FFFFFF" : "#A2384B"} />
        </Pressable>
      </View>
    </View>
  );
}

export const useCols = (kind?: "pattern") => { const { width } = useWindowDimensions(); return kind === "pattern" ? (width >= 768 ? 2 : 1) : width >= 1100 ? 4 : width >= 768 ? 3 : 2; };  // INSP5: phone Pattern 1 / others 2; tablet 2 / 3–4

// A grid of cards with viewer, details and heart sheet — used by InDesign tabs and Inspiration rows
export function CardList({ cards, hearts, spaces, current, onSave, onRemove, onHeartDirect, testID, cats, kind, legacy }: {
  cards: Card[]; hearts: Hearts; spaces: Space[]; current?: string | null; testID: string; cats?: string[]; kind?: "pattern"; legacy?: Record<string, string>;
  onSave: (c: Card, sel: Record<string, unknown>) => Promise<unknown>; onRemove: (c: Card) => Promise<unknown>; onHeartDirect?: (c: Card) => void;
}) {
  const s = useStyles();
  const toast = useToast();
  const cols = useCols(kind);
  const { width } = useWindowDimensions();
  const w = (width / cols) * PixelRatio.get() > 720 ? 960 : 480;  // INSP5 sizes: one card copy per density
  const [view, setView] = useState<number | null>(null);
  const [info, setInfo] = useState<Card | null>(null);
  const [sheet, setSheet] = useState<Card | null>(null);
  const used = new Set(Object.values(hearts).flatMap((h) => h.rooms));
  const chip = chipOf(hearts, used);
  const heart = (c: Card) => (onHeartDirect ? onHeartDirect(c) : setSheet(c));
  const views: ViewItem[] = cards.map((c) => ({ key: c.key, uri: abs(c.large || c.img), title: c.title, meta: [c.details?.category, c.details?.room].filter(Boolean).join(" · "), sub: chip(c) || undefined, hearted: !!hearts[c.key], raw: c }));
  return (
    <>
      <View style={s.grid} testID={testID}>
        {cards.map((c, i) => (
          <View key={c.key} style={{ width: `${100 / cols}%`, padding: 5 }}>
            <CardTile c={c} chip={chip(c)} hearted={!!hearts[c.key] || legacy?.[c.key] === "love"} onOpen={() => setView(i)} onInfo={() => setInfo(c)} onHeart={() => heart(c)} testID={`${testID}-${i}`} w={w}
              tag={!hearts[c.key] && legacy?.[c.key] === "maybe" ? "Maybe" : null} />
          </View>
        ))}
      </View>
      {view !== null && <ZoomViewer items={views} index={view} onClose={() => setView(null)} testID="card-viewer" onHeart={(v) => { setView(null); heart(v.raw); }} />}
      {info && <Details c={info} onClose={() => setInfo(null)} />}
      {sheet && <HeartSheet c={sheet} spaces={spaces} current={current ?? sheet.room_id} saved={hearts[sheet.key]} cats={cats}
        onSave={async (sel) => { await onSave(sheet, sel); setSheet(null); }} onRemove={() => onRemove(sheet).then(() => setSheet(null)).catch((e) => toast(errMsg(e), "error"))} onClose={() => setSheet(null)} />}
    </>
  );
}

export function Sheet({ onClose, title, children, testID }: { onClose: () => void; title: string; children: React.ReactNode; testID: string }) {
  const s = useStyles();
  const insets = useSafeAreaInsets();
  return (
    <Modal visible transparent animationType="slide" onRequestClose={onClose} supportedOrientations={["portrait", "landscape"]}>
      <View style={s.backdrop}>
        <Pressable style={{ flex: 1 }} onPress={onClose} accessibilityLabel="Close" />
        <View style={[s.sheet, { paddingBottom: insets.bottom + 16 }]} testID={testID}>
          <View style={s.head}><Text style={s.title}>{title}</Text><IconBtn name="x" label="Close" onPress={onClose} testID={`${testID}-close`} /></View>
          {children}
        </View>
      </View>
    </Modal>
  );
}

export function Details({ c, onClose }: { c: Card; onClose: () => void }) {
  const s = useStyles();
  const rows = FIELDS.filter(([k]) => c.details?.[k]);
  const rich = rows.some(([k]) => !["room", "source"].includes(k));
  return (
    <Sheet onClose={onClose} title="View details" testID="card-details">
      {!rich && <Text style={s.muted} testID="card-details-empty">No details yet</Text>}
      {rows.filter(([k]) => rich || k === "room" || k === "source").map(([k, l]) => <View key={k} style={{ gap: 2 }}><Text style={s.label}>{l}</Text><Text style={s.val} testID={`card-detail-${k}`}>{c.details![k]}</Text></View>)}
    </Sheet>
  );
}

function Row({ label, on, set, testID }: { label: string; on: boolean; set: (v: boolean) => void; testID: string }) {
  const s = useStyles();
  return (
    <Pressable onPress={() => set(!on)} style={s.row} accessibilityRole="switch" accessibilityState={{ checked: on }} testID={testID}>
      <Text style={s.val}>{label}</Text>
      <Switch value={on} onValueChange={set} trackColor={{ false: "#CFC9BE", true: "#1F74B3" }} thumbColor="#FFFFFF" {...({ activeThumbColor: "#FFFFFF" } as object)} testID={`${testID}-toggle`} />
    </Pressable>
  );
}

// components/present2/cards/HeartSheet.jsx
export function HeartSheet({ c, spaces, current, saved, onSave, onRemove, onClose, cats = [] }: {
  c: Card; spaces: Space[]; current?: string | null; saved?: { rooms: (string | null)[] }; cats?: string[];
  onSave: (sel: Record<string, unknown>) => Promise<void>; onRemove: () => void; onClose: () => void;
}) {
  const s = useStyles();
  const start = (saved?.rooms?.length ? saved.rooms : current ? [current] : []).filter(Boolean) as string[];
  const [rooms, setRooms] = useState(new Set(start));
  const [whole, setWhole] = useState(WHOLE.includes(c.kind) && (saved ? saved.rooms.includes(null) : !current));
  const [cat, setCat] = useState(c.category_name || "");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const opts = [...new Set([c.category_name, ...cats].filter(Boolean))] as string[];
  const flip = (id: string, on: boolean) => setRooms((r) => { const n = new Set(r); if (on) n.add(id); else n.delete(id); return n; });
  const ok = (whole || rooms.size > 0) && (!c.needs_category || !!cat);
  const order = [...spaces].sort((a, b) => (a.id === current ? -1 : b.id === current ? 1 : 0));
  const save = async () => {
    setBusy(true); setErr("");
    try { await onSave({ rooms: whole ? [] : [...rooms], whole, ...(c.needs_category ? { category_name: cat } : {}), ...(c.look_ok && !whole ? { look: true } : {}) }); }
    catch { setErr("Couldn't save — try again"); setBusy(false); }
  };
  return (
    <Sheet onClose={onClose} title="Love it for…" testID="heart-sheet">
      <ScrollView style={{ maxHeight: 420 }} contentContainerStyle={{ gap: 4 }}>
        {c.needs_category && (
          <View style={{ gap: 6, paddingBottom: 8 }} testID="heart-category">
            <Text style={s.label}>Category{!cat ? <Text style={s.need}>  choose one to save</Text> : null}</Text>
            <View style={s.wrap}>{opts.map((x) => (
              <Pressable key={x} onPress={() => setCat(x)} style={[s.pick, cat === x && s.pickOn]} accessibilityRole="button" accessibilityState={{ selected: cat === x }} testID={`heart-cat-${x.toLowerCase().replace(/[^a-z0-9]+/g, "-")}`}>
                <Text style={[s.pickText, cat === x && { color: "#FFFFFF" }]}>{x}</Text></Pressable>))}</View>
          </View>
        )}
        {c.look_ok && !whole && <Text style={s.label} testID="heart-look">Use as room look</Text>}
        {WHOLE.includes(c.kind) && <Row label="Whole home" on={whole} set={setWhole} testID="heart-whole" />}
        {!whole && order.map((sp, i) => (
          <View key={sp.id}>
            {i === 1 && order[0].id === current && <Text style={[s.label, { paddingTop: 10 }]}>Also use in…</Text>}
            <Row label={sp.name} on={rooms.has(sp.id)} set={(v) => flip(sp.id, v)} testID={`heart-room-${sp.id}`} />
          </View>
        ))}
        {!spaces.length && !WHOLE.includes(c.kind) && <Text style={s.muted}>This flat has no rooms yet.</Text>}
      </ScrollView>
      {err ? <Text style={s.err} accessibilityRole="alert" testID="heart-sheet-error">{err}</Text> : null}
      <View style={{ flexDirection: "row", gap: 8 }}>
        <Btn label={busy ? "Saving…" : "Save"} onPress={save} disabled={!ok || busy} testID="heart-sheet-save" style={{ flex: 1 }} />
        {saved && <Btn kind="plain" label="Remove ♥" onPress={onRemove} disabled={busy} testID="heart-sheet-remove" />}
      </View>
    </Sheet>
  );
}

const useStyles = makeStyles((c) => ({
  grid: { flexDirection: "row", flexWrap: "wrap", marginHorizontal: -5 },
  card: { borderRadius: 22, overflow: "hidden", backgroundColor: "#FBF8F3", borderWidth: 1, borderColor: c.border },
  img: { width: "100%", aspectRatio: 4 / 5, backgroundColor: "#F3EFE8" },
  tag: { marginRight: "auto", alignSelf: "center", fontFamily: F.semi, fontSize: 11, color: "#7A4A00", backgroundColor: "#FDEBC8", borderRadius: 12, paddingHorizontal: 10, paddingVertical: 4, overflow: "hidden" },
  chip: { position: "absolute", left: 8, top: 8, maxWidth: "80%", borderRadius: 999, paddingHorizontal: 10, paddingVertical: 4, backgroundColor: "rgba(255,255,255,0.92)" },
  chipDefault: { backgroundColor: "rgba(255,255,255,0.8)" },
  chipText: { fontFamily: F.semi, fontSize: 12, color: "#A2384B" },
  bar: { flexDirection: "row", justifyContent: "flex-end", gap: 6, padding: 6 },
  round: { width: 44, height: 44, borderRadius: 22, alignItems: "center", justifyContent: "center", backgroundColor: "#FFFFFF", borderWidth: 1, borderColor: c.border },
  roundOn: { backgroundColor: "#A2384B", borderColor: "#A2384B" },
  backdrop: { flex: 1, backgroundColor: "rgba(31,42,55,0.3)" },
  sheet: { backgroundColor: c.surface, borderTopLeftRadius: 26, borderTopRightRadius: 26, padding: 20, gap: 10, width: "100%", maxWidth: 520, alignSelf: "center" },
  head: { flexDirection: "row", alignItems: "center", justifyContent: "space-between" },
  title: { fontFamily: F.serif, fontSize: 26, color: c.onSurface },
  label: { fontFamily: F.bold, fontSize: 11, letterSpacing: 1.4, textTransform: "uppercase", color: c.muted },
  need: { color: "#A2384B", textTransform: "none", letterSpacing: 0 },
  val: { fontFamily: F.sans, fontSize: 15, color: c.onSurface, flex: 1 },
  muted: { fontFamily: F.sans, fontSize: 14, color: c.muted },
  err: { fontFamily: F.semi, fontSize: 14, color: "#A2384B" },
  row: { minHeight: 48, flexDirection: "row", alignItems: "center", gap: 12, paddingHorizontal: 4 },
  wrap: { flexDirection: "row", flexWrap: "wrap", gap: 6 },
  pick: { minHeight: 44, paddingHorizontal: 16, borderRadius: 22, justifyContent: "center", backgroundColor: "#FFFFFF", borderWidth: 1, borderColor: c.border },
  pickOn: { backgroundColor: c.onSurface, borderColor: c.onSurface },
  pickText: { fontFamily: F.semi, fontSize: 14, color: c.onSurface },
}));
