// HJ3 Home Jewels on the phone (present2/JewelStore.jsx): room chips + Whole home, hero "Little things that make <Room> yours",
// aisles as horizontal rows ("Goes with your pattern" first), Grid toggle, filter chips as bottom-sheet menus, viewer with
// title · description · credit (±3 prefetch), ♥ = CARD1 kind `jewel` (several per room, 10 s Undo), "Your jewels" tray. No prices.
import { useCallback, useContext, useEffect, useMemo, useRef, useState } from "react";
import { Pressable, ScrollView, Text, useWindowDimensions, View } from "react-native";

import { abs, api, errMsg } from "@/src/api";
import { AuthImage } from "@/src/AuthImage";
import { makeStyles } from "@/src/theme";
import { useToast } from "@/src/toast";
import { Btn, F, Loading, Seg } from "@/src/ui";
import { Chip, Sheet } from "@/src/vv/parts";
import { ZoomViewer } from "@/src/ZoomViewer";
import { Crumbs, useBackLevel } from "@/src/backstack";
import { setRoomInView } from "./notes2";
import { CatBar, ScrollCtx } from "./views";
import { CardTile, HeartSheet, type Card, type Hearts } from "./cards";

const FILTERS: [string, string][] = [["style", "Style"], ["material", "Material"], ["colours", "Colour"], ["placement", "Placement"], ["size", "Size"]];
const has = (c: any, k: string, v: string) => (Array.isArray(c[k]) ? c[k].includes(v) : c[k] === v);
const vals = (items: any[], k: string) => [...new Set(items.flatMap((c) => (Array.isArray(c[k]) ? c[k] : c[k] ? [c[k]] : [])))].sort() as string[];
const slug = (v: string) => v.toLowerCase().replace(/[^a-z0-9]+/g, "-");
let on: Promise<boolean> | null = null;
export const jewelsOn = () => (on ||= api("/hj3/settings").then((r) => !!r.show_chapter).catch(() => { on = null; return false; }));
export function useJewelsOn() { const [v, setV] = useState(false); useEffect(() => { jewelsOn().then(setV); }, []); return v; }
const cache = new Map<string, any>();

function Filters({ items, f, setF }: { items: any[]; f: Record<string, string>; setF: (f: Record<string, string>) => void }) {
  const s = useStyles();
  const [open, setOpen] = useState<string | null>(null);
  const k = FILTERS.find(([x]) => x === open);
  return <View style={s.row} testID="jewels-filters">
    {FILTERS.map(([key, label]) => <Chip key={key} label={f[key] ? f[key][0].toUpperCase() + f[key].slice(1) : label} on={!!f[key]} onPress={() => setOpen(key)} testID={`jewels-filter-${key}`} />)}
    {Object.values(f).some(Boolean) && <Btn kind="plain" icon="x" label="Clear" onPress={() => setF({})} testID="jewels-clear" />}
    {k && <Sheet title={k[1]} onClose={() => setOpen(null)} testID={`jewels-filter-menu-${k[0]}`}>
      {vals(items, k[0]).map((v) => <Btn key={v} kind={f[k[0]] === v ? "primary" : "quiet"} label={v[0].toUpperCase() + v.slice(1)} onPress={() => { setF({ ...f, [k[0]]: v }); setOpen(null); }} testID={`jewels-filter-${k[0]}-${slug(v)}`} full />)}
      {f[k[0]] && <Btn kind="plain" label={`Any ${k[1].toLowerCase()}`} onPress={() => { const { [k[0]]: _, ...rest } = f; setF(rest); setOpen(null); }} testID={`jewels-filter-${k[0]}-any`} full />}
    </Sheet>}
  </View>;
}

export function JewelStore({ sid, initRoom, onRoom }: { sid: string; initRoom?: string | null; onRoom?: (room: string) => void }) {
  const s = useStyles();
  const toast = useToast();
  const { width } = useWindowDimensions();
  const tablet = width >= 768;
  const cardW = tablet ? 290 : Math.max(180, Math.round((width - 48) / 2));  // phone ≥ 172 pt, tablet ≥ 286 pt
  const [room, setRoom] = useState<string | null>(initRoom || null);
  const [d, setD] = useState<any>(cache.get(`${sid}:${room || ""}`) || null);
  const [hearts, setHearts] = useState<Hearts>(d?.hearts || {});
  const [f, setF] = useState<Record<string, string>>({});
  const [grid, setGrid] = useState(false);
  const [view, setView] = useState<{ list: any[]; i: number } | null>(null);
  const filtered = Object.values(f).some(Boolean);
  const [all, setAll] = useState<string | null>(null);  // LIVE3: "Show all (N)" → that category as a grid
  const [only, setOnly] = useState<string | null>(null);  // LIVE3: a category chip → just that row
  const sc = useContext(ScrollCtx);
  const rowRefs = useRef<Record<string, any>>({});
  const backFromAll = () => { const k = all; setAll(null); setTimeout(() => k && sc?.scrollToView(rowRefs.current[k]), 60); };
  useBackLevel(!!all, backFromAll);
  useBackLevel(!!only, () => setOnly(null));
  useBackLevel(grid, () => setGrid(false));  // LIVE2: back leaves the grid, then the filter
  useBackLevel(filtered, () => setF({}));
  const [sheet, setSheet] = useState<any>(null);
  const load = useCallback(() => api(`/hj3/${sid}/store`, { params: { room: room || undefined } })
    .then((r) => { cache.set(`${sid}:${room || ""}`, r); setD(r); setHearts(r.hearts || {}); })
    .catch((e) => setD({ rooms: [], items: [], aisles: [], goes: [], message: errMsg(e) })), [sid, room]);
  useEffect(() => { load(); }, [load]);
  const items = useMemo(() => (d?.items || []).filter((c: any) => Object.entries(f).every(([k, v]) => !v || has(c, k, v))), [d, f]);
  if (!d) return <Loading testID="jewels-loading" />;
  const cur = d.room || "whole";
  const by = Object.fromEntries(items.map((c: any) => [c.key, c]));
  const goes = (d.goes || []).map((k: string) => by[k]).filter(Boolean);
  const aisles = [...(goes.length ? [{ key: "goes", name: "Goes with your pattern", cards: goes }] : []), ...(d.aisles || []).map((a: any) => ({ ...a, cards: a.keys.map((k: string) => by[k]).filter(Boolean) })).filter((a: any) => a.cards.length)];
  const mine = Object.entries(hearts).filter(([k, h]) => k.startsWith("jewel:") && h.rooms.includes(d.room)).map(([k]) => (d.items || []).find((c: any) => c.key === k)).filter(Boolean);
  const chipOf = (c: any) => (hearts[c.key] ? `♥ ${hearts[c.key].chip}` : null);
  const open = (c: any, list: any[]) => setView({ list, i: Math.max(0, list.findIndex((x) => x.key === c.key)) });
  const done = (r: any, msg: string) => { setHearts(r.hearts); toast(msg, "info", { label: "Undo", onPress: () => api(`/card1/${sid}/undo`, { method: "POST", body: { undo_id: r.undo_id } }).then((u) => setHearts(u.hearts)).catch((e) => toast(errMsg(e), "error")) }); };
  const save = async (c: any, sel: Record<string, unknown>) => { const r = await api(`/card1/${sid}/heart`, { method: "POST", body: { key: c.key, kind: "jewel", title: c.title, asset_id: c.asset_id, img: c.large, source: "Home Jewels", ...sel } }); setSheet(null); done(r, `♥ ${c.title}`); };
  const remove = async (c: any) => { try { const r = await api(`/card1/${sid}/unheart`, { method: "POST", body: { key: c.key } }); setSheet(null); done(r, "Removed"); } catch (e) { toast(errMsg(e), "error"); } };
  const pick = (id: string) => { setRoomInView(id); setRoom(id); setF({}); onRoom?.(id); };
  const tile = (c: any, list: any[], t: string) => <CardTile c={{ ...c, look_ok: false } as Card} chip={chipOf(c)} hearted={!!hearts[c.key]} onOpen={() => open(c, list)} onInfo={() => open(c, list)} onHeart={() => setSheet(c)} testID={t} w={tablet ? 960 : 480} />;
  return <View style={{ gap: 20 }} testID="chapter-jewels">
    {(grid || filtered) && <Crumbs testID="jewels-crumbs" onBack={() => (grid ? setGrid(false) : setF({}))} items={[
      { label: "Home Jewels", onPress: () => { setGrid(false); setF({}); } },
      { label: d.room_name || (d.room ? "Room" : "Whole home"), onPress: () => { setGrid(false); setF({}); } },
      ...(filtered ? [{ label: Object.values(f).filter(Boolean).join(" · "), onPress: grid ? () => setGrid(false) : undefined }] : []),
      ...(grid ? [{ label: "Grid" }] : [])]} />}
    <Seg value={cur} onChange={pick} testID="jewels-rooms" options={[...d.rooms.map((r: any) => ({ value: r.id, label: r.name })), { value: "whole", label: "Whole home" }]} />
    {d.message ? <Text style={s.note} testID="jewels-message">{d.message}</Text> : null}
    {d.hero && <View style={[s.hero, { height: tablet ? 360 : 280 }]} testID="jewels-hero">
      <AuthImage uri={abs(d.hero.large)} style={{ width: "100%", height: "100%" }} alt={d.hero.title} />
      <View style={s.heroShade} pointerEvents="none"><Text style={[s.heroLine, tablet && { fontSize: 40 }]} testID="jewels-hero-line">{d.room ? `Little things that make ${d.room_name} yours` : "Little things that make your home yours"}</Text></View>
    </View>}
    {!d.items?.length && !d.message && <Text style={s.empty} testID="jewels-empty">No jewels for this room yet</Text>}
    {d.items?.length > 0 && <View style={s.row}><View style={{ flex: 1 }}><Filters items={d.items} f={f} setF={setF} /></View>
      <Btn kind="quiet" icon={grid ? "list" : "grid"} label={grid ? "Aisles" : "Grid"} onPress={() => setGrid(!grid)} testID="jewels-grid-toggle" /></View>}
    {d.items?.length > 0 && !items.length && <View style={s.row} testID="jewels-nomatch"><Text style={s.body}>Nothing matches —</Text><Btn kind="plain" label="Clear filters" onPress={() => setF({})} testID="jewels-nomatch-clear" /></View>}
    {!grid && !all && aisles.length > 1 && <CatBar prefix="jewels" items={aisles.map((a: any) => ({ id: a.key, name: a.name, count: a.cards.length }))} active={only} onPick={(k) => setOnly(only === k ? null : k)} />}
    {all && aisles.find((a: any) => a.key === all) ? (() => { const a = aisles.find((x: any) => x.key === all); return <View style={{ gap: 12 }} testID="jewels-showall">
      <Crumbs testID="jewels-showall-crumbs" onBack={backFromAll} items={[{ label: "Home Jewels", onPress: backFromAll }, { label: a.name }]} />
      <View style={s.grid} testID="jewels-showall-grid">{a.cards.map((c: any) => <View key={c.key} style={{ width: tablet ? "33.333%" : "50%", padding: 6 }}>{tile(c, a.cards, `jewel-all-${c.id}`)}</View>)}</View>
    </View>; })()
    : grid ? <View style={s.grid} testID="jewels-grid">{items.map((c: any) => <View key={c.key} style={{ width: tablet ? "33.333%" : "50%", padding: 6 }}>{tile(c, items, `jewel-grid-${c.id}`)}</View>)}</View>
      : aisles.filter((a: any) => !only || a.key === only).map((a: any) => <View key={a.key} ref={(v) => { rowRefs.current[a.key] = v; }} style={{ gap: 10 }} testID={`jewels-aisle-${a.key}`}>
        <View style={[s.row, { justifyContent: "space-between" }]}><Text style={[s.aisle, { flexShrink: 1 }]}>{a.name} <Text style={s.small}>{a.cards.length}</Text></Text>
          <Btn kind="plain" label={`Show all (${a.cards.length})`} onPress={() => setAll(a.key)} testID={`jewels-showall-${a.key}`} /></View>
        <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ gap: 12, paddingRight: 16 }}>
          {a.cards.map((c: any) => <View key={c.key} style={{ width: cardW }} testID={`jewel-${a.key}-${c.id}`}>{tile(c, a.cards, `jewel-${a.key}-${c.id}-card`)}</View>)}
        </ScrollView></View>)}
    {d.room && <View style={s.tray} testID="jewels-tray">
      <Text style={s.trayText} testID="jewels-tray-count">Your jewels · {mine.length}</Text>
      {mine.length ? <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ gap: 8 }}>
        {mine.map((c: any) => <Pressable key={c.key} onPress={() => open(c, mine)} style={s.trayPic} accessibilityRole="button" accessibilityLabel={`Open ${c.title}`} testID={`jewels-tray-${c.id}`}>
          <AuthImage uri={abs(c.img)} style={{ width: "100%", height: "100%" }} alt={c.title} /></Pressable>)}
      </ScrollView> : <Text style={[s.small, { flex: 1 }]}>Tap ♥ on a jewel to add it to {d.room_name}</Text>}
    </View>}
    {view && <ZoomViewer items={view.list.map((c: any) => ({ key: c.key, uri: abs(c.large), title: c.title, sub: c.description, credit: c.credit, hearted: !!hearts[c.key], raw: c }))} index={view.i}
      onClose={() => setView(null)} onHeart={(x) => { setView(null); setSheet(x.raw); }} testID="jewel-viewer" />}
    {sheet && <HeartSheet c={{ ...sheet, look_ok: false }} spaces={d.rooms} current={d.room} saved={hearts[sheet.key]} onSave={(sel) => save(sheet, sel)} onRemove={() => remove(sheet)} onClose={() => setSheet(null)} />}
  </View>;
}

const useStyles = makeStyles((c) => ({
  row: { flexDirection: "row", flexWrap: "wrap", alignItems: "center", gap: 8 },
  note: { fontFamily: F.sans, fontSize: 14, color: c.onSurface, backgroundColor: c.surfaceSecondary, borderRadius: 18, padding: 16 },
  hero: { width: "100%", borderRadius: 28, overflow: "hidden", backgroundColor: "#EFE9E0" },
  heroShade: { position: "absolute", left: 0, right: 0, bottom: 0, padding: 20, paddingTop: 48, backgroundColor: "rgba(0,0,0,0.38)" },
  heroLine: { fontFamily: F.serif, fontSize: 30, lineHeight: 36, color: "#FFFFFF" },
  empty: { fontFamily: F.serif, fontSize: 24, color: c.muted },
  body: { fontFamily: F.sans, fontSize: 16, color: c.muted },
  aisle: { fontFamily: F.serif, fontSize: 24, color: c.onSurface },
  small: { fontFamily: F.sans, fontSize: 13, color: c.muted },
  grid: { flexDirection: "row", flexWrap: "wrap", marginHorizontal: -6 },
  tray: { flexDirection: "row", alignItems: "center", gap: 12, borderRadius: 28, borderWidth: 1, borderColor: c.border, backgroundColor: c.surfaceSecondary, paddingHorizontal: 16, paddingVertical: 8, minHeight: 60 },
  trayText: { fontFamily: F.semi, fontSize: 14, color: c.onSurface, flexShrink: 0 },
  trayPic: { width: 44, height: 44, borderRadius: 22, overflow: "hidden", backgroundColor: "#EFE9E0" },
}));
