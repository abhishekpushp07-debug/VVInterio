import { Feather } from "@expo/vector-icons";
import { router, useLocalSearchParams } from "expo-router";
import { useEffect, useState } from "react";
import { Pressable, ScrollView, Text, View } from "react-native";

import { api, errMsg } from "@/src/api";
import { canReadSites, useAuth } from "@/src/auth";
import { Screen, TopBar } from "@/src/screen";
import { makeStyles, useTheme } from "@/src/theme";
import { Banner, Card, F, Loading } from "@/src/ui";

type Row = { key: string; title: string; sub?: string; go: () => void; accent?: boolean };

function Rows({ rows, testID }: { rows: Row[]; testID: string }) {
  const s = useStyles();
  const { colors } = useTheme();
  return (
    <View style={{ gap: 8 }} testID={testID}>
      {rows.map((r) => (
        <Pressable key={r.key} onPress={r.go} style={({ pressed }) => [s.row, r.accent && s.accent, pressed && { opacity: 0.85 }]} accessibilityRole="button" accessibilityLabel={r.title} testID={`${testID}-${r.key}`}>
          <View style={{ flex: 1 }}><Text style={s.title}>{r.title}</Text>{r.sub ? <Text style={s.sub}>{r.sub}</Text> : null}</View>
          <Feather name={r.accent ? "image" : "chevron-right"} size={18} color={colors.muted} />
        </Pressable>
      ))}
    </View>
  );
}

// Site photos: Projects → Towers → Flats (GET /meetings/projects, /projects/{sid}/towers, /towers/{tid}/flats) → Specific pictures
export function SitesBrowser({ level }: { level: "projects" | "towers" | "flats" }) {
  const s = useStyles();
  const { id, name } = useLocalSearchParams<{ id?: string; name?: string }>();
  const [rows, setRows] = useState<any[] | null>(null);
  const [err, setErr] = useState("");
  const { user } = useAuth();
  const allowed = canReadSites(user?.role);
  useEffect(() => {
    if (!allowed) return;
    const path = level === "projects" ? "/meetings/projects" : level === "towers" ? `/meetings/projects/${id}/towers` : `/meetings/towers/${id}/flats`;
    api(path).then((r) => setRows(r.projects || r.towers || r.flats || [])).catch((e) => { setErr(errMsg(e)); setRows([]); });
  }, [level, id, allowed]);
  const spec = (kind: string, pid: string, label: string) => router.push({ pathname: "/spec/[kind]/[pid]", params: { kind, pid, label } });
  const list: Row[] = (rows || []).map((x) => level === "projects"
    ? { key: x.id, title: x.name, go: () => router.push({ pathname: "/sites/[id]", params: { id: x.id, name: x.name } }) }
    : level === "towers" ? { key: x.id, title: `Tower ${x.name.replace(/^Tower\s+/i, "")}`, go: () => router.push({ pathname: "/sites/tower/[id]", params: { id: x.id, name: `${name} · ${x.name}` } }) }
      : { key: x.unit_id, title: x.label, sub: x.family?.name ? "Has a family" : undefined, go: () => spec("flat", x.unit_id, x.label) });
  const top: Row[] = level === "towers" && id !== "personal-homes" ? [{ key: "place", title: "Pictures for the whole project", sub: "Shows in every tower and flat", accent: true, go: () => spec("project", id!, name || "Project") }]
    : level === "flats" ? [{ key: "place", title: "Pictures for the whole tower", sub: "Shows in every flat of this tower", accent: true, go: () => spec("tower", id!, name || "Tower") }] : [];
  if (!allowed) return <NotForRole />;
  return (
    <Screen testID={`sites-${level}`}>
      <TopBar title={level === "projects" ? "Site photos" : name || ""} eyebrow={level === "projects" ? "Projects" : level === "towers" ? "Towers" : "Flats"} back />
      <ScrollView contentContainerStyle={s.body}>
        {err ? <Banner tone="red" text={err} testID="sites-error" /> : null}
        {top.length > 0 && <Rows rows={top} testID="sites-place" />}
        {!rows ? <Loading /> : rows.length ? <Rows rows={list} testID={`sites-${level}-list`} /> : <Text style={s.sub} testID="sites-empty">Nothing here yet.</Text>}
      </ScrollView>
    </Screen>
  );
}

// REQ-1523: a calm note instead of the backend's 403 banner
export function NotForRole({ title = "Site photos", note = "Site photos are for the Owner, Designers, Consultants and Front desk." }: { title?: string; note?: string }) {
  const s = useStyles();
  return (
    <Screen testID="sites-not-for-role">
      <TopBar title={title} back />
      <View style={s.body}><Card testID="sites-not-available"><Text style={s.title}>Not available for your role</Text><Text style={s.sub}>{note}</Text></Card></View>
    </Screen>
  );
}

const useStyles = makeStyles((c) => ({
  body: { padding: 16, gap: 14, paddingBottom: 48 },
  row: { minHeight: 60, flexDirection: "row", alignItems: "center", gap: 12, paddingHorizontal: 16, paddingVertical: 10, borderRadius: 18, backgroundColor: c.surfaceSecondary, borderWidth: 1, borderColor: c.border },
  accent: { backgroundColor: c.brandSecondary },
  title: { fontFamily: F.semi, fontSize: 16, color: c.onSurface },
  sub: { fontFamily: F.sans, fontSize: 12, color: c.muted },
}));
