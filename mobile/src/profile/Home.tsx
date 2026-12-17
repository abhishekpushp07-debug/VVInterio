import { Text, View } from "react-native";

import { ftin } from "@/src/format";
import { makeStyles } from "@/src/theme";
import { Card, F, Pill } from "@/src/ui";

export type Room = { room_id: string; name: string; L: number; W: number; plan_L?: number; plan_W?: number; edited?: boolean; scope?: string; retained?: string; member?: string };
export type Home = { unit_id: string; label: string; code: string; society?: string; tower?: string; personal?: boolean; plan_name?: string; sim?: boolean; rooms: Room[]; media: { key: string; type: string; title: string }[] };

const SCOPE: Record<string, string> = { in: "In scope", deferred: "Later", out: "Out" };
export const homeTitle = (h: Home) => (h.personal ? h.code : `${h.tower ? `Tower ${h.tower} · ` : ""}${h.code}`);

// components/cus/ProfileSections.jsx HomeCards + the family flat table (read on the phone)
export function HomeSection({ homes }: { homes: Home[] }) {
  const s = useStyles();
  if (!homes.length) return <Card testID="profile-no-home"><Text style={s.muted}>No home yet — add it any time on the web.</Text></Card>;
  return (
    <View style={{ gap: 12 }}>
      {homes.map((h, i) => (
        <Card key={h.unit_id} testID={`home-card-${h.label}`}>
          <View style={s.row}>
            <View style={{ flex: 1 }}>
              <Text style={s.title}>{homeTitle(h)}</Text>
              <Text style={s.muted}>{[h.society, h.plan_name].filter(Boolean).join(" · ")}</Text>
            </View>
            {i === 0 && <Pill label="Main home" tone="blue" testID="home-main-badge" />}
          </View>
          {h.rooms.map((r) => (
            <View key={r.room_id} style={s.room} testID={`home-room-${r.room_id}`}>
              <Text style={s.roomName}>{r.name}</Text>
              <Text style={s.size}>{ftin(r.L)} × {ftin(r.W)}</Text>
              {r.edited && <Pill label="their size" tone="amber" />}
              {r.scope && r.scope !== "in" && <Pill label={SCOPE[r.scope]} tone="neutral" />}
            </View>
          ))}
          {h.media?.length > 0 && <View style={s.wrap}>{h.media.map((m) => <Pill key={m.key} label={`${m.type} · ${m.title}`} tone="blue" />)}</View>}
        </Card>
      ))}
    </View>
  );
}

const useStyles = makeStyles((c) => ({
  row: { flexDirection: "row", alignItems: "flex-start", gap: 8 },
  title: { fontFamily: F.serif, fontSize: 24, color: c.onSurface },
  muted: { fontFamily: F.sans, fontSize: 14, color: c.muted },
  room: { flexDirection: "row", alignItems: "center", gap: 8, minHeight: 36, borderTopWidth: 1, borderTopColor: c.divider, paddingTop: 6, flexWrap: "wrap" },
  roomName: { fontFamily: F.semi, fontSize: 14, color: c.onSurface, flex: 1, minWidth: 120 },
  size: { fontFamily: F.sans, fontSize: 14, color: c.onSurfaceSecondary },
  wrap: { flexDirection: "row", flexWrap: "wrap", gap: 6 },
}));
