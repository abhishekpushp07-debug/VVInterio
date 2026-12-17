import { router, useFocusEffect, useLocalSearchParams } from "expo-router";
import { useCallback, useState } from "react";
import { RefreshControl, ScrollView, Text, View } from "react-native";

import { api, errMsg } from "@/src/api";
import { canMoney, canQuote, useAuth } from "@/src/auth";
import { STATUS_TONE, startPresent } from "@/src/family";
import { DesignsSection } from "@/src/profile/Designs";
import { DocsSection } from "@/src/profile/Documents";
import { HomeSection, homeTitle, type Home } from "@/src/profile/Home";
import { MeasureSection } from "@/src/profile/Measurements";
import { MoneySection } from "@/src/profile/Money";
import { QuoteSection } from "@/src/profile/Quotation";
import { TimelineSection } from "@/src/profile/Timeline";
import { Screen, TopBar } from "@/src/screen";
import { NoteSheet, ShareSheet } from "@/src/sheets";
import { makeStyles, useTheme } from "@/src/theme";
import { useToast } from "@/src/toast";
import { Banner, Btn, F, Loading, Pill, Seg } from "@/src/ui";

// pages/p5/Families.jsx FamilyProfile → one screen with section tabs (SectionNav on the web)
export default function FamilyProfile() {
  const s = useStyles();
  const { colors } = useTheme();
  const toast = useToast();
  const { id } = useLocalSearchParams<{ id: string }>();
  const { user } = useAuth();
  const money = canMoney(user?.role);
  const quote = canQuote(user?.role);
  const [f, setF] = useState<any>(null);
  const [homes, setHomes] = useState<Home[]>([]);
  const [err, setErr] = useState("");
  const [tab, setTab] = useState("home");
  const [sheet, setSheet] = useState<"share" | "note" | null>(null);
  const [focusKey, setFocusKey] = useState(0);
  const [refreshing, setRefreshing] = useState(false);

  const load = useCallback(async () => {
    try {
      const [fam, h] = await Promise.all([api(`/families/${id}`), api(`/cus/families/${id}/homes`).catch(() => ({ homes: [] }))]);
      setF(fam); setHomes(h.homes); setErr("");
    } catch (e) { setErr(errMsg(e)); }
  }, [id]);
  useFocusEffect(useCallback(() => { load(); setFocusKey((k) => k + 1); }, [load]));

  if (!f) return <Screen testID="family-profile"><TopBar title="Family" back />{err ? <View style={{ padding: 16 }}><Banner tone="red" text={err} testID="family-error" /></View> : <Loading />}</Screen>;

  const main = homes[0];
  const unitId = f.flats[0]?.unit_id;
  const homeLine = main ? [homeTitle(main), main.society, main.plan_name].filter(Boolean).join(" · ") : "No home yet";
  const tabs = [["home", "Home & rooms"], ["measure", "Measurements"], ["docs", "Documents"], ["designs", "Designs"],
    ...(quote ? [["quotation", "Quotation"]] : []), ...(money ? [["money", "Deal & payments"]] : []), ["timeline", "Timeline"]];
  const refresh = async () => { setRefreshing(true); await load(); setFocusKey((k) => k + 1); setRefreshing(false); };

  return (
    <Screen testID="family-profile">
      <TopBar title={f.name} eyebrow={`Families · ${f.ref}`} back testID="family-title" />
      <ScrollView contentContainerStyle={s.body} keyboardShouldPersistTaps="handled" stickyHeaderIndices={[1]}
        refreshControl={<RefreshControl refreshing={refreshing} onRefresh={refresh} tintColor={colors.brandPrimary} />}>
        <View style={s.header} testID="profile-header">
          <View style={s.metaRow}>
            {f.family.mobile ? <Pill label={f.family.mobile} tone="neutral" testID="family-phone" /> : null}
            <Pill label={f.status} tone={STATUS_TONE[f.status]} testID="profile-status" />
            {f.archived && <Pill label="Archived" tone="neutral" />}
          </View>
          <Text style={s.homeLine} testID="profile-home-line">{homeLine}</Text>
          <Btn icon="monitor" label="Present" onPress={() => startPresent(f, toast)} testID="start-present-btn" full />
          <View style={s.actions}>
            <Btn kind="quiet" icon="film" label="Films & walkthroughs" onPress={() => router.push(`/families/${id}/films`)} testID="family-films-btn" style={s.action} />
            <Btn kind="quiet" icon="share-2" label="Share with the family" onPress={() => setSheet("share")} testID="family-share-btn" style={s.action} />
            <Btn kind="quiet" icon="edit-3" label="Meeting note" onPress={() => setSheet("note")} testID="family-note-btn" style={s.action} />
          </View>
        </View>
        <View style={s.tabs}><Seg value={tab} onChange={setTab} testID="profile-nav" options={tabs.map(([value, label]) => ({ value, label }))} /></View>
        <View style={s.section} testID={`profile-sec-${tab}`}>
          {tab === "home" && <HomeSection homes={homes} />}
          {tab === "measure" && <MeasureSection fid={f.id} homes={homes} reloadHomes={load} focusKey={focusKey} />}
          {tab === "docs" && <DocsSection key={focusKey} fid={f.id} />}
          {tab === "designs" && <DesignsSection fid={f.id} unitId={unitId} money={money} />}
          {tab === "quotation" && quote && <QuoteSection fid={f.id} />}
          {tab === "money" && money && <MoneySection fid={f.id} />}
          {tab === "timeline" && <TimelineSection fid={f.id} unitId={unitId} timeline={f.timeline || []} money={money} onDone={load} />}
        </View>
      </ScrollView>
      <ShareSheet open={sheet === "share"} onClose={() => setSheet(null)} fid={f.id} unitId={unitId} />
      <NoteSheet open={sheet === "note"} onClose={() => setSheet(null)} fid={f.id} unitId={unitId} onSaved={load} />
    </Screen>
  );
}

const useStyles = makeStyles((c) => ({
  body: { paddingBottom: 64 },
  header: { padding: 16, gap: 12 },
  metaRow: { flexDirection: "row", flexWrap: "wrap", gap: 8 },
  homeLine: { fontFamily: F.semi, fontSize: 15, color: c.onSurfaceSecondary },
  actions: { flexDirection: "row", flexWrap: "wrap", gap: 8 },
  action: { flexGrow: 1 },
  tabs: { paddingHorizontal: 16, paddingVertical: 8, backgroundColor: c.surface, borderBottomWidth: 1, borderBottomColor: c.divider },
  section: { padding: 16, gap: 12 },
}));
