import { Feather } from "@expo/vector-icons";
import { Pressable, Text, useWindowDimensions, View } from "react-native";

import { AuthImage } from "@/src/AuthImage";
import { makeStyles } from "@/src/theme";
import { F } from "@/src/ui";

export type Tile = { key: string; uri: string | null; title: string; line?: string; hearted?: boolean };

// Columns by width: 2 on phones, 3 on small tablets, 4 on large tablets. Thumbnails are `cover` in a fixed 4:5 frame (never stretched).
export const useCols = () => { const { width } = useWindowDimensions(); return width >= 1000 ? 4 : width >= 700 ? 3 : 2; };

export function TileGrid({ tiles, onOpen, testID, ratio = 4 / 5 }: { tiles: Tile[]; onOpen: (i: number) => void; testID: string; ratio?: number }) {
  const s = useStyles();
  const cols = useCols();
  return (
    <View style={s.grid} testID={testID}>
      {tiles.map((t, i) => (
        <Pressable key={t.key} onPress={() => onOpen(i)} style={({ pressed }) => [s.tile, { width: `${100 / cols}%` }, pressed && { opacity: 0.85 }]}
          accessibilityRole="button" accessibilityLabel={`Open ${t.title}`} testID={`${testID}-${i}`}>
          <View style={s.card}>
            <AuthImage uri={t.uri} style={[s.img, { aspectRatio: ratio }]} alt={t.title} lazy />
            <View style={s.cap}>
              <View style={{ flex: 1, minWidth: 0 }}>
                <Text style={s.title} numberOfLines={2} testID={`${testID}-${i}-title`}>{t.title}</Text>
                {t.line ? <Text style={s.line} numberOfLines={1} testID={`${testID}-${i}-label`}>{t.line}</Text> : null}
              </View>
              {t.hearted && <Feather name="heart" size={14} color="#C2264B" testID={`${testID}-${i}-hearted`} />}
            </View>
          </View>
        </Pressable>
      ))}
    </View>
  );
}

const useStyles = makeStyles((c) => ({
  grid: { flexDirection: "row", flexWrap: "wrap", marginHorizontal: -6 },
  tile: { padding: 6 },
  card: { borderRadius: 18, overflow: "hidden", backgroundColor: c.surfaceSecondary, borderWidth: 1, borderColor: c.border },
  img: { width: "100%", backgroundColor: c.surfaceTertiary },
  cap: { flexDirection: "row", gap: 6, padding: 10, minHeight: 56 },
  title: { fontFamily: F.semi, fontSize: 13, color: c.onSurface, lineHeight: 17 },
  line: { fontFamily: F.sans, fontSize: 11, color: c.muted, marginTop: 2 },
}));
