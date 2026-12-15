import { useCallback, useEffect, useState } from "react";
import { PitchTools } from "../../components/PitchTools";
import { Link, useNavigate, useParams } from "react-router-dom";
import { useSearchParams as useSP } from "react-router-dom";
import { DemoChip } from "../../components/nav/DemoChip";
import { toast } from "sonner";
import { Archive, IndianRupee, Plus, Presentation, RotateCcw, Search, Trash2 } from "lucide-react";
import { useAuth } from "../../lib/auth";
import { AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent, AlertDialogDescription, AlertDialogFooter, AlertDialogHeader, AlertDialogTitle } from "../../components/ui/alert-dialog";
import { api, errMsg } from "../../lib/api";
import { Chip, PageHead, PrimaryButton, QuietButton, Segmented } from "../../components/glass";
import { StatusPill, Toggle } from "../../components/kit";
import { FlatQuickEntry } from "../../components/FlatQuickEntry";
import { openFamily } from "../p6/common";
import { FamilyFavourites } from "../p6/Favourites";

const inp = "glass h-11 rounded-xl px-3 text-sm";
const TONE = { New: "sky", "In meeting": "pink", Selected: "amber", Confirmed: "ink" };
const F = ({ label, children }) => <label className="grid gap-1 text-xs font-semibold text-ink/60">{label}{children}</label>;

function NewFamily({ onDone }) {
  const nav = useNavigate();
  const [v, setV] = useState({ name: "", mobile: "", city: "", language: "EN", source: "", consent: false });
  const [flat, setFlat] = useState(null);
  const [dup, setDup] = useState(null);
  const save = async () => {
    setDup(null);
    try { const r = await api.post("/families", { ...v, unit_id: flat?.id }); toast.success(`Family ${r.data.ref} created`); onDone(); nav(`/families/${r.data.id}`); } catch (e) {
      const ex = e.response?.data?.error?.fields?.find((x) => x.startsWith("existing:"));
      if (ex) setDup(ex.split(":")[1]); toast.error(errMsg(e));
    }
  };
  const set = (k) => (e) => setV({ ...v, [k]: e.target.value });
  return <div className="glass space-y-4 rounded-[26px] p-5" data-testid="new-family-form">
    <div className="grid gap-3 sm:grid-cols-4">
      <F label="Family name"><input className={inp} value={v.name} onChange={set("name")} placeholder="e.g. Sharma" data-testid="family-name-input" /></F>
      <F label="Mobile (10 digits)"><input className={inp} value={v.mobile} onChange={set("mobile")} inputMode="numeric" data-testid="family-mobile-input" /></F>
      <F label="City"><input className={inp} value={v.city} onChange={set("city")} data-testid="family-city-input" /></F>
      <F label="Source"><input className={inp} value={v.source} onChange={set("source")} placeholder="Walk-in, referral…" data-testid="family-source-input" /></F>
    </div>
    <div className="eyebrow">Their flat</div>
    <FlatQuickEntry onOpen={setFlat} testid="family-flat" />
    {flat && <Chip tone="pink" data-testid="family-flat-chosen">{flat.label} · {flat.project?.name} · {flat.flat_type?.code || "no flat type"}</Chip>}
    <div className="flex flex-wrap items-center gap-4"><Segmented value={v.language} onChange={(x) => setV({ ...v, language: x })} testid="family-language" options={[{ value: "EN", label: "English" }, { value: "HI", label: "हिन्दी" }]} />
      <span className="flex items-center gap-2 text-sm"><Toggle checked={v.consent} onChange={(x) => setV({ ...v, consent: x })} label="Consent to store details" testid="family-consent" />Family consents to us storing their details</span></div>
    <div className="flex gap-2"><PrimaryButton onClick={save} disabled={!v.name || !v.mobile} data-testid="family-save-btn">Create family</PrimaryButton>
      {dup && <Link to={`/families/${dup}`}><QuietButton data-testid="open-existing-family-btn">Open existing family</QuietButton></Link>}</div>
  </div>;
}

export const restoreFamily = async (id, after) => { try { const r = await api.post(`/families/${id}/restore`); toast.success(r.data.message); after?.(); } catch (e) { toast.error(errMsg(e)); } };

function DeletedFamilies({ reload }) {
  const [rows, setRows] = useState(null);
  const load = useCallback(() => api.get("/families-deleted").then((r) => setRows(r.data.families)), []);
  useEffect(() => { load(); }, [load]);
  if (!rows) return null;
  return <section className="glass space-y-2 rounded-[26px] p-5" data-testid="families-deleted"><div className="eyebrow">Recently deleted · owner only</div>
    {rows.length ? rows.map((x) => <div key={x.id} className="flex flex-wrap items-center gap-3 text-sm" data-testid={`deleted-row-${x.ref}`}><span className="font-mono text-xs text-brass">{x.ref}</span><span className="font-semibold">{x.name}</span>
      <span className="text-xs text-ink/50">deleted by {x.deleted?.by}</span><QuietButton className="ml-auto" onClick={() => restoreFamily(x.id, () => { load(); reload(); })} data-testid={`deleted-restore-${x.ref}`}><RotateCcw className="h-4 w-4" />Restore</QuietButton></div>)
      : <p className="text-sm text-ink/55">Nothing deleted.</p>}</section>;
}

export function Families() {
  const { user } = useAuth();
  const [showDeleted, setShowDeleted] = useState(false);
  const [d, setD] = useState(null);
  const [q, setQ] = useState("");
  const [status, setStatus] = useState("");
  const [sp] = useSP();
  const [adding, setAdding] = useState(sp.get("new") === "1");
  useEffect(() => { if (sp.get("new") === "1") setAdding(true); }, [sp]);
  const [archived, setArchived] = useState(false);
  const load = useCallback(() => api.get("/families", { params: { q, status: status || undefined, archived } }).then((r) => setD(r.data)), [q, status, archived]);
  useEffect(() => { load(); }, [load]);
  return (
    <div className="space-y-8 pb-24" data-testid="families-page">
      <PageHead eyebrow="Sell" title="Families" testid="families-title">{user?.role === "Owner" && <QuietButton onClick={() => setShowDeleted(!showDeleted)} data-testid="families-deleted-toggle"><Trash2 className="h-4 w-4" />{showDeleted ? "Hide deleted" : "Recently deleted"}</QuietButton>}<QuietButton onClick={() => setArchived(!archived)} data-testid="families-archived-toggle">{archived ? "Show active" : "Show archived"}</QuietButton><PrimaryButton onClick={() => setAdding(!adding)} data-testid="new-family-btn"><Plus className="h-4 w-4" />New family</PrimaryButton></PageHead>
      {sp.get("present") === "1" && <div className="rounded-2xl border border-[#9CCBE6] bg-[#EAF5FB] p-4 text-sm text-ink" data-testid="present-hint">Present mode runs inside a family: open a family below, then tap <b>Start presenting</b>.</div>}
      {adding && <NewFamily onDone={load} />}
      {showDeleted && <DeletedFamilies reload={load} />}
      <div className="flex flex-wrap items-center gap-3">
        <div className="glass flex h-11 flex-1 items-center gap-2 rounded-full px-4"><Search className="h-4 w-4 text-ink/40" /><input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search name, ref, flat, city" className="flex-1 bg-transparent text-sm outline-none" aria-label="Search families" data-testid="families-search" /></div>
        {d && <Segmented value={status} onChange={setStatus} testid="families-status" options={[{ value: "", label: "All" }, ...d.statuses.map((s) => ({ value: s, label: `${s} · ${d.counts[s]}` }))]} />}
      </div>
      <div className="space-y-2">{d?.families.map((f) => <Link key={f.id} to={`/families/${f.id}`} className="pearl flex flex-wrap items-center gap-4 rounded-full py-2.5 pl-5 pr-3 transition-transform hover:-translate-y-px" data-testid={`family-row-${f.ref}`}>
        <span className="font-mono text-xs text-brass">{f.ref}</span><span className="font-serif text-xl text-ink">{f.name}</span>{f.demo && <DemoChip testid={`demo-chip-${f.ref}`} />}<span className="text-xs text-ink/55">{f.phone} · {f.city || "—"} · {f.flats.join(", ") || "no flat yet"}</span>
        <StatusPill tone={TONE[f.status]} className="ml-auto" data-testid={`family-status-${f.ref}`}>{f.status}</StatusPill></Link>)}
        {d && !d.families.length && <p className="text-sm text-ink/55">No families yet.</p>}</div>
    </div>
  );
}

function Members({ f, save }) {
  const [m, setM] = useState(f.family.members || []);
  return <div className="space-y-2" data-testid="family-members">{m.map((x, i) => <div key={i} className="grid gap-2 sm:grid-cols-[1fr_1fr_auto_auto]">
    <input className={inp} value={x.name} onChange={(e) => setM(m.map((y, j) => (j === i ? { ...y, name: e.target.value } : y)))} aria-label="Member name" data-testid={`member-name-${i}`} />
    <input className={inp} value={x.relation} onChange={(e) => setM(m.map((y, j) => (j === i ? { ...y, relation: e.target.value } : y)))} placeholder="Relation" aria-label="Relation" data-testid={`member-relation-${i}`} />
    <span className="flex items-center gap-2 text-xs"><Toggle checked={x.decision_maker} onChange={(c) => setM(m.map((y, j) => (j === i ? { ...y, decision_maker: c } : y)))} label="Decision maker" testid={`member-dm-${i}`} />Decides</span>
    <QuietButton onClick={() => setM(m.filter((_, j) => j !== i))}>Remove</QuietButton></div>)}
    <div className="flex gap-2"><QuietButton onClick={() => setM([...m, { name: "", relation: "", decision_maker: false }])} data-testid="member-add-btn">Add member</QuietButton><PrimaryButton onClick={() => save({ members: m.filter((x) => x.name.trim()) })} data-testid="members-save-btn">Save members</PrimaryButton></div></div>;
}

function DeleteFamily({ f }) {
  const nav = useNavigate();
  const [open, setOpen] = useState(false);
  const del = async () => {
    try { const r = await api.post(`/families/${f.id}/delete`); toast.success(r.data.message, { duration: 10000, action: { label: "Undo", onClick: () => restoreFamily(f.id, () => nav(`/families/${f.id}`)) } }); nav("/families"); } catch (e) { toast.error(errMsg(e)); }
  };
  return <><QuietButton onClick={() => setOpen(true)} data-testid="family-delete-btn"><Trash2 className="h-4 w-4" />Delete family</QuietButton>
    <AlertDialog open={open} onOpenChange={setOpen}><AlertDialogContent data-testid="family-delete-dialog"><AlertDialogHeader><AlertDialogTitle>Delete {f.name}?</AlertDialogTitle>
      <AlertDialogDescription>The family disappears from lists, meetings and search. You can undo it from Families → Recently deleted. Families with a confirmed Selection can't be deleted.</AlertDialogDescription></AlertDialogHeader>
      <AlertDialogFooter><AlertDialogCancel data-testid="family-delete-cancel">Keep</AlertDialogCancel><AlertDialogAction onClick={del} data-testid="family-delete-confirm">Delete family</AlertDialogAction></AlertDialogFooter></AlertDialogContent></AlertDialog></>;
}

export function FamilyProfile() {
  const { user } = useAuth();
  const { id } = useParams();
  const nav = useNavigate();
  const [f, setF] = useState(null);
  const [brief, setBrief] = useState(null);
  const [addFlat, setAddFlat] = useState(false);
  const load = useCallback(() => api.get(`/families/${id}`).then((r) => { setF(r.data); setBrief((b) => b || { source: r.data.family.source || "", brief: r.data.family.brief || "", budget_band: r.data.family.budget_band || "", move_in: r.data.family.move_in || "", estimate_ref: r.data.family.estimate_ref || "" }); }), [id]);
  useEffect(() => { load(); }, [load]);
  const save = async (body, msg = "Saved") => { try { setF((await api.patch(`/families/${id}`, body)).data); toast.success(msg); } catch (e) { toast.error(errMsg(e)); } };
  const room = async (unit_id, room_id, body, undo) => { try { setF((await api.patch(`/families/${id}/rooms`, { unit_id, room_id, ...body })).data); toast.success("Room updated", undo && { action: { label: "Undo", onClick: () => room(unit_id, room_id, undo) } }); } catch (e) { toast.error(errMsg(e)); } };
  const present = async () => { try { const r = await api.post(`/families/${id}/present`); nav(`/present/${r.data.id}`); } catch (e) { toast.error(errMsg(e)); } };
  if (!f) return <div className="h-96 lg-skeleton rounded-3xl" />;
  const members = f.family.members || [];
  return (
    <div className="space-y-8 pb-24" data-testid="family-profile">
      <PageHead eyebrow={<span className="flex items-center gap-2"><Link to="/families" className="underline">Families · {f.ref}</Link>{f.demo && <DemoChip testid="family-demo-chip" />}</span>} title={f.name} testid="family-title">
        <PrimaryButton onClick={present} data-testid="start-present-btn"><Presentation className="h-4 w-4" />Start presenting</PrimaryButton>
        <QuietButton onClick={() => { openFamily.set({ id: f.id, name: f.name, unit_id: f.flats[0]?.unit_id }); nav("/woa"); }} data-testid="family-open-woa-btn">Open in World of Aesthetics</QuietButton>
        <QuietButton onClick={() => save({ archived: !f.archived }, f.archived ? "Restored" : "Archived")} data-testid="family-archive-btn"><Archive className="h-4 w-4" />{f.archived ? "Restore" : "Archive"}</QuietButton>
        <QuietButton onClick={() => nav(`/families/${f.id}/pricing`)} data-testid="family-pricing-btn"><IndianRupee className="h-4 w-4" />Pricing</QuietButton>
        {user?.role === "Owner" && <DeleteFamily f={f} />}
      </PageHead>
      {new URLSearchParams(window.location.search).get("checkin") && <div className="rounded-2xl border border-sky/50 bg-sky-tint px-5 py-4 font-semibold text-ink" data-testid="checkin-banner">Checked in — {f.name} is here. Start presenting when you're ready.</div>}
      <div className="flex flex-wrap items-center gap-3"><Segmented value={f.status} onChange={(s) => save({ status: s }, `Status: ${s}`)} testid="family-status" options={f.statuses} />
        <Chip data-testid="family-phone">{f.family.mobile}</Chip><Chip>{f.family.city || "—"}</Chip><Chip>{f.family.language === "HI" ? "हिन्दी" : "English"}</Chip>
        <Chip tone={f.family.consent_at ? "ok" : "pink"} data-testid="family-consent-chip">{f.family.consent_at ? "Consent recorded" : "No consent yet"}</Chip></div>
      <section className="glass space-y-3 rounded-[26px] p-5"><div className="eyebrow">Members & decision makers</div><Members f={f} save={(b) => save(b, "Members saved")} /></section>
      <section className="glass grid gap-3 rounded-[26px] p-5 md:grid-cols-2 xl:grid-cols-4" data-testid="family-brief">
        <F label="Budget band (private — never shown to TV)"><input className={inp} value={brief.budget_band} onChange={(e) => setBrief({ ...brief, budget_band: e.target.value })} placeholder="e.g. ₹15–20 lakh" data-testid="family-budget-input" /></F>
        <F label="Move-in month"><input type="month" className={inp} value={brief.move_in} onChange={(e) => setBrief({ ...brief, move_in: e.target.value })} data-testid="family-movein-input" /></F>
        <F label="Linked calculator estimate"><input className={inp} value={brief.estimate_ref} onChange={(e) => setBrief({ ...brief, estimate_ref: e.target.value })} placeholder="Estimate ref" data-testid="family-estimate-input" /></F>
        <F label="Source"><input className={inp} value={brief.source} onChange={(e) => setBrief({ ...brief, source: e.target.value })} data-testid="family-source-edit" /></F>
        <F label="Language"><Segmented value={f.family.language || "EN"} onChange={(x) => save({ language: x }, "Language saved")} testid="family-language-edit" options={[{ value: "EN", label: "English" }, { value: "HI", label: "हिन्दी" }]} /></F>
        <F label="Brief"><textarea className="glass min-h-[44px] rounded-xl p-3 text-sm" value={brief.brief} onChange={(e) => setBrief({ ...brief, brief: e.target.value })} data-testid="family-brief-input" /></F>
        <div className="md:col-span-2 xl:col-span-4"><PrimaryButton onClick={() => save({ ...brief, estimate_ref: brief.estimate_ref || undefined })} data-testid="family-brief-save">Save brief</PrimaryButton></div></section>
      {f.flats.map((fl) => <section key={fl.unit_id} className="space-y-3" data-testid={`family-flat-${fl.label}`}><div className="flex items-baseline gap-3"><h2 className="display text-3xl">{fl.label}</h2><span className="text-sm text-ink/60">{fl.project?.name} · {fl.flat_type?.name}</span></div>
        <div className="overflow-x-auto rounded-3xl glass"><table className="w-full min-w-[720px] text-sm"><thead className="bg-paper-2 text-left text-[11px] uppercase tracking-[0.14em] text-ink/55"><tr><th className="p-2.5">Room</th><th className="p-2.5">Size</th><th className="p-2.5">Scope</th><th className="p-2.5">Retained furniture</th><th className="p-2.5">Who uses it</th></tr></thead>
          <tbody>{fl.rooms.map((r) => <tr key={r.room_id} className="border-t border-sand" data-testid={`family-room-${r.room_id}`}><td className="p-2.5 font-semibold text-forest">{r.name}</td><td className="p-2.5 text-xs">{r.L} × {r.W} ft</td>
            <td className="p-2.5"><Segmented value={r.scope} onChange={(s) => room(fl.unit_id, r.room_id, { scope: s }, { scope: r.scope })} testid={`room-scope-${r.room_id}`} options={[{ value: "in", label: "In scope" }, { value: "deferred", label: "Later" }, { value: "out", label: "Out" }]} /></td>
            <td className="p-2.5"><input className="w-full rounded-lg border border-sand px-2 py-1 text-xs" defaultValue={r.retained} onBlur={(e) => e.target.value !== r.retained && room(fl.unit_id, r.room_id, { retained: e.target.value })} placeholder="e.g. their own sofa" aria-label="Retained furniture" data-testid={`room-retained-${r.room_id}`} /></td>
            <td className="p-2.5"><select className="rounded-lg glass px-2 py-1 text-xs" value={r.member} onChange={(e) => room(fl.unit_id, r.room_id, { member: e.target.value })} aria-label="Member" data-testid={`room-member-${r.room_id}`}><option value="">—</option>{members.map((m) => <option key={m.name}>{m.name}</option>)}</select></td></tr>)}</tbody></table></div></section>)}
      {addFlat ? <div className="glass rounded-[26px] p-5"><FlatQuickEntry testid="add-flat" onOpen={async (p) => { try { setF((await api.post(`/families/${id}/flats`, { unit_id: p.id })).data); setAddFlat(false); toast.success("Flat added"); } catch (e) { toast.error(errMsg(e)); } }} /></div>
        : <QuietButton onClick={() => setAddFlat(true)} data-testid="add-flat-btn">Add another flat</QuietButton>}
      <PitchTools fid={f.id} moveIn={f.family.move_in} />
      {f.flats.length > 0 && <section className="glass rounded-[26px] p-5"><FamilyFavourites fid={f.id} /></section>}
      <section className="space-y-2" data-testid="family-timeline"><div className="eyebrow">Timeline</div>{[...(f.timeline || [])].reverse().map((t, i) => <div key={i} className="flex gap-3 text-sm"><span className="w-44 shrink-0 text-xs text-ink/50">{t.ist}</span><span className="text-ink/80"><b>{t.actor}</b> · {t.text}</span></div>)}</section>
    </div>
  );
}
