import { useEffect, useState } from "react";
import { ScrollView, Text } from "react-native";

import { api, errMsg } from "@/src/api";
import { canLibrary, useAuth } from "@/src/auth";
import { fromLibrary, MediaList, type MediaCard } from "@/src/MediaList";
import { Screen, TopBar } from "@/src/screen";
import { makeStyles } from "@/src/theme";
import { Banner, Card, F, Loading, Seg } from "@/src/ui";

// pages/fm1/MediaHub.jsx library (GET /fm1/library), read and play on the phone — Owner / Designer as on the web
export default function Library() {
  const s = useStyles();
  const { user } = useAuth();
  const ok = canLibrary(user?.role);
  const [cards, setCards] = useState<MediaCard[] | null>(null);
  const [err, setErr] = useState("");
  const [kind, setKind] = useState("all");
  useEffect(() => { if (ok) api("/fm1/library").then((d) => setCards(fromLibrary(d.items))).catch((e) => { setErr(errMsg(e)); setCards([]); }); }, [ok]);
  const shown = (cards || []).filter((c) => kind === "all" || (kind === "film" ? c.play.kind === "film" : c.play.kind === "tour"));
  return (
    <Screen testID="library-screen">
      <TopBar title="Films & walkthroughs" eyebrow="Library" back />
      <ScrollView contentContainerStyle={s.body}>
        {!ok ? <Card testID="hub-no-access"><Text style={s.muted}>Only the Owner or a Designer can manage films and walkthroughs.</Text></Card> : (
          <>
            <Seg value={kind} onChange={setKind} testID="library-kind" options={[{ value: "all", label: "All" }, { value: "film", label: "Films" }, { value: "tour", label: "Walkthroughs" }]} />
            {err ? <Banner tone="red" text={err} testID="library-error" /> : null}
            {!cards ? <Loading /> : <MediaList cards={shown} testID="library-list" />}
          </>
        )}
      </ScrollView>
    </Screen>
  );
}

const useStyles = makeStyles((c) => ({
  body: { padding: 16, gap: 12, paddingBottom: 48 },
  muted: { fontFamily: F.sans, fontSize: 14, color: c.muted },
}));
