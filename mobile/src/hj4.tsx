// HJ4 on the phone (pages/hj4/*): Studio → Home Jewels → Upload (Owner / Designer, only while the Owner switch "Home Jewels upload" is on).
// Pictures from the camera or the library (multi-select, originals — never re-encoded, so duplicates are found) → free check (quality,
// duplicates, guessed category, title, palette) → category (required), tag chips, title, brand → Save N. PDFs through the document picker →
// the shared free reader → review grid → "Add N to Home Jewels". My uploads: search, Edit, Undo this upload / Restore. No prices.
import { Feather } from "@expo/vector-icons";
import * as DocumentPicker from "expo-document-picker";
import * as ImagePicker from "expo-image-picker";
import { useCallback, useEffect, useState } from "react";
import { Alert, Platform, Pressable, ScrollView, Text, TextInput, View, useWindowDimensions } from "react-native";

import { abs, api, errWithRef, upload } from "@/src/api";
import { AuthImage } from "@/src/AuthImage";
import { makeStyles } from "@/src/theme";
import { useToast } from "@/src/toast";
import { Btn, F } from "@/src/ui";
import { Sheet } from "@/src/vv/parts";
import { ZoomViewer } from "@/src/ZoomViewer";

type Cat = { key: string; name: string; excluded?: boolean };
type Tags = { room: string[]; style: string | null; material: string[]; placement: string | null; size: string | null };
type File = { uri: string; name: string; mimeType: string };
const MULTI: Record<string, number> = { room: 3, material: 3 };
const GROUPS: [keyof Tags, string][] = [["room", "Room"], ["style", "Style"], ["material", "Material"], ["placement", "Placement"], ["size", "Size"]];
export const emptyTags = (): Tags => ({ room: [], style: null, material: [], placement: null, size: null });
const newBatch = () => `b-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 7)}`;
const slug = (v: string) => v.toLowerCase().replace(/[^a-z0-9]+/g, "-");
const when = (iso: string) => new Date(iso).toLocaleString("en-IN", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });

export function useHj4On(): [boolean | null, (v: boolean) => void] {
  const [on, setOn] = useState<boolean | null>(null);
  useEffect(() => { api("/hj4/settings").then((r) => setOn(!!r.upload), () => setOn(false)); }, []);
  return [on, setOn];
}

export function Hj4Switch({ on, setOn }: { on: boolean; setOn: (v: boolean) => void }) {  // Owner only
  const s = useStyles();
  const toast = useToast();
  const flip = () => api("/hj4/settings", { method: "PUT", body: { upload: !on } }).then((r) => { setOn(!!r.upload); toast(r.upload ? "Home Jewels upload is on" : "Home Jewels upload is off", "info"); }, (e) => toast(errWithRef(e, "Couldn't change it"), "error"));
  return <View style={s.switchCard} testID="hj4-switch">
    <View style={{ flex: 1, minWidth: 0 }}><Text style={s.bold}>Home Jewels upload</Text><Text style={s.small}>Owner and Designers add their own pictures and catalogue PDFs</Text></View>
    <Pressable onPress={flip} accessibilityRole="switch" accessibilityState={{ checked: on }} accessibilityLabel="Home Jewels upload" style={[s.toggle, on && s.toggleOn]} testID="hj4-switch-toggle"><View style={[s.knob, on && { alignSelf: "flex-end" }]} /></Pressable>
  </View>;
}

function TagChips({ vocab, tags, onChange, testID }: { vocab: any; tags: Tags; onChange: (t: Tags) => void; testID: string }) {
  const s = useStyles();
  const [more, setMore] = useState(false);
  const flip = (k: keyof Tags, v: string) => {
    if (MULTI[k]) { const cur = tags[k] as string[]; const has = cur.includes(v); if (!has && cur.length >= MULTI[k]) return; onChange({ ...tags, [k]: has ? cur.filter((x) => x !== v) : [...cur, v] }); }
    else onChange({ ...tags, [k]: tags[k] === v ? null : v });
  };
  return <View style={{ gap: 8 }} testID={testID}>
    {(more ? GROUPS : GROUPS.slice(0, 3)).map(([k, label]) => <View key={k} style={{ gap: 4 }}>
      <Text style={s.group}>{label}{MULTI[k] ? ` · ${MULTI[k]}` : ""}</Text>
      <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ gap: 6 }}>
        {(vocab?.[k] || []).map((v: string) => { const on = MULTI[k] ? (tags[k] as string[]).includes(v) : tags[k] === v;
          return <Pressable key={v} onPress={() => flip(k, v)} accessibilityRole="button" accessibilityState={{ selected: on }} style={[s.chip, on && s.chipOn]} testID={`${testID}-${k}-${slug(v)}`}><Text style={[s.chipText, on && { color: "#FFFFFF" }]}>{v}</Text></Pressable>; })}
      </ScrollView>
    </View>)}
    <Pressable onPress={() => setMore(!more)} accessibilityRole="button" style={{ minHeight: 44, justifyContent: "center", alignSelf: "flex-start" }} testID={`${testID}-more`}><Text style={s.link}>{more ? "Fewer tags" : "Placement and size"}</Text></Pressable>
  </View>;
}

function Palette({ colours, testID }: { colours?: any[]; testID: string }) {
  if (!colours?.length) return null;
  return <View style={{ flexDirection: "row", gap: 4 }} testID={testID}>{colours.map((c) => <View key={c.hex} accessibilityLabel={`${c.name} ${Math.round((c.share || 0) * 100)}%`} style={{ width: 20, height: 20, borderRadius: 10, backgroundColor: c.hex, borderWidth: 1, borderColor: "rgba(0,0,0,0.1)" }} />)}</View>;
}

function CategorySelect({ cats, value, onChange, testID }: { cats: Cat[]; value: string | null; onChange: (v: string | null) => void; testID: string }) {
  const s = useStyles();
  const [open, setOpen] = useState(false);
  const [q, setQ] = useState("");
  const name = cats.find((c) => c.key === value)?.name;
  const list = cats.filter((c) => !q || c.name.toLowerCase().includes(q.toLowerCase()));
  return <>
    <Pressable onPress={() => setOpen(true)} accessibilityRole="button" accessibilityLabel={name ? `Category ${name}` : "Choose a category"} style={s.select} testID={testID}>
      <Text style={[s.selectText, !value && { color: "#A2384B" }]} numberOfLines={1}>{name || "Choose a category"}</Text><Feather name="chevron-down" size={16} color="#5B6676" /></Pressable>
    {open && <Sheet title="Choose a category" onClose={() => setOpen(false)} testID={`${testID}-sheet`}>
      <TextInput value={q} onChangeText={setQ} placeholder="Find a category" placeholderTextColor="#8A93A0" style={s.input} autoCapitalize="none" testID={`${testID}-find`} />
      <ScrollView style={{ maxHeight: 380 }} keyboardShouldPersistTaps="handled" contentContainerStyle={{ gap: 4 }}>
        {list.map((c) => <Pressable key={c.key} onPress={() => { onChange(c.key); setOpen(false); setQ(""); }} accessibilityRole="button" style={[s.opt, value === c.key && s.chipOn]} testID={`${testID}-opt-${c.key}`}>
          <Text style={[s.chipText, value === c.key && { color: "#FFFFFF" }]}>{c.name}</Text></Pressable>)}
      </ScrollView>
    </Sheet>}
  </>;
}

type Pic = { key: string; file: File; check: any; category: string | null; tags: Tags; title: string; brand: string; keepNear: boolean; result: any };
const newPicture = (file: File, check: any): Pic => ({ key: `${file.name}-${Math.random().toString(36).slice(2, 7)}`, file, check, category: check.category || null, tags: emptyTags(), title: check.title || "", brand: "", keepNear: false, result: null });

function Result({ r, onOpen }: { r: any; onOpen: (u: string | null) => void }) {
  const s = useStyles();
  if (!r) return null;
  if (r.error) return <Text style={s.err} testID="hj4-pic-error">{r.error}</Text>;
  if (r.skipped) return <View style={s.line} testID="hj4-pic-skipped"><Text style={s.small}>Already in Home Jewels ·</Text><Pressable onPress={() => onOpen(abs(r.item?.large || r.item?.card))} style={s.open} testID="hj4-pic-open"><Text style={s.link}>Open</Text></Pressable></View>;
  if (r.near) return <Text style={s.warn} testID="hj4-pic-near">Looks like a jewel already in Home Jewels</Text>;
  return <Text style={s.ok} testID="hj4-pic-added">✓ Added · {r.added.status === "approved" ? "approved" : "ready for the Owner"}{r.small ? " · small picture" : ""}</Text>;
}

function PictureCard({ p, i, cats, vocab, set, drop, onOpen }: { p: Pic; i: number; cats: Cat[]; vocab: any; set: (v: Partial<Pic>) => void; drop: () => void; onOpen: (u: string | null) => void }) {
  const s = useStyles();
  const { width } = useWindowDimensions();
  const c = p.check;
  const done = p.result?.added || p.result?.skipped;
  const id = `hj4-pic-${i}`;
  const side = width >= 768 ? 180 : 112;
  return <View style={[s.card, done && { opacity: 0.7 }]} testID={id}>
    <View style={{ flexDirection: "row", gap: 12 }}>
      <View>
        <AuthImage uri={p.file.uri} style={{ width: side, height: side, borderRadius: 16 }} alt={p.title || p.file.name} />
        {!done && <Pressable onPress={drop} accessibilityRole="button" accessibilityLabel="Remove" style={s.remove} testID={`${id}-remove`}><Feather name="x" size={16} color="#FFFFFF" /></Pressable>}
      </View>
      <View style={{ flex: 1, minWidth: 0, gap: 6 }}>
        <Text style={s.bold} numberOfLines={2} testID={`${id}-name`}>{p.file.name}</Text>
        <Text style={s.small}>{c.width}×{c.height}</Text>
        <Palette colours={c.palette} testID={`${id}-palette`} />
        {c.small && <Text style={s.smallNote} testID={`${id}-small`}>Small picture — fine, but sharper is better</Text>}
      </View>
    </View>
    {c.duplicate && !p.result && <View style={s.line} testID={`${id}-dupe`}><Text style={s.small}>Already in Home Jewels ·</Text>
      <Pressable onPress={() => onOpen(abs(c.duplicate_item?.large || c.duplicate_item?.card))} style={s.open} testID={`${id}-open`}><Text style={s.link}>Open</Text></Pressable><Text style={s.small}>· not added again</Text></View>}
    {c.near && !p.result?.added && <Pressable onPress={() => set({ keepNear: !p.keepNear })} accessibilityRole="checkbox" accessibilityState={{ checked: p.keepNear }} style={s.check} testID={`${id}-near`}>
      <View style={[s.box, p.keepNear && s.boxOn]} testID={`${id}-keep`}>{p.keepNear && <Feather name="check" size={14} color="#FFFFFF" />}</View>
      <Text style={[s.warn, { flex: 1 }]}>Looks like one already in Home Jewels · Keep anyway</Text></Pressable>}
    <CategorySelect cats={cats} value={p.category} onChange={(v) => set({ category: v })} testID={`${id}-category`} />
    <TextInput value={p.title} onChangeText={(t) => set({ title: t })} maxLength={80} placeholder="Title (optional)" placeholderTextColor="#8A93A0" style={s.input} testID={`${id}-title`} />
    <TextInput value={p.brand} onChangeText={(t) => set({ brand: t })} maxLength={80} placeholder="Source or brand (optional)" placeholderTextColor="#8A93A0" style={s.input} testID={`${id}-brand`} />
    <TagChips vocab={vocab} tags={p.tags} onChange={(t) => set({ tags: t })} testID={`${id}-tags`} />
    <Result r={p.result} onOpen={onOpen} />
  </View>;
}

function PictureList({ pics, setPics, cats, vocab, batch, onSaved, onOpen }: { pics: Pic[]; setPics: (f: (p: Pic[]) => Pic[]) => void; cats: Cat[]; vocab: any; batch: string; onSaved: (n: number) => void; onOpen: (u: string | null) => void }) {
  const s = useStyles();
  const toast = useToast();
  const [busy, setBusy] = useState(false);
  const todo = pics.filter((p) => !p.result?.added && !p.result?.skipped && !p.check.duplicate);
  const missing = todo.filter((p) => !p.category).length;
  const save = async () => {
    if (busy) return;
    setBusy(true);
    let added = 0;
    for (const p of todo) {
      let result;
      try { result = await upload("/hj4/pictures", p.file, { category: p.category!, tags: JSON.stringify(p.tags), title: p.title, brand: p.brand, batch, keep_near: p.keepNear ? "true" : "false" }); }
      catch (e) { result = { error: errWithRef(e, "Couldn't save this picture") }; }
      if (result.added) added += 1;
      setPics((ps) => ps.map((x) => (x.key === p.key ? { ...x, result } : x)));
    }
    setBusy(false);
    if (added) onSaved(added); else toast("Nothing new was added", "info");
  };
  if (!pics.length) return null;
  return <View style={{ gap: 12 }} testID="hj4-pictures">
    <Text style={s.h3}>Pictures</Text>
    <View style={{ gap: 4 }}><CategorySelect cats={cats} value={null} onChange={(category) => setPics((ps) => ps.map((p) => (p.result?.added ? p : { ...p, category })))} testID="hj4-set-all-category" /><Text style={s.small}>sets the category for all</Text></View>
    {pics.map((p, i) => <PictureCard key={p.key} p={p} i={i} cats={cats} vocab={vocab} onOpen={onOpen} set={(v) => setPics((ps) => ps.map((x) => (x.key === p.key ? { ...x, ...v } : x)))} drop={() => setPics((ps) => ps.filter((x) => x.key !== p.key))} />)}
    {todo.length > 0 && <View style={s.saveBar}>
      <Text style={s.saveText} testID="hj4-save-summary">{todo.length} to save{missing ? ` · ${missing} need a category` : ""}</Text>
      <Btn kind="quiet" label={`Save ${todo.length} to Home Jewels`} loading={busy} disabled={busy || missing > 0} onPress={save} testID="hj4-save" />
    </View>}
  </View>;
}

function PdfCard({ job, cats, i, onAdded }: { job: any; cats: Cat[]; i: number; onAdded: (n: number, b: string) => void }) {
  const s = useStyles();
  const toast = useToast();
  const { width } = useWindowDimensions();
  const [st, setSt] = useState<any>({ status: "reading", page: 0, pages: job.pages });
  const [rows, setRows] = useState<any[] | null>(null);
  const [busy, setBusy] = useState(false);
  const [done, setDone] = useState<any>(null);
  useEffect(() => {
    if (st.status !== "reading") return undefined;
    const t = setInterval(() => api(`/hj4/pdfs/${job.job_id}`).then((r) => { setSt(r); if (r.items) setRows(r.items.map((x: any) => ({ ...x, on: x.on && !x.small && x.status !== "added" }))); }).catch(() => {}), 2000);
    return () => clearInterval(t);
  }, [st.status, job.job_id]);
  const set = (id: string, v: any) => setRows((rs) => (rs || []).map((r) => (r.id === id ? { ...r, ...v } : r)));
  const picked = (rows || []).filter((r) => r.on);
  const retry = () => api(`/hj4/pdfs/${job.job_id}/retry`, { method: "POST" }).then(() => setSt({ status: "reading", page: 0, pages: st.pages }), (e) => toast(errWithRef(e, "Couldn't retry"), "error"));
  const ai = () => api(`/hj4/pdfs/${job.job_id}/ai`, { method: "POST" }).then(() => { toast("Reading with AI — stops before $0.50", "info"); setSt({ ...st, status: "reading" }); }, (e) => toast(errWithRef(e, "AI read isn't available"), "error"));
  const add = async () => {
    setBusy(true);
    try {
      const r = await api(`/hj4/pdfs/${job.job_id}/add`, { method: "POST", body: { items: picked.map((x) => ({ id: x.id, category: x.category, title: x.title || "", tags: {} })) } });
      setDone(r);
      r.added.forEach((a: any) => { const row = (rows || []).find((x) => x.id === a.origin?.candidate); if (row) set(row.id, { status: "added", on: false }); });
      if (r.added.length) onAdded(r.added.length, r.batch);
    } catch (e) { toast(errWithRef(e, "Couldn't add these"), "error"); }
    setBusy(false);
  };
  const pct = st.pages ? Math.round((100 * (st.page || 0)) / st.pages) : 0;
  const cols = width >= 768 ? 3 : 2;
  const id = `hj4-pdf-${i}`;
  return <View style={s.card} testID={id}>
    <View style={s.line}><Feather name="file-text" size={18} color="#5B6676" /><Text style={[s.bold, { flexShrink: 1 }]} numberOfLines={1}>{job.name}</Text><Text style={s.small}>{st.pages} {st.pages === 1 ? "page" : "pages"}</Text></View>
    {st.status === "reading" && <View testID={`${id}-reading`}><View style={s.track}><View style={[s.fill, { width: `${Math.max(pct, 4)}%` }]} /></View>
      <Text style={[s.small, { marginTop: 6 }]}>Reading page {st.page || 0} of {st.pages} — scanned pages are read too</Text></View>}
    {st.status === "failed" && <View style={{ gap: 8 }} testID={`${id}-failed`}><Text style={s.err}>{st.message}</Text><Btn icon="rotate-ccw" label="Retry" onPress={retry} testID={`${id}-retry`} /></View>}
    {st.status === "review" && rows && <>
      {!rows.length && <Text style={s.small}>{st.message}</Text>}
      <View style={s.grid} testID={`${id}-grid`}>{rows.map((r, n) => <View key={r.id} style={{ width: `${100 / cols}%`, padding: 5 }}>
        <View style={[s.cand, r.on && s.candOn]} testID={`${id}-item-${n}`}>
          <Pressable onPress={() => set(r.id, { on: !r.on })} disabled={r.status === "added" || r.small} accessibilityRole="checkbox" accessibilityState={{ checked: r.on, disabled: r.status === "added" || r.small }} testID={`${id}-item-${n}-tick`}>
            <AuthImage uri={abs(r.thumb)} style={{ width: "100%", aspectRatio: 1, borderRadius: 12 }} alt={r.title || `Page ${r.page}`} lazy />
            <View style={[s.box, s.boxAbs, r.on && s.boxOn]}>{r.on && <Feather name="check" size={14} color="#FFFFFF" />}</View>
            <Text style={s.pTag}>p{r.page}{r.status === "added" ? " · added" : r.small ? " · too small" : ""}</Text>
          </Pressable>
          <TextInput value={r.title || ""} onChangeText={(t) => set(r.id, { title: t })} maxLength={80} placeholder="Title" placeholderTextColor="#8A93A0" style={[s.input, { minHeight: 44, fontSize: 13 }]} testID={`${id}-item-${n}-title`} />
          <CategorySelect cats={cats} value={r.category} onChange={(v) => set(r.id, { category: v, on: !!v && !r.small })} testID={`${id}-item-${n}-category`} />
        </View></View>)}</View>
      <Btn label={`Add ${picked.length} to Home Jewels`} loading={busy} disabled={busy || !picked.length || picked.some((r) => !r.category)} onPress={add} testID={`${id}-add`} full />
      <Btn kind="quiet" icon="star" label="Read with AI (stops before $0.50)" onPress={ai} testID={`${id}-ai`} />
      {done && <Text style={s.small} testID={`${id}-result`}>Added {done.added.length}{done.refused.length ? ` · ${done.refused.length} skipped (${[...new Set(done.refused.map((x: any) => x.reason))].join(", ")})` : ""}</Text>}
    </>}
  </View>;
}

function Editor({ it, cats, vocab, onDone }: { it: any; cats: Cat[]; vocab: any; onDone: () => void }) {
  const toast = useToast();
  const t = it.tags || {};
  const [cat, setCat] = useState<string | null>(it.category);
  const [tags, setTags] = useState<Tags>({ ...emptyTags(), room: t.room || [], style: t.style || null, material: t.material || [], placement: t.placement || null, size: t.size || null });
  const save = () => api(`/hj4/items/${it.id}`, { method: "PATCH", body: { category: cat, tags } }).then(() => { toast("Saved — the meeting shows it now", "info"); onDone(); }, (e) => toast(errWithRef(e, "Couldn't save"), "error"));
  return <View style={{ gap: 8, paddingTop: 8 }} testID={`hj4-edit-${it.id}`}>
    <CategorySelect cats={cats} value={cat} onChange={setCat} testID={`hj4-edit-${it.id}-category`} />
    <TagChips vocab={vocab} tags={tags} onChange={setTags} testID={`hj4-edit-${it.id}-tags`} />
    <Btn label="Save" disabled={!cat} onPress={save} testID={`hj4-edit-${it.id}-save`} />
  </View>;
}

function MyUploads({ cats, vocab, bump }: { cats: Cat[]; vocab: any; bump: number }) {
  const s = useStyles();
  const toast = useToast();
  const { width } = useWindowDimensions();
  const [q, setQ] = useState("");
  const [d, setD] = useState<any>(null);
  const [edit, setEdit] = useState<string | null>(null);
  const load = useCallback(() => api("/hj4/uploads", { params: { q } }).then(setD).catch(() => {}), [q]);
  useEffect(() => { const t = setTimeout(load, 250); return () => clearTimeout(t); }, [load, bump]);
  const act = (b: any, what: string) => api(`/hj4/batches/${b.batch}/${what}`, { method: "POST" }).then((r) => { toast(r.message, "info"); load(); }, (e) => toast(errWithRef(e, "Couldn't change this upload"), "error"));
  const name = (k: string) => cats.find((c) => c.key === k)?.name || k;
  const cols = width >= 768 ? 3 : 2;
  return <View style={{ gap: 12 }} testID="hj4-my-uploads">
    <Text style={s.h3}>My uploads</Text>
    <View style={s.search}><Feather name="search" size={16} color="#8A93A0" /><TextInput value={q} onChangeText={setQ} placeholder="Search title, brand or category" placeholderTextColor="#8A93A0" style={s.searchInput} autoCapitalize="none" testID="hj4-search" /></View>
    {d?.batches?.length > 0 && <View style={{ gap: 8 }} testID="hj4-batches">{d.batches.map((b: any) => <View key={b.batch} style={s.batch} testID={`hj4-batch-${b.batch}`}>
      <Text style={[s.small, { flex: 1, minWidth: 160 }]}>{when(b.at)} · {b.by} · {b.n} {b.n === 1 ? "jewel" : "jewels"}{b.undone ? ` · ${b.undone} undone` : ""}</Text>
      {b.undone < b.n && <Btn kind="quiet" icon="corner-up-left" label="Undo this upload" onPress={() => act(b, "undo")} testID={`hj4-batch-${b.batch}-undo`} />}
      {b.undone > 0 && <Btn kind="quiet" icon="rotate-ccw" label="Restore" onPress={() => act(b, "restore")} testID={`hj4-batch-${b.batch}-restore`} />}
    </View>)}</View>}
    {d && !d.items.length && <Text style={s.small} testID="hj4-uploads-empty">{q ? "No uploads match" : "Nothing uploaded yet"}</Text>}
    <View style={s.grid} testID="hj4-upload-grid">{(d?.items || []).map((it: any) => <View key={it.id} style={{ width: edit === it.id ? "100%" : `${100 / cols}%`, padding: 5 }}>
      <View style={[s.cand, it.undone && { opacity: 0.5 }]} testID={`hj4-upload-${it.id}`}>
        <AuthImage uri={abs(it.card)} style={{ width: edit === it.id ? 120 : "100%", aspectRatio: 1, borderRadius: 12 }} alt={it.jewel_title || it.title} lazy />
        <Text style={s.bold} numberOfLines={1}>{it.jewel_title || it.title}</Text>
        <Text style={s.small} numberOfLines={1} testID={`hj4-upload-${it.id}-status`}>{name(it.category)} · {it.undone ? "undone" : it.status === "approved" ? "approved" : it.status}</Text>
        {!it.undone && <Pressable onPress={() => setEdit(edit === it.id ? null : it.id)} accessibilityRole="button" style={{ minHeight: 44, flexDirection: "row", alignItems: "center", gap: 4 }} testID={`hj4-upload-${it.id}-edit`}><Feather name="edit-2" size={14} color="#5B6676" /><Text style={s.link}>Edit</Text></Pressable>}
        {edit === it.id && <Editor it={it} cats={cats} vocab={vocab} onDone={() => { setEdit(null); load(); }} />}
      </View></View>)}</View>
  </View>;
}

async function pickPictures(source: "camera" | "library"): Promise<File[]> {
  const opts: ImagePicker.ImagePickerOptions = { mediaTypes: ["images"], quality: 1, exif: false, preferredAssetRepresentationMode: ImagePicker.UIImagePickerPreferredAssetRepresentationMode.Current };
  if (source === "camera") {
    const p = await ImagePicker.requestCameraPermissionsAsync();
    if (!p.granted) { if (Platform.OS !== "web") Alert.alert("Camera is off for VV Studio", "Allow the camera in Settings, or add pictures from the library."); return []; }
  }
  const r = source === "camera" ? await ImagePicker.launchCameraAsync(opts) : await ImagePicker.launchImageLibraryAsync({ ...opts, allowsMultipleSelection: true, selectionLimit: 30 });
  if (r.canceled) return [];
  return r.assets.map((a, n) => ({ uri: a.uri, name: a.fileName || `IMG_${Date.now()}_${n}.jpg`, mimeType: a.mimeType || "image/jpeg" }));
}

export function Upload({ cats, vocab }: { cats: Cat[]; vocab: any }) {
  const s = useStyles();
  const toast = useToast();
  const [batch, setBatch] = useState(newBatch);
  const [pics, setPics] = useState<Pic[]>([]);
  const [pdfs, setPdfs] = useState<any[]>([]);
  const [busy, setBusy] = useState(0);
  const [bump, setBump] = useState(0);
  const [view, setView] = useState<string | null>(null);
  const live = cats.filter((c) => !c.excluded);
  const saved = (n: number, b?: string) => {
    const bid = b || batch;
    setBump((x) => x + 1);
    toast(`Added ${n} to Home Jewels`, "info", { label: "Undo this upload", onPress: () => api(`/hj4/batches/${bid}/undo`, { method: "POST" }).then((r) => { toast(r.message, "info"); setBump((x) => x + 1); }, (e) => toast(errWithRef(e, "Couldn't undo"), "error")) });
  };
  const check = async (files: File[]) => {
    setBusy((n) => n + files.length);
    for (const f of files) {
      try {
        if (f.mimeType === "application/pdf" || f.name.toLowerCase().endsWith(".pdf")) {
          const data = await upload("/hj4/pdfs", f, { batch });
          setPdfs((ps) => [...ps, { ...data, name: f.name }]);
        } else {
          const data = await upload("/hj4/check", f, {});
          if (!data.ok) toast(`${f.name}: ${data.refused}`, "error");
          else setPics((ps) => [...ps, newPicture(f, data)]);
        }
      } catch (e) { toast(errWithRef(e, `Couldn't read ${f.name}`), "error"); }
      setBusy((n) => n - 1);
    }
  };
  const pdf = async () => {
    const r = await DocumentPicker.getDocumentAsync({ type: "application/pdf", multiple: true, copyToCacheDirectory: true });
    if (!r.canceled) check(r.assets.map((a) => ({ uri: a.uri, name: a.name, mimeType: a.mimeType || "application/pdf" })));
  };
  const fresh = () => { setPics([]); setPdfs([]); setBatch(newBatch()); };
  return <View style={{ gap: 24 }} testID="hj4-upload">
    <View style={s.drop} testID="hj4-drop">
      <Feather name="upload" size={26} color="#8A93A0" />
      <Text style={s.h3}>Add your own Home Jewels</Text>
      <Text style={[s.small, { textAlign: "center" }]}>Pictures (JPEG, PNG, WebP, HEIC — at least 600 px on the short side) or a catalogue PDF. Credit is VV Interio, licence Own.</Text>
      {busy > 0 && <Text style={s.bold} testID="hj4-checking">Checking {busy}…</Text>}
      <View style={s.wrap}>
        <Btn icon="camera" label="Camera" onPress={async () => check(await pickPictures("camera"))} testID="hj4-camera" />
        <Btn icon="image" label="Photo library" onPress={async () => check(await pickPictures("library"))} testID="hj4-choose" />
        <Btn kind="quiet" icon="file-text" label="PDF" onPress={pdf} testID="hj4-pdf-choose" />
      </View>
      {(pics.length > 0 || pdfs.length > 0) && <Pressable onPress={fresh} accessibilityRole="button" style={{ minHeight: 44, justifyContent: "center" }} testID="hj4-new-upload"><Text style={s.link}>Start a new upload</Text></Pressable>}
    </View>
    <PictureList pics={pics} setPics={setPics} cats={live} vocab={vocab} batch={batch} onSaved={(n) => saved(n)} onOpen={setView} />
    {pdfs.map((j, i) => <PdfCard key={j.job_id} job={j} i={i} cats={live} onAdded={saved} />)}
    <MyUploads cats={live} vocab={vocab} bump={bump} />
    {view && <ZoomViewer items={[{ key: view, uri: view, title: "Already in Home Jewels", raw: null }]} index={0} onClose={() => setView(null)} testID="hj4-viewer" />}
  </View>;
}

const useStyles = makeStyles((c) => ({
  switchCard: { flexDirection: "row", alignItems: "center", gap: 14, borderRadius: 20, borderWidth: 1, borderColor: c.border, backgroundColor: c.surfaceSecondary, padding: 16 },
  toggle: { width: 56, height: 32, borderRadius: 16, backgroundColor: "#D8D2C8", padding: 3, justifyContent: "center" },
  toggleOn: { backgroundColor: "#1F2A37" },
  knob: { width: 26, height: 26, borderRadius: 13, backgroundColor: "#FFFFFF" },
  bold: { fontFamily: F.semi, fontSize: 14, color: c.onSurface },
  small: { fontFamily: F.sans, fontSize: 12, color: c.muted },
  smallNote: { alignSelf: "flex-start", fontFamily: F.semi, fontSize: 11, color: "#7A4B0B", backgroundColor: "#FBEFD5", borderRadius: 999, paddingHorizontal: 8, paddingVertical: 3, overflow: "hidden" },
  h3: { fontFamily: F.serif, fontSize: 26, color: c.onSurface },
  link: { fontFamily: F.semi, fontSize: 13, color: c.onSurface, textDecorationLine: "underline" },
  err: { fontFamily: F.sans, fontSize: 13, color: "#A2384B" },
  warn: { fontFamily: F.sans, fontSize: 13, color: "#8A4F0E" },
  ok: { fontFamily: F.semi, fontSize: 13, color: "#1F6B45" },
  group: { fontFamily: F.semi, fontSize: 11, letterSpacing: 1.4, textTransform: "uppercase", color: c.muted },
  chip: { minHeight: 44, justifyContent: "center", borderRadius: 999, borderWidth: 1, borderColor: c.border, backgroundColor: c.surface, paddingHorizontal: 14 },
  chipOn: { backgroundColor: c.onSurface, borderColor: c.onSurface },
  chipText: { fontFamily: F.sans, fontSize: 13, color: c.onSurface },
  select: { minHeight: 48, flexDirection: "row", alignItems: "center", gap: 8, borderRadius: 999, borderWidth: 1, borderColor: c.border, backgroundColor: c.surface, paddingHorizontal: 16 },
  selectText: { flex: 1, fontFamily: F.semi, fontSize: 14, color: c.onSurface },
  opt: { minHeight: 48, justifyContent: "center", borderRadius: 14, paddingHorizontal: 14, backgroundColor: c.surfaceSecondary },
  input: { minHeight: 48, borderRadius: 999, borderWidth: 1, borderColor: c.border, backgroundColor: c.surface, paddingHorizontal: 16, fontFamily: F.sans, fontSize: 14, color: c.onSurface },
  card: { gap: 10, borderRadius: 22, borderWidth: 1, borderColor: c.border, backgroundColor: c.surfaceSecondary, padding: 14 },
  remove: { position: "absolute", right: 4, top: 4, width: 44, height: 44, borderRadius: 22, backgroundColor: "rgba(0,0,0,0.55)", alignItems: "center", justifyContent: "center" },
  line: { flexDirection: "row", flexWrap: "wrap", alignItems: "center", gap: 6 },
  open: { minHeight: 44, justifyContent: "center", paddingHorizontal: 4 },
  check: { flexDirection: "row", alignItems: "center", gap: 10, minHeight: 44 },
  box: { width: 24, height: 24, borderRadius: 6, borderWidth: 2, borderColor: "#5B6676", backgroundColor: "#FFFFFF", alignItems: "center", justifyContent: "center" },
  boxOn: { backgroundColor: "#1F2A37", borderColor: "#1F2A37" },
  boxAbs: { position: "absolute", left: 8, top: 8 },
  saveBar: { flexDirection: "row", flexWrap: "wrap", alignItems: "center", gap: 10, borderRadius: 26, backgroundColor: "#1F2A37", padding: 10, paddingLeft: 18 },
  saveText: { flex: 1, minWidth: 140, fontFamily: F.sans, fontSize: 14, color: "#FFFFFF" },
  track: { height: 8, borderRadius: 4, backgroundColor: "rgba(31,42,55,0.1)", overflow: "hidden" },
  fill: { height: "100%", backgroundColor: "#1F2A37" },
  grid: { flexDirection: "row", flexWrap: "wrap", marginHorizontal: -5 },
  cand: { gap: 6, borderRadius: 18, borderWidth: 1, borderColor: c.border, backgroundColor: c.surface, padding: 8 },
  candOn: { borderColor: "#1F2A37" },
  pTag: { position: "absolute", left: 8, bottom: 8, fontFamily: F.sans, fontSize: 10, color: "#FFFFFF", backgroundColor: "rgba(0,0,0,0.55)", borderRadius: 999, paddingHorizontal: 8, paddingVertical: 2, overflow: "hidden" },
  search: { flexDirection: "row", alignItems: "center", gap: 8, minHeight: 48, borderRadius: 999, borderWidth: 1, borderColor: c.border, backgroundColor: c.surfaceSecondary, paddingHorizontal: 16 },
  searchInput: { flex: 1, minHeight: 44, fontFamily: F.sans, fontSize: 14, color: c.onSurface },
  batch: { flexDirection: "row", flexWrap: "wrap", alignItems: "center", gap: 8, borderRadius: 18, borderWidth: 1, borderColor: c.border, backgroundColor: c.surfaceSecondary, padding: 10 },
  drop: { alignItems: "center", gap: 10, borderRadius: 26, borderWidth: 2, borderStyle: "dashed", borderColor: c.border, backgroundColor: c.surfaceSecondary, padding: 20 },
  wrap: { flexDirection: "row", flexWrap: "wrap", justifyContent: "center", gap: 8 },
}));
