import { useLocalSearchParams } from "expo-router";
import { useCallback, useEffect, useState } from "react";
import { RefreshControl, ScrollView, Text, View } from "react-native";

import { abs, api, errMsg, mediaUrl } from "@/src/api";
import { canEditSites, canReadSites, useAuth } from "@/src/auth";
import { NotForRole } from "@/src/spec/Sites";
import { TileGrid } from "@/src/insp/TileGrid";
import { Screen, TopBar } from "@/src/screen";
import { SpecUploader, type Tags } from "@/src/spec/Uploader";
import { makeStyles, useTheme } from "@/src/theme";
import { Banner, Card, Eyebrow, F, Loading } from "@/src/ui";
import { ZoomViewer, type ViewItem } from "@/src/ZoomViewer";

const NOTE: Record<string, string> = { project: "Shows in every tower and flat of this society.", tower: "Shows in every flat of this tower.", flat: "Shows only in this flat." };
const cap = (x: any) => x.caption || `${x.category} · ${x.room}`;
const line = (x: any) => [x.caption ? `${x.category} · ${x.room}` : "", x.level !== "any" ? x.level_label : "Any level"].filter(Boolean).join(" · ");

function Items({ items, testID }: { items: any[]; testID: string }) {
  const [open, setOpen] = useState<number | null>(null);
  const views: ViewItem[] = items.map((x) => ({ key: x.id, uri: mediaUrl(x.asset_id, "large"), title: cap(x), meta: line(x), sub: x.from, raw: x }));
  return (
    <>
      <TileGrid testID={testID} ratio={1} onOpen={setOpen} tiles={items.map((x) => ({ key: x.id, uri: abs(x.card) || mediaUrl(x.asset_id, "card"), title: cap(x), line: line(x) }))} />
      {open !== null && <ZoomViewer items={views} index={open} onClose={() => setOpen(null)} testID="spec-viewer" />}
    </>
  );
}

// components/spec1/SpecificPanel.jsx for a project, tower or flat — upload for Owner / Designer, view only for everyone else
export default function SpecPlace() {
  const s = useStyles();
  const { colors } = useTheme();
  const { kind, pid, label } = useLocalSearchParams<{ kind: string; pid: string; label?: string }>();
  const { user } = useAuth();
  const [d, setD] = useState<any>(null);
  const [tags, setTags] = useState<Tags | null>(null);
  const [refreshing, setRefreshing] = useState(false);
  const allowed = canReadSites(user?.role);
  const load = useCallback(() => (allowed ? api(`/spec/${kind}/${pid}`).then(setD).catch((e) => setD({ error: errMsg(e) })) : Promise.resolve()), [kind, pid, allowed]);
  useEffect(() => { load(); }, [load]);
  const canAdd = canEditSites(user?.role) && d?.can_edit !== false && !(d?.place?.personal && kind !== "flat");
  useEffect(() => {
    if (!canAdd) return;
    Promise.all([api("/tags", { params: { group: "categories" } }), api("/tags", { params: { group: "rooms" } })])
      .then(([c, r]) => setTags({ cats: c.groups[0].tags, rooms: r.groups[0].tags })).catch(() => setTags({ cats: [], rooms: [] }));
  }, [canAdd]);
  const place = label || d?.place?.name || "this place";
  if (!allowed) return <NotForRole />;
  return (
    <Screen testID="spec-place">
      <TopBar title={place} eyebrow={`Specific pictures · ${kind}`} back testID="spec-title" />
      <ScrollView contentContainerStyle={s.body} refreshControl={<RefreshControl refreshing={refreshing} onRefresh={async () => { setRefreshing(true); await load(); setRefreshing(false); }} tintColor={colors.brandPrimary} />}>
        {!d ? <Loading /> : d.error ? <Banner tone="red" text={d.error} testID="spec-error" /> : (
          <>
            <Text style={s.note} testID="spec-note">{d.place.society}{d.place.tower ? ` · Tower ${d.place.tower}` : ""} · {NOTE[kind] || ""}</Text>
            {canAdd ? (tags ? <SpecUploader kind={kind} pid={pid} place={place} tags={tags} onDone={load} /> : <Loading />)
              : <Card testID="spec-readonly"><Text style={s.ro}>Only Owner or Designer can add photos</Text><Text style={s.note}>View only.</Text></Card>}
            <Eyebrow>Pictures placed here · {d.items.length}</Eyebrow>
            {d.items.length ? <Items items={d.items} testID="spec-items" /> : <Text style={s.note} testID="spec-empty">No pictures placed here yet.</Text>}
            {kind === "flat" && d.inherited?.length > 0 && <View style={{ gap: 8 }}><Eyebrow>From the tower and society</Eyebrow><Items items={d.inherited} testID="spec-inherited" /></View>}
          </>
        )}
      </ScrollView>
    </Screen>
  );
}

const useStyles = makeStyles((c) => ({
  body: { padding: 16, gap: 14, paddingBottom: 64 },
  note: { fontFamily: F.sans, fontSize: 13, color: c.muted },
  ro: { fontFamily: F.semi, fontSize: 15, color: c.onSurface },
}));
