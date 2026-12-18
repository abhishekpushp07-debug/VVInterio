import { useCallback, useEffect, useState } from "react";
import { EyeOff, Trash2 } from "lucide-react";
import { toast } from "sonner";
import { api, errMsg } from "../../lib/api";
import { LgBubbles } from "../kit";
import { PageHead, QuietButton } from "../glass";
import { FlatsDialog } from "./FlatsDialog";
import { PdfList } from "../pdf1/PdfList";
import { SpecItem } from "./SpecItem";
import { SpecUploader } from "./SpecUploader";
import { TagSelects, useSpecTags } from "./TagSelects";

const NOTE = { project: "Shows in every tower and flat of this society.", tower: "Shows in every flat of this tower.", flat: "Shows only in this flat." };

function BulkBar({ ids, tags, kind, onHide, onDone, clear }) {
  const act = async (fn, msg) => { try { await fn(); toast.success(msg); clear(); onDone(); } catch (e) { toast.error(errMsg(e)); } };
  return <div className="flex flex-wrap items-center gap-2 rounded-2xl bg-ink/5 p-3" data-testid="spec-items-bulk">
    <span className="text-sm font-semibold text-ink/70">{ids.length} selected:</span>
    <TagSelects tags={tags} value={{}} blank="Set category…" testid="spec-items-bulk" onChange={(p) => act(() => api.post("/spec/items/bulk", { ids, ...p }), "Updated")} />
    {kind !== "flat" && <QuietButton onClick={onHide} data-testid="spec-items-bulk-hide"><EyeOff className="h-4 w-4" />Hide from flats…</QuietButton>}
    <QuietButton onClick={() => act(() => Promise.all(ids.map((i) => api.post(`/spec/items/${i}/archive`))), "Archived — restore within 30 days")} data-testid="spec-items-bulk-archive"><Trash2 className="h-4 w-4" />Archive</QuietButton>
    <button type="button" onClick={clear} className="text-xs underline text-ink/60" data-testid="spec-items-bulk-clear">Clear</button>
  </div>;
}

const Grid = ({ children, testid }) => <ul className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4" data-testid={testid}>{children}</ul>;

// SPEC1: "Specific pictures" on a Society, Tower, Flat or independent-home page
export function SpecificPanel({ kind, id, testid = "spec-panel" }) {
  const [d, setD] = useState(null);
  const [sel, setSel] = useState(new Set());
  const [dlg, setDlg] = useState(null);
  const [showGone, setShowGone] = useState(false);
  const [bump, setBump] = useState(0);
  const load = useCallback(() => api.get(`/spec/${kind}/${id}`).then((r) => setD(r.data)).catch((e) => setD({ error: errMsg(e) })), [kind, id]);
  useEffect(() => { load(); }, [load]);
  const tags = useSpecTags(!!d?.can_edit);
  if (!d) return <section className="glass rounded-[24px] p-5"><LgBubbles label="Loading specific pictures" /></section>;
  if (d.error) return <section className="glass rounded-[24px] p-5 text-sm text-ink/65" data-testid={`${testid}-error`}>{d.error}</section>;
  const edit = d.can_edit;
  const pick = (iid, on) => setSel((s) => { const n = new Set(s); if (on) n.add(iid); else n.delete(iid); return n; });
  const card = (it, i, pre, extra = {}) => <SpecItem key={it.id} it={it} tags={tags} canEdit={edit} flatId={kind === "flat" ? id : undefined} testid={`${testid}-${pre}-${i}`} onChange={load}
    onFlats={() => setDlg({ ids: [it.id], mode: "view" })} onHide={() => setDlg({ ids: [it.id], mode: "hide" })} {...extra} />;
  return <section className="glass space-y-4 rounded-[24px] p-5" data-testid={testid}>
    <div className="flex flex-wrap items-baseline justify-between gap-2">
      <div><div className="eyebrow">Specific pictures</div><p className="text-xs text-ink/60" data-testid={`${testid}-note`}>{d.place.personal && kind !== "flat" ? "Add pictures on each home." : NOTE[kind]}{!edit && " View only."}</p></div>
      {edit && d.items.length > 0 && <button type="button" className="text-xs underline text-ink/60" onClick={() => setSel(new Set(d.items.map((x) => x.id)))} data-testid={`${testid}-select-all`}>Select all ({d.items.length})</button>}
    </div>
    {edit && !(d.place.personal && kind !== "flat") && <SpecUploader kind={kind} id={id} tags={tags} heic={d.heic} onDone={() => { load(); setBump((b) => b + 1); }} testid={`${testid}-upload`} />}
    <PdfList kind={kind} id={id} tags={tags} canEdit={edit} bump={bump} onAdded={load} testid={`${testid}-pdfs`} />
    {sel.size > 0 && <BulkBar ids={[...sel]} tags={tags} kind={kind} onHide={() => setDlg({ ids: [...sel], mode: "hide" })} onDone={load} clear={() => setSel(new Set())} />}
    {d.items.length ? <Grid testid={`${testid}-items`}>{d.items.map((it, i) => card(it, i, "item", edit ? { sel: sel.has(it.id), onSel: (on) => pick(it.id, on) } : {}))}</Grid>
      : <p className="text-sm text-ink/55" data-testid={`${testid}-empty`}>No pictures placed here yet.</p>}
    {kind === "flat" && d.inherited?.length > 0 && <div className="space-y-2"><div className="text-sm font-semibold text-ink/70">From the tower and society</div>
      <Grid testid={`${testid}-inherited`}>{d.inherited.map((it, i) => card(it, i, "inh"))}</Grid></div>}
    {edit && d.archived.length > 0 && <div className="space-y-2">
      <button type="button" className="text-xs font-semibold text-ink/60 underline" onClick={() => setShowGone(!showGone)} data-testid={`${testid}-archived-toggle`}>Archived ({d.archived.length}) — restorable for 30 days</button>
      {showGone && <Grid testid={`${testid}-archived`}>{d.archived.map((it, i) => card(it, i, "gone"))}</Grid>}</div>}
    {dlg && <FlatsDialog ids={dlg.ids} mode={dlg.mode} canEdit={edit} onClose={() => setDlg(null)} onSaved={() => { setDlg(null); setSel(new Set()); load(); }} />}
  </section>;
}

// Consultant / Front desk: the place's Specific pictures, view only (the SIM1 edit page stays Owner / Designer)
export function SpecReadOnly({ kind, id }) {
  const [name, setName] = useState("");
  useEffect(() => { api.get(`/spec/${kind}/${id}`).then((r) => setName(r.data.place.name)).catch(() => {}); }, [kind, id]);
  return <div className="space-y-6" data-testid="spec-readonly-page"><PageHead eyebrow="Specific pictures · view only" title={name || " "} testid="spec-readonly-head" />
    <SpecificPanel kind={kind} id={id} /></div>;
}
