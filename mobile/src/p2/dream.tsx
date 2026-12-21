// DRM1 "Upload your dream" on the phone (present2/dream/DreamPanel + DreamFile): pictures the family brings become their choice in that room
// and join the library. Pick from the gallery → per picture: Product / Vibe, caption (≤120), room, category (free guess from the name / caption)
// or style, tags → Save (multipart /drm1/{sid}/upload). Saved tiles, Remove with 10 s Undo, PDF status read-only. PDFs are added on the web.
import { Feather } from "@expo/vector-icons";
import { useCallback, useEffect, useState } from "react";
import { Pressable, ScrollView, Text, TextInput, View, useWindowDimensions } from "react-native";

import { api, errMsg, mediaUrl, upload } from "@/src/api";
import { AuthImage } from "@/src/AuthImage";
import { pickAssets } from "@/src/files";
import { toJpeg } from "@/src/spec/Uploader";
import { makeStyles } from "@/src/theme";
import { useToast } from "@/src/toast";
import { Btn, F, IconBtn, Loading } from "@/src/ui";
import { Sheet } from "@/src/vv/parts";

type Pick = { key: string; uri: string; name: string; err?: string };
const STATUS: Record<string, string> = { reading: "Reading…", review: "Ready to review", added: "Products added" };

function Chips({ list, value, onPick, testID }: { list: [string, string][]; value?: string | null; onPick: (k: string) => void; testID: string }) {
  const s = useStyles();
  return <ScrollView horizontal showsHorizontalScrollIndicator={false} keyboardShouldPersistTaps="handled" contentContainerStyle={{ gap: 6 }} testID={testID}>
    {list.map(([k, label]) => <Pressable key={k} onPress={() => onPick(k)} accessibilityRole="button" accessibilityState={{ selected: value === k }} style={[s.chip, value === k && s.chipOn]} testID={`${testID}-${k}`}>
      <Text style={[s.chipText, value === k && { color: "#FFFFFF" }]} numberOfLines={1}>{label}</Text></Pressable>)}
  </ScrollView>;
}

function DreamFile({ f, i, panel, onSave, onDrop }: { f: Pick; i: number; panel: any; onSave: (fields: Record<string, string>, meta: any) => void; onDrop: () => void }) {
  const s = useStyles();
  const [kind, setKind] = useState("product");
  const [caption, setCaption] = useState("");
  const [tags, setTags] = useState("");
  const [room, setRoom] = useState<string>(panel.rooms[0]?.id);
  const [cat, setCat] = useState<string | null>(null);
  const [manual, setManual] = useState(false);
  const [other, setOther] = useState(false);
  const [style, setStyle] = useState("");
  const lab: Record<string, string> = Object.fromEntries(panel.categories.map((c: any) => [c.key, c.label]));
  const rm = panel.rooms.find((r: any) => r.id === room) || panel.rooms[0];
  useEffect(() => {  // free preselection from the file name (+ caption once typed), until staff pick one themselves
    if (manual || kind !== "product") return undefined;
    const t = setTimeout(() => api("/drm1/guess/category", { params: { name: f.name, caption } }).then((r) => {
      const g = r.category; if (!g) return;
      setCat(g);
      if (!caption) { const fit = panel.rooms.find((x: any) => x.name !== "Whole home" && x.chips.includes(g)); if (fit) setRoom(fit.id); }
    }).catch(() => {}), caption ? 350 : 0);
    return () => clearTimeout(t);
  }, [caption, kind, manual]); // eslint-disable-line react-hooks/exhaustive-deps -- room follows the first guess only
  const roomChips: string[] = (rm?.chips || []).slice(0, rm?.name === "Whole home" ? 10 : 14);
  const catList = [...new Set([...(cat && !roomChips.includes(cat) ? [cat] : []), ...roomChips])].map((k) => [k, lab[k] || k] as [string, string]);
  const ready = !!caption.trim() && !!room && (kind !== "product" || !!cat);
  const id = `drm1-file-${i}`;
  return <View style={s.file} testID={id}>
    <View style={{ flexDirection: "row", gap: 12 }}>
      <AuthImage uri={f.uri} style={s.preview} alt="" />
      <View style={{ flex: 1, minWidth: 0, gap: 6 }}>
        <View style={{ flexDirection: "row", alignItems: "center" }}><Text style={[s.name, { flex: 1 }]} numberOfLines={1} testID={`${id}-name`}>{f.name}</Text><IconBtn name="x" label="Leave this file out" onPress={onDrop} testID={`${id}-drop`} /></View>
        <Chips list={[["product", "Product picture"], ["vibe", "Vibe / mood picture"]]} value={kind} onPick={setKind} testID={`${id}-kind`} />
      </View>
    </View>
    <TextInput value={caption} onChangeText={setCaption} maxLength={120} placeholder="Caption — what the family said about it" placeholderTextColor="#8A93A0" style={s.input} testID={`${id}-caption`} />
    <Text style={[s.small, { textAlign: "right" }]}>{caption.length}/120</Text>
    <Text style={s.label}>Room</Text>
    <Chips list={panel.rooms.map((r: any) => [r.id, r.name])} value={room} onPick={setRoom} testID={`${id}-room`} />
    {kind === "product" && <><Text style={s.label}>Category</Text>
      <Chips list={[...catList, ["other", other ? "Other ▾" : "Other…"]]} value={cat} onPick={(k) => { if (k === "other") setOther(true); else { setCat(k); setManual(true); } }} testID={`${id}-cat`} /></>}
    {other && <Sheet title="Choose a category" onClose={() => setOther(false)} testID={`${id}-cat-other-select`}>
      <ScrollView style={{ maxHeight: 420 }} contentContainerStyle={{ gap: 6 }}>{panel.categories.map((c: any) => <Btn key={c.key} kind={cat === c.key ? "primary" : "quiet"} label={`${c.label} · ${c.group}`} onPress={() => { setCat(c.key); setManual(true); setOther(false); }} testID={`${id}-cat-other-${c.key}`} full />)}</ScrollView>
    </Sheet>}
    {kind === "vibe" && <><Text style={s.label}>Style (optional — brings that look&apos;s products)</Text>
      <Chips list={[["", "No style — just the picture"], ...panel.styles.map((x: any) => [x.id, x.name] as [string, string])]} value={style} onPick={setStyle} testID={`${id}-style`} /></>}
    <Text style={s.label}>Tags</Text>
    <TextInput value={tags} onChangeText={setTags} placeholder="Add tags, separated by commas" placeholderTextColor="#8A93A0" style={s.input} testID={`${id}-tags-input`} />
    {f.err ? <Text style={s.err} accessibilityRole="alert" testID={`${id}-error`}>{f.err}</Text> : null}
    <Btn label="Save" disabled={!ready} testID={`${id}-save`} onPress={() => onSave(
      { kind, caption: caption.trim(), tags: tags.split(",").map((t) => t.trim()).filter(Boolean).slice(0, 12).join(","), room_id: room, category: kind === "product" ? cat || "" : "", style_id: kind === "vibe" ? style : "" },
      { kind, caption: caption.trim(), room: rm?.name, category_label: kind === "product" ? lab[cat || ""] : null })} />
  </View>;
}

export function DreamPanel({ sid, onChanged }: { sid: string; onChanged?: () => void }) {
  const s = useStyles();
  const toast = useToast();
  const { width } = useWindowDimensions();
  const [p, setP] = useState<any>(null);
  const [files, setFiles] = useState<Pick[]>([]);
  const [saving, setSaving] = useState<any[]>([]);
  const load = useCallback(() => api(`/drm1/${sid}`).then(setP).catch((e) => setP({ error: errMsg(e, "Couldn't load dream uploads") })), [sid]);
  useEffect(() => { load(); }, [load]);
  useEffect(() => {  // PDFs being read: poll their status every 3 s
    if (!p?.uploads?.some((u: any) => u.status === "reading")) return undefined;
    const t = setInterval(() => Promise.all(p.uploads.filter((u: any) => u.status === "reading").map((u: any) => api(`/drm1/${sid}/uploads/${u.id}/status`)))
      .then((rs) => { if (rs.some((r: any) => r.status !== "reading")) load(); }).catch(() => {}), 3000);
    return () => clearInterval(t);
  }, [p, sid, load]);
  if (!p) return <Loading testID="drm1-loading" />;
  if (p.error) return <Text style={s.err} accessibilityRole="alert" testID="drm1-load-error">{p.error}</Text>;
  const choose = async () => {
    const list = await pickAssets("gallery", () => {});
    const room = p.limits.per_home - p.count - files.length;
    const add: Pick[] = [];
    for (const [i, a] of list.entries()) {
      if (i >= room) { toast(`Up to ${p.limits.per_home} dream uploads per home — remove one to add more`, "error"); break; }
      if ((a.fileSize || 0) > p.limits.image_mb * 1024 * 1024) { toast(`${a.fileName || "This picture"} is too large — pictures up to ${p.limits.image_mb} MB`, "error"); continue; }
      try { const j = await toJpeg(a); add.push({ key: `${a.uri}-${Date.now()}-${i}`, uri: j.uri, name: (a.fileName || `dream-${i + 1}`).replace(/\.[^.]+$/, "") + ".jpg" }); }
      catch { toast("Couldn't read that picture — try another", "error"); }
    }
    if (add.length) setFiles((x) => [...x, ...add]);
  };
  const send = async (f: Pick, fields: Record<string, string>, meta: any) => {
    setFiles((x) => x.filter((y) => y.key !== f.key));
    setSaving((x) => [{ key: f.key, uri: f.uri, ...meta }, ...x]);
    try {
      const u = await upload(`/drm1/${sid}/upload`, { uri: f.uri, mimeType: "image/jpeg", name: f.name }, fields);
      setSaving((x) => x.filter((t) => t.key !== f.key));
      setP((x: any) => ({ ...x, uploads: [u, ...x.uploads], count: x.count + 1 }));
      onChanged?.();
      toast(u.kind === "product" ? `${u.caption} added to ${u.room} · ${u.category_label} · in World of Aesthetics now` : `${u.caption} added to ${u.room} · in the Vibe Board now`, "info");
    } catch (e) {
      setSaving((x) => x.filter((t) => t.key !== f.key));
      setFiles((x) => [{ ...f, err: errMsg(e, `Couldn't upload ${f.name} — try again`) }, ...x]);
    }
  };
  const remove = async (u: any) => {
    try {
      const r = await api(`/drm1/${sid}/uploads/${u.id}/remove`, { method: "POST" });
      setP((x: any) => ({ ...x, uploads: x.uploads.filter((y: any) => y.id !== u.id), count: x.count - 1 })); onChanged?.();
      toast(`Removed ${u.caption} · the library copy stays`, "info", { label: "Undo", onPress: () => api(`/drm1/${sid}/undo`, { method: "POST", body: { undo_id: r.undo_id } }).then(() => { load(); onChanged?.(); }).catch((e) => toast(errMsg(e, "Couldn't undo"), "error")) });
    } catch (e) { toast(errMsg(e, `Couldn't remove ${u.caption}`), "error"); }
  };
  const cols = width >= 768 ? 3 : 2;
  const tw = `${100 / cols}%` as const;
  return <View style={s.panel} testID="drm1-panel">
    <View style={s.head}><View style={{ flex: 1 }}><Text style={s.eyebrow}>From the family</Text><Text style={s.title}>Upload your dream</Text>
      <Text style={s.small}>Pictures and PDFs they bring become their choice in that room — and join our library.</Text></View>
      <Text style={s.small} testID="drm1-count">{p.count} of {p.limits.per_home}</Text></View>
    {p.can_edit && <View style={s.drop} testID="drm1-drop">
      <Feather name="image" size={28} color="#5B6676" />
      <Btn label="Choose pictures" icon="plus" onPress={choose} testID="drm1-choose" />
      <Text style={s.small}>jpg · png · webp · heic up to {p.limits.image_mb} MB · PDFs are added on the web</Text>
    </View>}
    {files.length > 0 && <View style={{ gap: 12 }} testID="drm1-files">{files.map((f, i) => <DreamFile key={f.key} f={f} i={i} panel={p} onSave={(fields, meta) => send(f, fields, meta)} onDrop={() => setFiles((x) => x.filter((y) => y.key !== f.key))} />)}</View>}
    {(p.uploads.length > 0 || saving.length > 0) && <View style={s.grid} testID="drm1-uploads">
      {saving.map((t) => <View key={t.key} style={{ width: tw, padding: 5 }}><View style={s.tile} testID="drm1-saving"><AuthImage uri={t.uri} style={[s.tilePic, { opacity: 0.7 }]} alt="" />
        <View style={s.tileBody}><Text style={s.tileTitle} numberOfLines={2}>{t.caption}</Text><Text style={s.small}>Saving…</Text></View></View></View>)}
      {p.uploads.map((u: any) => <View key={u.id} style={{ width: tw, padding: 5 }}><View style={s.tile} testID={`drm1-upload-${u.id}`}>
        {u.asset_id ? <AuthImage uri={mediaUrl(u.asset_id)} style={s.tilePic} alt={u.caption} lazy /> : <View style={[s.tilePic, s.center]}><Feather name="file-text" size={32} color="#5B6676" /></View>}
        <View style={s.tileBody}>
          <Text style={s.tileTitle} numberOfLines={2}>{u.caption}</Text>
          <Text style={s.small} numberOfLines={1} testID={`drm1-upload-sub-${u.id}`}>{[u.room, u.kind === "product" ? u.category_label : u.kind === "vibe" ? "Vibe" : "PDF"].filter(Boolean).join(" · ")}</Text>
          <View style={{ flexDirection: "row", flexWrap: "wrap", gap: 4 }}><Text style={s.badge}>Your upload</Text>
            {u.kind === "pdf" && <Text style={s.badgeQuiet} testID={`drm1-upload-status-${u.id}`}>{STATUS[u.status] || "Couldn't read — add by hand"}</Text>}
            {u.lib?.woa === "waiting for 6" && <Text style={s.badgeQuiet}>Library · waiting for 6</Text>}</View>
        </View>
        {p.can_edit && <Pressable onPress={() => remove(u)} style={s.remove} accessibilityRole="button" accessibilityLabel={`Remove ${u.caption}`} testID={`drm1-upload-remove-${u.id}`}><Feather name="trash-2" size={16} color="#5B6676" /></Pressable>}
      </View></View>)}
    </View>}
    {!p.uploads.length && !files.length && !p.can_edit && <Text style={s.small} testID="drm1-empty">No dream uploads yet</Text>}
  </View>;
}

const useStyles = makeStyles((c) => ({
  panel: { borderRadius: 28, backgroundColor: "#FBF7EF", borderWidth: 1, borderColor: c.border, padding: 18, gap: 14 },
  head: { flexDirection: "row", alignItems: "flex-end", gap: 12 },
  eyebrow: { fontFamily: F.semi, fontSize: 11, letterSpacing: 2, textTransform: "uppercase", color: c.muted },
  title: { fontFamily: F.serif, fontSize: 28, color: c.onSurface },
  small: { fontFamily: F.sans, fontSize: 12, color: c.muted },
  label: { fontFamily: F.semi, fontSize: 11, letterSpacing: 1.6, textTransform: "uppercase", color: c.muted },
  err: { fontFamily: F.sans, fontSize: 14, color: "#A2384B" },
  drop: { alignItems: "center", gap: 10, borderRadius: 22, borderWidth: 2, borderStyle: "dashed", borderColor: c.border, backgroundColor: "rgba(255,255,255,0.6)", padding: 20 },
  file: { gap: 8, borderRadius: 24, backgroundColor: "rgba(255,255,255,0.9)", borderWidth: 1, borderColor: c.border, padding: 14 },
  preview: { width: 88, height: 88, borderRadius: 16 },
  name: { fontFamily: F.semi, fontSize: 14, color: c.onSurface },
  input: { minHeight: 44, borderRadius: 12, borderWidth: 1, borderColor: c.border, backgroundColor: c.surface, paddingHorizontal: 14, fontFamily: F.sans, fontSize: 15, color: c.onSurface },
  chip: { minHeight: 44, justifyContent: "center", borderRadius: 999, borderWidth: 1, borderColor: c.border, backgroundColor: c.surfaceSecondary, paddingHorizontal: 14, maxWidth: 260 },
  chipOn: { backgroundColor: c.onSurface, borderColor: c.onSurface },
  chipText: { fontFamily: F.sans, fontSize: 13, color: c.onSurface },
  grid: { flexDirection: "row", flexWrap: "wrap", marginHorizontal: -5 },
  tile: { borderRadius: 20, overflow: "hidden", backgroundColor: c.surfaceSecondary, borderWidth: 1, borderColor: c.border },
  tilePic: { width: "100%", aspectRatio: 4 / 3, backgroundColor: "#EFE9E0" },
  center: { alignItems: "center", justifyContent: "center" },
  tileBody: { padding: 10, gap: 4 },
  tileTitle: { fontFamily: F.semi, fontSize: 13, lineHeight: 17, color: c.onSurface },
  badge: { fontFamily: F.semi, fontSize: 10, color: "#FFFFFF", backgroundColor: "#8A4F0E", borderRadius: 999, paddingHorizontal: 8, paddingVertical: 2, overflow: "hidden" },
  badgeQuiet: { fontFamily: F.semi, fontSize: 10, color: c.muted, backgroundColor: "#EFE9E0", borderRadius: 999, paddingHorizontal: 8, paddingVertical: 2, overflow: "hidden" },
  remove: { position: "absolute", right: 6, top: 6, width: 44, height: 44, borderRadius: 22, backgroundColor: "rgba(255,255,255,0.92)", alignItems: "center", justifyContent: "center" },
}));
