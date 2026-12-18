// APP3 Site camera (Owner / Designer): project → tower → model → space → Patterns or a product category (or a new one)
// → camera or gallery (several) → JPEG on the device (≤ 3000 px) → the same PAT1 / PROD1 upload endpoints the web Studio uses.
import { router } from "expo-router";
import { useEffect, useState } from "react";
import { ScrollView, Text, View } from "react-native";

import { api, ApiError, errMsg, upload } from "@/src/api";
import { AuthImage } from "@/src/AuthImage";
import { canEditSites, useAuth } from "@/src/auth";
import { pickAssets } from "@/src/files";
import { Screen, TopBar } from "@/src/screen";
import { NotForRole } from "@/src/spec/Sites";
import { toJpeg } from "@/src/spec/Uploader";
import { makeStyles } from "@/src/theme";
import { useToast } from "@/src/toast";
import { Banner, Btn, Card, Eyebrow, F, IconBtn, Input, Loading, Seg } from "@/src/ui";

type Row = { key: string; uri: string; name: string; status: "ready" | "up" | "done" | "failed"; reason?: string };
type Pick = { project?: any; tower?: any; model?: any; space?: any; target?: { kind: "patterns" } | { kind: "category"; id: string; name: string } };
let seq = 0;

function Step({ label, items, value, onPick, testID }: { label: string; items: { id: string; name: string }[] | null; value?: string; onPick: (x: any) => void; testID: string }) {
  return (
    <View style={{ gap: 6 }}>
      <Eyebrow>{label}</Eyebrow>
      {!items ? <Loading /> : !items.length ? <Text style={{ fontFamily: F.sans, color: "#5B6676" }} testID={`${testID}-empty`}>Nothing here yet.</Text>
        : <Seg value={value || ""} onChange={(id) => onPick(items.find((x) => x.id === id))} testID={testID} options={items.map((x) => ({ value: x.id, label: x.name }))} />}
    </View>
  );
}

export default function SiteCamera() {
  const s = useStyles();
  const toast = useToast();
  const { user } = useAuth();
  const ok = canEditSites(user?.role);
  const [p, setP] = useState<Pick>({});
  const [projects, setProjects] = useState<any[] | null>(null);
  const [towers, setTowers] = useState<any[] | null>(null);
  const [models, setModels] = useState<any[] | null>(null);
  const [spaces, setSpaces] = useState<any[] | null>(null);
  const [cats, setCats] = useState<any>(null);
  const [newCat, setNewCat] = useState("");
  const [rows, setRows] = useState<Row[]>([]);
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState<{ tone: "blue" | "amber" | "red"; text: string } | null>(null);
  useEffect(() => { if (ok) api("/meetings/projects").then((r) => setProjects(r.projects.filter((x: any) => x.id !== "personal-homes"))).catch(() => setProjects([])); }, [ok]);
  useEffect(() => { setTowers(null); if (p.project) api(`/vv/projects/${p.project.id}`).then((r) => setTowers(r.towers)).catch(() => setTowers([])); }, [p.project]);
  useEffect(() => { setModels(null); if (p.tower) api(`/vv/towers/${p.tower.id}`).then((r) => setModels(r.models.filter((m: any) => !m.archived))).catch(() => setModels([])); }, [p.tower]);
  useEffect(() => { setSpaces(null); if (p.model) api(`/vv/models/${p.model.id}`).then((r) => setSpaces(r.spaces)).catch(() => setSpaces([])); }, [p.model]);
  useEffect(() => { setCats(null); if (p.model && p.space) api(`/vv/models/${p.model.id}/spaces/${p.space.id}/products`).then(setCats).catch(() => setCats({ categories: [], space: {} })); }, [p.model, p.space]);
  if (!ok) return <NotForRole title="Site camera" note="Site camera is for the Owner and Designers." />;

  const place = p.space ? `${p.space.name} · ${p.target?.kind === "category" ? p.target.name : "Patterns"}` : "";
  const addCat = async () => {
    const name = newCat.trim();
    if (!name) return;
    try {
      const r = await api(`/vv/models/${p.model.id}/spaces/${p.space.id}/categories`, { method: "POST", body: { names: [name] } });
      setCats(r); setNewCat("");
      const c = (r.categories || []).find((x: any) => x.name.toLowerCase() === name.toLowerCase());
      if (c) setP({ ...p, target: { kind: "category", id: c.id, name: c.name } });
    } catch (e) { setMsg({ tone: "red", text: errMsg(e) }); }
  };
  const add = async (src: "camera" | "gallery") => {
    setMsg(null);
    for (const a of await pickAssets(src, () => add("gallery"))) {
      try { const j = await toJpeg(a); const key = `c${Date.now().toString(36)}${++seq}`; setRows((r) => [...r, { key, uri: j.uri, name: `site-${key}.jpg`, status: "ready" }]); }
      catch { setMsg({ tone: "red", text: "A photo could not be read — try another" }); }
    }
  };
  const send = async () => {
    if (!p.target) return setMsg({ tone: "red", text: "Choose Patterns or a category" });
    setBusy(true); setMsg(null);
    const path = p.target.kind === "patterns" ? `/vv/models/${p.model.id}/spaces/${p.space.id}/patterns` : `/vv/categories/${p.target.id}/products`;
    let n = 0;
    const todo = rows.filter((r) => r.status === "ready" || r.status === "failed");
    for (const r of todo) {
      setRows((x) => x.map((y) => (y.key === r.key ? { ...y, status: "up", reason: undefined } : y)));
      try {
        const res = await upload(path, { uri: r.uri, name: r.name, mimeType: "image/jpeg" }, {}, "files");
        const no = res.refused?.[0];
        const dupe = no && /^already in/i.test(no.reason || "");  // a retry of a photo that did land counts as added — never twice
        if ((no && !dupe) || (!no && res.added === 0)) setRows((x) => x.map((y) => (y.key === r.key ? { ...y, status: "failed", reason: no?.reason || "Not added" } : y)));
        else { n += 1; setRows((x) => x.map((y) => (y.key === r.key ? { ...y, status: "done" } : y))); }
      } catch (e) {
        setRows((x) => x.map((y) => (y.key === r.key ? { ...y, status: "failed", reason: e instanceof ApiError && e.offline ? "Not sent — tap Retry" : errMsg(e) } : y)));
      }
    }
    setBusy(false);
    const left = todo.length - n;
    if (n) toast(`${n} added to ${place}`);
    setMsg(left ? { tone: "amber", text: `${n ? `${n} added to ${place}. ` : ""}${left} not sent — tap Retry.` } : n ? { tone: "blue", text: `${n} added to ${place}` } : null);
    setTimeout(() => setRows((x) => x.filter((y) => y.status !== "done")), 1500);
  };
  const failed = rows.some((r) => r.status === "failed");
  const pending = rows.filter((r) => r.status !== "done").length;
  const set = (k: keyof Pick, v: any) => setP((o) => ({ ...o, [k]: v, ...({ project: { tower: undefined, model: undefined, space: undefined, target: undefined }, tower: { model: undefined, space: undefined, target: undefined }, model: { space: undefined, target: undefined }, space: { target: undefined }, target: {} } as any)[k] }));
  return (
    <Screen testID="site-camera">
      <TopBar title="Site camera" eyebrow="Model spaces" back />
      <ScrollView contentContainerStyle={s.body} keyboardShouldPersistTaps="handled">
        <Step label="Project" items={projects} value={p.project?.id} onPick={(x) => set("project", x)} testID="cam-project" />
        {p.project && <Step label="Tower" items={towers} value={p.tower?.id} onPick={(x) => set("tower", x)} testID="cam-tower" />}
        {p.tower && <Step label="Model" items={models} value={p.model?.id} onPick={(x) => set("model", x)} testID="cam-model" />}
        {p.model && <Step label="Space" items={spaces} value={p.space?.id} onPick={(x) => set("space", x)} testID="cam-space" />}
        {p.space && (
          <View style={{ gap: 6 }}>
            <Eyebrow>Add to</Eyebrow>
            {!cats ? <Loading /> : <Seg value={p.target?.kind === "category" ? p.target.id : p.target ? "patterns" : ""} testID="cam-target"
              onChange={(v) => set("target", v === "patterns" ? { kind: "patterns" } : { kind: "category", id: v, name: cats.categories.find((c: any) => c.id === v)?.name })}
              options={[{ value: "patterns", label: "Patterns" }, ...cats.categories.map((c: any) => ({ value: c.id, label: c.name }))]} />}
            <View style={s.row}>
              <View style={{ flex: 1 }}><Input testID="cam-new-cat" value={newCat} onChangeText={setNewCat} placeholder={cats?.space?.suggestions?.[0] ? `New category, e.g. ${cats.space.suggestions[0]}` : "New category"} maxLength={80} /></View>
              <Btn kind="quiet" label="Add" onPress={addCat} disabled={!newCat.trim()} testID="cam-new-cat-add" />
            </View>
          </View>
        )}
        {p.target && (
          <Card testID="cam-photos">
            <Text style={s.place} testID="cam-place">{place}</Text>
            <View style={s.row}>
              <Btn icon="camera" label="Camera" onPress={() => add("camera")} disabled={busy} testID="cam-camera-btn" style={{ flex: 1 }} />
              <Btn kind="quiet" icon="image" label="Gallery" onPress={() => add("gallery")} disabled={busy} testID="cam-gallery-btn" style={{ flex: 1 }} />
            </View>
            <View style={s.thumbs}>{rows.map((r, i) => (
              <View key={r.key} style={s.thumb} testID={`cam-row-${i}`}>
                <AuthImage uri={r.uri} style={s.img} alt="" />
                <Text style={[s.state, r.status === "failed" && { color: "#8A5A12" }]} numberOfLines={2} testID={`cam-row-${i}-status`}>{r.status === "done" ? "Added" : r.status === "up" ? "Sending…" : r.status === "failed" ? r.reason || "Not sent" : "Ready"}</Text>
                {r.status !== "up" && r.status !== "done" && <IconBtn name="x" label="Remove photo" onPress={() => setRows((x) => x.filter((y) => y.key !== r.key))} testID={`cam-row-${i}-remove`} />}
              </View>))}
            </View>
            {rows.length > 0 && <Btn icon={failed ? "refresh-cw" : "upload"} label={failed ? `Retry ${rows.filter((r) => r.status === "failed" || r.status === "ready").length}` : `Upload ${pending}`} onPress={send} loading={busy} disabled={!pending} testID={failed ? "cam-retry-btn" : "cam-upload-btn"} full />}
            {msg ? <Banner tone={msg.tone} text={msg.text} testID="cam-msg" /> : null}
          </Card>
        )}
        <Btn kind="plain" label="Done" onPress={() => (router.canGoBack() ? router.back() : router.replace("/families"))} testID="cam-done" />
      </ScrollView>
    </Screen>
  );
}

const useStyles = makeStyles((c) => ({
  body: { padding: 16, gap: 16, paddingBottom: 64, maxWidth: 900, width: "100%", alignSelf: "center" },
  row: { flexDirection: "row", gap: 10, alignItems: "flex-end" },
  place: { fontFamily: F.serif, fontSize: 22, color: c.onSurface },
  thumbs: { flexDirection: "row", flexWrap: "wrap", gap: 10 },
  thumb: { width: 100, alignItems: "center", gap: 4 },
  img: { width: 100, height: 100, borderRadius: 12, backgroundColor: c.surfaceTertiary },
  state: { fontFamily: F.semi, fontSize: 11, color: c.info, textAlign: "center" },
}));
