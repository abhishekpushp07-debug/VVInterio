// PRE1 Welcome (resolved walkthrough, Auto walk) + Your home (this flat only, Gallery mode); PRE5 Choose items hub + Confirm + book; Summary.
import { BrandLogo, BrandMark } from "@/src/brand";
import { useCallback, useEffect, useRef, useState } from "react";
import { Linking, Modal, Pressable, Text, useWindowDimensions, View } from "react-native";

import { abs, api, BASE, errMsg, mediaUrl } from "@/src/api";
import { AuthImage } from "@/src/AuthImage";
import { openFile } from "@/src/files";
import { makeStyles } from "@/src/theme";
import { useToast } from "@/src/toast";
import { Banner, Btn, F, Loading, Pill } from "@/src/ui";
import { WebFrame } from "@/src/WebFrame";

// VV-hosted (our own site / *.chatgpt.site walkthroughs) open in the app; anything else in the system browser
const url = (u?: string | null) => (u ? (u.startsWith("/") ? `${BASE}${u}` : u) : "");
const vvHosted = (u: string) => u.startsWith(BASE) || /\.chatgpt\.site\//.test(u) || /vv-interio/.test(u);

// LIVE3: a slim dark bar ABOVE the walkthrough — the VV mark, "project · tower" beside it (one line), "Not loading?" at its right; nothing on the embed
export function Walk({ w, mode, testID, project, tower }: { w: any; mode: "auto" | "gallery"; testID: string; project?: string; tower?: string }) {
  const s = useStyles();
  const [failed, setFailed] = useState(false);
  const [skip, setSkip] = useState(false);
  const [alt, setAlt] = useState(0);
  if (!w) return <Text style={s.muted} testID={`${testID}-none`}>No walkthrough for this flat yet.</Text>;
  const srcs = [...new Set([w[mode], w.gallery, w.auto, w.fallback].filter(Boolean))];
  const src = url(srcs[alt]);
  const next = () => (alt + 1 < srcs.length ? setAlt(alt + 1) : setFailed(true));
  if (skip) return null;
  if (failed || !src) return (
    <View style={{ gap: 8 }} testID={`${testID}-failed`}>
      <Banner tone="amber" text="Walkthrough unavailable — continue" testID={`${testID}-unavailable`} />
      <Btn kind="quiet" label="Continue" onPress={() => setSkip(true)} testID={`${testID}-continue`} />
    </View>
  );
  if (!vvHosted(src)) return <Btn icon="external-link" label={`Open ${w.label || "walkthrough"}`} onPress={() => Linking.openURL(src).catch(() => setFailed(true))} testID={`${testID}-external`} />;
  return (
    <View style={{ gap: 0 }}>
      <View style={s.walkBar} testID={`${testID}-bar`}>
        <BrandMark size={34} testID={`${testID}-bar-logo`} />
        <Text style={s.walkName} numberOfLines={1} testID={`${testID}-bar-name`}>{project || "Welcome"}{tower ? <Text style={s.walkTower}>  · {tower}</Text> : null}</Text>
        <Pressable onPress={next} accessibilityRole="button" style={s.walkTrouble} testID={`${testID}-trouble`}><Text style={s.walkTroubleText}>Not loading?</Text></Pressable>
      </View>
      <View style={[s.frame, { borderTopLeftRadius: 0, borderTopRightRadius: 0 }]} testID={testID}>
        <WebFrame key={src} src={src} title={w.label || "Walkthrough"} testID={`${testID}-web`} onError={next} />
      </View>
    </View>
  );
}

export function Welcome2({ sid, family }: { sid: string; family: string }) {
  const s = useStyles();
  const [d, setD] = useState<any>(null);
  useEffect(() => { api(`/present2/${sid}/welcome`).then(setD).catch(() => setD({})); }, [sid]);
  return (
    <View style={{ gap: 14 }} testID="p2-welcome">
      <View style={{ alignSelf: "flex-end" }} testID="p2-welcome-logo"><BrandLogo height={96} testID="welcome-logo" /></View>
      <Text style={s.hero}>Welcome, {family}</Text>
      {!d ? <Loading /> : <>
        <Text style={s.lead}>{[d.project, d.tower].filter(Boolean).join(" · ")}</Text>
        <Walk w={d.walkthrough} mode="auto" testID="p2-welcome-walk" project={d.project} tower={d.tower} />
      </>}
    </View>
  );
}

export function Home2({ sid, noWalk }: { sid: string; noWalk?: boolean }) {
  const s = useStyles();
  const [d, setD] = useState<any>(null);
  useEffect(() => { api(`/present2/${sid}/home`).then(setD).catch((e) => setD({ error: errMsg(e) })); }, [sid]);
  if (!d) return <Loading />;
  if (d.error) return <Banner tone="red" text={d.error} testID="p2-home-error" />;
  return (
    <View style={{ gap: 14 }} testID="p2-home">
      <Text style={s.hero} testID="p2-home-code">Flat {d.code}</Text>
      <Text style={s.lead} testID="p2-home-line">{[d.tower && `Tower ${d.tower}`, d.floor, d.model].filter(Boolean).join(" · ")}</Text>
      <View style={s.spaces} testID="p2-home-spaces">
        {d.spaces.map((x: any, i: number) => <View key={x.name} style={s.space} testID={`p2-home-space-${i}`}><Text style={s.name}>{x.name}</Text><Text style={s.muted}>{x.size}</Text></View>)}
      </View>
      {!noWalk && <Walk w={d.walkthrough} mode="gallery" testID="p2-home-walk" project={d.project} tower={d.tower} />}
    </View>
  );
}

const STATE: Record<string, [string, "pink" | "neutral" | "red"]> = { picked: ["♥", "pink"], default: ["Default", "neutral"], missing: ["Not chosen", "red"] };

function Tile({ it, name, onOptions, testID }: { it: any; name: string; onOptions?: () => void; testID: string }) {
  const s = useStyles();
  const img = it.img ? abs(it.img) : it.asset_id ? mediaUrl(it.asset_id, "card") : null;
  return (
    <View style={s.tile} testID={testID}>
      <View style={s.tileImg}>{img && it.state !== "missing" ? <AuthImage uri={img} style={{ width: "100%", height: "100%" }} fit="contain" alt={it.title} /> : <Text style={s.muted}>Nothing yet</Text>}</View>
      <View style={{ flex: 1, gap: 4 }}>
        <Text style={s.small}>{name}</Text>
        <Text style={s.name} numberOfLines={1}>{it.state === "missing" ? "Not chosen" : it.title}</Text>
        <Pill label={STATE[it.state]?.[0] || it.state} tone={STATE[it.state]?.[1] || "neutral"} testID={`${testID}-state`} />
        {onOptions && <Btn kind="plain" label="Options" onPress={onOptions} testID={`${testID}-options`} style={{ alignSelf: "flex-start", paddingHorizontal: 0 }} />}
      </View>
    </View>
  );
}

// Fixed column width so a lone card keeps its column (phone 1, tablet 2, wide tablet 3)
const useCol = () => { const { width } = useWindowDimensions(); return { width: width >= 1100 ? "33.333%" : width >= 700 ? "50%" : "100%" } as const; };

const pdf = (sid: string, n: number) => openFile(`/card1/${sid}/versions/${n}/pdf`, `VV-book-v${n}.pdf`);

type HubProps = { sid: string; canConfirm: boolean; onOptions: (sub: string, space: string, cat?: string) => void; focus?: { space?: string; cat?: string } | null; onScrollTo?: (y: number) => void };
export function ChooseHub({ sid, canConfirm, onOptions, focus, onScrollTo }: HubProps) {
  const s = useStyles();
  const col = useCol();
  // Back from Options: once the hub and the origin space have laid out, scroll that space to the top (once)
  const pos = useRef<{ hub?: number; spaces: Record<string, number>; done: boolean }>({ spaces: {}, done: false });
  const tryScroll = () => {
    const p = pos.current; const y = focus?.space ? p.spaces[focus.space] : undefined;
    if (p.done || p.hub === undefined || y === undefined) return;
    p.done = true; onScrollTo?.(p.hub + y);
  };
  const toast = useToast();
  const [d, setD] = useState<any>(null);
  const [sheet, setSheet] = useState(false);
  const [busy, setBusy] = useState(false);
  const load = useCallback(() => api(`/card1/${sid}/hub`).then(setD).catch((e) => setD({ error: errMsg(e) })), [sid]);
  useEffect(() => { load(); }, [load]);
  if (!d) return <Loading testID="hub-loading" />;
  if (d.error) return <View style={{ gap: 12 }}><Banner tone="amber" text={d.error} testID="hub-error" /><Btn kind="quiet" icon="refresh-cw" label="Try again" onPress={() => { setD(null); load(); }} testID="hub-retry" /></View>;
  if (!d.vv) return <Banner tone="amber" text="Choose items appears when the flat has a VV model." testID="hub-no-vv" />;
  const confirm = async () => {
    setBusy(true);
    try { const r = await api(`/card1/${sid}/confirm`, { method: "POST", body: { anyway: true } }); setD(r); setSheet(false); toast(`v${r.version.n} confirmed — the book is ready`); }
    catch (e) { toast(errMsg(e), "error"); } finally { setBusy(false); }
  };
  const v = d.version;
  return (
    <View style={{ gap: 14 }} testID="hub" onLayout={(e) => { pos.current.hub = e.nativeEvent.layout.y; tryScroll(); }}>
      <View style={s.top}>
        {v && <Pill tone={v.changed ? "amber" : "blue"} label={v.changed ? `Changed since v${v.n}` : `v${v.n} confirmed`} testID="hub-version" />}
        <Text style={s.lead} testID="hub-missing">{d.n_missing ? `${d.n_missing} to choose` : "Everything has a pick or a default"}</Text>
      </View>
      <View style={s.actions}>
        {canConfirm && <Btn icon="check" label="Confirm" onPress={() => setSheet(true)} testID="hub-confirm" />}
        {v && <Btn kind="quiet" icon="download" label="Download book (PDF)" onPress={() => pdf(sid, v.n).catch((e) => toast(errMsg(e), "error"))} testID="hub-pdf" />}
      </View>
      {d.spaces.map((sp: any) => (
        <View key={sp.id} style={{ gap: 8 }} testID={`hub-space-${sp.id}`} onLayout={(e) => { pos.current.spaces[sp.id] = e.nativeEvent.layout.y; tryScroll(); }}>
          <Text style={s.title}>{sp.name} <Text style={s.muted}>{sp.size}</Text></Text>
          <View style={s.tiles}>
            {sp.looks?.map((l: any, i: number) => <View key={`l${i}`} style={[s.cell, col]}><Tile it={{ ...l, state: "picked" }} name="Look" testID={`hub-${sp.id}-look-${i}`} /></View>)}
            <View style={[s.cell, col]}><Tile it={sp.pattern} name="Pattern" testID={`hub-${sp.id}-pattern`} onOptions={() => onOptions("pattern", sp.id)} /></View>
            {sp.categories.flatMap((c: any) => (c.items.length ? c.items : [{ state: "missing", title: c.name }]).map((it: any, i: number) => (
              <View key={`${c.id}${i}`} style={[s.cell, col]}><Tile it={it} name={c.name} testID={`hub-${sp.id}-cat-${c.id}-${i}`} onOptions={i === 0 ? () => onOptions("specific", sp.id, c.id) : undefined} /></View>)))}
          </View>
        </View>
      ))}
      <Modal visible={sheet} transparent animationType="slide" onRequestClose={() => setSheet(false)}>
        <View style={s.dim}>
          <View style={s.sheet} testID="hub-confirm-sheet">
            <Text style={s.title}>{d.n_missing ? `${d.n_missing} still to choose` : "Confirm these choices?"}</Text>
            {d.missing.map((m: any) => <Text key={`${m.space}${m.category_id}`} style={s.muted}>{m.space} · {m.category}</Text>)}
            <Btn label={busy ? "Making the book…" : d.n_missing ? "Confirm anyway" : "Confirm"} onPress={confirm} loading={busy} testID="hub-confirm-go" full />
            <Btn kind="quiet" label="Keep choosing" onPress={() => setSheet(false)} testID="hub-keep-choosing" full />
          </View>
        </View>
      </Modal>
    </View>
  );
}

export function Summary2({ sid }: { sid: string }) {
  const s = useStyles();
  const col = useCol();
  const toast = useToast();
  const [sel, setSel] = useState<any[] | null>(null);
  const [hub, setHub] = useState<any>(null);
  const [err, setErr] = useState("");
  useEffect(() => {
    api(`/card1/${sid}/selections`).then((r) => setSel(r.selections)).catch((e) => { setSel([]); setErr(errMsg(e)); });
    api(`/card1/${sid}/hub`).then(setHub).catch((e) => { setHub({}); setErr(errMsg(e)); });
  }, [sid]);
  if (!sel || !hub) return <Loading />;
  const rooms = [...new Set(sel.map((x) => x.room || "Whole home"))];
  return (
    <View style={{ gap: 16 }} testID="p2-summary">
      <Text style={s.hero}>Your picks</Text>
      {!!err && <Banner tone="amber" text={err} testID="p2-summary-error" />}
      {!sel.length && !err && <Text style={s.muted} testID="p2-summary-empty">No picks yet — defaults are used.</Text>}
      {rooms.map((r) => (
        <View key={r} style={{ gap: 8 }} testID={`p2-summary-room-${r}`}>
          <Text style={s.title}>{r}</Text>
          <View style={s.tiles}>{sel.filter((x) => (x.room || "Whole home") === r).map((x) => (
            <View key={x.id} style={[s.cell, col]}><Tile it={{ ...x, state: "picked" }} name={x.category || (x.kind === "pattern" ? "Pattern" : x.kind)} testID={`p2-pick-${x.id}`} /></View>))}</View>
        </View>
      ))}
      {(hub.versions || []).length > 0 && <Text style={s.title}>Your book</Text>}
      {[...(hub.versions || [])].reverse().map((v: any) => (
        <Pressable key={v.n} style={s.ver} onPress={() => pdf(sid, v.n).catch((e) => toast(errMsg(e), "error"))} accessibilityRole="button" testID={`p2-version-${v.n}`}>
          <Text style={s.name}>v{v.n} · {new Date(v.at).toLocaleDateString("en-IN", { day: "numeric", month: "short" })} · {v.pages} pages</Text>
          <Text style={[s.small, { color: "#17628D" }]}>Download book (PDF)</Text>
        </Pressable>
      ))}
    </View>
  );
}

const useStyles = makeStyles((c) => ({
  walkBar: { flexDirection: "row", alignItems: "center", gap: 10, minHeight: 52, backgroundColor: "#1F2A37", borderTopLeftRadius: 22, borderTopRightRadius: 22, paddingHorizontal: 10 },
  walkName: { flex: 1, minWidth: 0, fontFamily: F.serif, fontSize: 18, color: "#FFFFFF" },
  walkTower: { fontFamily: F.sans, fontSize: 13, color: "rgba(255,255,255,0.75)" },
  walkTrouble: { minHeight: 44, justifyContent: "center", borderRadius: 999, backgroundColor: "rgba(255,255,255,0.12)", paddingHorizontal: 12 },
  walkTroubleText: { fontFamily: F.semi, fontSize: 12, color: "rgba(255,255,255,0.85)" },
  hero: { fontFamily: F.serif, fontSize: 36, lineHeight: 40, color: c.onSurface },
  lead: { fontFamily: F.sans, fontSize: 15, color: c.muted },
  title: { fontFamily: F.serif, fontSize: 24, color: c.onSurface },
  name: { fontFamily: F.semi, fontSize: 15, color: c.onSurface },
  muted: { fontFamily: F.sans, fontSize: 13, color: c.muted },
  small: { fontFamily: F.bold, fontSize: 11, letterSpacing: 1.2, textTransform: "uppercase", color: c.muted },
  frame: { height: 460, borderRadius: 22, overflow: "hidden", borderWidth: 1, borderColor: c.border },
  spaces: { flexDirection: "row", flexWrap: "wrap", gap: 10 },
  space: { flexGrow: 1, minWidth: 160, padding: 14, borderRadius: 18, backgroundColor: c.surfaceSecondary, borderWidth: 1, borderColor: c.border, gap: 2 },
  plan: { width: "100%", aspectRatio: 4 / 3, borderRadius: 18, backgroundColor: c.surfaceTertiary },
  top: { flexDirection: "row", flexWrap: "wrap", gap: 10, alignItems: "center" },
  actions: { flexDirection: "row", flexWrap: "wrap", gap: 8 },
  tiles: { flexDirection: "row", flexWrap: "wrap", marginHorizontal: -5 },
  cell: { padding: 5 },
  tile: { flexDirection: "row", gap: 12, padding: 10, borderRadius: 18, backgroundColor: c.surfaceSecondary, borderWidth: 1, borderColor: c.border },
  tileImg: { width: 96, height: 96, borderRadius: 12, backgroundColor: "#F3EFE8", alignItems: "center", justifyContent: "center", overflow: "hidden" },
  dim: { flex: 1, backgroundColor: "rgba(31,42,55,0.3)", justifyContent: "flex-end" },
  sheet: { backgroundColor: c.surface, borderTopLeftRadius: 26, borderTopRightRadius: 26, padding: 20, gap: 10, width: "100%", maxWidth: 520, alignSelf: "center" },
  ver: { minHeight: 56, padding: 14, borderRadius: 18, backgroundColor: c.surfaceSecondary, borderWidth: 1, borderColor: c.border, gap: 2 },
}));
