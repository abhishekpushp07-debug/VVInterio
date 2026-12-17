import { useEvent } from "expo";
import { useVideoPlayer, VideoView } from "expo-video";
import { Text, View } from "react-native";

import { makeStyles } from "@/src/theme";
import { Btn, F } from "@/src/ui";

// TOUR1: a direct film file (Atelier) plays in a native player with seek, not a web frame
export function FilmPlayer({ src, poster }: { src: string; poster?: string }) {
  const s = useStyles();
  const player = useVideoPlayer({ uri: src }, (p) => { p.loop = false; p.timeUpdateEventInterval = 1; });
  const { isPlaying } = useEvent(player, "playingChange", { isPlaying: player.playing });
  const { currentTime } = useEvent(player, "timeUpdate", { currentTime: player.currentTime, currentLiveTimestamp: null, currentOffsetFromLive: null, bufferedPosition: 0 });
  const seek = (d: number) => { player.currentTime = Math.max(0, Math.min((player.duration || 0) - 0.5, player.currentTime + d)); };
  const t = (x: number) => `${Math.floor(x / 60)}:${String(Math.floor(x % 60)).padStart(2, "0")}`;
  return (
    <View style={s.wrap}>
      <VideoView testID="film-video" player={player} style={s.video} nativeControls contentFit="contain" />
      <View style={s.controls}>
        <Btn kind="quiet" icon="rotate-ccw" label="10 s" onPress={() => seek(-10)} testID="film-back-10" style={s.ctrl} />
        <Btn icon={isPlaying ? "pause" : "play"} label={isPlaying ? "Pause" : "Play"} onPress={() => (isPlaying ? player.pause() : player.play())} testID="film-play-toggle" style={s.ctrl} />
        <Btn kind="quiet" icon="rotate-cw" label="10 s" onPress={() => seek(10)} testID="film-fwd-10" style={s.ctrl} />
      </View>
      <Text style={s.time} testID="film-time">{t(currentTime || 0)} / {t(player.duration || 0)}</Text>
    </View>
  );
}

const useStyles = makeStyles((c) => ({
  wrap: { flex: 1, gap: 12 },
  video: { width: "100%", aspectRatio: 16 / 9, backgroundColor: "#141821", borderRadius: 16 },
  controls: { flexDirection: "row", gap: 8, paddingHorizontal: 16 },
  ctrl: { flex: 1, paddingHorizontal: 8 },
  time: { fontFamily: F.semi, fontSize: 13, color: c.muted, textAlign: "center" },
}));
