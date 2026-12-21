import { Feather } from "@expo/vector-icons";
import { router } from "expo-router";
import { useCallback, useEffect, useState } from "react";
import { FlatList, Pressable, RefreshControl, Text, TextInput, View } from "react-native";
import Animated, { FadeInDown } from "react-native-reanimated";

import { api, errMsg } from "@/src/api";
import { canEditSites, canLibrary, canMoney, canReadSites, useAuth } from "@/src/auth";
import { STATUS_TONE, startPresent } from "@/src/family";
import { BrandLogo } from "@/src/brand";
import { Screen, TopBar } from "@/src/screen";
import { canCustomers, StaffTabs } from "@/src/vv/parts";
import { makeStyles, useTheme } from "@/src/theme";
import { useToast } from "@/src/toast";
import { Banner, Btn, F, IconBtn, Pill, Seg, ToggleRow } from "@/src/ui";

type Fam = { id: string; ref: string; name: string; phone: string; city: string; status: string; flats: string[]; home?: { label: string; society?: string } | null; demo?: boolean };
type List = { families: Fam[]; statuses: string[]; counts: Record<string, number> };

function FamilyCard({ f, paid, index }: { f: Fam; paid?: string; index: number }) {
  const s = useStyles();
  const toast = useToast();
  const home = f.home ? `${f.home.label}${f.home.society ? ` · ${f.home.society}` : ""}${f.flats.length > 1 ? ` · +${f.flats.length - 1} more` : ""}` : "No home yet";
  return (
    <Animated.View entering={FadeInDown.delay(Math.min(index, 8) * 40)} style={s.card} testID={`family-card-${f.ref}`}>
      <Pressable testID={`family-row-${f.ref}`} accessibilityRole="button" onPress={() => router.push(`/families/${f.id}`)} style={({ pressed }) => [s.cardMain, pressed && { opacity: 0.85 }]}>
        <View style={s.cardTop}>
          <Text style={s.ref}>{f.ref}</Text>
          {f.demo && <Pill label="Demo" tone="neutral" />}
          <View style={{ flex: 1 }} />
          <Pill label={f.status} tone={STATUS_TONE[f.status]} testID={`family-status-${f.ref}`} />
        </View>
        <Text style={s.name} numberOfLines={2}>{f.name}</Text>
        <Text style={s.meta}>{f.phone} · {f.city || "—"}</Text>
        <Text style={s.home} testID={`family-home-${f.ref}`}>{home}</Text>
        {paid ? <Text style={s.paid} testID={`family-paid-${f.ref}`}>{paid}</Text> : null}
      </Pressable>
      <View style={s.cardFoot}>
        <Btn kind="plain" icon="monitor" label="Present" testID={`family-present-${f.ref}`} onPress={() => startPresent(f, toast)} />
      </View>
    </Animated.View>
  );
}

export default function Families() {
  const s = useStyles();
  const { colors } = useTheme();
  const { user, logout } = useAuth();
  const [d, setD] = useState<List | null>(null);
  const [err, setErr] = useState("");
  const [q, setQ] = useState("");
  const [status, setStatus] = useState("");
  const [archived, setArchived] = useState(false);
  const [paid, setPaid] = useState<Record<string, { label: string }>>({});
  const [menu, setMenu] = useState(false);
  const [refreshing, setRefreshing] = useState(false);

  const load = useCallback(async () => {
    try {
      setD(await api("/families", { params: { q, status: status || undefined, archived } }));
      setErr("");
    } catch (e) { setErr(errMsg(e)); }
  }, [q, status, archived]);
  useEffect(() => { const t = setTimeout(load, q ? 300 : 0); return () => clearTimeout(t); }, [load, q]);
  // money summary only for Owner / Consultant — exactly as the web
  useEffect(() => { if (canMoney(user?.role)) api("/cus2/summary").then((r) => setPaid(r.families)).catch(() => {}); }, [user?.role]);

  const refresh = async () => { setRefreshing(true); await load(); setRefreshing(false); };
  const right = <IconBtn name={menu ? "x" : "menu"} label="Menu" onPress={() => setMenu(!menu)} testID="families-menu-btn" />;

  return (
    <Screen testID="families-page">
      <TopBar title="Families" eyebrow={`${user?.name} · ${user?.role_label || user?.role}`} right={right} testID="families-title" />
      {menu && (
        <View style={s.menu} testID="families-menu">
          {canEditSites(user?.role) && <Btn kind="quiet" icon="aperture" label="Site camera" testID="menu-camera-btn" onPress={() => { setMenu(false); router.push("/camera"); }} full />}
          {canReadSites(user?.role) && <Btn kind="quiet" icon="camera" label="Site photos" testID="menu-sites-btn" onPress={() => { setMenu(false); router.push("/sites"); }} full />}
          {canLibrary(user?.role) && <Btn kind="quiet" icon="star" label="Studio · Home Jewels" testID="menu-home-jewels-btn" onPress={() => { setMenu(false); router.push("/studio/home-jewels" as any); }} full />}
          {canLibrary(user?.role) && <Btn kind="quiet" icon="film" label="Films & walkthroughs library" testID="menu-library-btn" onPress={() => { setMenu(false); router.push("/library"); }} full />}
          <Btn kind="quiet" icon="log-out" label="Sign out" testID="menu-signout-btn" onPress={async () => { await logout(); router.replace("/signin"); }} full />
        </View>
      )}
      <FlatList
        data={d?.families || []}
        keyExtractor={(f) => f.id}
        contentContainerStyle={s.list}
        keyboardShouldPersistTaps="handled"
        refreshControl={<RefreshControl refreshing={refreshing} onRefresh={refresh} tintColor={colors.brandPrimary} />}
        ListHeaderComponent={
          <View style={s.head}>
            <BrandLogo height={80} testID="home-logo" />
            {canCustomers(user?.role) && <StaffTabs active="families" />}
            <View style={s.search}>
              <Feather name="search" size={18} color={colors.muted} />
              <TextInput testID="families-search" value={q} onChangeText={setQ} placeholder="Search name, phone, flat (e.g. C-1102)" placeholderTextColor={colors.muted}
                style={s.searchInput} autoCapitalize="none" returnKeyType="search" accessibilityLabel="Search families" />
              {q ? <IconBtn name="x" label="Clear search" onPress={() => setQ("")} testID="families-search-clear" /> : null}
            </View>
            {d && <Seg value={status} onChange={setStatus} testID="families-status"
              options={[{ value: "", label: "All" }, ...d.statuses.map((x) => ({ value: x, label: `${x} · ${d.counts[x] ?? 0}` }))]} />}
            <ToggleRow label="Show archived" value={archived} onChange={setArchived} testID="families-archived-toggle" />
            {err ? <Banner tone="red" text={err} testID="families-error" /> : null}
          </View>
        }
        renderItem={({ item, index }) => <FamilyCard f={item} index={index} paid={paid[item.id]?.label} />}
        ListEmptyComponent={d ? <Text style={s.empty} testID="families-empty">{q ? "No family matches that search." : "No families yet."}</Text> : undefined}
      />
    </Screen>
  );
}

const useStyles = makeStyles((c) => ({
  list: { padding: 16, gap: 12, paddingBottom: 48 },
  head: { gap: 12, marginBottom: 4 },
  menu: { padding: 16, gap: 10, borderBottomWidth: 1, borderBottomColor: c.divider, backgroundColor: c.surfaceSecondary },
  search: { flexDirection: "row", alignItems: "center", gap: 8, minHeight: 52, borderRadius: 26, paddingLeft: 16, paddingRight: 4, backgroundColor: c.surfaceSecondary, borderWidth: 1, borderColor: c.border },
  searchInput: { flex: 1, minHeight: 48, fontFamily: F.sans, fontSize: 15, color: c.onSurface },
  card: { backgroundColor: c.surfaceSecondary, borderRadius: 22, borderWidth: 1, borderColor: c.border, overflow: "hidden" },
  cardMain: { padding: 16, gap: 4 },
  cardTop: { flexDirection: "row", alignItems: "center", gap: 8 },
  ref: { fontFamily: F.mono, fontSize: 12, color: c.brassText },
  name: { fontFamily: F.serif, fontSize: 26, color: c.onSurface },
  meta: { fontFamily: F.sans, fontSize: 13, color: c.muted },
  home: { fontFamily: F.semi, fontSize: 14, color: c.onSurfaceSecondary },
  paid: { fontFamily: F.semi, fontSize: 13, color: c.info },
  cardFoot: { flexDirection: "row", justifyContent: "flex-end", borderTopWidth: 1, borderTopColor: c.divider, paddingHorizontal: 4 },
  empty: { fontFamily: F.sans, fontSize: 14, color: c.muted, padding: 16 },
}));
