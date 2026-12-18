import { router, useLocalSearchParams } from "expo-router";
import { useCallback, useEffect, useRef, useState } from "react";
import { Modal, ScrollView, type ScrollViewInstance, Text, View } from "react-native";

import { api, errMsg } from "@/src/api";
import { canReadSites, useAuth } from "@/src/auth";
import { ChooseHub, Home2, Summary2, Welcome2 } from "@/src/p2/meeting";
import { InDesign, Inspiration } from "@/src/p2/views";
import { Screen } from "@/src/screen";
import { NoteSheet, ShareSheet } from "@/src/sheets";
import { makeStyles } from "@/src/theme";
import { useToast } from "@/src/toast";
import { Banner, Btn, F, IconBtn, Loading, Seg } from "@/src/ui";

// pages/p5/Stage.jsx CHAPTERS — Present 2.0 (PRE1; Colours lives in InDesign; — one plain chapter bar; keys unchanged so the TV and saved sessions follow)
export const CHAPTERS = [
  { key: "welcome", title: "Welcome" }, { key: "flat", title: "Your home" }, { key: "indesign", title: "InDesign" },
  { key: "inspiration", title: "Inspiration" }, { key: "customise", title: "Choose items" }, { key: "review", title: "Summary" },
];

// pages/p5/Present.jsx — light Present on a phone or tablet. No prices anywhere.
export default function Present() {
  const s = useStyles();
  const toast = useToast();
  const { sid } = useLocalSearchParams<{ sid: string }>();
  const [p, setP] = useState<any>(null);
  const [f, setF] = useState<any>(null);
  const [film, setFilm] = useState<any>(undefined);
  const [menu, setMenu] = useState(false);
  const [sheet, setSheet] = useState<"share" | "note" | null>(null);
  const [end, setEnd] = useState<any>(null);
  const [err, setErr] = useState("");
  const { user } = useAuth();
  const [back, setBack] = useState(false);  // PRE5: "Back to Choose items" after an Options deep link
  const [inspo, setInspo] = useState<{ sub?: string; space?: string; cat?: string } | null>(null);
  const [inspoKey, setInspoKey] = useState(0);
  const [origin, setOrigin] = useState<{ space?: string; cat?: string } | null>(null);  // space to scroll back to in Choose items
  const scroll = useRef<ScrollViewInstance>(null);
  const sub = useCallback((body: Record<string, unknown>) => { api(`/present/${sid}`, { method: "PATCH", body }).catch(() => {}); }, [sid]);  // the TV follows tab + space

  useEffect(() => {
    api(`/present/${sid}`).then(async (r) => {
      if (r.ended_at) { toast("This meeting has ended"); router.replace(`/families/${r.family_id}`); return; }
      setP(r);
      setF(await api(`/families/${r.family_id}`, { params: { meeting: true } }));
    }).catch((e) => setErr(errMsg(e)));
    api("/films").then((r) => setFilm(r.films.find((x: any) => x.welcome) || null)).catch(() => setFilm(null));
  }, [sid]); // eslint-disable-line react-hooks/exhaustive-deps

  // Latest tap wins: an older PATCH answering late must never put the bar back on the previous chapter
  const last = useRef(0);
  const go = useCallback(async (chapter: string) => {
    const n = ++last.current;
    setP((x: any) => (x.chapter === chapter ? x : { ...x, chapter }));
    try {
      const r = await api(`/present/${sid}`, { method: "PATCH", body: { chapter } });
      if (n === last.current) setP(r);
    } catch (e) { if (n === last.current) toast(errMsg(e), "error"); }
  }, [sid, toast]);
  const finish = async () => { try { setEnd(await api(`/present/${sid}/end`, { method: "POST" })); } catch (e) { toast(errMsg(e), "error"); } };

  if (err) return <Screen testID="present-mode"><View style={s.pad}><Banner tone="red" text={err} testID="present-error" /><Btn kind="quiet" label="Back" onPress={() => (router.canGoBack() ? router.back() : router.replace("/families"))} testID="present-back" /></View></Screen>;
  if (!p || !f || film === undefined) return <Screen testID="present-mode"><Loading /></Screen>;
  const flat = f.flats.find((x: any) => x.unit_id === p.unit_id) || f.flats[0];
  const idx = CHAPTERS.findIndex((c) => c.key === p.chapter);
  const next = CHAPTERS[idx + 1];

  return (
    <Screen testID="present-mode">
      <View style={s.header} testID="present-header">
        <IconBtn name="chevron-left" label="Back to the family" onPress={() => (router.canGoBack() ? router.back() : router.replace(`/families/${f.id}`))} testID="present-back-btn" />
        <Text style={s.fam} numberOfLines={1}>{f.name}</Text>
        <IconBtn name="more-horizontal" label="Staff tools" onPress={() => setMenu(!menu)} testID="present-staff-menu" />
        <Btn label="End" onPress={finish} testID="end-meeting-btn" />
      </View>
      {menu && (
        <View style={s.menu} testID="present-staff-menu-content">
          <Btn kind="quiet" icon="share-2" label="Share with the family" onPress={() => { setMenu(false); setSheet("share"); }} testID="present-share" full />
          <Btn kind="quiet" icon="edit-3" label="Meeting note" onPress={() => { setMenu(false); setSheet("note"); }} testID="present-note" full />
        </View>
      )}
      <View style={s.bar}><Seg value={p.chapter} onChange={go} testID="chapter-bar" options={CHAPTERS.map((c) => ({ value: c.key, label: c.title }))} /></View>
      <ScrollView ref={scroll} contentContainerStyle={s.body} testID={`chapter-scroll-${p.chapter}`}>
        {back && p.chapter === "inspiration" && <Btn kind="quiet" icon="arrow-left" label="Back to Choose items" onPress={() => { setBack(false); setOrigin(inspo ? { space: inspo.space, cat: inspo.cat } : null); go("customise"); }} testID="back-to-choose" />}
        {p.chapter === "welcome" && <Welcome2 sid={sid} family={f.name} />}
        {p.chapter === "flat" && <Home2 sid={sid} />}
        {p.chapter === "indesign" && <InDesign sid={sid} sub={p.sub} onSub={(k) => sub({ sub: k })} />}
        {p.chapter === "inspiration" && <Inspiration key={inspoKey} sid={sid} init={inspo || { sub: p.sub, space: p.focus?.p3_space }} onSub={(k) => sub({ sub: k })} />}
        {p.chapter === "customise" && <ChooseHub sid={sid} canConfirm={canReadSites(user?.role)} focus={origin} onScrollTo={(y) => { scroll.current?.scrollTo({ y, animated: false }); setOrigin(null); }} onOptions={(k, space, cat) => {
          setInspo({ sub: k, space, cat }); setInspoKey((n) => n + 1); setBack(true); sub({ sub: k, focus: { p3_space: space, p3_cat: cat } }); go("inspiration");
        }} />}
        {p.chapter === "review" && <Summary2 sid={sid} />}
        {next && <Btn kind="quiet" icon="arrow-right" label={`Next: ${next.title}`} onPress={() => go(next.key)} testID="present-next-btn" full />}
      </ScrollView>
      <ShareSheet open={sheet === "share"} onClose={() => setSheet(null)} fid={f.id} unitId={flat?.unit_id} />
      <NoteSheet open={sheet === "note"} onClose={() => setSheet(null)} fid={f.id} unitId={flat?.unit_id} />
      <Modal visible={!!end} transparent animationType="fade" onRequestClose={() => router.replace(`/families/${f.id}`)}>
        <View style={s.dim}>
          <View style={s.summary} testID="meeting-summary">
            <Text style={s.eyebrow}>Meeting summary</Text>
            <Text style={s.big}>{end?.minutes} min</Text>
            <Text style={s.muted}>Chapters: {(end?.visited || []).map((k: string) => CHAPTERS.find((c) => c.key === k)?.title).join(" · ")}</Text>
            <Text style={s.muted}>Saved to the family timeline.</Text>
            <Btn label="Back to the family" onPress={() => { setEnd(null); router.replace(`/families/${f.id}`); }} testID="summary-done-btn" full />
          </View>
        </View>
      </Modal>
    </Screen>
  );
}

const useStyles = makeStyles((c) => ({
  pad: { padding: 16, gap: 12 },
  header: { flexDirection: "row", alignItems: "center", gap: 8, paddingHorizontal: 12, paddingVertical: 8 },
  fam: { flex: 1, fontFamily: F.serif, fontSize: 22, color: c.onSurface },
  menu: { paddingHorizontal: 16, paddingBottom: 12, gap: 8 },
  bar: { paddingHorizontal: 12, paddingBottom: 8, borderBottomWidth: 1, borderBottomColor: c.divider },
  body: { padding: 16, gap: 20, paddingBottom: 64 },
  dim: { flex: 1, backgroundColor: "rgba(246,241,232,0.75)", alignItems: "center", justifyContent: "center", padding: 24 },
  summary: { width: "100%", maxWidth: 420, backgroundColor: c.surfaceSecondary, borderRadius: 28, padding: 24, gap: 10, borderWidth: 1, borderColor: c.border },
  eyebrow: { fontFamily: F.bold, fontSize: 11, letterSpacing: 1.6, textTransform: "uppercase", color: c.muted },
  big: { fontFamily: F.serif, fontSize: 40, color: c.onSurface },
  muted: { fontFamily: F.sans, fontSize: 14, color: c.muted },
}));
