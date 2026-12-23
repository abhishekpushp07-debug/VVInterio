import { useEffect, useState } from "react";
import { ScrollView, Text, View } from "react-native";

import { ftin } from "@/src/format";
import { abs, api, errMsg, mediaUrl, picUri } from "@/src/api";
import { AuthImage } from "@/src/AuthImage";
import { makeStyles } from "@/src/theme";
import { Banner, Btn, Card, F, Loading, Pill, Seg, ToggleRow, type Tone } from "@/src/ui";
import { VibeCard, vibeBestAll } from "@/src/vibe";

// pages/p6/InDesignChapter.jsx (SIM2 Designs + FM2b-R "Room by room") with components/space/Space.jsx (SPACE1).
// Never asks for prices (no `prices=true`) and never renders a price field.
const SPACE_TONE: Record<string, Tone> = { blue: "blue", amber: "amber", red: "red" };
type Layers = { sizes: boolean; spacing: boolean };
const sketch = (o: any, l: Layers) => abs(l.sizes || l.spacing ? `${o.sketch}?sizes=${+l.sizes}&spacing=${+l.spacing}` : o.sketch);

export const Palette = ({ colors = [] }: { colors?: string[] }) => {
  const s = useStyles();
  return <View style={s.palette}>{colors.map((c) => <View key={c} style={[s.dot, { backgroundColor: c }]} />)}</View>;
};

function StyleCard({ st, open, onOpen, vibe }: { st: any; open: boolean; onOpen: () => void; vibe?: any }) {
  const s = useStyles();
  const cover = st.hero ? picUri(st.hero, "card") : mediaUrl(st.rooms?.[0]?.cover?.products?.[0], "card");
  return (
    <Card testID={`style-card-${st.style_id}`} style={st.chosen ? s.chosen : undefined}>
      <AuthImage uri={cover} style={s.hero} alt={st.name} />
      <View style={s.rowWrap}>
        {st.label ? <Pill label={st.label} tone="neutral" /> : null}
        {st.chosen && <Pill label="Chosen" tone="pink" testID={`style-chosen-${st.style_id}`} />}
        {!st.prepared && <Pill label="Being prepared" tone="amber" testID={`style-preparing-${st.style_id}`} />}
        {st.fit?.badge && <Pill label={st.fit.badge} tone={st.fit.fits ? "blue" : "amber"} testID={`style-fit-${st.style_id}`} />}
      </View>
      <Text style={s.title}>{st.name}</Text>
      <Text style={s.muted} numberOfLines={2}>{st.story?.[0]}</Text>
      {(st.fit?.lines || []).slice(0, 2).map((l: string) => <Text key={l} style={s.warn}>{l}</Text>)}
      <Palette colors={st.palette} />
      <VibeCard v={vibe} testID={`design-vibe-best-${st.style_id}`} />
      {st.prepared && <Btn kind="quiet" label={open ? "Hide the look" : "See the look for my flat"} onPress={onOpen} testID={`style-look-${st.style_id}`} />}
      {open && st.rooms.map((r: any) => (
        <View key={r.room_id} style={s.tourRoom} testID={`tour-room-${r.room_id}`}>
          <AuthImage uri={r.picture ? picUri(r.picture, "card") : mediaUrl(r.cover?.products?.[0], "card")} style={s.roomPic} alt={r.name} />
          <Text style={s.roomName}>{r.name} <Text style={s.muted}>{ftin(r.L)} × {ftin(r.W)}</Text></Text>
          {r.retained ? <Text style={s.muted}>Yours (retained): {r.retained}</Text> : null}
          {(r.items || []).map((i: any) => <Text key={i.slot} style={s.item}>· {i.title} <Text style={s.muted}>({i.slot})</Text></Text>)}
        </View>
      ))}
    </Card>
  );
}

function SpaceNote({ o, l }: { o: any; l: Layers }) {
  const s = useStyles();
  const sp = o.space;
  if (!sp || !(l.sizes || l.spacing)) return null;
  return (
    <View style={s.note} testID={`fit-space-${o.id}`}>
      {l.spacing && <Pill label={sp.status} tone={SPACE_TONE[sp.colour] || "neutral"} testID={`fit-space-${o.id}-status`} />}
      {l.spacing && <Text style={s.small} testID={`fit-space-${o.id}-summary`}>Floor {sp.built_sqft} sq ft · free {sp.free_sqft} sq ft ({sp.free_pct}%){sp.narrowest ? ` · narrowest ${sp.narrowest.gap} (${sp.narrowest.gap_mm} mm), needs ${sp.narrowest.need}` : ""}</Text>}
      {l.sizes && (sp.items || []).map((it: any) => <Text key={it.name} style={s.small}><Text style={s.bold}>{it.name}</Text> · {it.size} · {it.size_mm}</Text>)}
    </View>
  );
}

function RoomByRoom({ fit }: { fit: any }) {
  const s = useStyles();
  const [l, setL] = useState<Layers>({ sizes: false, spacing: false });
  return (
    <View style={{ gap: 16 }} testID="fit-view">
      <View testID="space-toggles">
        <ToggleRow label="Product sizes" value={l.sizes} onChange={(v) => setL({ ...l, sizes: v })} testID="space-toggle-sizes" />
        <ToggleRow label="Spacing" value={l.spacing} onChange={(v) => setL({ ...l, spacing: v })} testID="space-toggle-spacing" />
      </View>
      {fit.rooms.map((r: any) => (
        <View key={r.room_id} style={{ gap: 10 }} testID={`fit-room-${r.room_id}`}>
          <Text style={s.title}>{r.name} <Text style={s.muted}>{r.size}</Text></Text>
          {r.categories.map((c: any) => (
            <View key={c.category} style={{ gap: 6 }}>
              <Text style={s.cat}>{c.label || c.category}</Text>
              <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ gap: 10 }}>
                {c.options.map((o: any) => {
                  const pic = !(l.sizes || l.spacing) && o.picture ? picUri(o.picture, "card") : sketch(o, l);
                  return (
                    <View key={o.id} style={s.opt} testID={`fit-opt-${o.id}`}>
                      <AuthImage uri={pic} style={s.optPic} fit={o.picture && !(l.sizes || l.spacing) ? "cover" : "contain"} alt={o.caption} />
                      <View style={s.optBody}>
                        <Text style={s.eyebrow}>{o.level_label} · #{o.n}</Text>
                        <Text style={s.caption} testID={`fit-opt-${o.id}-caption`}>{o.caption}</Text>
                        {["VV visualisation", "Similar look"].includes(o.source) && !(l.sizes || l.spacing) && <Text style={s.small}>{o.source === "Similar look" ? "Similar look — sized for your room" : o.source}</Text>}
                        <SpaceNote o={o} l={l} />
                      </View>
                    </View>
                  );
                })}
              </ScrollView>
            </View>
          ))}
        </View>
      ))}
    </View>
  );
}

export function DesignsChapter({ fid, unitId }: { fid: string; unitId?: string }) {
  const s = useStyles();
  const [theme, setTheme] = useState("minimal");
  const [mode, setMode] = useState("all");
  const [d, setD] = useState<any>(null);
  const [fit, setFit] = useState<any>(null);
  const [open, setOpen] = useState<string | null>(null);
  const [err, setErr] = useState("");
  const [best, setBest] = useState<Record<string, any>>({});
  useEffect(() => { vibeBestAll().then(setBest); }, []);
  useEffect(() => {
    if (!unitId) return;
    setD(null); setErr("");
    api(`/families/${fid}/indesign`, { params: { theme, unit_id: unitId } }).then(setD).catch((e) => setErr(errMsg(e)));
    api(`/families/${fid}/fit`, { params: { theme, unit_id: unitId } }).then(setFit).catch(() => setFit({ has_sizes: false }));
  }, [fid, unitId, theme]);
  if (!unitId) return <Banner tone="amber" text="This chapter builds on the family's flat. Add their home first." testID="chapter-indesign-no-flat" />;
  if (err) return <Banner tone="red" text={err} testID="indesign-error" />;
  if (!d) return <Loading />;
  const made = new Set((fit?.made_for_flat || []).map((m: any) => m.style_id));
  const styles = [...d.styles].sort((a: any, b: any) => (made.has(b.style_id) ? 1 : 0) - (made.has(a.style_id) ? 1 : 0));
  return (
    <View style={{ gap: 14 }} testID="chapter-indesign">
      <Seg value={mode} onChange={setMode} testID="indesign-mode" options={[{ value: "all", label: "Designs" }, ...(fit?.has_sizes ? [{ value: "fit", label: "Room by room" }] : [])]} />
      <Seg value={theme} onChange={(t) => { setTheme(t); setOpen(null); }} testID="indesign-tabs" options={d.categories.map((c: any) => ({ value: c.code, label: c.label }))} />
      {d.preparing && <Banner tone="blue" text="Getting designs ready…" testID="designs-preparing" />}
      {fit && !fit.has_sizes && fit.hint ? <Text style={s.muted} testID="fit-staff-hint">Staff only: {fit.hint}</Text> : null}
      {mode === "fit" && fit?.has_sizes ? <RoomByRoom fit={fit} />
        : styles.map((st: any) => <StyleCard key={st.style_id} st={st} vibe={best[st.style_id]} open={open === st.style_id} onOpen={() => setOpen(open === st.style_id ? null : st.style_id)} />)}
    </View>
  );
}

const useStyles = makeStyles((c) => ({
  rowWrap: { flexDirection: "row", flexWrap: "wrap", gap: 6 },
  chosen: { borderColor: c.selectedEdge, borderWidth: 2 },
  hero: { width: "100%", aspectRatio: 4 / 3, borderRadius: 16, backgroundColor: c.surfaceTertiary },
  title: { fontFamily: F.serif, fontSize: 24, color: c.onSurface },
  muted: { fontFamily: F.sans, fontSize: 13, color: c.muted },
  warn: { fontFamily: F.semi, fontSize: 12, color: c.warning },
  palette: { flexDirection: "row", gap: 6 },
  dot: { width: 18, height: 18, borderRadius: 9, borderWidth: 1, borderColor: c.border },
  tourRoom: { gap: 4, borderTopWidth: 1, borderTopColor: c.divider, paddingTop: 10 },
  roomPic: { width: "100%", aspectRatio: 16 / 10, borderRadius: 14, backgroundColor: c.surfaceTertiary },
  roomName: { fontFamily: F.semi, fontSize: 15, color: c.onSurface },
  item: { fontFamily: F.sans, fontSize: 14, color: c.onSurfaceSecondary },
  cat: { fontFamily: F.semi, fontSize: 14, color: c.onSurfaceSecondary },
  opt: { width: 250, backgroundColor: c.surfaceSecondary, borderRadius: 18, borderWidth: 1, borderColor: c.border, overflow: "hidden" },
  optPic: { width: 250, height: 180, backgroundColor: "#FBF8F3" },
  optBody: { padding: 12, gap: 6 },
  eyebrow: { fontFamily: F.bold, fontSize: 11, letterSpacing: 1.2, textTransform: "uppercase", color: c.brassText },
  caption: { fontFamily: F.semi, fontSize: 14, color: c.onSurface, lineHeight: 19 },
  note: { gap: 4, borderTopWidth: 1, borderTopColor: c.divider, paddingTop: 8 },
  small: { fontFamily: F.sans, fontSize: 12, color: c.muted, lineHeight: 17 },
  bold: { fontFamily: F.semi, color: c.onSurfaceSecondary },
}));
