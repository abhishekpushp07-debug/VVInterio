import { useLocalSearchParams } from "expo-router";
import { useEffect, useState } from "react";
import { ScrollView, Text } from "react-native";

import { api, errMsg } from "@/src/api";
import { fromYourFlat, MediaList, type MediaCard } from "@/src/MediaList";
import { Screen, TopBar } from "@/src/screen";
import { makeStyles } from "@/src/theme";
import { Banner, F, Loading, Seg } from "@/src/ui";

// Films & walkthroughs linked to the family's flat (GET /families/{fid}/your-flat, as in Present "Your home")
export default function FamilyFilms() {
  const s = useStyles();
  const { id } = useLocalSearchParams<{ id: string }>();
  const [f, setF] = useState<any>(null);
  const [unit, setUnit] = useState("");
  const [cards, setCards] = useState<MediaCard[] | null>(null);
  const [err, setErr] = useState("");
  useEffect(() => { api(`/families/${id}`).then((x) => { setF(x); setUnit(x.flats[0]?.unit_id || ""); }).catch((e) => setErr(errMsg(e))); }, [id]);
  useEffect(() => {
    if (!f) return;
    setCards(null);
    api(`/families/${id}/your-flat`, { params: { unit_id: unit || undefined } }).then((d) => setCards(fromYourFlat(d))).catch((e) => { setErr(errMsg(e)); setCards([]); });
  }, [f, id, unit]);
  return (
    <Screen testID="family-films">
      <TopBar title="Films & walkthroughs" eyebrow={f?.name || "Family"} back />
      <ScrollView contentContainerStyle={s.body}>
        {f?.flats?.length > 1 && <Seg value={unit} onChange={setUnit} testID="films-flat" options={f.flats.map((x: any) => ({ value: x.unit_id, label: x.label }))} />}
        {f && !f.flats.length && <Banner tone="amber" text="Add their home to see its films and walkthroughs." testID="films-no-home" />}
        {err ? <Banner tone="red" text={err} testID="films-error" /> : null}
        {!cards ? <Loading /> : cards.length ? <MediaList cards={cards} testID="films-list" /> : <Text style={s.muted} testID="films-empty">No films or walkthroughs are linked to this flat yet.</Text>}
      </ScrollView>
    </Screen>
  );
}

const useStyles = makeStyles((c) => ({
  body: { padding: 16, gap: 12, paddingBottom: 48 },
  muted: { fontFamily: F.sans, fontSize: 14, color: c.muted },
}));
