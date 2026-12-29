// HOME H5 — a hearted Home design on the Heart page / Summary (present2/home/HomeExtras.jsx): colour chips, "Finishes (N)"
// with swatches, Open in Home. No prices. Plus the read-only Home link status for staff (pages/vv/homeLink.jsx; editing stays on the web).
import { Feather } from "@expo/vector-icons";
import { useEffect, useState } from "react";
import { Pressable, Text, View } from "react-native";

import { api, mediaUrl } from "@/src/api";
import { AuthImage } from "@/src/AuthImage";
import { useBackLevel } from "@/src/backstack";
import { makeStyles } from "@/src/theme";
import { F } from "@/src/ui";
import { Sheet } from "@/src/vv/parts";

export function Chips({ colours, max = 8, testID }: { colours?: any[]; max?: number; testID?: string }) {
  const s = useStyles();
  if (!colours?.length) return null;
  return <View style={s.chips} testID={testID}>{colours.slice(0, max).map((c, i) => <View key={`${c.hex}${i}`} style={[s.dot, { backgroundColor: c.hex }]}
    accessibilityLabel={[c.part, c.name].filter(Boolean).join(" · ")} />)}</View>;
}

export function HomeExtras({ it, t, openHome }: { it: any; t: string; openHome?: ((link: string) => void) | null }) {
  const s = useStyles();
  const [open, setOpen] = useState(false);
  useBackLevel(open, () => setOpen(false));
  const h = it.home || {};
  const fin: any[] = h.finishes || [];
  return <View style={s.row} testID={`${t}-home`}>
    <Chips colours={h.colours} testID={`${t}-colours`} />
    {fin.length > 0 && <Pressable onPress={() => setOpen(true)} accessibilityRole="button" style={s.link} testID={`${t}-finishes`}>
      <Feather name="layers" size={14} color="#5B6573" /><Text style={s.linkText}>Finishes ({fin.length})</Text></Pressable>}
    {h.link && openHome && <Pressable onPress={() => openHome(h.link)} accessibilityRole="button" style={s.link} testID={`${t}-open-home`}>
      <Feather name="home" size={14} color="#17628D" /><Text style={[s.linkText, { color: "#17628D" }]}>Open in Home</Text></Pressable>}
    {open && <Sheet title="Colours & finishes" sub={[it.title, it.room].filter(Boolean).join(" · ")} onClose={() => setOpen(false)} testID={`${t}-finishes-sheet`}>
      {fin.map((f, i) => <View key={i} style={s.fin} testID={`${t}-finish-${i}`}>
        {f.swatch_asset ? <AuthImage uri={mediaUrl(f.swatch_asset, "card")} style={s.sw} alt={f.finish} /> : <View style={[s.sw, { backgroundColor: f.hex || "#EEEEEE" }]} />}
        <View style={{ flex: 1, minWidth: 0 }}><Text style={s.where}>{f.where}</Text><Text style={s.finish}>{f.finish}</Text></View></View>)}
    </Sheet>}
  </View>;
}

// REQ-3145: the flat model's Home link, read only (GET /vv/models/{id}/home-link)
export function HomeLinkStatus({ modelId }: { modelId: string }) {
  const s = useStyles();
  const [d, setD] = useState<any>(undefined);
  useEffect(() => { api(`/vv/models/${modelId}/home-link`).then(setD).catch(() => setD(null)); }, [modelId]);
  if (d === undefined) return <Text style={s.muted}>Checking the Home link…</Text>;
  const l = d?.link;
  if (!l) return <Text style={s.muted} testID="home-link-status-none">No Home link for this model yet — add it on the model page on the web.</Text>;
  const c = l.check || {};
  const names: Record<string, string> = Object.fromEntries((d.model_spaces || []).map((x: any) => [x.id, x.name]));
  return <View style={{ gap: 6 }} testID="home-link-status">
    <Text style={s.finish} numberOfLines={2} selectable testID="home-link-status-url">{l.url}</Text>
    <Text style={s.muted} testID="home-link-status-state">{c.framable === false ? "This site can't open inside the meeting" : c.connected ? `Connected · ${(c.spaces || []).length} spaces` : "Shows in the meeting, not connected yet — hearts will ask for a screenshot"}
      {l.inherited ? ` · from tower ${l.tower_name || ""}` : ""}</Text>
    {(c.spaces || []).map((x: any) => <Text key={x.id} style={s.muted} numberOfLines={1}>{x.name} → {x.match ? names[x.match] || "matched" : "not matched"}</Text>)}
    <Text style={s.muted}>Edit the link on the model page on the web.</Text>
  </View>;
}

const useStyles = makeStyles(() => ({
  row: { flexDirection: "row", flexWrap: "wrap", alignItems: "center", gap: 6 },
  chips: { flexDirection: "row", gap: 4, alignItems: "center" },
  dot: { width: 16, height: 16, borderRadius: 8, borderWidth: 1, borderColor: "rgba(0,0,0,0.1)" },
  link: { minHeight: 36, flexDirection: "row", alignItems: "center", gap: 4, paddingHorizontal: 6 },
  linkText: { fontFamily: F.semi, fontSize: 12, color: "#5B6573" },
  fin: { flexDirection: "row", alignItems: "center", gap: 12, padding: 10, borderRadius: 16, backgroundColor: "rgba(255,255,255,0.7)" },
  sw: { width: 64, height: 48, borderRadius: 12, borderWidth: 1, borderColor: "rgba(0,0,0,0.08)" },
  where: { fontFamily: F.semi, fontSize: 11, letterSpacing: 1.2, textTransform: "uppercase", color: "#8A8276" },
  finish: { fontFamily: F.sans, fontSize: 14, color: "#1F2A37" },
  muted: { fontFamily: F.sans, fontSize: 13, color: "#5B6573" },
}));
