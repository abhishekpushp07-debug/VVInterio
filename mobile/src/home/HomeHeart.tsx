// HOME H5 — the ♥ on Home (present2/home/HomeHeart.jsx): capture → one Home design heart through the SAME endpoints as the web.
// POST /home2/{sid}/designs (multipart meta + picture [+ room_id]); 409 which_space → "Which space is this for?" (remembered per model);
// filled ♥ "Saved for <space>" → Remove (Undo: POST /hrt1/{sid}/undo) / Add note; one save in flight (a double tap saves one);
// not connected → "Add screenshot of the final design" (POST /home2/{sid}/screenshots). The picture is uploaded from a temporary
// file (phone) or an in-memory blob (web) and never kept.
import { Feather } from "@expo/vector-icons";
import * as FileSystem from "expo-file-system/legacy";
import { ImageManipulator, SaveFormat } from "expo-image-manipulator";
import * as ImagePicker from "expo-image-picker";
import { useCallback, useEffect, useRef, useState } from "react";
import { ActivityIndicator, Platform, Pressable, Text, View } from "react-native";

import { api, ApiError, errMsg, upload } from "@/src/api";
import { useBackLevel } from "@/src/backstack";
import { ItemNote } from "@/src/p2/notes2";
import { makeStyles } from "@/src/theme";
import { useToast } from "@/src/toast";
import { Btn, F, Input } from "@/src/ui";
import type { LocalFile } from "@/src/utils/upload";
import { Chip, Sheet } from "@/src/vv/parts";
import { homeProblem, withRef, type Design, type Space, type State } from "./connect";

export const NO_REPLY = "Couldn't take this design — try again";
const SHOT_MAX = 25 * 1024 * 1024;
const HEIC = "HEIC photos can't be read here — please send a JPG, PNG or WebP";
export const saveFail = (e: unknown) => (!(e instanceof ApiError) || e.offline ? "Couldn't save — no connection. Try again"
  : e.status >= 500 ? `Couldn't save — Ref ${e.reference || "unknown"}` : e.message);

// the design picture (a data URL from the site) → a part the upload can send; the temp file is removed after the upload
async function pictureFile(u: unknown): Promise<{ file: LocalFile; done: () => void }> {
  const m = typeof u === "string" ? /^data:(image\/(?:jpeg|png|webp));base64,(.*)$/s.exec(u) : null;
  if (!m) return { file: { uri: "data:application/octet-stream;base64,", name: "design", mimeType: "application/octet-stream" }, done: () => {} };
  if (Platform.OS === "web") return { file: { uri: u as string, name: "design", mimeType: m[1] }, done: () => {} };
  const path = `${FileSystem.cacheDirectory}home-design-${Date.now()}.${m[1].split("/")[1]}`;
  await FileSystem.writeAsStringAsync(path, m[2], { encoding: FileSystem.EncodingType.Base64 });
  return { file: { uri: path, name: "design", mimeType: m[1] }, done: () => { FileSystem.deleteAsync(path, { idempotent: true }).catch(() => {}); } };
}

export function useHomeDesigns(sid: string) {
  const [d, setD] = useState<{ designs: any[]; spaces: Space[] }>({ designs: [], spaces: [] });
  const load = useCallback(() => api(`/home2/${sid}/designs`).then(setD).catch(() => {}), [sid]);
  useEffect(() => { load(); }, [load]);
  return [d, load] as const;
}

export type HeartErr = { msg: string; retry: () => void } | null;
type Props = { sid: string; url: string; st: State | null; ask: () => Promise<Design>; onErr: (e: HeartErr) => void; dark?: boolean; onChanged?: () => void };

export function HomeHeart({ sid, url, st, ask, onErr, dark, onChanged }: Props) {
  const s = useStyles();
  const toast = useToast();
  const [d, load] = useHomeDesigns(sid);
  const [busy, setBusy] = useState(false);
  const [q, setQ] = useState<Design | null>(null);
  const [shot, setShot] = useState(false);
  const [menu, setMenu] = useState(false);
  const lock = useRef(false);
  useBackLevel(menu, () => setMenu(false));  // REQ-3144: back closes the top sheet first
  useBackLevel(!!q, () => setQ(null));
  useBackLevel(shot, () => setShot(false));
  const connected = !!st;
  const filled = connected ? d.designs.find((x) => x.hearted && x.link === st!.link) : null;
  const changed = () => { load(); onChanged?.(); };
  const post = async (reply: Design, roomId?: string) => {
    const { picture, type: _t, vv: _v, v: _n, ...meta } = reply;
    const pic = await pictureFile(picture);
    try {
      const r = await upload(`/home2/${sid}/designs`, pic.file, { meta: JSON.stringify(meta), ...(roomId ? { room_id: roomId } : {}) }, "picture");
      onErr(null); changed(); toast(`Saved for ${r.design.room}`, "info");
    } catch (e) {
      if (e instanceof ApiError && e.code === "which_space") { setQ(reply); return; }
      onErr({ msg: saveFail(e), retry: () => go(reply, roomId) });
    } finally { pic.done(); }
  };
  const go = async (again?: Design, roomId?: string) => {  // REQ-3078: one save in flight; a second tap while saving does nothing
    if (lock.current) return;
    lock.current = true; setBusy(true); onErr(null);
    try {
      let reply = again;
      if (!reply) { try { reply = await ask(); } catch { onErr({ msg: withRef(NO_REPLY, await homeProblem(sid, "capture_failed", url)), retry: () => go() }); return; } }
      await post(reply, roomId);
    } finally { lock.current = false; setBusy(false); }
  };
  const remove = async () => {
    setMenu(false);
    try {
      const r = await api(`/home2/${sid}/designs/${filled.id}`, { method: "DELETE" }); changed();
      toast(`Removed from ${filled.room}`, "info", { label: "Undo", onPress: () => { api(`/hrt1/${sid}/undo`, { method: "POST", body: { undo_id: r.undo_id } }).then(changed).catch((e) => toast(errMsg(e), "error")); } });
    } catch (e) { toast(errMsg(e), "error"); }
  };
  const tap = () => (filled ? setMenu(true) : connected ? go() : setShot(true));
  const label = filled ? `Saved for ${filled.room}` : `Heart this design${connected ? ` · ${[st!.space?.name, st!.title].filter(Boolean).join(" · ")}` : " · Add a screenshot"}`;
  return <>
    <Pressable onPress={tap} disabled={busy} accessibilityRole="button" accessibilityLabel={label} accessibilityState={{ busy, selected: !!filled }}
      style={({ pressed }) => [s.heart, dark && s.heartDark, pressed && { opacity: 0.8 }]} testID="home-heart" {...({ dataSet: { state: busy ? "busy" : filled ? "filled" : "empty" } } as object)}>
      {busy ? <ActivityIndicator size="small" color={dark ? "#FFFFFF" : "#A2384B"} /> : <Text style={[s.heartIcon, dark && { color: "#FFFFFF" }]}>{filled ? "♥" : "♡"}</Text>}
      <Text style={[s.heartText, dark && { color: "#FFFFFF" }]} numberOfLines={1}>{filled ? "Saved" : "Heart"}</Text>
    </Pressable>
    {menu && filled && <Sheet title={`Saved for ${filled.room}`} sub={filled.title} onClose={() => setMenu(false)} testID="home-heart-menu">
      <Btn kind="quiet" icon="trash-2" label="Remove" onPress={remove} testID="home-heart-remove" full />
      <View style={s.noteRow} testID="home-heart-note"><Feather name="file-text" size={16} color="#1F2A37" />
        <ItemNote sid={sid} c={{ key: filled.key, title: filled.title }} hearted step="homesite" room={filled.room_id} testID="home-heart-note-btn" /></View>
    </Sheet>}
    {q && <Sheet title="Which space is this for?" sub={q.space?.name ? `"${q.space.name}" on the site — we'll remember your answer for this model.` : "We'll file the design there."} onClose={() => setQ(null)} testID="home-which-space">
      <View style={s.grid}>{d.spaces.map((x) => <Chip key={x.id} label={x.name} onPress={() => { const r = q; setQ(null); lock.current = false; go(r, x.id); }} testID={`home-which-space-${x.id}`} />)}</View>
    </Sheet>}
    {shot && <Screenshot sid={sid} spaces={d.spaces} link={url} onClose={() => setShot(false)} onSaved={(x) => { changed(); toast(`Saved for ${x.room}`, "info"); }} />}
  </>;
}

type Picked = { file: LocalFile; label: string } | null;
async function pickShot(): Promise<{ picked: Picked; err: string }> {
  const r = await ImagePicker.launchImageLibraryAsync({ mediaTypes: ["images"], quality: 1, exif: false, allowsMultipleSelection: false });
  if (r.canceled || !r.assets?.length) return { picked: null, err: "" };
  const a = r.assets[0];
  const name = a.fileName || "screenshot.jpg";
  const type = (a.mimeType || "").toLowerCase();
  if (a.fileSize && a.fileSize > SHOT_MAX) return { picked: null, err: "The picture is larger than 25 MB" };
  if (/\.(heic|heif)$/i.test(name) || /hei[cf]/.test(type)) {  // HEIC: converted to JPG on the phone; the web preview can't read it
    if (Platform.OS === "web") return { picked: null, err: HEIC };
    try { const out = await (await ImageManipulator.manipulate(a.uri).renderAsync()).saveAsync({ format: SaveFormat.JPEG, compress: 0.9 });
      return { picked: { file: { uri: out.uri, name: name.replace(/\.[^.]+$/, ".jpg"), mimeType: "image/jpeg" }, label: `${name} → JPG` }, err: "" }; }
    catch { return { picked: null, err: HEIC }; }
  }
  if (type && !/^image\/(jpeg|png|webp)$/.test(type)) return { picked: null, err: "Only JPG, PNG or WebP pictures" };
  return { picked: { file: { uri: a.uri, name, mimeType: type || "image/jpeg" }, label: name }, err: "" };
}

function Screenshot({ sid, spaces, link, onClose, onSaved }: { sid: string; spaces: Space[]; link: string; onClose: () => void; onSaved: (x: any) => void }) {
  const s = useStyles();
  const [p, setP] = useState<Picked>(null);
  const [room, setRoom] = useState("");
  const [name, setName] = useState("");
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);
  const choose = async () => { setErr(""); const r = await pickShot().catch(() => ({ picked: null, err: "Couldn't open your photos" })); if (r.picked || r.err) { setP(r.picked); setErr(r.err); } };
  const save = async () => {
    setBusy(true); setErr("");
    try { const r = await upload(`/home2/${sid}/screenshots`, p!.file, { room_id: room, name, link: link || "" }); onSaved(r.design); onClose(); }
    catch (e) { setErr(saveFail(e)); } finally { setBusy(false); }
  };
  return <Sheet title="Add screenshot of the final design" sub="This site isn't connected yet, so take a screenshot of the finished design and add it here." onClose={onClose} testID="home-shot">
    <Pressable onPress={choose} accessibilityRole="button" style={s.drop} testID="home-shot-file">
      <Feather name="image" size={20} color="#1F2A37" /><Text style={s.dropText} numberOfLines={2}>{p ? p.label : "Choose one JPG, PNG or WebP (up to 25 MB)"}</Text></Pressable>
    <Text style={s.label}>Which space is this for?</Text>
    <View style={s.grid} testID="home-shot-space">{spaces.map((x) => <Chip key={x.id} label={x.name} on={room === x.id} onPress={() => setRoom(x.id)} testID={`home-shot-space-${x.id}`} />)}</View>
    <Input value={name} onChangeText={setName} maxLength={120} placeholder="Name (optional)" testID="home-shot-name" />
    {err ? <Text style={s.err} accessibilityRole="alert" testID="home-shot-error">{err}</Text> : null}
    <Btn label={busy ? "Saving…" : "Save design"} icon="heart" loading={busy} disabled={!p || !room || busy} onPress={save} testID="home-shot-save" full />
  </Sheet>;
}

const useStyles = makeStyles(() => ({
  heart: { minHeight: 44, flexDirection: "row", alignItems: "center", gap: 6, paddingHorizontal: 14, borderRadius: 22, backgroundColor: "#FFFFFF", borderWidth: 1, borderColor: "rgba(162,56,75,0.25)" },
  heartDark: { backgroundColor: "rgba(255,255,255,0.18)", borderColor: "rgba(255,255,255,0.3)" },
  heartIcon: { fontSize: 20, lineHeight: 22, color: "#A2384B" },
  heartText: { fontFamily: F.semi, fontSize: 14, color: "#1F2A37" },
  noteRow: { minHeight: 44, flexDirection: "row", alignItems: "center", gap: 8, paddingHorizontal: 4 },
  grid: { flexDirection: "row", flexWrap: "wrap", gap: 8 },
  drop: { minHeight: 88, alignItems: "center", justifyContent: "center", gap: 6, borderRadius: 18, borderWidth: 1, borderStyle: "dashed", borderColor: "rgba(31,42,55,0.25)", backgroundColor: "rgba(255,255,255,0.6)", paddingHorizontal: 16 },
  dropText: { fontFamily: F.sans, fontSize: 14, color: "#5B6573", textAlign: "center" },
  label: { fontFamily: F.semi, fontSize: 13, color: "#5B6573" },
  err: { fontFamily: F.semi, fontSize: 14, color: "#A2384B" },
}));
