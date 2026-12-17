import { Feather } from "@expo/vector-icons";
import { router } from "expo-router";
import { Pressable, Text, View } from "react-native";

import { mediaUrl } from "@/src/api";
import { AuthImage } from "@/src/AuthImage";
import { isFilm, setPlayable, type Playable } from "@/src/family";
import { makeStyles, useTheme } from "@/src/theme";
import { F, Pill } from "@/src/ui";

export type MediaCard = { key: string; title: string; meta: string; thumb?: string | null; play: Playable; badge?: string };

const ytId = (u?: string) => (u || "").match(/(?:v=|youtu\.be\/|embed\/)([\w-]{11})/)?.[1];

// /families/{fid}/your-flat → films + tours; /fm1/library → items
export const fromYourFlat = (d: any): MediaCard[] => [
  ...(d?.films || []).map((x: any) => ({ key: `film-${x.film.id}-${x.level}`, title: x.film.title, meta: `Film · ${x.label} · via ${x.via}`, thumb: x.film.thumbnail,
    play: { kind: "film", title: x.film.title, video_id: x.film.video_id } as Playable })),
  ...(d?.tours || []).map((x: any) => ({ key: `tour-${x.tour.id}-${x.level}`, title: x.tour.title, meta: `${x.tour.type} · ${x.tour.provider} · ${x.label}`,
    thumb: x.tour.cover ? mediaUrl(x.tour.cover, "card") : null, badge: x.tour.type,
    play: { kind: isFilm(x.tour.src || x.tour.url) ? "film" : "tour", title: x.tour.title, src: x.tour.src || x.tour.url, rooms: x.tour.rooms, tour_id: x.tour.id } as Playable })),
];

export const fromLibrary = (items: any[]): MediaCard[] => items.filter((x) => !x.archived).map((x) => {
  const vid = x.media === "film" ? ytId(x.url) : undefined;
  return {
    key: x.id, title: x.title, meta: `${x.type} · ${x.provider}${x.flat_types?.length ? ` · ${x.flat_types.map((f: any) => f.code).join(", ")}` : ""}`,
    thumb: vid ? `https://i.ytimg.com/vi/${vid}/hqdefault.jpg` : x.cover_asset ? mediaUrl(x.cover_asset, "card") : null, badge: x.type,
    play: vid ? { kind: "film", title: x.title, video_id: vid } : { kind: isFilm(x.src || x.url) ? "film" : "tour", title: x.title, src: x.src || x.url, rooms: x.rooms, tour_id: x.media === "tour" ? x.id : undefined },
  } as MediaCard;
});

export function MediaList({ cards, testID }: { cards: MediaCard[]; testID: string }) {
  const s = useStyles();
  const { colors } = useTheme();
  return (
    <View style={{ gap: 12 }} testID={testID}>
      {cards.map((c) => (
        <Pressable key={c.key} testID={`media-${c.key}`} accessibilityRole="button" accessibilityLabel={`Play ${c.title}`}
          onPress={() => { setPlayable(c.play); router.push("/player"); }} style={({ pressed }) => [s.card, pressed && { opacity: 0.85 }]}>
          <View style={s.thumbWrap}>
            {c.thumb ? <AuthImage uri={c.thumb} style={s.thumb} alt={c.title} /> : <View style={[s.thumb, s.noThumb]}><Feather name={c.play.kind === "film" ? "film" : "compass"} size={28} color={colors.muted} /></View>}
            <View style={s.playBadge}><Feather name="play" size={18} color={colors.onBrandPrimary} /></View>
          </View>
          <View style={s.text}>
            {c.badge ? <Pill label={c.badge} tone="blue" /> : null}
            <Text style={s.title} numberOfLines={2}>{c.title}</Text>
            <Text style={s.meta} numberOfLines={2}>{c.meta}</Text>
          </View>
        </Pressable>
      ))}
    </View>
  );
}

const useStyles = makeStyles((c) => ({
  card: { backgroundColor: c.surfaceSecondary, borderRadius: 22, borderWidth: 1, borderColor: c.border, overflow: "hidden" },
  thumbWrap: { width: "100%", aspectRatio: 16 / 9 },
  thumb: { width: "100%", height: "100%", backgroundColor: c.surfaceTertiary },
  noThumb: { alignItems: "center", justifyContent: "center" },
  playBadge: { position: "absolute", right: 12, bottom: 12, width: 48, height: 48, borderRadius: 24, backgroundColor: c.brandPrimary, alignItems: "center", justifyContent: "center" },
  text: { padding: 14, gap: 6 },
  title: { fontFamily: F.serif, fontSize: 22, color: c.onSurface },
  meta: { fontFamily: F.sans, fontSize: 13, color: c.muted },
}));
