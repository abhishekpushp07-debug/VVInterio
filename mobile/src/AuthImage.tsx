// Staff media (/api/media/...) needs the session; native sends the Bearer header with the
// request, web fetches the bytes with the header and shows a blob URL. Public URLs pass through.
// TST1 REQ-2016: grid images (lazy) load only near the screen, through a shared queue of 6 at a time,
// and a failed picture is retried once after a short pause before a calm placeholder shows.
import { Feather } from "@expo/vector-icons";
import { Image, type ImageStyle } from "expo-image";
import { useEffect, useRef, useState } from "react";
import { Platform, StyleProp, StyleSheet, View } from "react-native";

import { authHeaders, BASE } from "@/src/api";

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

function LazyImage({ uri, style, testID, alt, fit }: { uri: string | null; style: StyleProp<ImageStyle>; testID?: string; alt?: string; fit: "cover" | "contain" }) {
  const { ref, near } = useNear();
  const q = useQueued(uri, near);
  const local = !!uri && webAuth(uri);
  const source = !q.src ? null : local || !uri || !needsAuth(uri) ? { uri: q.src } : { uri: q.src, headers: authHeaders() };
  return (
    <View ref={ref} style={[style as object, s.wrap]} testID={testID ? `${testID}-box` : undefined}>
      {q.failed ? <View style={s.ph} testID={testID ? `${testID}-unavailable` : undefined}><Feather name="image" size={22} color="#A39E96" /></View>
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

function useWebBlob(uri: string | null) {
  const [src, setSrc] = useState<string | null>(() => (uri && cache.get(uri)) || null);
  useEffect(() => {
    if (!uri || Platform.OS !== "web" || !needsAuth(uri)) return undefined;
    const hit = cache.get(uri);
    if (hit) { setSrc(hit); return undefined; }
    let live = true;
    setSrc(null);
    fetchBlob(uri).then((u) => { if (live && u) setSrc(u); });
    return () => { live = false; };
  }, [uri]);
  return src;
}

export function AuthImage({ uri, style, testID, alt, fit = "cover", lazy = false }: { uri: string | null; style: StyleProp<ImageStyle>; testID?: string; alt?: string; fit?: "cover" | "contain"; lazy?: boolean }) {
  if (lazy) return <LazyImage uri={uri} style={style} testID={testID} alt={alt} fit={fit} />;
  return <EagerImage uri={uri} style={style} testID={testID} alt={alt} fit={fit} />;
}

function EagerImage({ uri, style, testID, alt, fit }: { uri: string | null; style: StyleProp<ImageStyle>; testID?: string; alt?: string; fit: "cover" | "contain" }) {
  const blob = useWebBlob(uri);
  const web = Platform.OS === "web" && uri && needsAuth(uri);
  const source = !uri ? null : web ? (blob ? { uri: blob } : null) : needsAuth(uri) ? { uri, headers: authHeaders() } : { uri };
  return <Image testID={testID} source={source} style={style} contentFit={fit} accessibilityLabel={alt} transition={blob && web ? 0 : 200} />;
}

const s = StyleSheet.create({
  wrap: { overflow: "hidden" },
  ph: { position: "absolute", top: 0, left: 0, right: 0, bottom: 0, alignItems: "center", justifyContent: "center", backgroundColor: "#F3EFE8" },
});
