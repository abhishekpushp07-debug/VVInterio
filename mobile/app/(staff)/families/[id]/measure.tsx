import { router, useLocalSearchParams } from "expo-router";
import { useEffect, useState } from "react";
import { Text, TextInput, View } from "react-native";
import { KeyboardAwareScrollView } from "react-native-keyboard-controller";

import { api, ApiError, errMsg, OFFLINE, upload } from "@/src/api";
import { AuthImage } from "@/src/AuthImage";
import { useAuth } from "@/src/auth";
import { pickPhotos } from "@/src/files";
import { ftin, join, today } from "@/src/format";
import type { Home } from "@/src/profile/Home";
import { Screen, TopBar } from "@/src/screen";
import { makeStyles, useTheme } from "@/src/theme";
import { useToast } from "@/src/toast";
import { Banner, Btn, Card, Eyebrow, F, IconBtn, Input, Loading, Seg } from "@/src/ui";
import type { LocalFile } from "@/src/utils/upload";

type Size = { lf?: string; li?: string; wf?: string; wi?: string; hf?: string; hi?: string };
type Photo = { local: LocalFile; id?: string };
const num = (v: string) => v.replace(/[^\d]/g, "").slice(0, 3);

function FtIn({ label, ft, inch, onFt, onIn, ids }: { label: string; ft?: string; inch?: string; onFt: (v: string) => void; onIn: (v: string) => void; ids: [string, string] }) {
  const s = useStyles();
  const { colors } = useTheme();
  return (
    <View style={s.ftin}>
      <Text style={s.dim}>{label}</Text>
      <TextInput testID={ids[0]} value={ft || ""} onChangeText={(v) => onFt(num(v))} keyboardType="number-pad" placeholder="ft" placeholderTextColor={colors.muted} style={s.box} accessibilityLabel={`${label} feet`} />
      <Text style={s.unit}>′</Text>
      <TextInput testID={ids[1]} value={inch || ""} onChangeText={(v) => onIn(num(v))} keyboardType="number-pad" placeholder="in" placeholderTextColor={colors.muted} style={s.box} accessibilityLabel={`${label} inches`} />
      <Text style={s.unit}>″</Text>
    </View>
  );
}

// components/cus/ProfileSections.jsx MeasureForm → POST /cus/families/{fid}/measurements; photos via POST /cus/families/{fid}/docs (Object Storage)
export default function Measure() {
  const s = useStyles();
  const toast = useToast();
  const { id } = useLocalSearchParams<{ id: string }>();
  const { user } = useAuth();
  const [homes, setHomes] = useState<Home[] | null>(null);
  const [unit, setUnit] = useState("");
  const [v, setV] = useState({ date: today(), measured_by: user?.name || "", notes: "" });
  const [sizes, setSizes] = useState<Record<string, Size>>({});
  const [photos, setPhotos] = useState<Photo[]>([]);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  useEffect(() => { api(`/cus/families/${id}/homes`).then((r) => { setHomes(r.homes); setUnit(r.homes[0]?.unit_id || ""); }).catch((e) => { setHomes([]); setErr(errMsg(e)); }); }, [id]);
  const h = homes?.find((x) => x.unit_id === unit);
  const leave = () => (router.canGoBack() ? router.back() : router.replace(`/families/${id}`));
  const up = (rid: string, k: keyof Size, x: string) => setSizes((p) => ({ ...p, [rid]: { ...(p[rid] || {}), [k]: x } }));

  const sendPhoto = async (p: Photo): Promise<Photo> => (p.id ? p : { ...p, id: (await upload(`/cus/families/${id}/docs`, p.local, { category: "Photos" })).id });
  const addPhotos = async (src: "camera" | "gallery") => {
    const files = await pickPhotos(src, () => addPhotos("gallery"));
    for (const local of files) {
      try { const p = await sendPhoto({ local }); setPhotos((x) => [...x, p]); }
      catch (e) { setPhotos((x) => [...x, { local }]); setErr(e instanceof ApiError && e.offline ? OFFLINE : errMsg(e)); }
    }
  };

  const save = async () => {
    setErr("");
    const rooms = (h?.rooms || []).map((r) => {
      const z = sizes[r.room_id] || {};
      const L = join(z.lf || 0, z.li || 0), W = join(z.wf || 0, z.wi || 0), H = join(z.hf || 0, z.hi || 0);
      return L && W ? { room_id: r.room_id, name: r.name, L, W, H: H || undefined } : null;
    }).filter(Boolean);
    if (!rooms.length) return setErr("Enter the length and width of at least one room");
    if (!v.measured_by.trim()) return setErr("Who measured?");
    setBusy(true);
    try {
      const sent: Photo[] = [];
      for (const p of photos) sent.push(await sendPhoto(p));  // photos picked while offline go up now
      setPhotos(sent);
      const r = await api(`/cus/families/${id}/measurements`, { method: "POST", body: { unit_id: unit, ...v, rooms, photos: sent.map((p) => p.id) } });
      toast(r.message);
      leave();
    } catch (e) {
      setErr(e instanceof ApiError && e.offline ? OFFLINE : errMsg(e));  // REQ-1182: typed values stay
    } finally { setBusy(false); }
  };

  return (
    <Screen testID="measure-screen">
      <TopBar title="Site measurement" eyebrow="Measurement" back />
      {!homes ? <Loading /> : (
        <KeyboardAwareScrollView bottomOffset={24} contentContainerStyle={s.body} keyboardShouldPersistTaps="handled" testID="measure-form">
          {homes.length > 1 && <Seg value={unit} onChange={(x) => { setUnit(x); setSizes({}); }} testID="measure-home" options={homes.map((x) => ({ value: x.unit_id, label: x.label }))} />}
          {!homes.length && <Banner tone="amber" text="Add their home first." testID="measure-no-home" />}
          <View style={s.row2}>
            <View style={{ flex: 1 }}><Input label="Date" testID="measure-date" value={v.date} onChangeText={(x) => setV({ ...v, date: x })} placeholder="YYYY-MM-DD" /></View>
            <View style={{ flex: 1 }}><Input label="Measured by" testID="measure-by" value={v.measured_by} onChangeText={(x) => setV({ ...v, measured_by: x })} /></View>
          </View>
          {(h?.rooms || []).map((r) => {
            const z = sizes[r.room_id] || {};
            return (
              <Card key={`${unit}-${r.room_id}`} testID={`measure-room-${r.room_id}`}>
                <View><Text style={s.room}>{r.name}</Text><Text style={s.plan}>plan {ftin(r.plan_L)} × {ftin(r.plan_W)}</Text></View>
                <FtIn label="Length" ft={z.lf} inch={z.li} onFt={(x) => up(r.room_id, "lf", x)} onIn={(x) => up(r.room_id, "li", x)} ids={[`measure-${r.room_id}-lft`, `measure-${r.room_id}-lin`]} />
                <FtIn label="Width" ft={z.wf} inch={z.wi} onFt={(x) => up(r.room_id, "wf", x)} onIn={(x) => up(r.room_id, "wi", x)} ids={[`measure-${r.room_id}-wft`, `measure-${r.room_id}-win`]} />
                <FtIn label="Height" ft={z.hf} inch={z.hi} onFt={(x) => up(r.room_id, "hf", x)} onIn={(x) => up(r.room_id, "hi", x)} ids={[`measure-${r.room_id}-hft`, `measure-${r.room_id}-hin`]} />
                <Text style={s.plan}>Height is optional</Text>
              </Card>
            );
          })}
          <Input label="Notes" testID="measure-notes" value={v.notes} onChangeText={(x) => setV({ ...v, notes: x })} multiline placeholder="Beams, windows, switches…" />
          <Eyebrow>Photos</Eyebrow>
          <View style={s.row2}>
            <Btn icon="camera" label="Camera" kind="quiet" onPress={() => addPhotos("camera")} testID="measure-camera-btn" style={{ flex: 1 }} />
            <Btn icon="image" label="Gallery" kind="quiet" onPress={() => addPhotos("gallery")} testID="measure-gallery-btn" style={{ flex: 1 }} />
          </View>
          <View style={s.photos}>
            {photos.map((p, i) => (
              <View key={`${p.local.uri}-${i}`} style={s.photo} testID={`measure-photo-${i}`}>
                <AuthImage uri={p.local.uri} style={s.photoImg} alt={p.local.name} />
                <Text style={[s.plan, !p.id && { color: "#8A5A12" }]}>{p.id ? "Uploaded" : "Not sent yet"}</Text>
                <IconBtn name="x" label="Remove photo" onPress={() => setPhotos((x) => x.filter((_, j) => j !== i))} testID={`measure-photo-remove-${i}`} />
              </View>
            ))}
          </View>
          {err ? <Banner tone={err === OFFLINE ? "amber" : "red"} text={err} testID="measure-error" /> : null}
          <Btn label="Save measurement" onPress={save} loading={busy} disabled={!homes.length} testID="measure-save" full />
          <Btn kind="plain" label="Cancel" onPress={leave} testID="measure-cancel" full />
        </KeyboardAwareScrollView>
      )}
    </Screen>
  );
}

const useStyles = makeStyles((c) => ({
  body: { padding: 16, gap: 14, paddingBottom: 48 },
  row2: { flexDirection: "row", gap: 10 },
  room: { fontFamily: F.serif, fontSize: 22, color: c.onSurface },
  plan: { fontFamily: F.sans, fontSize: 12, color: c.muted },
  ftin: { flexDirection: "row", alignItems: "center", gap: 6 },
  dim: { width: 64, fontFamily: F.semi, fontSize: 14, color: c.onSurfaceSecondary },
  box: { width: 64, minHeight: 48, borderRadius: 12, borderWidth: 1, borderColor: c.border, backgroundColor: c.surface, textAlign: "center", fontFamily: F.semi, fontSize: 17, color: c.onSurface },
  unit: { fontFamily: F.semi, fontSize: 16, color: c.muted, width: 12 },
  photos: { flexDirection: "row", flexWrap: "wrap", gap: 10 },
  photo: { width: 104, alignItems: "center", gap: 4 },
  photoImg: { width: 104, height: 80, borderRadius: 12, backgroundColor: c.surfaceTertiary },
}));
