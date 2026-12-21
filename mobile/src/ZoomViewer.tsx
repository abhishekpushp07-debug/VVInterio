// Full-screen viewer: swipe between pictures (paging list), pinch / double-tap / buttons to zoom, pan when zoomed.
// Pictures always `contain` — never stretched. Mirrors pages/insp2/SpecViewer.jsx and pool1/PoolTab.jsx PoolViewer (no TV / staff place line on the phone).
import { Feather } from "@expo/vector-icons";
import { useEffect, useRef, useState, type ReactNode } from "react";
import { FlatList, Modal, Pressable, Text, useWindowDimensions, View } from "react-native";
import { Gesture, GestureDetector, GestureHandlerRootView } from "react-native-gesture-handler";
import Animated, { runOnJS, useAnimatedStyle, useSharedValue, withTiming } from "react-native-reanimated";
import { SafeAreaView } from "react-native-safe-area-context";

import { AuthImage, prefetch } from "@/src/AuthImage";
import { useBackLevel } from "@/src/backstack";
import { makeStyles } from "@/src/theme";
import { F } from "@/src/ui";

export type ViewItem = { key: string; uri: string | null; title: string; meta?: string; sub?: string; credit?: string; hearted?: boolean; raw: any };

const clamp = (v: number) => { "worklet"; return Math.min(4, Math.max(1, v)); };

function ZoomImage({ uri, title, w, h, cmd, onZoomed, testID }: { uri: string | null; title: string; w: number; h: number; cmd: { n: number; f: number }; onZoomed: (z: boolean) => void; testID: string }) {
  const scale = useSharedValue(1), base = useSharedValue(1), tx = useSharedValue(0), ty = useSharedValue(0), sx = useSharedValue(0), sy = useSharedValue(0);
  const [zoomed, setZoomed] = useState(false);
  const report = (z: boolean) => { setZoomed(z); onZoomed(z); };
  const settle = () => {
    "worklet";
    base.value = scale.value;
    if (scale.value <= 1.01) { scale.value = withTiming(1); base.value = 1; tx.value = withTiming(0); ty.value = withTiming(0); sx.value = 0; sy.value = 0; }
    runOnJS(report)(scale.value > 1.01);
  };
  useEffect(() => {
    if (!cmd.n) return;
    const next = clamp(base.value * cmd.f);
    scale.value = withTiming(next); base.value = next;
    if (next <= 1.01) { tx.value = withTiming(0); ty.value = withTiming(0); sx.value = 0; sy.value = 0; }
    report(next > 1.01);
  }, [cmd.n]); // eslint-disable-line react-hooks/exhaustive-deps
  const pinch = Gesture.Pinch().onUpdate((e) => { scale.value = clamp(base.value * e.scale); }).onEnd(settle);
  const pan = Gesture.Pan().enabled(zoomed).onUpdate((e) => { tx.value = sx.value + e.translationX; ty.value = sy.value + e.translationY; }).onEnd(() => { sx.value = tx.value; sy.value = ty.value; });
  const dbl = Gesture.Tap().numberOfTaps(2).onEnd(() => {
    const n = scale.value > 1.01 ? 1 : 2.5;
    scale.value = withTiming(n); base.value = n;
    if (n === 1) { tx.value = withTiming(0); ty.value = withTiming(0); sx.value = 0; sy.value = 0; }
    runOnJS(report)(n > 1);
  });
  const st = useAnimatedStyle(() => ({ transform: [{ translateX: tx.value }, { translateY: ty.value }, { scale: scale.value }] }));
  return (
    <GestureDetector gesture={Gesture.Simultaneous(pinch, pan, dbl)}>
      <Animated.View style={[{ width: w, height: h }, st]} testID={testID}>
        <AuthImage uri={uri} style={{ width: w, height: h }} fit="contain" alt={title} />
      </Animated.View>
    </GestureDetector>
  );
}

type Props = { items: ViewItem[]; index: number; onClose: () => void; onHeart?: (x: ViewItem, on: boolean) => void; extra?: (x: ViewItem) => ReactNode; testID: string };

export function ZoomViewer({ items, index, onClose, onHeart, extra, testID }: Props) {
  const s = useStyles();
  const { width, height } = useWindowDimensions();
  const [i, setI] = useState(index);
  const [zoomed, setZoomed] = useState(false);
  const [cmd, setCmd] = useState({ n: 0, f: 1 });
  const list = useRef<FlatList<ViewItem>>(null);
  const stageH = Math.max(240, height - 260);
  const x = items[i];
  useEffect(() => { for (let d = 1; d <= 3; d++) { prefetch(items[i + d]?.uri); prefetch(items[i - d]?.uri); } }, [i, items]);  // INSP5 ±3
  useBackLevel(true, onClose);  // LIVE2: back closes the viewer first
  const go = (d: number) => { const n = Math.min(items.length - 1, Math.max(0, i + d)); list.current?.scrollToIndex({ index: n, animated: true }); setI(n); setCmd({ n: 0, f: 1 }); };
  return (
    <Modal visible animationType="fade" onRequestClose={onClose} supportedOrientations={["portrait", "landscape"]}>
      <GestureHandlerRootView style={{ flex: 1 }}>
        <SafeAreaView style={s.root} testID={testID}>
          <View style={s.top}>
            <Pressable onPress={onClose} style={s.back} accessibilityRole="button" accessibilityLabel="Back" testID={`${testID}-back`}><Feather name="chevron-left" size={20} color="#F7F3EC" /><Text style={s.backText}>Back</Text></Pressable>
            <Text style={s.pos} testID={`${testID}-pos`}>{i + 1} / {items.length}</Text>
            <View style={{ flex: 1 }} />
            <Dark icon="minus" label="Zoom out" onPress={() => setCmd((c) => ({ n: c.n + 1, f: 1 / 1.4 }))} testID={`${testID}-zoom-out`} />
            <Dark icon="plus" label="Zoom in" onPress={() => setCmd((c) => ({ n: c.n + 1, f: 1.4 }))} testID={`${testID}-zoom-in`} />
            <Dark icon="x" label="Close" onPress={onClose} testID={`${testID}-close`} />
          </View>
          <FlatList ref={list} data={items} horizontal pagingEnabled scrollEnabled={!zoomed} initialScrollIndex={index} keyExtractor={(y) => y.key}
            getItemLayout={(_, n) => ({ length: width, offset: width * n, index: n })} showsHorizontalScrollIndicator={false} style={{ flexGrow: 0 }}
            onMomentumScrollEnd={(e) => { const n = Math.round(e.nativeEvent.contentOffset.x / width); if (n !== i) { setI(n); setCmd({ n: 0, f: 1 }); } }}
            renderItem={({ item, index: n }) => (
              <View style={{ width, height: stageH, alignItems: "center", justifyContent: "center", overflow: "hidden" }}>
                {Math.abs(n - i) <= 3 && <ZoomImage uri={item.uri} title={item.title} w={width - 16} h={stageH} cmd={n === i ? cmd : { n: 0, f: 1 }} onZoomed={setZoomed} testID={`${testID}-img-${n}`} />}
              </View>
            )} />
          {x && (
            <View style={s.foot}>
              <View style={s.row}>
                {items.length > 1 && <Dark icon="chevron-left" label="Previous" onPress={() => go(-1)} testID={`${testID}-prev`} />}
                <View style={{ flex: 1, minWidth: 0 }}>
                  <Text style={s.title} numberOfLines={2} testID={`${testID}-title`}>{x.title}</Text>
                  {x.meta ? <Text style={s.meta} numberOfLines={1} testID={`${testID}-meta`}>{x.meta}</Text> : null}
                  {x.sub ? <Text style={s.sub} numberOfLines={2} testID={`${testID}-sub`}>{x.sub}</Text> : null}
                  {x.credit ? <Text style={s.sub} numberOfLines={2} testID={`${testID}-credit`}>{x.credit}</Text> : null}
                </View>
                {items.length > 1 && <Dark icon="chevron-right" label="Next" onPress={() => go(1)} testID={`${testID}-next`} />}
              </View>
              <View style={s.row}>
                {onHeart && (
                  <Pressable onPress={() => onHeart(x, !x.hearted)} style={[s.heart, x.hearted && s.heartOn]} accessibilityRole="button" accessibilityLabel={x.hearted ? "Remove heart" : "Heart"} testID={`${testID}-heart`}>
                    <Feather name="heart" size={18} color={x.hearted ? "#C2264B" : "#F7F3EC"} />
                    <Text style={[s.heartText, x.hearted && { color: "#1F1A14" }]} testID={`${testID}-heart-label`}>{x.hearted ? "Hearted" : "Heart"}</Text>
                  </Pressable>
                )}
                {extra?.(x)}
              </View>
            </View>
          )}
        </SafeAreaView>
      </GestureHandlerRootView>
    </Modal>
  );
}

function Dark({ icon, label, onPress, testID }: { icon: any; label: string; onPress: () => void; testID: string }) {
  const s = useStyles();
  return <Pressable onPress={onPress} style={({ pressed }) => [s.dark, pressed && { opacity: 0.7 }]} accessibilityRole="button" accessibilityLabel={label} testID={testID}><Feather name={icon} size={20} color="#F7F3EC" /></Pressable>;
}

const useStyles = makeStyles(() => ({
  root: { flex: 1, backgroundColor: "#17140F" },
  top: { flexDirection: "row", alignItems: "center", gap: 8, paddingHorizontal: 12, paddingVertical: 8 },
  pos: { fontFamily: F.semi, fontSize: 13, color: "rgba(247,243,236,0.7)" },
  back: { minHeight: 48, flexDirection: "row", alignItems: "center", gap: 2, borderRadius: 24, backgroundColor: "rgba(255,255,255,0.12)", paddingLeft: 10, paddingRight: 16 },
  backText: { fontFamily: F.semi, fontSize: 14, color: "#F7F3EC" },
  dark: { width: 48, height: 48, borderRadius: 24, backgroundColor: "rgba(255,255,255,0.12)", alignItems: "center", justifyContent: "center" },
  foot: { padding: 12, gap: 10, flex: 1, justifyContent: "flex-end" },
  row: { flexDirection: "row", alignItems: "center", gap: 10, flexWrap: "wrap" },
  title: { fontFamily: F.serif, fontSize: 24, color: "#F7F3EC" },
  meta: { fontFamily: F.sans, fontSize: 13, color: "rgba(247,243,236,0.7)" },
  sub: { fontFamily: F.sans, fontSize: 12, color: "rgba(247,243,236,0.55)" },
  heart: { minHeight: 48, borderRadius: 24, paddingHorizontal: 18, flexDirection: "row", alignItems: "center", gap: 8, backgroundColor: "rgba(255,255,255,0.12)" },
  heartOn: { backgroundColor: "#F6F1E8" },
  heartText: { fontFamily: F.semi, fontSize: 15, color: "#F7F3EC" },
}));
