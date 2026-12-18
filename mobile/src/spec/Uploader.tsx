// SPEC1 uploader on the phone (components/spec1/SpecUploader.jsx): several photos, one category / room / level for all,
// POST /spec/{kind}/{pid}/photos multipart (files, category_id, room_id, level, caption). Every photo is re-encoded on the
// device as JPEG, long edge ≤ 3000 px, so HEIC never reaches the server. Failed photos stay with Retry; a retry first checks
// the place's list by the photo's unique name, so nothing is ever sent twice.
import { ImageManipulator, SaveFormat } from "expo-image-manipulator";
import type { ImagePickerAsset } from "expo-image-picker";
import { useState } from "react";
import { Text, View } from "react-native";

import { api, ApiError, errMsg, OFFLINE, upload } from "@/src/api";
import { AuthImage } from "@/src/AuthImage";
import { pickAssets } from "@/src/files";
import { makeStyles } from "@/src/theme";
import { useToast } from "@/src/toast";
import { Banner, Btn, Card, Eyebrow, F, IconBtn, Seg } from "@/src/ui";

export const LEVELS = [{ value: "any", label: "Any level" }, { value: "minimal", label: "Minimal" }, { value: "modern", label: "Modern" }, { value: "luxe", label: "Luxe" }];
const LONG = 3000;
let seq = 0;

export type Tags = { cats: { id: string; name: string; rooms: string[] }[]; rooms: { id: string; name: string }[] };
type Row = { key: string; uri: string; name: string; w: number; h: number; status: "ready" | "up" | "done" | "failed"; reason?: string };

export async function toJpeg(a: ImagePickerAsset) {
  const w = a.width || 0, h = a.height || 0;
  const ctx = ImageManipulator.manipulate(a.uri);
  if (Math.max(w, h) > LONG) ctx.resize(w >= h ? { width: LONG } : { height: LONG });
  const ref = await ctx.renderAsync();
  const out = await ref.saveAsync({ format: SaveFormat.JPEG, compress: 0.85 });
  return { uri: out.uri, w: out.width, h: out.height };
}

const stem = (n?: string | null) => (n || "site-photo").replace(/\.[^.]+$/, "").replace(/[^\w-]+/g, "-").slice(0, 40) || "site-photo";

export function SpecUploader({ kind, pid, place, tags, onDone }: { kind: string; pid: string; place: string; tags: Tags; onDone: () => void }) {
  const s = useStyles();
  const toast = useToast();
  const [rows, setRows] = useState<Row[]>([]);
  const [bulk, setBulk] = useState({ category_id: "", room_id: "", level: "any" });
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState<{ tone: "blue" | "amber" | "red"; text: string } | null>(null);
  const patch = (key: string, p: Partial<Row>) => setRows((rs) => rs.map((r) => (r.key === key ? { ...r, ...p } : r)));
  const cat = tags.cats.find((c) => c.id === bulk.category_id);
  const roomOrder = cat ? [...cat.rooms, ...tags.rooms.map((r) => r.id).filter((id) => !cat.rooms.includes(id))] : tags.rooms.map((r) => r.id);
  const rname = (id: string) => tags.rooms.find((r) => r.id === id)?.name || id;

  const add = async (src: "camera" | "gallery") => {
    setMsg(null);
    const assets = await pickAssets(src, () => add("gallery"));
    for (const a of assets) {
      try {
        const j = await toJpeg(a);
        const key = `r${Date.now().toString(36)}${++seq}`;
        setRows((rs) => [...rs, { key, uri: j.uri, w: j.w, h: j.h, name: `${stem(a.fileName)}-${key}.jpg`, status: "ready" }]);
      } catch { setMsg({ tone: "red", text: `${a.fileName || "A photo"} could not be read — try another photo` }); }
    }
  };

  const send = async () => {
    if (!bulk.category_id) return setMsg({ tone: "red", text: "Choose a category for the photos" });
    setBusy(true); setMsg(null);
    let todo = rows.filter((r) => r.status === "ready" || r.status === "failed");
    try {  // no duplicates: anything already on the server under this unique name counts as sent
      const d = await api(`/spec/${kind}/${pid}`);
      const have = new Set<string>([...(d.items || []), ...(d.archived || [])].map((x: any) => x.name));
      todo.filter((r) => have.has(r.name)).forEach((r) => patch(r.key, { status: "done" }));
      todo = todo.filter((r) => !have.has(r.name));
    } catch { /* offline: the uploads below fail and stay with Retry */ }
    let ok = 0, offline = false;
    for (const r of todo) {
      patch(r.key, { status: "up", reason: undefined });
      try {
        const res = await upload(`/spec/${kind}/${pid}/photos`, { uri: r.uri, name: r.name, mimeType: "image/jpeg" },
          { category_id: bulk.category_id, room_id: bulk.room_id || cat?.rooms[0] || "", level: bulk.level || "any", caption: "" }, "files");
        const no = res.refused?.[0];
        if (no) patch(r.key, { status: "failed", reason: no.reason }); else { patch(r.key, { status: "done" }); ok += 1; }
      } catch (e) {
        offline = offline || (e instanceof ApiError && e.offline);
        patch(r.key, { status: "failed", reason: e instanceof ApiError && e.offline ? "Not sent — tap Retry" : errMsg(e) });
      }
    }
    setBusy(false);
    const left = todo.length - ok;
    if (ok) { toast(`${ok} photo${ok === 1 ? "" : "s"} added to ${place}`); onDone(); }
    setMsg(left ? { tone: "amber", text: `${ok ? `${ok} photo${ok === 1 ? "" : "s"} added to ${place}. ` : ""}${left} not sent${offline ? ` — ${OFFLINE.toLowerCase()}` : ""}. Tap Retry.` }
      : ok ? { tone: "blue", text: `${ok} photo${ok === 1 ? "" : "s"} added to ${place}` } : null);
    setTimeout(() => setRows((rs) => rs.filter((x) => x.status !== "done")), 1500);
  };

  const pending = rows.filter((r) => r.status !== "done");
  const failed = rows.some((r) => r.status === "failed");
  return (
    <Card testID="spec-upload">
      <Eyebrow>Add site photos</Eyebrow>
      <View style={s.row}>
        <Btn icon="camera" label="Camera" onPress={() => add("camera")} disabled={busy} testID="spec-camera-btn" style={{ flex: 1 }} />
        <Btn kind="quiet" icon="image" label="Gallery" onPress={() => add("gallery")} disabled={busy} testID="spec-gallery-btn" style={{ flex: 1 }} />
      </View>
      <Text style={s.muted}>Photos are saved as JPEG on this phone before they are sent.</Text>
      {rows.length > 0 && (
        <>
          <Text style={s.label}>For all {pending.length} photo{pending.length === 1 ? "" : "s"}: category</Text>
          <Seg value={bulk.category_id} onChange={(v) => setBulk({ ...bulk, category_id: v, room_id: tags.cats.find((c) => c.id === v)?.rooms[0] || "" })} testID="spec-bulk-category" options={tags.cats.map((c) => ({ value: c.id, label: c.name }))} />
          <Text style={s.label}>Room</Text>
          <Seg value={bulk.room_id} onChange={(v) => setBulk({ ...bulk, room_id: v })} testID="spec-bulk-room" options={roomOrder.map((id) => ({ value: id, label: rname(id) }))} />
          <Text style={s.label}>Level (optional)</Text>
          <Seg value={bulk.level} onChange={(v) => setBulk({ ...bulk, level: v })} testID="spec-bulk-level" options={LEVELS} />
          <View style={s.thumbs}>
            {rows.map((r, i) => (
              <View key={r.key} style={s.thumb} testID={`spec-row-${i}`}>
                <AuthImage uri={r.uri} style={s.img} alt={r.name} />
                <Text style={[s.state, r.status === "failed" && s.bad]} numberOfLines={2} testID={`spec-row-${i}-status`}>
                  {r.status === "done" ? "Added" : r.status === "up" ? "Sending…" : r.status === "failed" ? r.reason || "Not sent" : "Ready"}
                </Text>
                {r.status !== "up" && r.status !== "done" && <IconBtn name="x" label="Remove photo" onPress={() => setRows((rs) => rs.filter((x) => x.key !== r.key))} testID={`spec-row-${i}-remove`} />}
              </View>
            ))}
          </View>
          <Btn icon={failed ? "refresh-cw" : "upload"} label={failed ? `Retry ${rows.filter((r) => r.status === "failed" || r.status === "ready").length}` : `Upload ${pending.length} photo${pending.length === 1 ? "" : "s"}`}
            onPress={send} loading={busy} disabled={!pending.length} testID={failed ? "spec-retry-btn" : "spec-upload-btn"} full />
        </>
      )}
      {msg ? <Banner tone={msg.tone} text={msg.text} testID="spec-upload-msg" /> : null}
    </Card>
  );
}

const useStyles = makeStyles((c) => ({
  row: { flexDirection: "row", gap: 10 },
  muted: { fontFamily: F.sans, fontSize: 12, color: c.muted },
  label: { fontFamily: F.semi, fontSize: 12, color: c.muted, letterSpacing: 0.6, textTransform: "uppercase" },
  thumbs: { flexDirection: "row", flexWrap: "wrap", gap: 10 },
  thumb: { width: 100, alignItems: "center", gap: 4 },
  img: { width: 100, height: 100, borderRadius: 12, backgroundColor: c.surfaceTertiary },
  state: { fontFamily: F.semi, fontSize: 11, color: c.info, textAlign: "center" },
  bad: { color: c.warning },
}));
