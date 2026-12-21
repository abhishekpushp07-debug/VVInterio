// HJ4: Studio → Home Jewels on the phone. Only the Upload tab is mirrored (the curation tabs stay on the web).
// Owner sees the "Home Jewels upload" switch; the Upload tab shows only while it is on, and only for Owner / Designer.
// Others (Front desk …) get "No access" — the same 403 the web gets from /hj/categories.
import { useEffect, useState } from "react";
import { ScrollView, Text, View } from "react-native";

import { api, ApiError, errMsg } from "@/src/api";
import { canLibrary, useAuth } from "@/src/auth";
import { Hj4Switch, Upload, useHj4On } from "@/src/hj4";
import { Screen, TopBar } from "@/src/screen";
import { makeStyles } from "@/src/theme";
import { Banner, F, Loading, Seg } from "@/src/ui";

export default function StudioHomeJewels() {
  const s = useStyles();
  const { user } = useAuth();
  const owner = user?.role === "Owner";
  const [cats, setCats] = useState<any[] | null>(null);
  const [vocab, setVocab] = useState<any>(null);
  const [err, setErr] = useState("");
  const [on, setOn] = useHj4On();
  useEffect(() => {
    if (!canLibrary(user?.role)) { setErr("403"); return; }
    api("/hj/categories").then((r) => setCats(r.categories)).catch((e) => setErr(e instanceof ApiError && e.status === 403 ? "403" : errMsg(e)));
    api("/hj2/summary").then((r) => setVocab(r.vocab)).catch(() => {});
  }, [user?.role]);
  const tab = on ? "upload" : "";
  return <Screen testID="hj-page">
    <TopBar title="Home Jewels" eyebrow="Studio" back testID="hj-title" />
    {err === "403" ? <View style={s.pad} testID="hj-no-access"><Text style={s.title}>No access</Text><Text style={s.body}>Home Jewels is for the Owner and Designers.</Text></View>
      : err ? <View style={s.pad}><Banner tone="red" text={err} testID="hj-error" /></View>
      : !cats || on === null ? <Loading testID="hj-loading" />
      : <ScrollView contentContainerStyle={s.body2} keyboardShouldPersistTaps="handled">
        {owner && <Hj4Switch on={!!on} setOn={setOn} />}
        {on ? <Seg value={tab} onChange={() => {}} testID="hj-tab" options={[{ value: "upload", label: "Upload" }]} />
          : <Text style={s.body} testID="hj4-off">{owner ? "Turn on Home Jewels upload to add your own pictures and catalogue PDFs." : "Home Jewels upload is off — the Owner can turn it on."}</Text>}
        {on && <Upload cats={cats} vocab={vocab} />}
      </ScrollView>}
  </Screen>;
}

const useStyles = makeStyles((c) => ({
  pad: { padding: 24, gap: 8 },
  title: { fontFamily: F.serif, fontSize: 28, color: c.onSurface },
  body: { fontFamily: F.sans, fontSize: 15, lineHeight: 22, color: c.muted },
  body2: { padding: 16, paddingBottom: 80, gap: 18, maxWidth: 1000, width: "100%", alignSelf: "center" },
}));
