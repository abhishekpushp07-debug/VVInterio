// VIBE1 on the phone: pages/vibe1/HomeVibe.jsx VibeBest / SeeWholeHome / VibeViewer. No prices.
import { Feather } from "@expo/vector-icons";
import { useEffect, useState } from "react";
import { Modal, Pressable, ScrollView, Text, useWindowDimensions, View } from "react-native";
import { Gesture, GestureDetector, GestureHandlerRootView } from "react-native-gesture-handler";
import { runOnJS } from "react-native-reanimated";
import { SafeAreaView } from "react-native-safe-area-context";

import { abs, api } from "@/src/api";
import { AuthImage } from "@/src/AuthImage";
import { makeStyles } from "@/src/theme";
import { Btn, F, IconBtn, Loading } from "@/src/ui";

const LEVELS: Record<string, string> = { minimal: "Minimal", modern: "Modern", royal: "Luxe" };
const who = (c: any) => { const n = c?.name || c?.text || ""; return /^\d+$/.test(n) || !n ? "Pixabay contributor" : n; };

let codesP: Promise<Set<string>> | null = null;
export const vibeCodes = () => (codesP ||= api("/vibe/codes").then((r) => new Set<string>(r.codes)).catch(() => { codesP = null; return new Set<string>(); }));
let bestP: Promise<Record<string, any>> | null = null;
export const vibeBestAll = () => (bestP ||= api("/vibe/best-all").then((r) => r.best || {}).catch(() => { bestP = null; return {}; }));

export function VibeViewer({ vibe, onClose }: { vibe: any; onClose: () => void }) {
  const s = useStyles();
  const { width } = useWindowDimensions();
  const [d, setD] = useState<any>(null);
  const [zoom, setZoom] = useState(1);
  useEffect(() => { api(`/vibe/boards/${vibe.id}`).then(setD).catch(() => setD({ rows: [] })); }, [vibe.id]);
  const baseW = Math.min(width - 32, 760);
  const w = baseW * zoom;
  const h = vibe.w && vibe.h ? (w * vibe.h) / vibe.w : w * (5 / 3);
  const z = (f: number) => setZoom((v) => Math.min(4, Math.max(1, v * f)));
  const pinch = Gesture.Pinch().onEnd((e) => { runOnJS(z)(e.scale); });
  return (
    <Modal visible animationType="slide" onRequestClose={onClose}>
      <GestureHandlerRootView style={{ flex: 1 }}>
        <SafeAreaView style={s.root} testID="vibe-viewer">
          <View style={s.bar}>
            <View style={{ flex: 1, minWidth: 0 }}>
              <Text style={s.eyebrow}>Home vibe · {LEVELS[vibe.level] || vibe.level}</Text>
              <Text style={s.title} numberOfLines={1} testID="vibe-viewer-title">{vibe.title}</Text>
            </View>
            <IconBtn name="minus" label="Zoom out" onPress={() => z(1 / 1.4)} testID="vibe-zoom-out" />
            <IconBtn name="plus" label="Zoom in" onPress={() => z(1.4)} testID="vibe-zoom-in" />
            <IconBtn name="x" label="Close" onPress={onClose} testID="vibe-viewer-close" />
          </View>
          <ScrollView contentContainerStyle={s.body} testID="vibe-viewer-scroll">
            <GestureDetector gesture={pinch}>
              <ScrollView horizontal contentContainerStyle={{ minWidth: width - 32 }} showsHorizontalScrollIndicator={zoom > 1}>
                <AuthImage uri={abs(vibe.large_url)} style={{ width: w, height: h, borderRadius: 18 }} fit="contain" alt={`${vibe.title} — the whole home`} testID="vibe-viewer-img" />
              </ScrollView>
            </GestureDetector>
            {vibe.subtitle ? <Text style={s.sub}>{vibe.subtitle}</Text> : null}
            <Text style={s.rooms}>{(vibe.rooms || []).join(" · ")}</Text>
            {vibe.story ? <Text style={s.story}>{vibe.story}</Text> : null}
            <View testID="vibe-credits" style={{ gap: 4 }}>
              <Text style={s.eyebrow}>Photo credits</Text>
              {!d ? <Loading /> : d.rows.flatMap((r: any) => r.pictures.map((p: any) => (
                <Text key={`${r.room}-${p.picture_id}`} style={s.credit}>{r.room}: {who(p.credit)}{p.licence?.label ? ` · ${p.licence.label}` : p.source ? ` · ${p.source}` : ""}</Text>
              )))}
            </View>
          </ScrollView>
        </SafeAreaView>
      </GestureHandlerRootView>
    </Modal>
  );
}

// "Home vibe" card on a design's detail (VibeBest) — renders nothing when there is no approved best match
export function VibeCard({ v, testID }: { v: any; testID: string }) {
  const s = useStyles();
  const [open, setOpen] = useState(false);
  if (!v) return null;
  return (
    <>
      <Pressable onPress={() => setOpen(true)} style={({ pressed }) => [s.card, pressed && { opacity: 0.85 }]} accessibilityRole="button" accessibilityLabel={`Home vibe ${v.title}`} testID={testID}>
        <AuthImage uri={abs(v.thumb_url)} style={s.cardImg} alt="" lazy />
        <View style={{ flex: 1 }}><Text style={s.eyebrow}>Home vibe</Text><Text style={s.cardTitle} numberOfLines={2}>{v.title}</Text><Text style={s.credit}>{v.rooms?.length} rooms · the whole home</Text></View>
        <Feather name="maximize-2" size={18} color="#5B6676" />
      </Pressable>
      {open && <VibeViewer vibe={v} onClose={() => setOpen(false)} />}
    </>
  );
}

// "See the whole home" in a room board viewer — only when the board has an approved vibe (vibe/codes then vibe/by-board)
export function SeeWholeHome({ code, testID }: { code?: string | null; testID?: string }) {
  const [v, setV] = useState<any>(null);
  const [open, setOpen] = useState(false);
  useEffect(() => {
    let on = true;
    setV(null);
    if (code) vibeCodes().then((set) => { if (on && set.has(String(code).split("-v")[0])) api(`/vibe/by-board/${code}`).then((r) => on && setV(r.vibe)).catch(() => {}); });
    return () => { on = false; };
  }, [code]);
  if (!v) return null;
  return (
    <>
      <Btn kind="quiet" icon="home" label="See the whole home" onPress={() => setOpen(true)} testID={testID || `see-whole-home-${code}`} />
      {open && <VibeViewer vibe={v} onClose={() => setOpen(false)} />}
    </>
  );
}

const useStyles = makeStyles((c) => ({
  root: { flex: 1, backgroundColor: "#F4EFE8" },
  bar: { flexDirection: "row", alignItems: "center", gap: 8, paddingHorizontal: 16, paddingVertical: 8 },
  body: { padding: 16, gap: 12, paddingBottom: 48, alignItems: "flex-start" },
  eyebrow: { fontFamily: F.bold, fontSize: 11, letterSpacing: 1.6, textTransform: "uppercase", color: c.muted },
  title: { fontFamily: F.serif, fontSize: 28, color: c.onSurface },
  sub: { fontFamily: F.serifLight, fontSize: 20, fontStyle: "italic", color: c.muted },
  rooms: { fontFamily: F.sans, fontSize: 14, color: c.onSurfaceSecondary },
  story: { fontFamily: F.serif, fontSize: 18, color: c.onSurface, lineHeight: 24 },
  credit: { fontFamily: F.sans, fontSize: 12, color: c.muted },
  card: { flexDirection: "row", alignItems: "center", gap: 12, minHeight: 72, padding: 8, borderRadius: 18, backgroundColor: "#F5F0E8", borderWidth: 1, borderColor: c.border },
  cardImg: { width: 48, height: 64, borderRadius: 10, backgroundColor: c.surfaceTertiary },
  cardTitle: { fontFamily: F.serif, fontSize: 20, color: c.onSurface },
}));
