// Staff media (/api/media/...) needs the session; native sends the Bearer header with the
// request, web fetches the bytes with the header and shows a blob URL. Public URLs pass through.
// TST1 REQ-2016: grid images (lazy) load only near the screen, through a shared queue of 6 at a time,
// and a failed picture is retried once after a short pause before a calm placeholder shows.
// LIVE1: on the customer screens (Present / TV / share) that placeholder stays calm (icon + title); on staff screens it reads
// "Picture missing", is reported once per asset (POST /live1/missing) and Owner / Designer get "Re-upload" with Undo.
import { Feather } from "@expo/vector-icons";
import { Image, type ImageStyle } from "expo-image";
import { usePathname } from "expo-router";
import { useEffect, useRef, useState } from "react";
import { Platform, Pressable, StyleProp, StyleSheet, Text, View } from "react-native";

import { api, authHeaders, BASE, errMsg, upload } from "@/src/api";
import { useAuth } from "@/src/auth";
import { pickAssets } from "@/src/files";
import { useToast } from "@/src/toast";

const needsAuth = (u: string) => u.startsWith(`${BASE}/api/media/`) || u.startsWith(`${BASE}/api/cus/`);

// ---- shared load queue: 6 at a time, a short gap between starts, a pause after any failure ------
// (the preview ingress answers bursts with 429s that the browser reports as CORS errors)
const MAX = 6;
const GAP = 80;
let active = 0;
let last = 0;
let pausedUntil = 0;
let timer: ReturnType<typeof setTimeout> | null = null;
const waiting: (() => void)[] = [];
function pump() {
  timer = null;
  while (active < MAX && waiting.length) {
    const now = Date.now();
    const wait = Math.max(pausedUntil - now, last + GAP - now);
    if (wait > 0) { timer = setTimeout(pump, wait); return; }
    last = now; active++;
    waiting.shift()!();
  }
}
const kick = () => { if (!timer) pump(); };
const pause = () => { pausedUntil = Date.now() + 3000; };
function take(onSlot: (release: () => void) => void) {
  let done = false;
  const go = () => onSlot(() => { if (done) return; done = true; active--; kick(); });
  waiting.push(go); kick();
  return () => { const i = waiting.indexOf(go); if (i >= 0) waiting.splice(i, 1); };  // leave the line (only while waiting)
}

// Web: fetched pictures stay as blob URLs for the session, so reopening a tab costs no requests
const cache = new Map<string, string>();
function keep(uri: string, url: string) {
  cache.set(uri, url);
  if (cache.size > 800) { const [k, v] = cache.entries().next().value as [string, string]; cache.delete(k); URL.revokeObjectURL(v); }
}

// ---- web: true while the element is within 600 px of its scrolling area -------------------------
function scrollParent(el: HTMLElement | null): HTMLElement | null {
  for (let p = el?.parentElement; p; p = p.parentElement) {
    const o = getComputedStyle(p).overflowY;
    if (o === "auto" || o === "scroll") return p;
  }
  return null;
}
const canWatch = Platform.OS === "web" && typeof IntersectionObserver !== "undefined";
function useNear() {
  const ref = useRef<any>(null);
  const [near, setNear] = useState(!canWatch);
  useEffect(() => {
    const el = ref.current as HTMLElement | null;
    if (!canWatch || !el) { setNear(true); return undefined; }
    const io = new IntersectionObserver((es) => setNear(es[es.length - 1].isIntersecting), { root: scrollParent(el), rootMargin: "600px 0px" });
    io.observe(el);
    return () => io.disconnect();
  }, []);
  return { ref, near };
}

// ---- queued source with one retry ---------------------------------------------------------------
const webAuth = (u: string) => Platform.OS === "web" && needsAuth(u);
function useQueued(uri: string | null, near: boolean) {
  const [src, setSrc] = useState<string | null>(() => (uri && cache.get(uri)) || null);
  const [attempt, setAttempt] = useState(0);
  const [failed, setFailed] = useState(false);
  const cur = useRef(uri);
  const job = useRef<{ started: boolean; cancel: () => void } | null>(null);
  const rel = useRef<(() => void) | null>(null);
  const live = useRef(true);
  const free = () => { rel.current?.(); rel.current = null; };
  useEffect(() => () => { live.current = false; job.current?.cancel(); free(); }, []);
  useEffect(() => {
    if (cur.current === uri) return;
    cur.current = uri; job.current?.cancel(); job.current = null; free();
    setSrc((uri && cache.get(uri)) || null); setAttempt(0); setFailed(false);
  }, [uri]);
  const fail = (n: number) => {
    free(); job.current = null; pause();
    if (!live.current) return;
    if (n === 0) setTimeout(() => { if (live.current) { setSrc(null); setAttempt(1); } }, 1500); else setFailed(true);
  };
  useEffect(() => {
    if (!uri || src || failed) return;
    if (!near) { if (job.current && !job.current.started) { job.current.cancel(); job.current = null; } return; }
    if (job.current) return;  // already waiting or loading
    const j = { started: false, cancel: () => {} };
    j.cancel = take((r) => {
      j.started = true;
      if (!live.current || cur.current !== uri) { r(); return; }
      rel.current = r;
      setTimeout(r, 20000);  // never hold a slot forever
      if (webAuth(uri)) {
        fetch(uri, { headers: authHeaders() })
          .then((x) => (x.ok ? x.blob() : Promise.reject(new Error(String(x.status)))))
          .then((b) => { const u = URL.createObjectURL(b); keep(uri, u); free(); job.current = null; if (live.current && cur.current === uri) setSrc(u); })
          .catch(() => { if (cur.current === uri) fail(attempt); });
      } else {
        setSrc(attempt ? `${uri}${uri.includes("?") ? "&" : "?"}r=1` : uri);  // the image's onLoad/onError frees the slot
      }
    });
    job.current = j;
  }, [uri, near, src, failed, attempt]); // eslint-disable-line react-hooks/exhaustive-deps
  return { src, failed, onLoad: free, onError: () => fail(attempt) };
}

function LazyImage({ uri, style, testID, alt, fit, onFail }: { uri: string | null; style: StyleProp<ImageStyle>; testID?: string; alt?: string; fit: "cover" | "contain"; onFail: () => void }) {
  const { ref, near } = useNear();
  const q = useQueued(uri, near);
  useEffect(() => { if (q.failed) onFail(); }, [q.failed]); // eslint-disable-line react-hooks/exhaustive-deps
  const local = !!uri && webAuth(uri);
  const source = !q.src ? null : local || !uri || !needsAuth(uri) ? { uri: q.src } : { uri: q.src, headers: authHeaders() };
  return (
    <View ref={ref} style={[style as object, s.wrap]} testID={testID ? `${testID}-box` : undefined}>
      {q.failed ? null
        : <Image testID={testID} source={source} style={StyleSheet.absoluteFill} contentFit={fit} accessibilityLabel={alt} transition={200}
            onLoad={local ? undefined : q.onLoad} onError={local ? undefined : q.onError} />}
    </View>
  );
}

// INSP5 / GAL1: viewers warm ±3 neighbours so a swipe swaps at once. Web: into the session blob cache; phone: expo-image's disk cache.
const pending = new Map<string, Promise<string | null>>();
function fetchBlob(uri: string) {
  const hit = cache.get(uri);
  if (hit) return Promise.resolve(hit);
  let p = pending.get(uri);
  if (!p) {
    p = fetch(uri, { headers: authHeaders() }).then((r) => (r.ok ? r.blob() : null))
      .then((b) => { if (!b) return null; const u = URL.createObjectURL(b); keep(uri, u); return u; }).catch(() => null)
      .finally(() => pending.delete(uri));
    pending.set(uri, p);
  }
  return p;
}
export function prefetch(uri?: string | null) {
  if (!uri) return;
  if (Platform.OS === "web") { if (needsAuth(uri)) fetchBlob(uri); else Image.prefetch(uri).catch(() => {}); return; }
  Image.prefetch(uri, needsAuth(uri) ? { headers: authHeaders() } : undefined).catch(() => {});
}

function useWebBlob(uri: string | null, onFail: () => void) {
  const [src, setSrc] = useState<string | null>(() => (uri && cache.get(uri)) || null);
  useEffect(() => {
    if (!uri || Platform.OS !== "web" || !needsAuth(uri)) return undefined;
    const hit = cache.get(uri);
    if (hit) { setSrc(hit); return undefined; }
    let live = true;
    setSrc(null);
    const got = (u: string | null) => { if (live && u) setSrc(u); return u; };
    fetchBlob(uri).then(got).then((u) => { if (u || !live) return; setTimeout(() => { if (live) fetchBlob(uri).then(got).then((v) => { if (!v && live) onFail(); }); }, 1500); });  // one retry, then the tile
    return () => { live = false; };
  }, [uri]); // eslint-disable-line react-hooks/exhaustive-deps
  return src;
}

// ---- LIVE1 missing-picture tiles ----
const CUSTOMER = /^\/(present|vv\/meet|tv|share|s|q|book)(\/|$)/;
const reported = new Set<string>();
const assetOf = (u?: string | null) => (String(u || "").match(/\/api\/media\/([^/?#]+)\//) || [])[1];

function Missing({ uri, alt, style, onFixed }: { uri: string | null; alt?: string; style: StyleProp<ImageStyle>; onFixed: () => void }) {
  const path = usePathname() || "";
  const { user } = useAuth();
  const toast = useToast();
  const [w, setW] = useState(0);
  const [busy, setBusy] = useState(false);
  const aid = assetOf(uri);
  const staff = !!aid && !CUSTOMER.test(path);
  const small = w > 0 && w < 120;
  useEffect(() => {
    if (!staff || !user?.role || !aid || reported.has(aid)) return;
    reported.add(aid);
    api("/live1/missing", { method: "POST", body: { asset_id: aid, surface: path.split("/").slice(0, 3).join("/") } }).catch(() => {});
  }, [staff, aid, user?.role]); // eslint-disable-line react-hooks/exhaustive-deps
  const reup = async () => {
    const [a] = await pickAssets("gallery", () => {});
    if (!a) return;
    setBusy(true);
    try {
      const r = await upload(`/live1/reupload/${aid}`, { uri: a.uri, mimeType: a.mimeType || "image/jpeg", name: a.fileName || `reupload-${Date.now()}.jpg` }, {});
      onFixed();
      toast("Picture replaced — every link keeps working", "info", { label: "Undo", onPress: () => api(`/live1/reupload/undo/${r.undo}`, { method: "POST" }).then(() => { toast("Previous picture is back", "info"); onFixed(); }).catch((e) => toast(errMsg(e, "Couldn't undo"), "error")) });
    } catch (e) { toast(errMsg(e, "Couldn't re-upload"), "error"); } finally { setBusy(false); }
  };
  const box = [style as object, s.wrap, s.tile, staff && s.staffTile];
  if (!staff) return <View style={box} accessibilityRole="image" accessibilityLabel={alt || "Picture unavailable"} onLayout={(e) => setW(e.nativeEvent.layout.width)} testID="img-fallback">
    <Feather name="image" size={small ? 14 : 22} color="#A39E96" />
    {alt && !small ? <Text style={s.tileText} numberOfLines={3}>{alt}</Text> : null}
  </View>;
  const can = ["Owner", "Designer"].includes(user?.role || "");
  return <View style={box} accessibilityRole="image" accessibilityLabel="Picture missing" onLayout={(e) => setW(e.nativeEvent.layout.width)} testID="img-missing">
    <Feather name="slash" size={small ? 14 : 20} color="#8A5A1F" />
    <Text style={[s.missText, small && { fontSize: 9 }]}>Picture missing</Text>
    {can && !small && <Pressable onPress={reup} disabled={busy} accessibilityRole={Platform.OS === "web" ? undefined : "button"} accessibilityLabel="Re-upload this picture" style={[s.reup, busy && { opacity: 0.5 }]} testID="img-missing-reupload">
      <Feather name="upload" size={14} color="#FFFFFF" /><Text style={s.reupText}>{busy ? "Uploading…" : "Re-upload"}</Text></Pressable>}
  </View>;
}

export function AuthImage({ uri, style, testID, alt, fit = "cover", lazy = false }: { uri: string | null; style: StyleProp<ImageStyle>; testID?: string; alt?: string; fit?: "cover" | "contain"; lazy?: boolean }) {
  const [bad, setBad] = useState(false);
  const [v, setV] = useState(0);  // LIVE1: after a re-upload / undo the same link is fetched fresh
  useEffect(() => { setBad(false); }, [uri]);
  const u = uri && v ? `${uri}${uri.includes("?") ? "&" : "?"}r=${v}` : uri;
  const fail = () => setBad(true);
  if (bad) return <Missing uri={uri} alt={alt} style={style} onFixed={() => { setV((n) => n + 1); setBad(false); }} />;
  if (lazy) return <LazyImage uri={u} style={style} testID={testID} alt={alt} fit={fit} onFail={fail} />;
  return <EagerImage key={u || ""} uri={u} style={style} testID={testID} alt={alt} fit={fit} onFail={fail} />;
}

function EagerImage({ uri, style, testID, alt, fit, onFail }: { uri: string | null; style: StyleProp<ImageStyle>; testID?: string; alt?: string; fit: "cover" | "contain"; onFail: () => void }) {
  const blob = useWebBlob(uri, onFail);
  const web = Platform.OS === "web" && uri && needsAuth(uri);
  const source = !uri ? null : web ? (blob ? { uri: blob } : null) : needsAuth(uri) ? { uri, headers: authHeaders() } : { uri };
  return <Image testID={testID} source={source} style={style} contentFit={fit} accessibilityLabel={alt} transition={blob && web ? 0 : 200} onError={web ? undefined : onFail} />;
}

const s = StyleSheet.create({
  wrap: { overflow: "hidden" },
  tile: { alignItems: "center", justifyContent: "center", gap: 6, padding: 8, backgroundColor: "#F3EFE8" },
  staffTile: { backgroundColor: "#F6EDE4", borderWidth: 1, borderColor: "rgba(201,162,39,0.4)" },
  tileText: { fontSize: 13, color: "#5B6676", textAlign: "center" },
  missText: { fontSize: 12, fontWeight: "600", color: "#7A4B0B" },
  reup: { flexDirection: "row", alignItems: "center", gap: 6, minHeight: 44, borderRadius: 999, backgroundColor: "#1F2A37", paddingHorizontal: 14 },
  reupText: { fontSize: 12, fontWeight: "600", color: "#FFFFFF" },
});
