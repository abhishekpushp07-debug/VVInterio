import { useEffect, useState } from "react";
import { Text, View } from "react-native";

import { api, errMsg } from "@/src/api";
import { openFile } from "@/src/files";
import { makeStyles } from "@/src/theme";
import { useToast } from "@/src/toast";
import { Btn, Card, Eyebrow, F, Loading, Pill } from "@/src/ui";

// components/cus/ProfileSections.jsx DesignsChoices (GET /families/{fid}/review — no prices in it).
// Older Selection PDFs can carry a price range, so the PDF list shows for money roles only.
export function DesignsSection({ fid, unitId, money }: { fid: string; unitId?: string; money: boolean }) {
  const s = useStyles();
  const toast = useToast();
  const [d, setD] = useState<any>(null);
  useEffect(() => { if (unitId) api(`/families/${fid}/review`, { params: { unit_id: unitId } }).then(setD).catch(() => setD({})); }, [fid, unitId]);
  if (!unitId) return <Card><Text style={s.muted}>Add their home to see designs and choices.</Text></Card>;
  if (!d) return <Loading />;
  return (
    <View style={{ gap: 12 }}>
      <Card testID="profile-chosen"><Eyebrow>Chosen design</Eyebrow><Text style={s.title}>{d.style?.name || "Not chosen yet"}</Text>{d.style?.category ? <Text style={s.muted}>{d.style.category}</Text> : null}</Card>
      <Card testID="profile-loved"><Eyebrow>Designs they loved</Eyebrow>
        <View style={s.wrap}>{(d.loved_designs || []).map((x: any) => <Pill key={x.style_id} label={x.name} tone="pink" />)}</View>
        {!d.loved_designs?.length && <Text style={s.muted}>None yet</Text>}
      </Card>
      {money && <Card testID="profile-pdfs"><Eyebrow>Summary / Selection PDFs</Eyebrow>
        {(d.versions || []).map((v: any) => <Btn key={v.ref} kind="quiet" icon="download" label={`${v.ref} · ${v.ist}`} testID={`profile-pdf-${v.ref}`}
          onPress={() => openFile(`/families/${fid}/selections/${v.ref}/pdf`, `${v.ref}.pdf`).catch((e) => toast(errMsg(e), "error"))} />)}
        {!d.versions?.length && <Text style={s.muted}>No PDF yet</Text>}
      </Card>}
    </View>
  );
}

const useStyles = makeStyles((c) => ({
  title: { fontFamily: F.serif, fontSize: 24, color: c.onSurface },
  muted: { fontFamily: F.sans, fontSize: 13, color: c.muted },
  wrap: { flexDirection: "row", flexWrap: "wrap", gap: 6 },
}));
