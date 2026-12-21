// GAL1 Your home on the phone: present2/HomeDetails + GalleryHome + PlansInline. One photo at a time on black (contain,
// never stretched), "<Room> · n/N", swipe / arrows, ±3 prefetch; tap → ♥ sheet with the photo's room. Plans: 2D pages with
// zoom (+ full-screen pinch) and page next/prev; 3D GLB in a lazy web view with Reset, or the tablet/TV note.
import { Feather } from "@expo/vector-icons";
import { useEffect, useRef, useState } from "react";
import { Modal, PanResponder, Pressable, ScrollView, Text, useWindowDimensions, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { useBackLevel } from "@/src/backstack";

import { api, authHeaders, BASE, errMsg, mediaUrl } from "@/src/api";
import { AuthImage, prefetch } from "@/src/AuthImage";
import { makeStyles } from "@/src/theme";
import { useToast } from "@/src/toast";
import { Btn, F, IconBtn, Loading, Seg } from "@/src/ui";
import { ZoomViewer } from "@/src/ZoomViewer";
import { HeartSheet, type Card } from "./cards";
import { Home2 } from "./meeting";
import { OrbitFrame, type OrbitHandle } from "./OrbitFrame";

const big = (id: string) => mediaUrl(id, "large");

export function GalleryPlayer({ items, onTap, chipOf, testID = "gal" }: { items: any[]; onTap: (it: any) => void; chipOf: (it: any) => string | null; testID?: string }) {
  const s = useStyles();
  const { width, height } = useWindowDimensions();
  const [i, setI] = useState(0);
  const dir = useRef(1);
  const n = items.length;
  const go = (k: number) => { dir.current = k < i ? -1 : 1; setI(((k % n) + n) % n); };
  useEffect(() => { for (let d = 1; d <= 3; d++) { prefetch(big(items[(i + dir.current * d + n) % n].asset_id)); prefetch(big(items[(i - dir.current * d + n * 4) % n].asset_id)); } }, [i, items, n]);  // ±3, direction first
  const ref = useRef({ go, i, it: items[0], onTap });
  ref.current = { go, i, it: items[i], onTap };
  const pan = useRef(PanResponder.create({
    onStartShouldSetPanResponder: () => true,
    onMoveShouldSetPanResponder: (_, g) => Math.abs(g.dx) > 8 && Math.abs(g.dx) > Math.abs(g.dy),
    onPanResponderRelease: (_, g) => { const r = ref.current; if (Math.abs(g.dx) > 40 && Math.abs(g.dx) > Math.abs(g.dy)) r.go(r.i + (g.dx < 0 ? 1 : -1)); else if (Math.abs(g.dx) < 8 && Math.abs(g.dy) < 8) r.onTap(r.it); },
  })).current;
  const it = items[i];
  const [fs, setFs] = useState(false);
  useBackLevel(fs, () => setFs(false));  // LIVE2: back leaves full screen first
  const insets = useSafeAreaInsets();
  const stageH = width >= 768 ? Math.max(420, height * 0.82 - 120) : Math.max(260, Math.min(height * 0.6, width * 1.05));  // GAL2: the stage, ≥ 82vh on a tablet
  const chip = chipOf(it);
  const stage = (full: boolean) => <View style={[s.stage, full ? s.stageFull : { height: stageH }]} {...pan.panHandlers} testID={full ? `${testID}-fs-player` : `${testID}-player`}>
    <AuthImage uri={big(it.asset_id)} style={{ width: "100%", height: "100%" }} fit="contain" alt={`${it.label} photo`} testID={full ? `${testID}-fs-img` : `${testID}-img`} />
    <View style={[s.label, full && { top: 12 + insets.top }]} pointerEvents="none"><Text style={s.labelText} testID={full ? `${testID}-fs-label` : `${testID}-label`}>{it.label} · {i + 1}/{n}</Text></View>
    {chip ? <View style={[s.chip, full && { top: 12 + insets.top, right: 68 }]} pointerEvents="none"><Text style={s.chipText} testID={full ? `${testID}-fs-chip` : `${testID}-chip`}>♥ {chip}</Text></View> : null}
    {n > 1 && <><Pressable onPress={() => go(i - 1)} style={[s.arrow, { left: 8 }]} accessibilityRole="button" accessibilityLabel="Previous photo" testID={full ? `${testID}-fs-prev` : `${testID}-prev`}><Text style={s.arrowText}>‹</Text></Pressable>
      <Pressable onPress={() => go(i + 1)} style={[s.arrow, { right: 8 }]} accessibilityRole="button" accessibilityLabel="Next photo" testID={full ? `${testID}-fs-next` : `${testID}-next`}><Text style={s.arrowText}>›</Text></Pressable></>}
    {full ? <><Pressable onPress={() => setFs(false)} style={[s.fsBack, { top: 8 + insets.top }]} accessibilityRole="button" accessibilityLabel="Back" testID={`${testID}-fs-back`}><Feather name="chevron-left" size={20} color="#FFFFFF" /><Text style={s.fsBackText}>Back</Text></Pressable>
      <Pressable onPress={() => setFs(false)} style={[s.round, { top: 8 + insets.top, right: 8 }]} accessibilityRole="button" accessibilityLabel="Exit full screen" testID={`${testID}-fs-close`}><Feather name="x" size={22} color="#FFFFFF" /></Pressable>
      <Pressable onPress={() => onTap(it)} style={[s.heartBtn, { bottom: 96 + insets.bottom }]} accessibilityRole="button" accessibilityLabel="Heart this photo" testID={`${testID}-fs-heart`}><Feather name="heart" size={22} color="#A2384B" /></Pressable></>
      : <Pressable onPress={() => setFs(true)} style={[s.round, { bottom: 10, right: 10 }]} accessibilityRole="button" accessibilityLabel="Full screen" testID={`${testID}-full`}><Feather name="maximize-2" size={20} color="#FFFFFF" /></Pressable>}
    {full && n > 1 && <ScrollView horizontal showsHorizontalScrollIndicator={false} style={[s.fsThumbs, { bottom: 12 + insets.bottom }]} contentContainerStyle={{ gap: 8, paddingHorizontal: 12 }} testID={`${testID}-fs-thumbs`}>
      {items.map((x, k) => <Pressable key={x.id} onPress={() => go(k)} style={[s.thumb, k === i && s.thumbFs]} accessibilityRole="button" accessibilityLabel={`${x.label} photo ${k + 1}`} testID={`${testID}-fs-thumb-${k}`}>
        <AuthImage uri={mediaUrl(x.asset_id, "thumb")} style={{ width: "100%", height: "100%" }} alt="" lazy /></Pressable>)}</ScrollView>}
  </View>;
  return <View style={{ gap: 10 }} testID={testID}>
    {stage(false)}
    <Text style={s.hint}>Tap the photo to ♥ it for a room</Text>
    {n > 1 && <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ gap: 8 }} testID={`${testID}-thumbs`}>
      {items.map((x, k) => <Pressable key={x.id} onPress={() => go(k)} style={[s.thumb, k === i && s.thumbOn]} accessibilityRole="button" accessibilityLabel={`${x.label} photo ${k + 1}`} testID={`${testID}-thumb-${k}`}>
        <AuthImage uri={mediaUrl(x.asset_id, "thumb")} style={{ width: "100%", height: "100%" }} alt="" lazy /></Pressable>)}
    </ScrollView>}
    {fs && <Modal visible animationType="fade" onRequestClose={() => setFs(false)} supportedOrientations={["portrait", "landscape"]}><View style={{ flex: 1, backgroundColor: "#000000" }} testID={`${testID}-fullscreen`}>{stage(true)}</View></Modal>}
  </View>;
}

function Pages({ pages, testID }: { pages: any[]; testID: string }) {
  const s = useStyles();
  const { width } = useWindowDimensions();
  const [k, setK] = useState(0);
  const [z, setZ] = useState(1);
  const [full, setFull] = useState(false);
  const n = pages.length;
  useEffect(() => { pages.forEach((p) => prefetch(mediaUrl(p.asset_id, "original"))); }, [pages]);
  useEffect(() => { setZ(1); }, [k]);
  const zoom = (d: number) => setZ((x) => Math.min(4, Math.max(1, +(x + d).toFixed(2))));
  return <View style={{ gap: 10 }} testID={testID}>
    <Pressable onPress={() => setFull(true)} style={[s.page, { height: Math.max(260, Math.min(width * 0.72, 640)) }]} accessibilityRole="button" accessibilityLabel="Open the plan full screen to pinch-zoom" testID={`${testID}-stage`}>
      <View style={{ width: "100%", height: "100%", transform: [{ scale: z }] }}><AuthImage uri={mediaUrl(pages[k].asset_id, "original")} style={{ width: "100%", height: "100%" }} fit="contain" alt={`Plan page ${k + 1}`} testID={`${testID}-img`} /></View>
    </Pressable>
    <View style={s.tools}>
      <IconBtn name="minus" label="Zoom out" onPress={() => zoom(-0.5)} testID={`${testID}-zoom-out`} />
      <IconBtn name="plus" label="Zoom in" onPress={() => zoom(0.5)} testID={`${testID}-zoom-in`} />
      <Btn kind="quiet" label="Fit" onPress={() => setZ(1)} testID={`${testID}-zoom-reset`} />
      <IconBtn name="maximize-2" label="Full screen" onPress={() => setFull(true)} testID={`${testID}-full`} />
      {n > 1 && <View style={s.pager}><IconBtn name="chevron-left" label="Previous page" onPress={() => setK(Math.max(0, k - 1))} testID={`${testID}-prev`} />
        <Text style={s.count} testID={`${testID}-count`}>Page {k + 1}/{n}</Text>
        <IconBtn name="chevron-right" label="Next page" onPress={() => setK(Math.min(n - 1, k + 1))} testID={`${testID}-next`} /></View>}
    </View>
    {full && <ZoomViewer items={pages.map((p, j) => ({ key: p.asset_id, uri: mediaUrl(p.asset_id, "original"), title: `Plan · page ${j + 1}/${n}`, raw: p }))} index={k} onClose={() => setFull(false)} testID={`${testID}-viewer`} />}
  </View>;
}

function Orbit({ sid, testID }: { sid: string; testID: string }) {
  const s = useStyles();
  const { width } = useWindowDimensions();
  const [on, setOn] = useState(false);
  const [st, setSt] = useState<"loading" | "load" | "error">("loading");
  const ref = useRef<OrbitHandle>(null);
  const h = Math.max(280, Math.min(width * 0.72, 640));
  if (st === "error") return <Text style={s.note} testID={`${testID}-error`}>3D plan available on the tablet/TV</Text>;
  if (!on) return <Pressable onPress={() => setOn(true)} style={[s.orbit, { height: h, alignItems: "center", justifyContent: "center" }]} accessibilityRole="button" testID={`${testID}-open`}><Text style={s.count}>Tap to open the 3D plan</Text></Pressable>;
  return <View style={{ gap: 10 }} testID={testID}>
    <View style={[s.orbit, { height: h }]}><OrbitFrame ref={ref} url={`${BASE}/api/present2/${sid}/plans/3d.glb`} auth={authHeaders().Authorization || ""} onState={setSt} testID={`${testID}-viewer`} />
      {st === "loading" && <View style={s.cover} pointerEvents="none"><Text style={s.count} testID={`${testID}-loading`}>Loading the 3D view…</Text></View>}</View>
    <Btn kind="quiet" icon="rotate-ccw" label="Reset view" onPress={() => ref.current?.reset()} testID={`${testID}-reset`} />
  </View>;
}

export function Plans({ sid }: { sid: string }) {
  const s = useStyles();
  const [p, setP] = useState<any>(null);
  const [tab, setTab] = useState("2d");
  useEffect(() => { api(`/present2/${sid}/plans`).then(setP).catch(() => setP({})); }, [sid]);
  const tabs = ["2d", "3d"].filter((k) => p?.[k] && (p[k].kind === "glb" || p[k].pages?.length));
  if (!tabs.length) return null;
  const t = tabs.includes(tab) ? tab : tabs[0];
  const x = p[t];
  return <View style={{ gap: 10 }} testID="p2-plans">
    <View style={s.tools}><Text style={s.h2}>Plans</Text>{tabs.length > 1 && <Seg value={t} onChange={setTab} testID="p2-plans-tab" options={tabs.map((k) => ({ value: k, label: k.toUpperCase() }))} />}<Text style={s.hint} testID="p2-plans-name">{x.name}</Text></View>
    {x.kind === "glb" ? <Orbit sid={sid} testID={`p2-plans-${t}`} /> : <Pages key={t} pages={x.pages} testID={`p2-plans-${t}`} />}
  </View>;
}

export function Home3({ sid }: { sid: string }) {
  const s = useStyles();
  const toast = useToast();
  const [g, setG] = useState<any>(null);
  const [sheet, setSheet] = useState<any>(null);
  const getG = () => api(`/present2/${sid}/gallery`).then(setG).catch(() => setG({ items: [] }));
  useEffect(() => { getG(); }, [sid]); // eslint-disable-line react-hooks/exhaustive-deps
  const waiting = !!g && !g.items?.length && g.import?.state === "importing";
  // GAL2: while the model imports its photos, check every 3 s for at most 60 s, then switch to the player by itself
  useEffect(() => { if (!waiting) return undefined; const t = setInterval(getG, 3000); const stop = setTimeout(() => { clearInterval(t); setG((x: any) => ({ ...x, import: { ...x.import, state: "timeout" } })); }, 60000); return () => { clearInterval(t); clearTimeout(stop); }; }, [waiting]); // eslint-disable-line react-hooks/exhaustive-deps
  if (!g) return <Loading testID="p2-home-loading" />;
  if (waiting) return <View style={[s.stage, s.wait]} testID="p2-home-importing"><Text style={s.waitTitle}>Getting the photos ready…</Text><Text style={s.waitSub}>This takes a few seconds the first time.</Text></View>;
  if (!g.items?.length) return <View style={{ gap: 20 }}><Home2 sid={sid} /><Plans sid={sid} /></View>;  // no imported photos: APP3 behaviour
  const card = (it: any): Card => ({ key: `gallery:${it.id}`, kind: "gallery_vibe", title: `${it.label} photo`, asset_id: it.asset_id, look_ok: true, source: "Your home gallery" });
  const keep = (r: any) => setG((x: any) => ({ ...x, hearts: Object.fromEntries(Object.entries(r.hearts || {}).filter(([k]) => k.startsWith("gallery:"))) }));
  const save = async (it: any, sel: Record<string, unknown>) => { const c = card(it); const r = await api(`/card1/${sid}/heart`, { method: "POST", body: { key: c.key, kind: c.kind, title: c.title, asset_id: c.asset_id, source: c.source, ...sel } }); keep(r); setSheet(null); toast("Saved as a vibe"); };
  const remove = async (it: any) => { try { keep(await api(`/card1/${sid}/unheart`, { method: "POST", body: { key: `gallery:${it.id}` } })); setSheet(null); } catch (e) { toast(errMsg(e), "error"); } };
  return <View style={{ gap: 22 }} testID="p2-home-gallery">
    <GalleryPlayer items={g.items} onTap={setSheet} chipOf={(it) => g.hearts?.[`gallery:${it.id}`]?.chip || null} />
    <Home2 sid={sid} noWalk />
    <Plans sid={sid} />
    {sheet && <HeartSheet c={card(sheet)} spaces={g.spaces} current={sheet.space_id} saved={g.hearts?.[`gallery:${sheet.id}`]} onSave={(sel) => save(sheet, sel)} onRemove={() => remove(sheet)} onClose={() => setSheet(null)} />}
  </View>;
}

const useStyles = makeStyles((c) => ({
  stage: { width: "100%", borderRadius: 22, overflow: "hidden", backgroundColor: "#000000" },
  stageFull: { flex: 1, borderRadius: 0 },
  fsBack: { position: "absolute", left: 8, minHeight: 48, flexDirection: "row", alignItems: "center", gap: 2, borderRadius: 24, backgroundColor: "rgba(0,0,0,0.5)", paddingLeft: 10, paddingRight: 16 },
  fsBackText: { fontFamily: F.semi, fontSize: 14, color: "#FFFFFF" },
  round: { position: "absolute", width: 48, height: 48, borderRadius: 24, backgroundColor: "rgba(0,0,0,0.5)", alignItems: "center", justifyContent: "center" },
  heartBtn: { position: "absolute", right: 16, width: 52, height: 52, borderRadius: 26, backgroundColor: "rgba(255,255,255,0.92)", alignItems: "center", justifyContent: "center" },
  fsThumbs: { position: "absolute", left: 0, right: 0, flexGrow: 0 },
  thumbFs: { borderColor: "#FFFFFF", opacity: 1 },
  wait: { height: 420, alignItems: "center", justifyContent: "center", gap: 8, padding: 24 },
  waitTitle: { fontFamily: F.serif, fontSize: 28, color: "#FFFFFF", textAlign: "center" },
  waitSub: { fontFamily: F.sans, fontSize: 14, color: "rgba(255,255,255,0.65)", textAlign: "center" },
  label: { position: "absolute", left: 12, top: 12, backgroundColor: "rgba(0,0,0,0.55)", borderRadius: 18, paddingHorizontal: 14, paddingVertical: 7 },
  labelText: { fontFamily: F.semi, fontSize: 14, color: "#FFFFFF" },
  chip: { position: "absolute", right: 12, top: 12, backgroundColor: "rgba(255,255,255,0.92)", borderRadius: 18, paddingHorizontal: 14, paddingVertical: 7 },
  chipText: { fontFamily: F.semi, fontSize: 14, color: "#A2384B" },
  arrow: { position: "absolute", top: "50%", marginTop: -28, width: 56, height: 56, borderRadius: 28, backgroundColor: "rgba(0,0,0,0.45)", alignItems: "center", justifyContent: "center" },
  arrowText: { fontSize: 34, lineHeight: 38, color: "#FFFFFF" },
  hint: { fontFamily: F.sans, fontSize: 12, color: c.muted },
  thumb: { width: 96, height: 64, borderRadius: 12, overflow: "hidden", borderWidth: 2, borderColor: "transparent", backgroundColor: "#000000", opacity: 0.75 },
  thumbOn: { borderColor: c.onSurface, opacity: 1 },
  page: { width: "100%", borderRadius: 20, overflow: "hidden", backgroundColor: "#FFFFFF" },
  tools: { flexDirection: "row", flexWrap: "wrap", alignItems: "center", gap: 8 },
  pager: { flexDirection: "row", alignItems: "center", gap: 6, marginLeft: "auto" },
  count: { fontFamily: F.semi, fontSize: 14, color: c.onSurface },
  orbit: { width: "100%", borderRadius: 20, overflow: "hidden", backgroundColor: "#EFEAE2" },
  cover: { position: "absolute", top: 0, left: 0, right: 0, bottom: 0, alignItems: "center", justifyContent: "center" },
  note: { fontFamily: F.sans, fontSize: 14, color: c.onSurface, backgroundColor: c.surfaceSecondary, borderRadius: 16, padding: 16 },
  h2: { fontFamily: F.serif, fontSize: 26, color: c.onSurface },
}));
