// VVC1 REQ-2075 on the phone: VV → Customers — search name / phone / flat, tower + stage filters, Add customer (duplicate phone → Open).
import { Feather } from "@expo/vector-icons";
import { router, useLocalSearchParams } from "expo-router";
import { useCallback, useEffect, useRef, useState } from "react";
import { FlatList, Pressable, RefreshControl, Text, TextInput, View } from "react-native";

import { api, errMsg } from "@/src/api";
import { useAuth } from "@/src/auth";
import { Screen, TopBar } from "@/src/screen";
import { makeStyles, useTheme } from "@/src/theme";
import { Banner, Btn, F, IconBtn, Pill, Seg } from "@/src/ui";
import { AddCustomer, canCustomers, q as qs, Sheet, StaffTabs } from "@/src/vv/parts";

// APP4b: with no ?project=, find the VV projects that have customers (projects list → /vv/customers per project, 4 at a time; once per session).
// Estimator cannot list projects, so it keeps the server's main project.
const LISTERS = ["Owner", "Consultant", "Front desk", "Designer"];
let found: Promise<{ id: string; name: string; total: number }[]> | null = null;
function vvProjects() {
  return (found ||= (async () => {
    const r = await api("/meetings/projects");
    const ps: any[] = r.projects || r;
    const out: { id: string; name: string; total: number }[] = [];
    for (let i = 0; i < ps.length; i += 4) {
      const got = await Promise.all(ps.slice(i, i + 4).map((p) => api("/vv/customers", { params: { project: p.id } }).then((c) => ({ id: c.project.id, name: c.project.name, total: c.total })).catch(() => null)));
      got.forEach((g) => { if (g && g.total > 0 && !out.some((x) => x.id === g.id)) out.push(g); });
    }
    return out.sort((a, b) => b.total - a.total);
  })().catch(() => { found = null; return []; }));
}

function Row({ c, pid }: { c: any; pid?: string }) {
  const s = useStyles();
  return (
    <Pressable onPress={() => router.push(`/customers/${c.id}${qs(pid)}`)} style={({ pressed }) => [s.card, pressed && { opacity: 0.85 }]} accessibilityRole="button" testID={`vv-customer-${c.id}`}>
      <Text style={s.name} numberOfLines={2}>{c.name}</Text>
      <Text style={s.meta}>{c.phone} · {c.members} member{c.members === 1 ? "" : "s"}</Text>
      <View style={s.pills}>
        {c.flats.map((f: any) => <Pill key={f.unit_id} label={f.name} />)}
        {c.due && <Pill label={c.due} tone={c.due === "Overdue" ? "red" : "amber"} testID={`vv-customer-due-${c.id}`} />}
        <Pill label={c.stage} tone="blue" testID={`vv-customer-stage-${c.id}`} />
      </View>
    </Pressable>
  );
}

export default function Customers() {
  const s = useStyles();
  const { colors } = useTheme();
  const { user } = useAuth();
  const params = useLocalSearchParams<{ project?: string }>();
  const [chosen, setChosen] = useState<string | undefined>(undefined);
  const project = params.project || chosen;
  const [others, setOthers] = useState<{ id: string; name: string; total: number }[] | null>(null);
  const [picker, setPicker] = useState(false);
  const lister = LISTERS.includes(user?.role || "");
  useEffect(() => { if (!params.project && lister) vvProjects().then(setOthers); }, [params.project, lister]);
  const [d, setD] = useState<any>(null);
  const [err, setErr] = useState("");
  const [text, setText] = useState("");
  const [tower, setTower] = useState("");
  const [stage, setStage] = useState("");
  const [more, setMore] = useState(50);
  const [add, setAdd] = useState(false);
  const [refreshing, setRefreshing] = useState(false);
  const seq = useRef(0);
  const load = useCallback(() => { const n = ++seq.current; return api("/vv/customers", { params: { project, q: text, tower, stage } })
    .then((r) => { if (n === seq.current) { setD(r); setMore(50); setErr(""); } }).catch((e) => setErr(errMsg(e))); }, [project, text, tower, stage]);  // only the newest answer counts
  useEffect(() => { const t = setTimeout(load, text ? 250 : 0); return () => clearTimeout(t); }, [load, text]);
  useEffect(() => {  // main project empty → the one VV project with customers, or the picker when there are several
    if (params.project || chosen || !others || !d || d.total > 0) return;
    if (others.length === 1) setChosen(others[0].id); else if (others.length > 1) setPicker(true);
  }, [others, d, params.project, chosen]);
  if (!canCustomers(user?.role)) return <Screen testID="vv-customers"><TopBar title="Families of Veena Vatika" back /><View style={{ padding: 16 }}><Banner tone="neutral" text="Not available for your role" testID="vv-no-access" /></View></Screen>;
  const list = (d?.customers || []).slice(0, more);
  return (
    <Screen testID="vv-customers">
      <TopBar title="Families of Veena Vatika" eyebrow={d ? `${d.total} famil${d.total === 1 ? "y" : "ies"} · ${d.project?.name}` : "Veena Vatika"} back
        right={<View style={{ flexDirection: "row" }}>
          {!params.project && (others?.length || 0) > 1 && <IconBtn name="layers" label="Change project" onPress={() => setPicker(true)} testID="vv-project-picker-open" />}
          {d?.can_edit && <IconBtn name="user-plus" label="Add customer" onPress={() => setAdd(true)} testID="vv-add-customer-open" />}</View>} />
      <FlatList data={list} keyExtractor={(c) => c.id} contentContainerStyle={s.list} keyboardShouldPersistTaps="handled"
        refreshControl={<RefreshControl refreshing={refreshing} onRefresh={async () => { setRefreshing(true); await load(); setRefreshing(false); }} />}
        ListHeaderComponent={<View style={s.head}>
          <StaffTabs active="customers" />
          <View style={s.search}><Feather name="search" size={18} color={colors.muted} />
            <TextInput value={text} onChangeText={setText} placeholder="Name, phone or flat" placeholderTextColor={colors.muted} style={s.searchInput} autoCapitalize="none" accessibilityLabel="Search customers" testID="vv-customers-search" />
            {text ? <IconBtn name="x" label="Clear search" onPress={() => setText("")} testID="vv-customers-search-clear" /> : null}</View>
          {d && <Seg value={tower} onChange={setTower} testID="vv-customers-tower" options={[{ value: "", label: "All towers" }, ...d.towers.map((t: any) => ({ value: t.id, label: t.name }))]} />}
          {d && <Seg value={stage} onChange={setStage} testID="vv-customers-stages" options={[{ value: "", label: "All" }, ...d.stages.map((x: string) => ({ value: x, label: `${x} · ${d.counts[x] ?? 0}` }))]} />}
          {!d?.can_edit && d && <Banner tone="neutral" text="View only" testID="vv-view-only" />}
          {err ? <Banner tone="red" text={err} testID="vv-customers-error" /> : null}
          {d && <Text style={s.meta} testID="vv-customers-shown">{d.shown} shown</Text>}
        </View>}
        renderItem={({ item }) => <Row c={item} pid={project} />}
        ListEmptyComponent={d ? <View style={{ gap: 8 }} testID="vv-customers-empty"><Text style={s.meta}>No customers match.</Text>{d.can_edit && <Btn kind="quiet" label="Add customer" onPress={() => setAdd(true)} testID="vv-customers-empty-add" />}</View> : undefined}
        ListFooterComponent={d && d.shown > more ? <Btn kind="quiet" label={`Show more (${d.shown - more} left)`} onPress={() => setMore(more + 100)} testID="vv-customers-more" /> : undefined}
      />
      {picker && others && <Sheet title="Which project?" sub="Veena Vatika projects with customers" onClose={() => setPicker(false)} testID="vv-project-picker">
        {others.map((o) => <Btn key={o.id} kind={o.id === d?.project?.id ? "primary" : "quiet"} label={`${o.name} · ${o.total}`} onPress={() => { setChosen(o.id); setPicker(false); }} testID={`vv-project-${o.id}`} full />)}
      </Sheet>}
      {add && d && <AddCustomer pid={d.project.id} onClose={() => setAdd(false)} onSaved={(c) => { setAdd(false); router.push(`/customers/${c.id}${qs(project)}`); }} />}
    </Screen>
  );
}

const useStyles = makeStyles((c) => ({
  list: { padding: 16, gap: 10, paddingBottom: 48, width: "100%", maxWidth: 900, alignSelf: "center" },
  head: { gap: 12, marginBottom: 4 },
  search: { flexDirection: "row", alignItems: "center", gap: 8, minHeight: 52, borderRadius: 26, paddingLeft: 16, paddingRight: 4, backgroundColor: c.surfaceSecondary, borderWidth: 1, borderColor: c.border },
  searchInput: { flex: 1, minHeight: 48, fontFamily: F.sans, fontSize: 15, color: c.onSurface },
  card: { minHeight: 64, backgroundColor: c.surfaceSecondary, borderRadius: 20, borderWidth: 1, borderColor: c.border, padding: 14, gap: 4 },
  name: { fontFamily: F.semi, fontSize: 17, color: c.onSurface },
  meta: { fontFamily: F.sans, fontSize: 13, color: c.muted },
  pills: { flexDirection: "row", flexWrap: "wrap", gap: 6, marginTop: 4 },
}));
