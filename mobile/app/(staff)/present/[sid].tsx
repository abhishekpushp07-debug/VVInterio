import { router, useLocalSearchParams, usePreventRemove } from "expo-router";
import { useCallback, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { Feather } from "@expo/vector-icons";
import { Modal, Pressable, ScrollView, type ScrollViewInstance, Text, useWindowDimensions, View } from "react-native";

import { api, errMsg, setCompleteListener } from "@/src/api";
import { canReadSites, useAuth } from "@/src/auth";
import { clearLevels, popLevel } from "@/src/backstack";
import { BrandMark } from "@/src/brand";
import { HeartHub, Summary3 } from "@/src/p2/heart";
import { Home3 } from "@/src/p2/home";
import { JewelStore, useJewelsOn } from "@/src/p2/jewels";
import { Welcome2 } from "@/src/p2/meeting";
import { InDesign, Inspiration, ScrollCtx } from "@/src/p2/views";
import { DreamPanel } from "@/src/p2/dream";
import { SummaryNotes } from "@/src/p2/notes";
import { NotesButton, noteStep, roomInView, StepNotesSummary } from "@/src/p2/notes2";
import { Screen } from "@/src/screen";
import { HomeStage, type HomeLink, type OpenLink } from "@/src/home/HomeStage";
import { HomeLinkStatus } from "@/src/home/HomeExtras";
import type { State } from "@/src/home/connect";
import { NoteSheet, ShareSheet } from "@/src/sheets";
import { makeStyles } from "@/src/theme";
import { useToast } from "@/src/toast";
import { Banner, Btn, F, IconBtn, Loading, Seg } from "@/src/ui";

// pages/p5/Stage.jsx CHAPTERS — Present 2.0 (PRE1; Colours lives in InDesign; — one plain chapter bar; keys unchanged so the TV and saved sessions follow)
export const CHAPTERS = [
  { key: "welcome", title: "Welcome" }, { key: "flat", title: "Staged" }, { key: "home", title: "Home" }, { key: "indesign", title: "InDesign" },  // HOME H5 REQ-3129–3131 (keys unchanged)
  { key: "inspiration", title: "Inspiration" }, { key: "jewels", title: "Home Jewels" }, { key: "customise", title: "Heart" }, { key: "review", title: "Summary" },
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
  const offset = useRef(0);
  const [sticky, setSticky] = useState<ReactNode | null>(null);
  const [vv, setVv] = useState<any>(null);
  const jw = useJewelsOn();
  const [jroom, setJroom] = useState<string | null>(null);  // "See Home Jewels for <Room>" from Heart  // HJ3: the chapter shows when the web shows it
  const { width } = useWindowDimensions();
  const done = useRef(new Set<string>());
  // HOME H5: the flat model's Home site + the "InDesign in meeting" Owner switch (GET /home1/meetings/{sid}, same as the web)
  const [hm, setHm] = useState<{ home: HomeLink | null; indesign: boolean } | undefined>(undefined);
  const [openLink, setOpenLink] = useState<OpenLink>(null);
  const tvQ = useRef<{ busy: boolean; next: any; space: string | null }>({ busy: false, next: null, space: null });
  const tvHome = useCallback((st: State) => {  // REQ-3140: the TV follows — one PUT in flight, the latest design wins
    const q = tvQ.current; q.space = st.space?.id || null; q.next = { link: st.link, space: st.space?.name || null, title: st.title || null };
    if (q.busy) return;
    const send = () => { const b = q.next; q.next = null; if (!b) { q.busy = false; return; } q.busy = true; api(`/home4/${sid}/tv-state`, { method: "PUT", body: b }).catch(() => {}).finally(send); };
    send();
  }, [sid]);
  // LIVE2 REQ-2646/2647: hardware back / swipe-back / browser back close one open level; at a chapter's top level ask first
  const [asking, setAsking] = useState(false);
  const [leaving, setLeaving] = useState<string | null>(null);
  usePreventRemove(!leaving, () => { if (!popLevel()) setAsking(true); });
  const leave = useCallback((to: string, replace = false) => { clearLevels(); setAsking(false); setLeaving(`${replace ? "r:" : ""}${to}`); }, []);
  useEffect(() => { if (!leaving) return; const to = leaving.replace(/^r:/, "") as any; if (leaving.startsWith("r:")) router.replace(to); else router.dismissTo(to); }, [leaving]);
  useEffect(() => {  // HJ3: "<Room> is complete" after any heart action (once per room per meeting)
    setCompleteListener((c) => { if (done.current.has(c.room_id)) return; done.current.add(c.room_id); toast(c.message, "info"); });
    return () => setCompleteListener(null);
  }, [toast]);  // VVC2: the VV meeting bar and the profile to return to
  const ctx = useMemo(() => ({ setSticky, scrollToView: (v: any) => {
    const sv: any = scroll.current;
    if (!v?.measure || !sv) return;
    (sv.getInnerViewNode ? sv : sv).measure?.((_x: number, _y: number, _w: number, _h: number, _px: number, spy: number) => v.measure((_a: number, _b: number, _c: number, _d: number, _e: number, py: number) => sv.scrollTo({ y: Math.max(0, offset.current + py - spy - 8), animated: true })));
  } }), []);
  const sub = useCallback((body: Record<string, unknown>) => { api(`/present/${sid}`, { method: "PATCH", body }).catch(() => {}); }, [sid]);  // the TV follows tab + space

  useEffect(() => {
    api(`/present/${sid}`).then(async (r) => {
      const fam = await api(`/families/${r.family_id}`, { params: { meeting: true } });
      const m = fam.project_scope ? await api(`/vv/meet/${sid}`).catch(() => null) : null;
      if (r.ended_at) { toast("This meeting has ended"); leave(m ? `/customers/${m.family_id}?project=${m.project}` : `/families/${r.family_id}`, true); return; }
      setVv(m); setP(r); setF(fam);
    }).catch((e) => setErr(errMsg(e)));
    api(`/home1/meetings/${sid}`).then(setHm).catch(() => setHm({ home: null, indesign: false }));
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
  if (!p || !f || film === undefined || hm === undefined) return <Screen testID="present-mode"><Loading /></Screen>;
  const flat = f.flats.find((x: any) => x.unit_id === p.unit_id) || f.flats[0];
  const home = (vv ? `/customers/${vv.family_id}?project=${vv.project}` : `/families/${f.id}`) as any;
  const typed = !!flat?.flat_type;  // older families have a flat type; VV flats don't
  const homeOn = !!(hm.home && flat);
  const chapters = CHAPTERS.filter((c) => (c.key !== "jewels" || jw || p.chapter === "jewels") && (c.key !== "indesign" || hm.indesign || p.chapter === "indesign")
    && (c.key !== "home" || homeOn || p.chapter === "home"));
  const idx = chapters.findIndex((c) => c.key === p.chapter);
  const next = chapters[idx + 1];
  const homePage = p.chapter === "home" && homeOn;
  const step = noteStep(p.chapter, p.sub);
  const noteRoom = () => (step === "homesite" ? (hm.home?.matches || {})[tvQ.current.space || ""] || null : roomInView() || p.focus?.p3_space || jroom || p.focus?.jewel_room || null);
  const openHome = (link: string) => { setOpenLink((o) => ({ link, n: (o?.n || 0) + 1 })); sub({ focus: { home_link: link } }); go("home"); };

  return (
    <Screen testID="present-mode">
      {vv && <View style={s.vvBar} testID="vv-meet-bar">
        <Pressable onPress={() => leave(home)} style={s.vvBack} accessibilityRole="button" accessibilityLabel="Back to profile" testID="vv-meet-back"><Feather name="arrow-left" size={16} color="#FFFFFF" /><Text style={s.vvTitle}>Profile</Text></Pressable>
        <Text style={s.vvName} numberOfLines={2} testID="vv-meet-title">Veena Vatika · {vv.family} · {vv.flat}</Text>
      </View>}
      <View style={s.header} testID="present-header">
        {!vv && <IconBtn name="chevron-left" label="Back to the family" onPress={() => leave(home)} testID="present-back-btn" />}
        <BrandMark size={36} testID="present-brand-mark" />
        {!homePage && <NotesButton sid={sid} step={step} room={noteRoom} />}
        <Text style={s.fam} numberOfLines={1}>{vv ? "Present" : f.name}</Text>
        <IconBtn name="more-horizontal" label="Staff tools" onPress={() => setMenu(!menu)} testID="present-staff-menu" />
        <Btn label="End" onPress={finish} testID="end-meeting-btn" />
      </View>
      {menu && (
        <View style={s.menu} testID="present-staff-menu-content">
          <Btn kind="quiet" icon="share-2" label="Share with the family" onPress={() => { setMenu(false); setSheet("share"); }} testID="present-share" full />
          <Btn kind="quiet" icon="edit-3" label="Meeting note" onPress={() => { setMenu(false); setSheet("note"); }} testID="present-note" full />
          {hm.home?.model_id && <View style={s.homeLink} testID="present-home-link"><Text style={s.eyebrow}>Home link · read only</Text><HomeLinkStatus modelId={hm.home.model_id} /></View>}
        </View>
      )}
      <View style={s.bar}><Seg value={p.chapter} onChange={go} testID="chapter-bar" options={chapters.map((c) => ({ value: c.key, label: c.key === "jewels" && width < 600 ? "Jewels" : c.title }))} /></View>
      {sticky && p.chapter === "inspiration" ? <View style={s.sticky} testID="present-sticky">{sticky}</View> : null}
      <ScrollCtx.Provider value={ctx}>
      {!homePage && <ScrollView ref={scroll} contentContainerStyle={s.body} testID={`chapter-scroll-${p.chapter}`} onScroll={(e) => { offset.current = e.nativeEvent.contentOffset.y; }} scrollEventThrottle={32}>
        {back && p.chapter === "inspiration" && <Btn kind="quiet" icon="arrow-left" label="Back to Heart" onPress={() => { setBack(false); setOrigin(inspo ? { space: inspo.space, cat: inspo.cat } : null); go("customise"); }} testID="back-to-heart" />}
        {p.chapter === "welcome" && <Welcome2 sid={sid} family={f.name} />}
        {p.chapter === "home" && !homeOn && <View style={{ gap: 10 }} testID="chapter-home-none"><Text style={s.big}>Home</Text><Text style={s.muted}>This flat's model has no Home site yet. Add its link on the model page.</Text></View>}
        {p.chapter === "flat" && <Home3 sid={sid} />}
        {p.chapter === "indesign" && <InDesign sid={sid} sub={p.sub} onSub={(k) => sub({ sub: k })} fid={f.id} unitId={p.unit_id} patch={sub} />}
        {p.chapter === "inspiration" && <Inspiration key={inspoKey} sid={sid} init={inspo || { sub: p.sub, space: p.focus?.p3_space }} onSub={(k) => sub({ sub: k })} />}
        {p.chapter === "jewels" && <JewelStore key={jroom || "jw"} sid={sid} initRoom={jroom || p.focus?.jewel_room} onRoom={(room) => sub({ focus: { jewel_room: room, jewel_aisle: null } })} />}
        {p.chapter === "customise" && <HeartHub onOpenHome={homeOn ? openHome : undefined} onReview={() => go("review")} onJewels={jw ? (room) => { setJroom(room); sub({ focus: { jewel_room: room } }); go("jewels"); } : null} sid={sid} canConfirm={canReadSites(user?.role)} older={typed} name={f.name} focus={origin?.space} onScrollTo={(y) => { scroll.current?.scrollTo({ y, animated: false }); setOrigin(null); }} onGo={(k, space, cat) => {
          setInspo({ sub: k, space, cat }); setInspoKey((n) => n + 1); setBack(true); sub({ sub: k, focus: { p3_space: space, p3_cat: cat || null } }); go("inspiration");
        }} />}
        {p.chapter === "review" && <><Summary3 sid={sid} fid={f.id} unitId={flat?.unit_id} family={f.name} staff={canReadSites(user?.role)} /><View style={{ gap: 18, marginTop: 18 }}><DreamPanel sid={sid} /><StepNotesSummary sid={sid} /><SummaryNotes sid={sid} /></View></>}
        {next && <Btn kind="quiet" icon="arrow-right" label={`Next: ${next.title}`} onPress={() => go(next.key)} testID="present-next-btn" full />}
      </ScrollView>}
      {homeOn && <HomeStage key={hm.home!.url} home={hm.home!} sid={sid} openLink={openLink} active={homePage} onState={tvHome}
        notes={step === "homesite" ? <NotesButton sid={sid} step={step} room={noteRoom} /> : null} />}
      </ScrollCtx.Provider>
      <Modal visible={asking} transparent animationType="fade" onRequestClose={() => setAsking(false)}>
        <View style={s.leaveWrap}>
          <View style={s.leaveCard} accessibilityRole="alert" accessibilityLabel="Leave the meeting?" testID="leave-meeting">
            <Text style={s.leaveTitle}>Leave the meeting?</Text>
            <Text style={s.leaveSub}>Everything chosen so far is saved.</Text>
            <View style={s.leaveRow}>
              <Btn kind="quiet" label="Stay" onPress={() => setAsking(false)} testID="leave-meeting-stay" />
              <Btn label="Leave" onPress={() => leave(home)} testID="leave-meeting-leave" />
            </View>
          </View>
        </View>
      </Modal>
      <ShareSheet open={sheet === "share"} onClose={() => setSheet(null)} fid={f.id} unitId={flat?.unit_id} />
      <NoteSheet open={sheet === "note"} onClose={() => setSheet(null)} fid={f.id} unitId={flat?.unit_id} />
      <Modal visible={!!end} transparent animationType="fade" onRequestClose={() => leave(home)}>
        <View style={s.dim}>
          <View style={s.summary} testID="meeting-summary">
            <Text style={s.eyebrow}>Meeting summary</Text>
            <Text style={s.big}>{end?.minutes} min</Text>
            <Text style={s.muted}>Chapters: {(end?.visited || []).map((k: string) => CHAPTERS.find((c) => c.key === k)?.title).join(" · ")}</Text>
            <Text style={s.muted}>Saved to the family timeline.</Text>
            <Btn label={vv ? "Back to profile" : "Back to the family"} onPress={() => { setEnd(null); leave(home); }} testID="summary-done-btn" full />
          </View>
        </View>
      </Modal>
    </Screen>
  );
}

const useStyles = makeStyles((c) => ({
  pad: { padding: 16, gap: 12 },
  header: { flexDirection: "row", alignItems: "center", gap: 8, paddingHorizontal: 12, paddingVertical: 4 },
  fam: { flex: 1, fontFamily: F.serif, fontSize: 22, color: c.onSurface },
  menu: { paddingHorizontal: 16, paddingBottom: 12, gap: 8 },
  vvBar: { height: 56, flexDirection: "row", alignItems: "center", gap: 8, paddingHorizontal: 8, backgroundColor: "#A2384B" },
  vvBack: { minHeight: 44, flexDirection: "row", alignItems: "center", gap: 6, paddingHorizontal: 14, backgroundColor: "rgba(255,255,255,0.16)", borderRadius: 22 },
  vvName: { flex: 1, fontFamily: F.semi, fontSize: 13, lineHeight: 17, color: "#FFFFFF" },
  vvTitle: { flexShrink: 1, fontFamily: F.semi, fontSize: 14, color: "#FFFFFF" },
  leaveWrap: { flex: 1, alignItems: "center", justifyContent: "center", padding: 24, backgroundColor: "rgba(31,42,55,0.4)" },
  leaveCard: { width: "100%", maxWidth: 380, gap: 14, borderRadius: 26, backgroundColor: c.surface, padding: 24 },
  leaveTitle: { fontFamily: F.serif, fontSize: 26, color: c.onSurface },
  leaveSub: { fontFamily: F.sans, fontSize: 14, color: c.muted },
  leaveRow: { flexDirection: "row", justifyContent: "flex-end", gap: 8 },
  sticky: { paddingHorizontal: 12, paddingVertical: 6, backgroundColor: c.surface, borderBottomWidth: 1, borderBottomColor: c.divider },
  bar: { paddingHorizontal: 12, paddingBottom: 4, borderBottomWidth: 1, borderBottomColor: c.divider },
  body: { padding: 16, gap: 20, paddingBottom: 64 },
  dim: { flex: 1, backgroundColor: "rgba(246,241,232,0.75)", alignItems: "center", justifyContent: "center", padding: 24 },
  summary: { width: "100%", maxWidth: 420, backgroundColor: c.surfaceSecondary, borderRadius: 28, padding: 24, gap: 10, borderWidth: 1, borderColor: c.border },
  eyebrow: { fontFamily: F.bold, fontSize: 11, letterSpacing: 1.6, textTransform: "uppercase", color: c.muted },
  big: { fontFamily: F.serif, fontSize: 40, color: c.onSurface },
  muted: { fontFamily: F.sans, fontSize: 14, color: c.muted },
  homeLink: { gap: 6, padding: 12, borderRadius: 18, backgroundColor: c.surfaceSecondary, borderWidth: 1, borderColor: c.border },
}));
