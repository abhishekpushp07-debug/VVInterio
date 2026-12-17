// FM5 share link + staff meeting note (components/meeting/ShareNote.jsx), as bottom sheets
import * as Clipboard from "expo-clipboard";
import { useEffect, useState, type PropsWithChildren } from "react";
import { Linking, Modal, Pressable, ScrollView, Text, View } from "react-native";
import { KeyboardAvoidingView } from "react-native-keyboard-controller";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { api, BASE, errMsg } from "@/src/api";
import { makeStyles } from "@/src/theme";
import { useToast } from "@/src/toast";
import { Banner, Btn, F, IconBtn, Input } from "@/src/ui";

// Same text as the web hand-off: wa.me/?text= only, no WhatsApp API
const wa = (flat: string, url: string) => `https://wa.me/?text=${encodeURIComponent(`Your saved designs for ${flat} from VV Interio (private link, valid 7 days): ${url}`)}`;

function Sheet({ open, onClose, title, sub, children, testID }: PropsWithChildren<{ open: boolean; onClose: () => void; title: string; sub: string; testID: string }>) {
  const s = useStyles();
  const insets = useSafeAreaInsets();
  return (
    <Modal visible={open} transparent animationType="slide" onRequestClose={onClose}>
      <KeyboardAvoidingView behavior="padding" style={s.backdrop}>
        <Pressable style={{ flex: 1 }} onPress={onClose} accessibilityLabel="Close" testID={`${testID}-backdrop`} />
        <View style={[s.sheet, { paddingBottom: insets.bottom + 20 }]} testID={testID}>
          <View style={s.head}><Text style={s.title}>{title}</Text><IconBtn name="x" label="Close" onPress={onClose} testID={`${testID}-close`} /></View>
          <Text style={s.sub}>{sub}</Text>
          <ScrollView keyboardShouldPersistTaps="handled" contentContainerStyle={{ gap: 12 }}>{children}</ScrollView>
        </View>
      </KeyboardAvoidingView>
    </Modal>
  );
}

type Share = { id: string; flat: string; status: string; expires_at: string; opens: number; path?: string };

export function ShareSheet({ open, onClose, fid, unitId }: { open: boolean; onClose: () => void; fid: string; unitId?: string | null }) {
  const s = useStyles();
  const toast = useToast();
  const [rows, setRows] = useState<Share[]>([]);
  const [made, setMade] = useState<(Share & { url: string }) | null>(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const load = () => api(`/families/${fid}/shares`).then((r) => setRows(r.shares)).catch(() => {});
  useEffect(() => { if (open) { setMade(null); setErr(""); load(); } }, [open]); // eslint-disable-line react-hooks/exhaustive-deps
  const create = async () => {
    setBusy(true); setErr("");
    try { const r = await api(`/families/${fid}/shares`, { method: "POST", body: { unit_id: unitId || null } }); setMade({ ...r, url: `${BASE}${r.path}` }); load(); }
    catch (e) { setErr(errMsg(e)); } finally { setBusy(false); }
  };
  const revoke = (id: string) => api(`/families/${fid}/shares/${id}/revoke`, { method: "POST" })
    .then(() => { toast("Link revoked"); if (made?.id === id) setMade(null); load(); }).catch((e) => toast(errMsg(e), "error"));
  return (
    <Sheet open={open} onClose={onClose} testID="share-dialog" title="Share with the family"
      sub="A private page with their loved designs and hearted pictures. No prices. It stops working after 7 days, or as soon as you revoke it.">
      {err ? <Banner tone="red" text={err} testID="share-error" /> : null}
      {made ? (
        <View style={{ gap: 10 }} testID="share-made">
          <Text selectable style={s.url} testID="share-url">{made.url}</Text>
          <Btn icon="send" label="Send on WhatsApp" testID="share-whatsapp" onPress={() => Linking.openURL(wa(made.flat, made.url)).catch(() => toast("WhatsApp could not open", "error"))} full />
          <Btn kind="quiet" icon="copy" label="Copy link" testID="share-copy" onPress={() => Clipboard.setStringAsync(made.url).then(() => toast("Link copied"))} full />
        </View>
      ) : <Btn icon="link" label={busy ? "Making the link…" : "Make a private link"} loading={busy} onPress={create} testID="share-create" full />}
      {rows.map((r) => (
        <View key={r.id} style={s.row} testID={`share-row-${r.id}`}>
          <Text style={s.rowText}>{r.flat} · {r.status}{r.status === "Active" ? ` until ${new Date(r.expires_at).toLocaleDateString("en-IN", { day: "numeric", month: "short" })}` : ""} · opened {r.opens}×</Text>
          {r.status === "Active" && <Btn kind="plain" label="Revoke" onPress={() => revoke(r.id)} testID={`share-revoke-${r.id}`} />}
        </View>
      ))}
    </Sheet>
  );
}

export function NoteSheet({ open, onClose, fid, unitId, onSaved }: { open: boolean; onClose: () => void; fid: string; unitId?: string | null; onSaved?: () => void }) {
  const toast = useToast();
  const [text, setText] = useState("");
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);
  const save = async () => {
    setBusy(true); setErr("");
    try {
      const r = await api(`/families/${fid}/notes`, { method: "POST", body: { text, unit_id: unitId || null } });
      toast(r.message); setText(""); onSaved?.(); onClose();
    } catch (e) { setErr(errMsg(e)); /* typed note stays */ } finally { setBusy(false); }
  };
  return (
    <Sheet open={open} onClose={onClose} testID="note-dialog" title="Meeting note" sub="Only staff see this. It is saved to the family's Timeline.">
      <Input testID="note-text" value={text} onChangeText={setText} multiline maxLength={2000} placeholder="e.g. Wants more storage in the kids' room" />
      {err ? <Banner tone="red" text={err} testID="note-error" /> : null}
      <Btn label="Save to Timeline" onPress={save} loading={busy} disabled={!text.trim()} testID="note-save" full />
    </Sheet>
  );
}

const useStyles = makeStyles((c) => ({
  backdrop: { flex: 1, backgroundColor: "rgba(31,42,55,0.35)" },
  sheet: { backgroundColor: c.surface, borderTopLeftRadius: 28, borderTopRightRadius: 28, padding: 20, gap: 10, maxHeight: "85%" },
  head: { flexDirection: "row", alignItems: "center", justifyContent: "space-between", gap: 12 },
  title: { fontFamily: F.serif, fontSize: 28, color: c.onSurface, flex: 1 },
  sub: { fontFamily: F.sans, fontSize: 14, lineHeight: 20, color: c.muted },
  url: { fontFamily: F.sans, fontSize: 13, color: c.onSurface, backgroundColor: c.surfaceSecondary, borderRadius: 12, padding: 12, borderWidth: 1, borderColor: c.border },
  row: { flexDirection: "row", alignItems: "center", gap: 8, minHeight: 44 },
  rowText: { flex: 1, fontFamily: F.sans, fontSize: 13, color: c.muted },
}));
