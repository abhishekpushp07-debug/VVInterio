import { useEffect, useState } from "react";
import { Text, View } from "react-native";

import { api } from "@/src/api";
import { getPlayable, isFilm, type Playable } from "@/src/family";
import { FilmPlayer } from "@/src/FilmPlayer";
import { Screen, TopBar } from "@/src/screen";
import { makeStyles } from "@/src/theme";
import { F, Seg } from "@/src/ui";
import { WebFrame } from "@/src/WebFrame";


// One player for films and walkthroughs (components/fm1/Walkthrough.jsx Player + meeting/Cinema.jsx)
export default function Player() {
  const s = useStyles();
  const [p] = useState<Playable | null>(getPlayable());
  const [room, setRoom] = useState("");
  useEffect(() => {
    if (p?.tour_id) api(`/fm1/media/tour/${p.tour_id}/open`, { method: "POST" }).catch(() => {});
    if (p?.film_id) api(`/films/${p.film_id}/play`, { method: "POST" }).catch(() => {});
    if (!p?.tour_id) return undefined;
    const t = setInterval(() => api(`/fm1/media/tour/${p.tour_id}/watch`, { method: "POST", body: { seconds: 30 } }).catch(() => {}), 30000);
    return () => clearInterval(t);
  }, [p]);
  if (!p) return <Screen testID="player-screen"><TopBar title="Nothing to play" back /><Text style={s.muted}>Open a film or walkthrough again.</Text></Screen>;
  const src = room || p.src || "";
  const yt = p.video_id ? `https://www.youtube-nocookie.com/embed/${p.video_id}?autoplay=1&rel=0&modestbranding=1&playsinline=1` : null;
  return (
    <Screen testID="player-screen">
      <TopBar title={p.title} eyebrow={p.kind === "film" ? "Film" : "Walkthrough"} back testID="player-title" />
      {!!p.rooms?.length && (
        <View style={s.rooms}><Seg value={room || p.rooms[0].src} onChange={setRoom} testID="walkthrough-rooms" options={p.rooms.map((r) => ({ value: r.src, label: r.name }))} /></View>
      )}
      <View style={s.stage}>
        {isFilm(src) ? <FilmPlayer src={src} poster={p.poster} />
          : yt ? <WebFrame src={yt} title={p.title} testID="film-webview" />
            : <WebFrame key={src} src={room || p.rooms?.[0]?.src || src} title={p.title} testID="walkthrough-webview" />}
      </View>
    </Screen>
  );
}

const useStyles = makeStyles((c) => ({
  rooms: { paddingHorizontal: 16, paddingVertical: 8 },
  stage: { flex: 1, paddingTop: 8 },
  muted: { fontFamily: F.sans, fontSize: 14, color: c.muted, padding: 16 },
}));
