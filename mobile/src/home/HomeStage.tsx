// HOME H5 — the Home chapter on the phone (present2/home/HomeStage.jsx + HomeZoom.jsx).
// Inside our meeting chrome: OUR room tabs on their own sideways row (site reports open-space), then a compact action row
// (Notes, Zoom, ♥, Full screen); below it the site edge to edge through the host-page WebView (connect.ts KEY RULE).
// Mounted when the meeting opens and kept (hidden, never reloaded) across chapters. Sheets and Zoom open from here, never
// inside another Modal (iOS); full screen is a plain overlay, not a Modal. Android back: sheet/viewer first, then full screen.
import { Feather } from "@expo/vector-icons";
import NetInfo from "@react-native-community/netinfo";
import { useCallback, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { ActivityIndicator, Platform, Pressable, ScrollView, StyleSheet, Text, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { api } from "@/src/api";
import { useBackLevel } from "@/src/backstack";
import { makeStyles } from "@/src/theme";
import { F } from "@/src/ui";
import { ZoomViewer } from "@/src/ZoomViewer";
import { has, homeProblem, hostHtml, newReqId, readHost, THEME, withRef, type Design, type Ready, type State } from "./connect";
import { HomeFrame, type FrameHandle } from "./HomeFrame";
import { HomeHeart, type HeartErr } from "./HomeHeart";

const SLOW_MS = 15000;
const WAIT_MS = 6000;
const ZOOM_FAIL = "Couldn't open zoom — try again";
const title = (st: State | null) => (st ? ["Home", st.space?.name, st.title].filter(Boolean).join(" · ") : "Home");

export type HomeLink = { url: string; origin: string; connected: boolean; blocked: boolean; model_id?: string; matches?: Record<string, string | null> };
export type OpenLink = { link: string; n: number } | null;
type Props = { home: HomeLink; sid: string; openLink?: OpenLink; active: boolean; notes?: ReactNode; onState?: (st: State) => void; onChanged?: () => void };

export function HomeStage({ home, sid, openLink, active, notes, onState, onChanged }: Props) {
  const s = useStyles();
  const insets = useSafeAreaInsets();
  const frame = useRef<FrameHandle>(null);
  const [n, setN] = useState(0);
  const [loaded, setLoaded] = useState(false);
  const [slow, setSlow] = useState(false);
  const [slowRef, setSlowRef] = useState<string | null>(null);
  const [online, setOnline] = useState(true);
  const [st, setSt] = useState<State | null>(null);
  const [rdy, setRdy] = useState<Ready | null>(null);
  const [full, setFull] = useState(false);
  const [err, setErr] = useState<HeartErr>(null);
  const [zoom, setZoom] = useState<{ uri: string; title: string } | null>(null);
  const [zBusy, setZBusy] = useState(false);
  const talks = useRef(false);
  const pending = useRef<string | null>(home.connected ? openLink?.link || null : null);
  const waiters = useRef(new Map<string, (d: Design) => void>());
  const tell = useRef(onState);
  tell.current = onState;
  const loadedNow = useRef(false);
  loadedNow.current = loaded;
  // the first open: a saved design's link for a site that is not connected (it can't take `open`), else the saved link
  const first = useRef(!home.connected && openLink ? openLink.link : home.url);
  const html = useMemo(() => hostHtml(first.current, home.origin), [home.origin, n]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {  // REQ-3142: offline message; back online → open again if it never opened
    const set = (on: boolean) => setOnline((was) => { if (on && !was && !loadedNow.current) setN((k) => k + 1); return on; });
    const un = NetInfo.addEventListener((x) => set(x.isConnected !== false));
    if (Platform.OS !== "web") return un;
    const on = () => set(true), off = () => set(false);  // the preview: the browser's own online / offline events
    window.addEventListener("online", on); window.addEventListener("offline", off);
    return () => { un(); window.removeEventListener("online", on); window.removeEventListener("offline", off); };
  }, []);
  useEffect(() => { setLoaded(false); setSlow(false); const t = setTimeout(() => setSlow(true), SLOW_MS); return () => clearTimeout(t); }, [n]);
  useEffect(() => { setSlowRef(null); if (slow && !loaded && online) homeProblem(sid, "frame_timeout", home.url).then(setSlowRef); }, [slow]); // eslint-disable-line react-hooks/exhaustive-deps
  const send = useCallback((m: object) => frame.current?.send({ vv: "home", v: 1, ...m }), []);
  useEffect(() => {  // REQ-3067: Open in Home — `open` to the kept frame (no reload)
    if (!openLink || !home.connected) return;
    if (talks.current) send({ type: "open", link: openLink.link }); else pending.current = openLink.link;
  }, [openLink, home.connected, send]);
  useEffect(() => { if (!active && full) setFull(false); }, [active, full]);
  useBackLevel(full && active, () => setFull(false));

  const onRaw = useCallback((raw: string) => {
    const e = readHost(raw, home.origin);
    if (!e) return;  // REQ-3133 / JRN-2348: another origin or a bad shape → ignored
    if (e.kind === "load") { setLoaded(true); setSlow(false); return; }
    if (e.kind !== "site") return;
    const m = e.msg;
    if (m.type === "design") { const w = waiters.current.get(m.reqId); if (w) { waiters.current.delete(m.reqId); w(m); } return; }
    talks.current = true;
    if (pending.current) { send({ type: "open", link: pending.current }); pending.current = null; }
    if (m.type === "ready") { setRdy(m); if (has(m, "theme")) send({ type: "theme", theme: THEME }); setSt((x) => x || null); }  // REQ-3134
    if (m.type === "state") { setSt(m); tell.current?.(m); }
  }, [home.origin, send]);

  const ask = useCallback(() => new Promise<Design>((ok, no) => {  // capture → the `design` reply with our reqId (6 s)
    const reqId = newReqId();
    const t = setTimeout(() => { waiters.current.delete(reqId); no(new Error("timeout")); }, WAIT_MS);
    waiters.current.set(reqId, (d) => { clearTimeout(t); ok(d); });
    send({ type: "capture", reqId });
  }), [send]);

  const doZoom = async () => {  // REQ-3138: capture with no save → the app's zoom viewer; the TV gets the picture in memory only
    setZBusy(true); setErr(null);
    try {
      const m = await ask();
      if (typeof m.picture !== "string" || !/^data:image\/(jpeg|png|webp);base64,/.test(m.picture)) throw new Error("bad picture");
      setZoom({ uri: m.picture, title: [m.space?.name, m.title].filter(Boolean).join(" · ") || "Home" });
      api(`/home4/${sid}/zoom`, { method: "PUT", body: { picture: m.picture } }).catch(() => {});
    } catch { const r = await homeProblem(sid, "zoom_failed", home.url); setErr({ msg: withRef(ZOOM_FAIL, r), retry: doZoom }); }
    finally { setZBusy(false); }
  };
  const closeZoom = () => { setZoom(null); api(`/home4/${sid}/zoom`, { method: "DELETE" }).catch(() => {}); };
  const retry = () => { setSt(null); setRdy(null); talks.current = false; setErr(null); setN((k) => k + 1); };
  const tabs = has(rdy, "open-space") ? rdy!.spaces : [];
  const connected = !!st?.link;
  const dark = full;

  return <View style={[s.stage, full ? [StyleSheet.absoluteFill, s.full, { paddingTop: insets.top, paddingBottom: insets.bottom }] : null, !active && s.hidden]}
    pointerEvents={active ? "auto" : "none"} accessibilityElementsHidden={!active} importantForAccessibility={active ? "auto" : "no-hide-descendants"}
    testID={active ? "chapter-home" : "chapter-home-standby"}>
    {tabs.length > 0 && <ScrollView horizontal showsHorizontalScrollIndicator={false} style={[s.tabs, dark && s.tabsDark]} contentContainerStyle={s.tabsIn} accessibilityLabel="Rooms" testID="home-room-tabs">
      {tabs.map((x) => { const on = st?.space?.id === x.id;
        return <Pressable key={x.id} onPress={() => send({ type: "open", space: x.id })} accessibilityRole="tab" aria-selected={on} style={[s.tab, on && (dark ? s.tabOnDark : s.tabOn)]} testID={`home-room-${x.id}`}>
          <Text style={[s.tabText, on && s.tabTextOn, dark && { color: on ? "#FFFFFF" : "rgba(255,255,255,0.6)" }]} numberOfLines={1}>{x.name}</Text></Pressable>; })}
    </ScrollView>}
    <View style={[s.bar, dark && s.barDark]} testID="home-bar">
      {tabs.length === 0 ? <Text style={[s.title, dark && { color: "#FFFFFF" }]} numberOfLines={1} testID="home-title">{title(st)}</Text> : <View style={{ flex: 1 }} />}
      <View style={s.acts} testID="home-actions">
        {notes}
        {!home.blocked && connected && <Pressable onPress={doZoom} disabled={zBusy} accessibilityRole="button" accessibilityLabel="Zoom — see this design bigger" style={[s.icon, dark && s.iconDark]} testID="home-zoom">
          {zBusy ? <ActivityIndicator size="small" color={dark ? "#FFFFFF" : "#1F2A37"} /> : <Feather name="zoom-in" size={18} color={dark ? "#FFFFFF" : "#1F2A37"} />}</Pressable>}
        {!home.blocked && <HomeHeart sid={sid} url={home.url} st={connected ? st : null} ask={ask} onErr={setErr} dark={dark} onChanged={onChanged} />}
        <Pressable onPress={() => setFull(!full)} accessibilityRole="button" accessibilityLabel={full ? "Close full screen" : "Full screen"} style={[s.icon, dark && s.iconDark]} testID={full ? "home-fullscreen-close" : "home-fullscreen"}>
          <Feather name={full ? "minimize-2" : "maximize-2"} size={18} color={dark ? "#FFFFFF" : "#1F2A37"} /></Pressable>
      </View>
    </View>
    {err && <View style={[s.errRow, dark && { backgroundColor: "rgba(255,255,255,0.12)" }]} accessibilityRole="alert" testID="home-heart-error">
      <Text style={[s.errText, dark && { color: "#FFFFFF" }]} numberOfLines={2}>{err.msg}</Text>
      <Pressable onPress={err.retry} accessibilityRole="button" style={s.retrySmall} testID="home-heart-retry"><Feather name="refresh-cw" size={14} color="#1F2A37" /><Text style={s.retrySmallText}>Retry</Text></Pressable>
    </View>}
    {!home.connected && !home.blocked && <Text style={[s.hint, dark && { color: "rgba(255,255,255,0.7)" }]} numberOfLines={1} testID="home-not-connected">Not connected — ♥ will ask for a screenshot</Text>}
    <View style={s.site} testID="home-stage">
      {home.blocked ? <View style={s.cover} testID="home-blocked"><Text style={s.coverTitle}>{"This site can't open inside the meeting — ask ChatGPT to allow it"}</Text></View> : <>
        <HomeFrame key={n} ref={frame} html={html} onRaw={onRaw} testID="home-frame" />
        {!loaded && online && <View style={s.cover} testID={slow ? "home-slow" : "home-loading"}>
          {slow ? <><Text style={s.coverTitle}>Home is taking long to open</Text>{slowRef ? <Text style={s.ref} testID="home-slow-ref">Ref {slowRef}</Text> : null}
            <Pressable onPress={retry} accessibilityRole="button" style={s.retry} testID="home-retry"><Feather name="refresh-cw" size={16} color="#FFFFFF" /><Text style={s.retryText}>Retry</Text></Pressable></>
            : <><ActivityIndicator color="#5B6573" /><Text style={s.ref}>Opening Home…</Text></>}
        </View>}
      </>}
      {!online && <View style={[s.cover, { backgroundColor: "rgba(244,239,230,0.96)" }]} accessibilityRole="alert" testID="home-offline"><Text style={s.coverTitle}>No internet — Home needs a connection</Text></View>}
    </View>
    {zoom && <ZoomViewer items={[{ key: "home-zoom", uri: zoom.uri, title: zoom.title, raw: null }]} index={0} onClose={closeZoom} testID="home-zoom-viewer" />}
  </View>;
}

const useStyles = makeStyles((c) => ({
  stage: { flex: 1, backgroundColor: c.surface },
  full: { zIndex: 50, backgroundColor: "#1F2A37" },
  hidden: { ...StyleSheet.absoluteFill, opacity: 0, zIndex: -1 },
  tabs: { flexGrow: 0, flexShrink: 0, borderBottomWidth: 1, borderBottomColor: c.divider },
  tabsDark: { borderBottomColor: "rgba(255,255,255,0.15)" },
  tabsIn: { paddingHorizontal: 16, gap: 20, alignItems: "stretch" },
  tab: { minHeight: 44, justifyContent: "center", borderBottomWidth: 2, borderBottomColor: "transparent" },
  tabOn: { borderBottomColor: "#A2384B" },
  tabOnDark: { borderBottomColor: "#FFFFFF" },
  tabText: { fontFamily: F.semi, fontSize: 14, color: "rgba(31,42,55,0.5)" },
  tabTextOn: { color: "#1F2A37" },
  bar: { minHeight: 52, flexDirection: "row", alignItems: "center", gap: 8, paddingHorizontal: 12, borderBottomWidth: 1, borderBottomColor: c.divider },
  barDark: { borderBottomColor: "rgba(255,255,255,0.15)" },
  title: { flex: 1, minWidth: 0, fontFamily: F.serif, fontSize: 18, color: c.onSurface },
  acts: { flexDirection: "row", alignItems: "center", gap: 6, flexShrink: 0 },
  icon: { width: 44, height: 44, borderRadius: 22, alignItems: "center", justifyContent: "center", backgroundColor: "rgba(255,255,255,0.75)", borderWidth: 1, borderColor: "rgba(31,42,55,0.1)" },
  iconDark: { backgroundColor: "rgba(255,255,255,0.15)", borderColor: "rgba(255,255,255,0.25)" },
  errRow: { flexDirection: "row", alignItems: "center", gap: 8, paddingHorizontal: 16, paddingVertical: 6, backgroundColor: "#F8E9EC" },
  errText: { flex: 1, minWidth: 0, fontFamily: F.semi, fontSize: 13, color: "#A2384B" },
  retrySmall: { minHeight: 36, flexDirection: "row", alignItems: "center", gap: 4, paddingHorizontal: 12, borderRadius: 18, backgroundColor: "#FFFFFF" },
  retrySmallText: { fontFamily: F.semi, fontSize: 13, color: "#1F2A37" },
  hint: { paddingHorizontal: 16, paddingVertical: 4, fontFamily: F.sans, fontSize: 12, color: c.muted },
  site: { flex: 1, minHeight: 0 },
  cover: { ...StyleSheet.absoluteFill, alignItems: "center", justifyContent: "center", gap: 14, paddingHorizontal: 24, backgroundColor: "#F4EFE6" },
  coverTitle: { fontFamily: F.serif, fontSize: 24, color: "#1F2A37", textAlign: "center" },
  ref: { fontFamily: F.sans, fontSize: 13, color: "#5B6573" },
  retry: { minHeight: 44, flexDirection: "row", alignItems: "center", gap: 8, paddingHorizontal: 20, borderRadius: 22, backgroundColor: "#1F2A37" },
  retryText: { fontFamily: F.semi, fontSize: 14, color: "#FFFFFF" },
}));
