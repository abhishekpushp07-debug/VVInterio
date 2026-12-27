// IND4 on the phone (present2/vibe/HomeBoards.jsx): InDesign → "Home ♥" — the flat's own boards, spaces down (model order), a space's
// boards across. A board opens in the Vibe-Board-style full-screen viewer: whole picture (contain), ♥ saves straight to the board's space
// (no room picker), Add note once hearted, Previous / Next within the space, Zoom, Back. The TV follows (focus.hb, same patch as the web).
import { Feather } from "@expo/vector-icons";
import { useCallback, useEffect, useState } from "react";
import { FlatList, Modal, Pressable, ScrollView, Text, View, useWindowDimensions } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { api, errMsg, mediaUrl } from "@/src/api";
import { AuthImage } from "@/src/AuthImage";
import { Crumbs, useBackLevel } from "@/src/backstack";
import { makeStyles } from "@/src/theme";
import { useToast } from "@/src/toast";
import { Btn, F } from "@/src/ui";
import { ZoomViewer } from "@/src/ZoomViewer";
import { ItemNote, setRoomInView, useAskKeep } from "./notes2";

type Space = { id: string; name: string; boards: any[] };
const card = (b: any, s: Space) => ({ key: b.key, kind: "design", title: b.title || `${s.name} board`, asset_id: b.asset_id, source: "Home ♥" });

function useBoardHearts(sid: string) {
  const toast = useToast();
  const askKeep = useAskKeep(sid);
  const [hearts, setHearts] = useState<Record<string, any>>({});
  useEffect(() => { api(`/card1/${sid}/heart-rooms`).then((r) => setHearts(r.hearts || {})).catch(() => {}); }, [sid]);
  const undo = (id: string) => api(`/card1/${sid}/undo`, { method: "POST", body: { undo_id: id } }).then((u) => setHearts(u.hearts)).catch(() => toast("Couldn't undo — try again", "error"));
  const flip = useCallback(async (b: any, s: Space) => {
    const c = card(b, s);
    try {
      if (hearts[c.key]) { const r = await api(`/card1/${sid}/unheart`, { method: "POST", body: { key: c.key } }); setHearts(r.hearts); toast("Removed · Undo", "info", { label: "Undo", onPress: () => undo(r.undo_id) }); askKeep(c.key); }
      else { const r = await api(`/card1/${sid}/heart`, { method: "POST", body: { ...c, title: c.title.slice(0, 120), rooms: [s.id] } }); setHearts(r.hearts); toast(`♥ ${r.hearts[c.key]?.chip || s.name}`, "info", { label: "Undo", onPress: () => undo(r.undo_id) }); }
    } catch (e) { toast(errMsg(e, "Couldn't save — try again"), "error"); }
  }, [hearts, sid]); // eslint-disable-line react-hooks/exhaustive-deps
  return { hearts, flip };
}

function Heart({ on, onPress, testID, label }: { on: boolean; onPress: () => void; testID: string; label?: string }) {
  const s = useStyles();
  return <Pressable onPress={onPress} accessibilityRole="button" accessibilityState={{ selected: on }} accessibilityLabel={on ? "Hearted — tap to remove" : "Heart for this space"} style={[s.heart, label ? s.heartWide : null, on && s.heartOn]} testID={testID}>
    <Feather name="heart" size={18} color={on ? "#FFFFFF" : "#A2384B"} />{label ? <Text style={[s.heartText, on && { color: "#FFFFFF" }]}>{label}</Text> : null}</Pressable>;
}

function Detail({ sid, s: sp, b, hearts, flip, onMove, onClose }: { sid: string; s: Space; b: any; hearts: Record<string, any>; flip: (b: any, s: Space) => void; onMove: (b: any) => void; onClose: () => void }) {
  const s = useStyles();
  const insets = useSafeAreaInsets();
  const { width, height } = useWindowDimensions();
  const [zoom, setZoom] = useState(false);
  useBackLevel(true, onClose);
  const i = sp.boards.findIndex((x) => x.id === b.id);
  const title = b.title || `${sp.name} board ${i + 1}`;
  const on = !!hearts[b.key];
  return <Modal visible animationType="slide" onRequestClose={onClose} supportedOrientations={["portrait", "landscape"]}>
    <View style={[s.overlay, { paddingTop: insets.top, paddingBottom: insets.bottom }]} testID="hb-detail">
      <View style={s.bar}><View style={{ flex: 1, minWidth: 0 }}><Crumbs testID="hb-detail-crumbs" onBack={onClose} items={[{ label: "InDesign", onPress: onClose }, { label: "Home ♥", onPress: onClose }, { label: sp.name, onPress: onClose }, { label: title }]} /></View></View>
      <ScrollView contentContainerStyle={{ padding: 16, gap: 14, paddingBottom: 40, maxWidth: 1100, width: "100%", alignSelf: "center" }}>
        <Pressable onPress={() => setZoom(true)} accessibilityRole="button" accessibilityLabel="Zoom" style={[s.pic, { height: Math.min(height * 0.62, (width - 32) * 1.3) }]}>
          <AuthImage uri={mediaUrl(b.asset_id, "large")} style={{ width: "100%", height: "100%" }} fit="contain" alt={title} testID="hb-detail-picture" /></Pressable>
        <Text style={s.eyebrow} testID="hb-detail-space">Home ♥ · {sp.name}</Text>
        <Text style={s.title} testID="hb-detail-title">{title}</Text>
        <View style={s.row}><Heart on={on} onPress={() => flip(b, sp)} label={on ? `Saved for ${hearts[b.key]?.chip || sp.name}` : `♥ for ${sp.name}`} testID="hb-detail-heart" />
          <ItemNote sid={sid} c={{ key: b.key, title }} hearted={on} step="indesign" room={sp.id} testID="hb-detail-note" /></View>
        <Text style={s.small} testID="hb-detail-pos">Board {i + 1} of {sp.boards.length} in {sp.name}</Text>
        <View style={s.row}>
          <Btn kind="quiet" icon="chevron-left" label="Previous" disabled={i === 0} onPress={() => onMove(sp.boards[i - 1])} testID="hb-detail-prev" />
          <Btn kind="quiet" icon="chevron-right" label="Next" disabled={i === sp.boards.length - 1} onPress={() => onMove(sp.boards[i + 1])} testID="hb-detail-next" />
          <Btn kind="quiet" icon="maximize-2" label="Zoom · full screen" onPress={() => setZoom(true)} testID="hb-detail-zoom" />
        </View>
        <Text style={s.small}>♥ saves this board for {sp.name} — hearts for several boards of a space all stay there. Once hearted, add a note.</Text>
      </ScrollView>
      {zoom && <ZoomViewer items={sp.boards.map((x) => ({ key: x.id, uri: mediaUrl(x.asset_id, "large"), title: x.title || sp.name, raw: x }))} index={i} onClose={() => setZoom(false)} testID="hb-zoom" />}
    </View>
  </Modal>;
}

export function HomeBoards({ sid, spaces, patch }: { sid: string; spaces: Space[]; patch?: (b: Record<string, unknown>) => void }) {
  const s = useStyles();
  const { width } = useWindowDimensions();
  const cw = width >= 768 ? 300 : Math.min(340, Math.round(width * 0.78));
  const { hearts, flip } = useBoardHearts(sid);
  const [open, setOpen] = useState<{ space: string; board: string } | null>(null);
  const go = (sp: Space, b: any | null) => { if (b) setRoomInView(sp.id); setOpen(b ? { space: sp.id, board: b.id } : null); patch?.({ focus: b ? { hb: b.id } : {} }); };
  const cur = open && spaces.find((x) => x.id === open.space);
  const b = cur && cur.boards.find((x) => x.id === open!.board);
  return <View style={{ gap: 28 }} testID="p2-home">
    {spaces.filter((sp) => sp.boards.length).map((sp) => <View key={sp.id} style={{ gap: 12 }} testID={`hb-space-${sp.name}`}>
      <Text style={s.space}>{sp.name} <Text style={s.small}>{sp.boards.length}</Text></Text>
      <FlatList horizontal data={sp.boards} keyExtractor={(x) => x.id} showsHorizontalScrollIndicator={false} contentContainerStyle={{ gap: 16, paddingRight: 16 }} initialNumToRender={3} windowSize={3} testID={`hb-row-${sp.name}`}
        renderItem={({ item }) => <View style={{ width: cw }} testID={`hb-card-${item.id}`}>
          <Pressable onPress={() => go(sp, item)} accessibilityRole="button" accessibilityLabel={`Open ${item.title || sp.name}`} style={s.cardPic} testID={`hb-open-${item.id}`}>
            <AuthImage uri={mediaUrl(item.asset_id, "card")} style={{ width: "100%", height: "100%" }} alt={item.title || sp.name} lazy /></Pressable>
          <View style={[s.row, { justifyContent: "space-between", marginTop: 8, flexWrap: "nowrap" }]}><Text style={[s.cardTitle, { flex: 1 }]} numberOfLines={1}>{item.title || sp.name}</Text>
            <Heart on={!!hearts[item.key]} onPress={() => flip(item, sp)} testID={`hb-heart-${item.id}`} /></View>
        </View>} />
    </View>)}
    {cur && b && <Detail sid={sid} s={cur} b={b} hearts={hearts} flip={flip} onMove={(x) => go(cur, x)} onClose={() => go(cur, null)} />}
  </View>;
}

const useStyles = makeStyles((c) => ({
  overlay: { flex: 1, backgroundColor: c.surface },
  bar: { flexDirection: "row", alignItems: "center", paddingHorizontal: 8, paddingVertical: 4, borderBottomWidth: 1, borderBottomColor: c.border },
  pic: { width: "100%", borderRadius: 28, overflow: "hidden", backgroundColor: "#EEE9E1" },
  eyebrow: { fontFamily: F.semi, fontSize: 11, letterSpacing: 2, textTransform: "uppercase", color: c.muted },
  title: { fontFamily: F.serif, fontSize: 34, lineHeight: 38, color: c.onSurface },
  small: { fontFamily: F.sans, fontSize: 13, color: c.muted },
  row: { flexDirection: "row", flexWrap: "wrap", alignItems: "center", gap: 8 },
  space: { fontFamily: F.serif, fontSize: 28, color: c.onSurface },
  cardPic: { width: "100%", aspectRatio: 4 / 5, borderRadius: 24, overflow: "hidden", backgroundColor: "#EEE9E1" },
  cardTitle: { fontFamily: F.semi, fontSize: 14, color: c.onSurface },
  heart: { minWidth: 44, height: 44, borderRadius: 22, borderWidth: 1, borderColor: c.border, backgroundColor: c.surfaceSecondary, alignItems: "center", justifyContent: "center", flexDirection: "row", gap: 6 },
  heartWide: { paddingHorizontal: 16 },
  heartOn: { backgroundColor: "#A2384B", borderColor: "#A2384B" },
  heartText: { fontFamily: F.semi, fontSize: 14, color: c.onSurface },
}));
