import { useCallback, useEffect, useRef, useState } from "react";
import { Text, TextInput, View } from "react-native";

import { abs, api, mediaUrl } from "@/src/api";
import { makeStyles, useTheme } from "@/src/theme";
import { useToast } from "@/src/toast";
import { Btn, F, Loading, Seg } from "@/src/ui";
import { SeeWholeHome } from "@/src/vibe";
import { ZoomViewer, type ViewItem } from "@/src/ZoomViewer";
import { HEART_FAIL, heartBoard, heartPool, type Fam } from "./hearts";
import { TileGrid } from "./TileGrid";

const PER = 24;
const boardLine = (b: any) => [b.room, b.level_label].filter(Boolean).join(" · ");

// insp1/BoardGallery.jsx: GET /inspiration/boards, room filter (CAT1 names), hearts save to the family (poster payload)
export function BoardGallery({ fam, preset = {}, testID }: { fam: Fam | null; preset?: Record<string, any>; testID: string }) {
  const toast = useToast();
  const [room, setRoom] = useState("");
  const [d, setD] = useState<any>(null);
  const [rows, setRows] = useState<any[]>([]);
  const [open, setOpen] = useState<number | null>(null);
  const params = useCallback((page: number) => {
    const p: Record<string, unknown> = { page, per: PER, family_id: fam?.id, sort: "room_style" };
    if (room) p.room = room; else if (preset.rooms?.length) p.rooms = preset.rooms.join(",");
    if (preset.style) p.style = preset.style; else if (preset.level) p.level = preset.level;
    return p;
  }, [room, fam?.id, preset.rooms, preset.style, preset.level]);
  useEffect(() => { setD(null); api("/inspiration/boards", { params: params(0) }).then((r) => { setD(r); setRows(r.boards); }).catch(() => setD({ boards: [], total: 0, counts: { room: {} } })); }, [params]);
  const more = () => api("/inspiration/boards", { params: params(d.page + 1) }).then((r) => { setD(r); setRows((x) => [...x, ...r.boards]); }).catch(() => {});
  const heart = async (b: any, on: boolean) => {
    if (!fam) return;
    try { await heartBoard(fam, b, on); setRows((x) => x.map((y) => (y.code === b.code ? { ...y, hearted: on } : y))); toast(on ? `Saved to ${fam.name}` : `Removed from ${fam.name}`); }
    catch { toast(HEART_FAIL, "error"); }
  };
  const live: any[] = d?.live?.room || Object.keys(d?.counts?.room || {}).map((v) => ({ value: v, name: v }));
  const views: ViewItem[] = rows.map((b) => ({ key: b.code, uri: mediaUrl(b.asset_id, "large"), title: b.title, meta: `${boardLine(b)} · ${b.code}`, hearted: !!b.hearted, raw: b }));
  return (
    <View style={{ gap: 12 }} testID={testID}>
      <Seg value={room} onChange={setRoom} testID={`${testID}-room`} options={[{ value: "", label: preset.rooms?.length ? "Family rooms" : "All rooms" },
        ...live.filter((r) => d?.counts?.room?.[r.value] != null || r.value === room).map((r) => ({ value: r.value, label: `${r.name} ${d?.counts?.room?.[r.value] ?? ""}`.trim() }))]} />
      {!d ? <Loading /> : (
        <>
          <Text style={{ fontFamily: F.semi, fontSize: 13, color: "#5B6676" }} testID={`${testID}-count`}>{d.total} {d.total === 1 ? "board" : "boards"}</Text>
          <TileGrid testID={`${testID}-grid`} onOpen={setOpen} tiles={rows.map((b) => ({ key: b.code, uri: mediaUrl(b.asset_id, "card"), title: b.title, line: boardLine(b), hearted: !!b.hearted }))} />
          {!rows.length && <Text testID={`${testID}-empty`}>No boards match — try All rooms.</Text>}
          {rows.length < d.total && <Btn kind="quiet" label={`Show more · ${d.total - rows.length} left`} onPress={more} testID={`${testID}-more`} />}
        </>
      )}
      {open !== null && <ZoomViewer items={views} index={open} onClose={() => setOpen(null)} testID="board-viewer" onHeart={fam ? (v, on) => heart(v.raw, on) : undefined}
        extra={(v) => <SeeWholeHome code={v.raw.code} />} />}
    </View>
  );
}

const VIEWS = [{ value: "all", label: "All" }, { value: "boards", label: "Boards" }, { value: "pictures", label: "Pictures" }];
const GROUPS: [string, string][] = [["category", "Category"], ["room", "Room"], ["style", "Style"], ["level", "Level"]];

// pool1/PoolTab.jsx: every approved VV asset not in this flat's Specific; generic source labels only (no place names on the phone)
export function PoolTab({ fam }: { fam: Fam }) {
  const s = useStyles();
  const { colors } = useTheme();
  const toast = useToast();
  const [view, setView] = useState("all");
  const [f, setF] = useState<Record<string, string | undefined>>({});
  const [typed, setTyped] = useState("");
  const [q, setQ] = useState("");
  const [d, setD] = useState<any>(null);
  const [items, setItems] = useState<any[]>([]);
  const [page, setPage] = useState(0);
  const [open, setOpen] = useState<number | null>(null);
  const [preset, setPreset] = useState<any>(null);
  const seq = useRef(0);
  useEffect(() => { const t = setTimeout(() => setQ(typed.trim()), 300); return () => clearTimeout(t); }, [typed]);
  useEffect(() => { api(`/inspiration/present/${fam.id}`, { params: { unit_id: fam.unit_id } }).then((p) => setPreset({ rooms: p.rooms || [], ...(p.style ? { style: p.style } : p.level ? { level: p.level } : {}) })).catch(() => setPreset({ rooms: [] })); }, [fam.id, fam.unit_id]);
  const load = useCallback((pg: number) => {
    if (!fam.unit_id) return setD({ total: 0, counts: {}, category_ids: [], items: [] });
    const n = ++seq.current;
    if (!pg) setD(null);
    api(`/pool/flats/${fam.unit_id}`, { params: { family_id: fam.id, view, page: pg, per: PER, q: q || undefined, ...f } })
      .then((r) => { if (n !== seq.current) return; setD(r); setItems((xs) => (pg ? [...xs, ...r.items] : r.items)); setPage(pg); })
      .catch(() => { if (n === seq.current) setD({ total: 0, counts: {}, category_ids: [], items: [], error: true }); });
  }, [fam.unit_id, fam.id, view, f, q]);
  useEffect(() => { if (view !== "boards") load(0); }, [load, view]);
  const set = (k: string, v: string) => setF((o) => ({ ...o, [k]: o[k] === v ? undefined : v }));
  const heart = async (x: any, on: boolean) => {
    try { await heartPool(fam, x, on); setItems((xs) => xs.map((y) => (y.key === x.key ? { ...y, hearted: on } : y))); toast(on ? `Saved to ${fam.name}` : `Removed from ${fam.name}`); }
    catch { toast(HEART_FAIL, "error"); }
  };
  const catId = (name: string) => d?.category_ids?.find((c: any) => c.name === name)?.id;
  const label = (k: string, v: string) => (k === "level" ? d?.levels?.[v] || v : v);
  const views: ViewItem[] = items.map((x) => ({ key: x.key, uri: abs(x.large), title: x.title, meta: [x.label, x.room, x.level_label].filter(Boolean).join(" · "), credit: x.credit || undefined, hearted: !!x.hearted, raw: x }));
  return (
    <View style={{ gap: 12 }} testID="pool-tab">
      <Seg value={view} onChange={setView} testID="pool-view" options={VIEWS} />
      {view === "boards" ? (preset ? <BoardGallery fam={fam.unit_id ? fam : null} preset={preset} testID="pool-boards" /> : <Loading />) : (
        <>
          <TextInput value={typed} onChangeText={setTyped} placeholder="Search pictures" placeholderTextColor={colors.muted} style={s.search} testID="pool-search" accessibilityLabel="Search pictures" />
          {d && GROUPS.map(([k, l]) => Object.keys(d.counts?.[k] || {}).length > 0 && (
            <View key={k} style={s.chipRow} testID={`pool-chips-${k}`}>
              <Text style={s.chipLabel}>{l}</Text>
              <View style={{ flex: 1 }}>
                <Seg value={f[k] || ""} onChange={(v) => set(k, v)} testID={`pool-chip-${k}`}
                  options={Object.entries(d.counts[k]).map(([v, n]) => ({ value: k === "category" ? catId(v) || v : v, label: `${label(k, v)} ${n}` }))} />
              </View>
            </View>
          ))}
          {!d ? <Loading testID="pool-loading" /> : !items.length ? <Text style={s.muted} testID="pool-empty">Nothing matches these filters.</Text>
            : <TileGrid testID="pool-card" onOpen={setOpen} tiles={items.map((x) => ({ key: x.key, uri: abs(x.thumb), title: x.title, line: [x.label, x.room].filter(Boolean).join(" · "), hearted: !!x.hearted }))} />}
          {d && items.length < d.total && <Btn kind="quiet" label={`Show more · ${d.total - items.length} left`} onPress={() => load(page + 1)} testID="pool-more" />}
        </>
      )}
      {open !== null && <ZoomViewer items={views} index={open} onClose={() => setOpen(null)} testID="pool-viewer" onHeart={(v, on) => heart(v.raw, on)}
        extra={(v) => (v.raw.kind === "board" ? <SeeWholeHome code={v.raw.code} /> : null)} />}
    </View>
  );
}

const useStyles = makeStyles((c) => ({
  search: { minHeight: 48, borderRadius: 24, paddingHorizontal: 16, backgroundColor: c.surfaceSecondary, borderWidth: 1, borderColor: c.border, fontFamily: F.sans, fontSize: 15, color: c.onSurface },
  chipRow: { flexDirection: "row", alignItems: "center", gap: 8 },
  chipLabel: { width: 64, fontFamily: F.bold, fontSize: 10, letterSpacing: 1.2, textTransform: "uppercase", color: c.muted },
  muted: { fontFamily: F.sans, fontSize: 14, color: c.muted, paddingVertical: 24, textAlign: "center" },
}));
