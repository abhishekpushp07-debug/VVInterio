import { useCallback, useEffect, useState } from "react";
import { Modal, Pressable, Text, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";

import { api, BASE, errMsg, upload } from "@/src/api";
import { AuthImage } from "@/src/AuthImage";
import { openFile, pickPhotos } from "@/src/files";
import { makeStyles } from "@/src/theme";
import { useToast } from "@/src/toast";
import { Banner, Btn, Card, Eyebrow, F, IconBtn, Loading, Seg } from "@/src/ui";

type Doc = { id: string; name: string; category: string; size: number; uploaded_by: string; mime?: string; content_type?: string };
type D = { docs: Doc[]; categories: string[]; max_mb: number; error?: string };
const fmt = (n: number) => (n > 1048576 ? `${(n / 1048576).toFixed(1)} MB` : `${Math.max(1, Math.round(n / 1024))} KB`);
const isImg = (x: Doc) => /\.(jpe?g|png|webp|heic|gif)$/i.test(x.name) || /^image\//.test(x.mime || x.content_type || "");

// components/cus/ProfileSections.jsx Documents: same list + upload API (POST /cus/families/{fid}/docs → Object Storage)
export function DocsSection({ fid }: { fid: string }) {
  const s = useStyles();
  const toast = useToast();
  const [d, setD] = useState<D | null>(null);
  const [cat, setCat] = useState("Photos");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const [view, setView] = useState<Doc | null>(null);
  const load = useCallback(() => api(`/cus/families/${fid}/docs`).then(setD).catch((e) => setD({ docs: [], categories: [], max_mb: 25, error: errMsg(e) })), [fid]);
  useEffect(() => { load(); }, [load]);
  if (!d) return <Loading />;
  if (d.error) return <Text style={s.muted}>{d.error}</Text>;
  const add = async (src: "camera" | "gallery") => {
    const files = await pickPhotos(src, () => add("gallery"));
    if (!files.length) return;
    setBusy(true); setErr("");
    for (const f of files) {
      try { await upload(`/cus/families/${fid}/docs`, f, { category: cat }); toast(`${f.name} uploaded`); } catch (e) { setErr(errMsg(e)); break; }
    }
    setBusy(false); load();
  };
  const open = (x: Doc) => (isImg(x) ? setView(x) : openFile(`/cus/docs/${x.id}/file`, x.name).catch((e) => toast(errMsg(e), "error")));
  return (
    <View style={{ gap: 12 }}>
      <Card testID="docs-upload">
        <Seg value={cat} onChange={setCat} testID="docs-category" options={d.categories.map((c) => ({ value: c, label: c }))} />
        <View style={s.row}>
          <Btn icon="camera" label="Camera" onPress={() => add("camera")} loading={busy} testID="docs-camera-btn" style={{ flex: 1 }} />
          <Btn kind="quiet" icon="image" label="Gallery" onPress={() => add("gallery")} disabled={busy} testID="docs-gallery-btn" style={{ flex: 1 }} />
        </View>
        <Text style={s.muted}>Photos up to {d.max_mb} MB · staff only, never shared</Text>
        {err ? <Banner tone="red" text={err} testID="docs-error" /> : null}
      </Card>
      {d.categories.map((c) => {
        const rows = d.docs.filter((x) => x.category === c);
        return rows.length > 0 && (
          <View key={c} style={{ gap: 8 }} testID={`docs-cat-${c}`}>
            <Eyebrow>{c}</Eyebrow>
            {rows.map((x) => (
              <Pressable key={x.id} onPress={() => open(x)} style={s.doc} testID={`doc-${x.id}`} accessibilityRole="button" accessibilityLabel={`Open ${x.name}`}>
                {isImg(x) ? <AuthImage uri={`${BASE}/api/cus/docs/${x.id}/file`} style={s.thumb} alt={x.name} /> : <View style={s.thumb} />}
                <View style={{ flex: 1 }}>
                  <Text style={s.name} numberOfLines={1} testID={`doc-name-${x.id}`}>{x.name}</Text>
                  <Text style={s.muted}>{fmt(x.size)} · {x.uploaded_by}</Text>
                </View>
              </Pressable>
            ))}
          </View>
        );
      })}
      {!d.docs.length && <Text style={s.muted} testID="docs-empty">No documents yet.</Text>}
      <Modal visible={!!view} animationType="fade" onRequestClose={() => setView(null)}>
        <SafeAreaView style={s.viewer} testID="doc-viewer">
          <View style={s.viewerBar}><Text style={s.viewerTitle} numberOfLines={1}>{view?.name}</Text><IconBtn name="x" label="Close" onPress={() => setView(null)} testID="doc-viewer-close" /></View>
          {view && <AuthImage uri={`${BASE}/api/cus/docs/${view.id}/file`} style={{ flex: 1 }} fit="contain" alt={view.name} testID="doc-viewer-image" />}
        </SafeAreaView>
      </Modal>
    </View>
  );
}

const useStyles = makeStyles((c) => ({
  row: { flexDirection: "row", gap: 10 },
  muted: { fontFamily: F.sans, fontSize: 13, color: c.muted },
  doc: { flexDirection: "row", alignItems: "center", gap: 12, minHeight: 64, padding: 8, borderRadius: 16, backgroundColor: c.surfaceSecondary, borderWidth: 1, borderColor: c.border },
  thumb: { width: 48, height: 48, borderRadius: 10, backgroundColor: c.surfaceTertiary },
  name: { fontFamily: F.semi, fontSize: 14, color: c.onSurface },
  viewer: { flex: 1, backgroundColor: c.surfaceInverse },
  viewerBar: { flexDirection: "row", alignItems: "center", gap: 12, padding: 12 },
  viewerTitle: { flex: 1, fontFamily: F.semi, fontSize: 15, color: c.onSurfaceInverse },
}));
