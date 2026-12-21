// MEET3 components/cus/ConfirmedSelections.jsx on the phone: frozen meeting versions + Selection reviews; the PDF is made here
// in the background (Create PDF / Make again / Retry), then Download / Share opens the system share sheet. Earlier revisions stay.
import { useCallback, useEffect, useRef, useState } from "react";
import { ActivityIndicator, Text, View } from "react-native";

import { api, errMsg } from "@/src/api";
import { sharePdf } from "@/src/files";
import { makeStyles } from "@/src/theme";
import { useToast } from "@/src/toast";
import { Btn, F, Loading } from "@/src/ui";
import { when } from "@/src/vv/parts";

function Row({ fid, r, can, reload }: { fid: string; r: any; can: boolean; reload: () => void }) {
  const s = useStyles();
  const toast = useToast();
  const [busy, setBusy] = useState(false);
  const last = r.revisions[r.revisions.length - 1];
  const make = async () => { setBusy(true); try { await api(`/meet3/families/${fid}/versions/${r.id}/pdf`, { method: "POST" }); toast(`Making the PDF of ${r.label}`); reload(); } catch (e) { toast(errMsg(e), "error"); } finally { setBusy(false); } };
  const url = (rev: any) => (r.kind === "selection" ? `/families/${fid}/selections/${r.id}/pdf` : `/meet3/families/${fid}/versions/${r.id}/pdf/${rev.rev}`);
  const dl = (rev: any) => sharePdf(url(rev), `${r.label}${r.kind === "meeting" ? ` r${rev.rev}` : ""}`).catch(() => toast("Couldn't download — try again", "error"));
  return <View style={s.row} testID={`confirmed-row-${r.id}`}>
    <Text style={s.label}>✓ {r.label}</Text>
    <Text style={s.small}>{when(r.at)}{r.by ? ` · ${r.by}` : ""}{r.counts ? ` · ${r.counts.picked} chosen` : ""}</Text>
    <View style={s.acts}>
      {r.pdf === "to_make" && <Text style={s.ready} testID={`confirmed-ready-${r.id}`}>Ready for PDF</Text>}
      {r.pdf === "making" && <View style={s.acts} testID={`confirmed-making-${r.id}`}><ActivityIndicator size="small" /><Text style={s.small}>Making the PDF…</Text></View>}
      {r.pdf === "failed" && <Text style={s.failed} testID={`confirmed-failed-${r.id}`}>Couldn{"'"}t make the PDF · Ref {r.job?.ref}</Text>}
      {last && r.pdf !== "making" && <Btn icon="download" label={`Download${r.revisions.length > 1 ? ` r${last.rev}` : ""}`} onPress={() => dl(last)} testID={`confirmed-download-${r.id}`} />}
      {can && r.kind === "meeting" && r.pdf !== "making" && <Btn kind={last ? "quiet" : "primary"} icon={r.pdf === "failed" ? "rotate-ccw" : last ? undefined : "file-text"} loading={busy}
        label={r.pdf === "failed" ? "Retry" : last ? "Make again" : "Create PDF"} onPress={make} testID={`confirmed-make-${r.id}`} />}
    </View>
    {r.revisions.length > 1 && <View style={s.acts} testID={`confirmed-revs-${r.id}`}><Text style={s.small}>Earlier:</Text>
      {r.revisions.slice(0, -1).map((x: any) => <Btn key={x.rev} kind="plain" label={`r${x.rev}`} onPress={() => dl(x)} testID={`confirmed-rev-${r.id}-${x.rev}`} />)}</View>}
  </View>;
}

export function ConfirmedSelections({ fid }: { fid: string }) {
  const s = useStyles();
  const [d, setD] = useState<any>(null);
  const load = useCallback(() => api(`/meet3/families/${fid}/confirmed`).then(setD).catch((e) => setD({ error: errMsg(e), rows: [] })), [fid]);
  useEffect(() => { load(); }, [load]);
  const toast = useToast();
  const making = d?.rows?.some((r: any) => r.pdf === "making");
  const was = useRef(false);
  useEffect(() => { if (was.current && !making && d && !d.error) toast("PDF ready"); was.current = !!making; }, [making]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => { if (!making) return undefined; const t = setInterval(load, 3000); return () => clearInterval(t); }, [making, load]);  // "PDF ready" without a reload
  if (!d) return <Loading testID="confirmed-loading" />;
  return <View style={{ gap: 10 }} testID="confirmed-selections">
    {d.to_make > 0 && <Text style={s.ready} testID="confirmed-to-make">{d.to_make} ready for PDF</Text>}
    {d.error ? <Text style={s.small}>{d.error}</Text> : d.rows.map((r: any) => <Row key={r.id} fid={fid} r={r} can={!!d.can_make} reload={load} />)}
    {!d.error && !d.rows.length && <Text style={s.small} testID="confirmed-empty">Nothing confirmed yet — Confirm in the meeting freezes their choices here.</Text>}
  </View>;
}

const useStyles = makeStyles((c) => ({
  row: { borderRadius: 18, backgroundColor: c.surface, borderWidth: 1, borderColor: c.border, padding: 12, gap: 6 },
  label: { fontFamily: F.semi, fontSize: 15, color: c.onSurface },
  small: { fontFamily: F.sans, fontSize: 12, color: c.muted },
  acts: { flexDirection: "row", flexWrap: "wrap", alignItems: "center", gap: 8 },
  ready: { alignSelf: "flex-start", fontFamily: F.semi, fontSize: 12, color: "#7A4B0B", backgroundColor: "#F4E3C7", borderRadius: 12, paddingHorizontal: 10, paddingVertical: 4, overflow: "hidden" },
  failed: { fontFamily: F.semi, fontSize: 13, color: "#A2384B" },
}));
