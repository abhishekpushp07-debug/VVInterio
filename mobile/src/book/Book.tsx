import { Feather } from "@expo/vector-icons";
import * as Clipboard from "expo-clipboard";
import { useCallback, useEffect, useRef, useState, type ReactElement } from "react";
import { FlatList, Linking, Pressable, ScrollView, Text, useWindowDimensions, View } from "react-native";

import { api, BASE, errMsg, mediaUrl } from "@/src/api";
import { AuthImage } from "@/src/AuthImage";
import { openFile } from "@/src/files";
import { makeStyles } from "@/src/theme";
import { useToast } from "@/src/toast";
import { Banner, Btn, F, Loading } from "@/src/ui";

// BOOK1 on the phone: pages/book1/BookChapter.jsx + BookReader.jsx + BookPage.jsx. Paper, serif, large pictures. No prices.
const INK = "#1F1A14", SOFT = "#7A7065", PAPER = "#F7F3EC", LINE = "#C9BBA6";
const img = (id?: string | null) => mediaUrl(id, "large");
const himg = (h: any) => (h?.asset_id ? mediaUrl(h.asset_id, "large") : h?.img || null);

function Pic({ uri, alt, ratio = 4 / 3, contain, testID }: { uri: string | null; alt?: string; ratio?: number; contain?: boolean; testID?: string }) {
  return <View style={{ width: "100%", aspectRatio: ratio, borderRadius: 14, overflow: "hidden", backgroundColor: "#ECE5D9" }}>{uri ? <AuthImage uri={uri} style={{ width: "100%", height: "100%" }} fit={contain ? "contain" : "cover"} alt={alt} testID={testID} /> : null}</View>;
}
const Gentle = ({ note, testID }: { note: string; testID?: string }) => {
  const s = useStyles();
  return <View style={s.gentle} testID={testID}><Text style={s.gentleText}>{note}</Text></View>;
};
const Swatches = ({ sw, big }: { sw: any[]; big?: boolean }) => {
  const s = useStyles();
  return <View style={s.swatches}>{sw.map((x) => <View key={x.hex + x.name} style={s.swatch}><View style={[s.dot, big && s.dotBig, { backgroundColor: x.hex }]} /><Text style={s.small}>{x.name || x.hex}</Text></View>)}</View>;
};
const Head = ({ p }: { p: any }) => {
  const s = useStyles();
  return <View style={{ marginBottom: 16 }}><Text style={s.h2} testID="book-page-title">{p.title}</Text>{(p.size || p.flat_type) ? <Text style={s.small} testID="book-page-sub">{p.size || p.flat_type}</Text> : null}</View>;
};

function Room({ p }: { p: any }) {
  const s = useStyles();
  if (p.empty) return <><Head p={p} /><Gentle note={p.note} testID="book-room-empty" /></>;
  const shown = [...p.hearts, ...(p.pieces || [])];
  const main = p.design ? img(p.design) : himg(shown[0]);
  const rest = p.design ? shown : shown.slice(1);
  return (
    <>
      <Head p={p} />
      <Pic uri={main} alt={p.title} contain={!p.design && p.hearts[0]?.kind === "poster"} testID="book-room-design" />
      {!p.design && p.hearts[0] && <View style={{ marginTop: 12 }}><Text style={s.eyebrow}>You loved</Text><Text style={s.h3} testID="book-room-loved-title">{p.hearts[0].title}</Text></View>}
      {rest.length > 0 && <View style={s.grid2}>{rest.slice(0, 4).map((h: any, i: number) => <View key={i} style={s.half}><Pic uri={himg(h)} alt={h.title} testID={`book-room-pic-${i}`} /></View>)}</View>}
      {p.board ? <View style={{ marginTop: 12 }}><Text style={s.h3}>{p.board}</Text>{p.mood ? <Text style={s.small}>{p.mood}</Text> : null}</View> : null}
      {p.swatches?.length > 0 && <Swatches sw={p.swatches.slice(0, 6)} />}
      {p.materials ? <Text style={s.small}>{p.materials}</Text> : null}
      {p.items?.length > 0 && <View style={{ marginTop: 12 }} testID="book-room-items"><Text style={s.eyebrow}>Chosen</Text>{p.items.slice(0, 6).map((x: string) => <Text key={x} style={s.body}>{x}</Text>)}{p.items.length > 6 && <Text style={s.small}>and {p.items.length - 6} more</Text>}</View>}
    </>
  );
}

function BookPage({ p }: { p: any }) {
  const s = useStyles();
  const k = p.kind;
  return (
    <View style={s.page} testID={`book-page-${p.n}`}>
      {k === "cover" && <View style={{ gap: 12 }}>
        <Text style={s.eyebrow} testID="book-cover-family">{p.family}</Text>
        <Text style={s.h1} testID="book-cover-title">{p.title}</Text>
        <Text style={s.hi}>{p.title_hi}</Text>
        <View style={s.rule} />
        <Text style={s.body}>{p.place}</Text>
        <Text style={s.small}>{[p.style, p.date].filter(Boolean).join(" · ")}</Text>
        <Pic uri={img(p.hero)} alt="Your home" testID="book-cover-hero" />
      </View>}
      {k === "home" && <><Head p={p} />{p.plan ? <Pic uri={img(p.plan)} alt="Your plan" contain /> : <Gentle note="Your plan appears here" />}
        <View testID="book-home-rooms" style={{ marginTop: 12 }}>{p.rooms.map((r: any) => <View key={r.name} style={s.roomRow}><Text style={s.h3}>{r.name}</Text><Text style={s.small}>{r.size}</Text></View>)}</View></>}
      {k === "room" && <Room p={p} />}
      {k === "palette" && <><Head p={p} />{p.swatches.length ? <Swatches sw={p.swatches} big /> : <Gentle note="Your colours appear here once rooms are designed" />}{p.materials.length > 0 && <Text style={[s.small, { marginTop: 16 }]}>{p.materials.join(" · ")}</Text>}</>}
      {k === "loved" && <><Head p={p} />{p.hearts.length ? <View style={s.grid2}>{p.hearts.map((h: any, i: number) => <View key={i} style={s.half} testID={`book-loved-${i}`}><Pic uri={himg(h)} alt={h.title} contain={h.kind === "poster"} /><Text style={s.small} numberOfLines={2}>{h.title}</Text></View>)}</View> : <Gentle note={p.note} testID="book-loved-empty" />}
        {p.more > 0 && <Text style={s.hiSmall} testID="book-loved-more">and {p.more} more you loved</Text>}</>}
      {k === "selections" && <><Text style={s.eyebrow} testID="book-sel-eyebrow">{p.eyebrow}</Text><Head p={p} />
        <View style={s.grid2}>{(p.items || []).map((h: any, i: number) => <View key={i} style={s.half} testID={`book-sel-${i}`}><Pic uri={himg(h)} alt={h.title} contain /><Text style={s.small} numberOfLines={2}>{[h.label, h.title].filter(Boolean).join(" · ")}</Text>{h.details ? <Text style={s.small} numberOfLines={2}>{h.details}</Text> : null}</View>)}</View>
        {!p.items?.length && <Gentle note={p.note || "We'll design this room together next"} />}</>}
      {k === "closing" && <View style={s.closing}><Text style={[s.h1, { textAlign: "center" }]}>{p.title}</Text><Text style={s.small}>{p.contact}</Text></View>}
      {k !== "cover" && <View style={s.foot}><Text style={s.footText}>Your beautiful home as imagined</Text><Text style={s.footText} testID="book-page-number">{p.n} / {p.total}</Text></View>}
    </View>
  );
}

// BOOK2: every page of a draft carries the Draft mark
function DraftMark({ when }: { when: string }) {
  return <View pointerEvents="none" style={{ position: "absolute", top: 0, left: 0, right: 0, bottom: 0, alignItems: "center", justifyContent: "center", overflow: "hidden" }} testID="book-draft-mark">
    <Text style={{ fontFamily: F.serif, fontSize: 110, color: "rgba(122,112,101,0.12)", transform: [{ rotate: "-28deg" }] }}>Draft</Text>
    <Text style={{ position: "absolute", left: 16, bottom: 10, fontFamily: F.semi, fontSize: 10, letterSpacing: 1.8, textTransform: "uppercase", color: SOFT }} testID="book-draft-eyebrow">Draft · {when}</Text>
  </View>;
}

export function Reader({ book }: { book: any }) {
  const s = useStyles();
  const { width, height } = useWindowDimensions();
  const [i, setI] = useState(0);
  const ref = useRef<FlatList>(null);
  const total = book.pages.length;
  const pageW = width;
  const go = (n: number) => { const t = Math.min(total - 1, Math.max(0, n)); ref.current?.scrollToIndex({ index: t, animated: true }); setI(t); };
  return (
    <View style={{ gap: 12 }} testID="book-reader">
      <FlatList ref={ref} data={book.pages} horizontal pagingEnabled showsHorizontalScrollIndicator={false} keyExtractor={(p: any) => String(p.n)}
        getItemLayout={(_, n) => ({ length: pageW, offset: pageW * n, index: n })} style={{ marginHorizontal: -16 }} testID="book-spread"
        onMomentumScrollEnd={(e) => setI(Math.round(e.nativeEvent.contentOffset.x / pageW))}
        renderItem={({ item }) => (
          <ScrollView style={{ width: pageW, maxHeight: Math.max(420, height - 300) }} contentContainerStyle={{ paddingHorizontal: 16, maxWidth: 900, alignSelf: "center", width: "100%" }} nestedScrollEnabled>
            <BookPage p={{ ...item, total }} />
            {book.draft ? <DraftMark when={book.draft} /> : null}
          </ScrollView>
        )} />
      <View style={s.nav}>
        <Pressable onPress={() => go(i - 1)} disabled={i === 0} style={[s.navBtn, i === 0 && { opacity: 0.3 }]} accessibilityRole="button" accessibilityLabel="Previous page" testID="book-prev-btn"><Feather name="chevron-left" size={20} color={INK} /></Pressable>
        <View style={s.dots} accessibilityLabel={`Page ${i + 1} of ${total}`} testID="book-dots">{book.pages.map((_: any, j: number) => <View key={j} style={[s.dotNav, j === i && s.dotNavOn]} testID={`book-dot-${j + 1}${j === i ? "-on" : ""}`} />)}</View>
        <Pressable onPress={() => go(i + 1)} disabled={i === total - 1} style={[s.navBtn, i === total - 1 && { opacity: 0.3 }]} accessibilityRole="button" accessibilityLabel="Next page" testID="book-next-btn"><Feather name="chevron-right" size={20} color={INK} /></Pressable>
      </View>
      <Text style={[s.small, { textAlign: "center" }]} testID="book-page-indicator">{book.pages[i]?.title} · {i + 1} of {total}</Text>
    </View>
  );
}

const shareText = (url: string) => `Your beautiful home as imagined — from VV Interio (private link, valid 7 days): ${url}`;

export function BookChapter({ fid, unitId, ListView }: { fid: string; unitId: string; ListView: () => ReactElement }) {
  const s = useStyles();
  const toast = useToast();
  const [book, setBook] = useState<any>(null);
  const [failed, setFailed] = useState(false);
  const [list, setList] = useState(false);
  const [busy, setBusy] = useState<"" | "pdf" | "share">("");
  const [link, setLink] = useState("");
  const load = useCallback(() => { setFailed(false); setBook(null); api(`/book/families/${fid}`, { params: { unit_id: unitId } }).then(setBook).catch(() => setFailed(true)); }, [fid, unitId]);
  useEffect(() => { load(); }, [load]);
  const pdf = async () => {
    setBusy("pdf");
    try { await openFile(`/book/families/${fid}/pdf?unit_id=${unitId}`, `${book?.family || "Family"} - Your beautiful home.pdf`); }
    catch { toast("The book could not be made. Please try again.", "error"); } finally { setBusy(""); }
  };
  const share = async () => {
    setBusy("share");
    try {
      const r = await api(`/families/${fid}/shares`, { method: "POST", body: { unit_id: unitId } });
      const url = `${BASE}${r.path}`;
      setLink(url);
      await Linking.openURL(`https://wa.me/?text=${encodeURIComponent(shareText(url))}`);
    } catch (e) { toast(errMsg(e, "WhatsApp could not open"), "error"); } finally { setBusy(""); }
  };
  const bar = (
    <View style={s.actions}>
      <Btn kind="quiet" icon={list ? "book-open" : "list"} label={list ? "Book view" : "List view"} onPress={() => setList(!list)} testID={list ? "book-view-btn" : "book-list-view-btn"} />
      <Btn kind="quiet" icon="send" label="Share the book" onPress={share} loading={busy === "share"} testID="book-share-btn" />
      <Btn icon="download" label={busy === "pdf" ? "Making your book…" : "Download PDF"} onPress={pdf} loading={busy === "pdf"} disabled={!book} testID="book-download-btn" />
    </View>
  );
  return (
    <View style={{ gap: 14 }} testID="chapter-book">
      <Text style={s.title} testID="book-title">{book?.title || "Your beautiful home as imagined"}</Text>
      {bar}
      {link ? <View style={s.linkRow} testID="book-share-made"><Text selectable style={[s.small, { flex: 1 }]} testID="book-share-url">{link}</Text><Btn kind="plain" icon="copy" label="Copy" onPress={() => Clipboard.setStringAsync(link).then(() => toast("Link copied"))} testID="book-share-copy" /></View> : null}
      {list ? <ListView /> : failed ? (
        <View style={{ gap: 10 }} testID="book-failed">
          <Banner tone="amber" text="Your book is taking a moment" testID="book-failed-msg" />
          <View style={s.actions}><Btn label="Try again" onPress={load} testID="book-retry-btn" /><Btn kind="quiet" label="See the list" onPress={() => setList(true)} testID="book-see-list-btn" /></View>
        </View>
      ) : !book ? <Loading testID="book-loading" /> : <Reader book={book} />}
    </View>
  );
}

const useStyles = makeStyles(() => ({
  title: { fontFamily: F.serif, fontSize: 30, color: INK },
  actions: { flexDirection: "row", flexWrap: "wrap", gap: 8 },
  linkRow: { flexDirection: "row", alignItems: "center", gap: 8 },
  page: { backgroundColor: PAPER, borderRadius: 8, padding: 20, gap: 4, borderWidth: 1, borderColor: "#E9E1D4" },
  eyebrow: { fontFamily: F.bold, fontSize: 10, letterSpacing: 2, textTransform: "uppercase", color: SOFT },
  h1: { fontFamily: F.serif, fontSize: 40, lineHeight: 42, color: INK },
  h2: { fontFamily: F.serif, fontSize: 34, lineHeight: 36, color: INK },
  h3: { fontFamily: F.serif, fontSize: 20, color: INK },
  hi: { fontSize: 20, color: SOFT },
  hiSmall: { fontFamily: F.serif, fontSize: 17, fontStyle: "italic", color: SOFT, marginTop: 12 },
  body: { fontFamily: F.sans, fontSize: 14, color: INK },
  small: { fontFamily: F.sans, fontSize: 12, color: SOFT },
  rule: { height: 1, width: 64, backgroundColor: LINE },
  gentle: { minHeight: 220, borderRadius: 18, borderWidth: 1, borderStyle: "dashed", borderColor: LINE, alignItems: "center", justifyContent: "center", padding: 20 },
  gentleText: { fontFamily: F.serif, fontSize: 24, fontStyle: "italic", color: SOFT, textAlign: "center" },
  swatches: { flexDirection: "row", flexWrap: "wrap", gap: 12, marginTop: 12 },
  swatch: { flexDirection: "row", alignItems: "center", gap: 8, minWidth: 130 },
  dot: { width: 20, height: 20, borderRadius: 10, borderWidth: 1, borderColor: LINE },
  dotBig: { width: 44, height: 44, borderRadius: 22 },
  grid2: { flexDirection: "row", flexWrap: "wrap", marginHorizontal: -5, marginTop: 10 },
  half: { width: "50%", padding: 5, gap: 4 },
  roomRow: { flexDirection: "row", justifyContent: "space-between", alignItems: "baseline", paddingVertical: 8, borderBottomWidth: 1, borderBottomColor: "#E2D8C8" },
  closing: { minHeight: 320, alignItems: "center", justifyContent: "center", gap: 10 },
  foot: { flexDirection: "row", justifyContent: "space-between", marginTop: 20 },
  footText: { fontFamily: F.semi, fontSize: 9, letterSpacing: 1.6, textTransform: "uppercase", color: SOFT },
  nav: { flexDirection: "row", alignItems: "center", justifyContent: "center", gap: 12 },
  navBtn: { width: 48, height: 48, borderRadius: 24, borderWidth: 1, borderColor: LINE, backgroundColor: PAPER, alignItems: "center", justifyContent: "center" },
  dots: { flexDirection: "row", flexWrap: "wrap", justifyContent: "center", gap: 5, flexShrink: 1, maxWidth: 220 },
  dotNav: { width: 6, height: 6, borderRadius: 3, backgroundColor: LINE },
  dotNavOn: { width: 20, backgroundColor: INK },
}));
