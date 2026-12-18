import { useCallback, useEffect, useState } from "react";
import { Link, Navigate, useNavigate, useParams } from "react-router-dom";
import { Building2, Plus, Pencil, Trash2 } from "lucide-react";
import { toast } from "sonner";
import { api, errMsg } from "../../lib/api";
import { LgBubbles } from "../../components/kit";
import { PageHead, PrimaryButton, QuietButton } from "../../components/glass";
import { Uploads, archive } from "../../components/sim/Uploads";
import { PresentButton } from "../../components/sim/PresentButton";
import { SpecificPanel, SpecReadOnly } from "../../components/spec1/SpecificPanel";
import { useAuth } from "../../lib/auth";

const VIEWER = ["Consultant", "Front desk"];  // SPEC1: they see the Specific pictures, view only

const plural = (n, w) => `${n} ${w}${n === 1 ? "" : "s"}`;
const Field = ({ label, ...p }) => <label className="block text-sm text-ink/70"><span className="mb-1 block font-semibold">{label}</span>
  <input {...p} className="glass min-h-[48px] w-full rounded-2xl px-4 text-base text-ink" /></label>;

function AddForm({ fields, onSave, onCancel, testid }) {
  const [v, setV] = useState(Object.fromEntries(fields.map((f) => [f.k, f.v || ""])));
  return <form className="glass grid gap-3 rounded-[24px] p-5 md:grid-cols-3" onSubmit={(e) => { e.preventDefault(); onSave(v); }} data-testid={testid}>
    {fields.map((f) => <Field key={f.k} label={f.label} placeholder={f.ph} value={v[f.k]} onChange={(e) => setV({ ...v, [f.k]: e.target.value })} autoFocus={f.focus} data-testid={`${testid}-${f.k}`} />)}
    <div className="flex items-end gap-2"><PrimaryButton type="submit" data-testid={`${testid}-save`}>Save</PrimaryButton><QuietButton type="button" onClick={onCancel}>Cancel</QuietButton></div>
  </form>;
}

const NoAccess = ({ msg }) => <p className="glass rounded-[22px] p-6 text-ink/70" data-testid="sim-no-access">{(msg || "You can't open this page").replace(/\.?$/, ".")} Ask the Owner or a Designer.</p>;
export function Societies() {
  const [d, setD] = useState(null);
  const [q, setQ] = useState("");
  const [adding, setAdding] = useState(false);
  const nav = useNavigate();
  const [err, setErr] = useState(null);
  const load = useCallback(() => api.get("/sim/societies", { params: { q } }).then((r) => setD(r.data.societies)).catch((e) => { setErr(errMsg(e)); setD([]); }), [q]);
  useEffect(() => { load(); }, [load]);
  const save = async (v) => { try { const r = await api.post("/sim/societies", v); toast.success(`${r.data.name} added`); nav(`/add/societies/${r.data.id}`); } catch (e) { toast.error(errMsg(e)); } };
  return <div className="space-y-6" data-testid="sim-societies-page">
    <PageHead eyebrow="Add" title="Societies" testid="sim-societies-head"><PrimaryButton onClick={() => setAdding(true)} data-testid="sim-add-society"><Plus className="h-4 w-4" />Add society</PrimaryButton></PageHead>
    {adding && <AddForm testid="sim-society-form" onSave={save} onCancel={() => setAdding(false)} fields={[{ k: "name", label: "Society name", ph: "Vinayak", focus: true }, { k: "city", label: "Area / city", ph: "Baner, Pune" }]} />}
    <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search societies" className="glass min-h-[48px] w-full max-w-md rounded-full px-4 text-sm" data-testid="sim-society-search" />
    {err && <p className="glass rounded-2xl p-4 text-sm text-ink/70" data-testid="sim-societies-error">{err}</p>}
    {!d ? <LgBubbles label="Loading societies" /> : <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">{d.map((s) => <Link key={s.id} to={`/add/societies/${s.id}`}
      className="glass block rounded-[22px] p-5 transition-transform duration-200 hover:-translate-y-0.5" data-testid={`sim-society-${s.id}`}>
      <Building2 className="mb-2 h-5 w-5 text-brass" /><div className="font-serif text-2xl text-ink">{s.name}</div><div className="text-sm text-ink/60">{s.city || s.address || ""}</div>
      <div className="mt-2 text-xs text-ink/55">{s.builtin ? plural(s.flats, "home") : `${plural(s.towers, "tower")} · ${plural(s.flats, "flat")}`}</div></Link>)}</div>}
  </div>;
}

export function Society() {
  const { sid } = useParams();
  const { user } = useAuth();
  const [d, setD] = useState(null);
  const [adding, setAdding] = useState(false);
  const [edit, setEdit] = useState(false);
  const nav = useNavigate();
  const load = useCallback(() => api.get(`/sim/societies/${sid}`).then((r) => setD(r.data)).catch((e) => setD({ error: errMsg(e) })), [sid]);
  useEffect(() => { load(); }, [load]);
  if (!d) return <div className="p-8"><LgBubbles label="Loading society" /></div>;
  if (d.error) return VIEWER.includes(user?.role) ? <SpecReadOnly kind="project" id={sid} /> : <NoAccess msg={d.error} />;
  const home = d.society.builtin && d.towers.find((t) => t.hidden);
  if (home) return <Navigate to={`/add/towers/${home.id}`} replace />;  // CUS1: Beautiful personal homes has no tower step
  const add = async (v) => { try { const r = await api.post(`/sim/societies/${sid}/towers`, v); const sk = r.data.skipped.length ? `${r.data.skipped.join(", ")} ${r.data.skipped.length === 1 ? "is" : "are"} already there` : "";
      toast.success(r.data.added.length ? `${plural(r.data.added.length, "tower")} added${sk ? ` · ${sk}` : ""}` : sk); setAdding(false); load(); } catch (e) { toast.error(errMsg(e)); } };
  const rename = async (v) => { try { await api.patch(`/sim/societies/${sid}`, v); setEdit(false); load(); } catch (e) { toast.error(errMsg(e)); } };
  return <div className="space-y-6" data-testid="sim-society-page">
    <PageHead eyebrow={<Link to="/add/societies" className="underline" data-testid="sim-back-societies">Societies</Link>} title={d.society.name} testid="sim-society-head">
      <div className="flex flex-wrap gap-2"><PrimaryButton onClick={() => setAdding(true)} data-testid="sim-add-tower"><Plus className="h-4 w-4" />Add tower</PrimaryButton>
        <QuietButton onClick={() => setEdit(true)} data-testid="sim-edit-society"><Pencil className="h-4 w-4" />Edit</QuietButton>
        <QuietButton onClick={() => archive("project", sid, d.society.name, (gone) => (gone ? nav("/add/societies") : load()))} data-testid="sim-delete-society"><Trash2 className="h-4 w-4" />Delete</QuietButton></div>
    </PageHead>
    {edit && <AddForm testid="sim-society-edit" onSave={rename} onCancel={() => setEdit(false)} fields={[{ k: "name", label: "Society name", v: d.society.name }, { k: "city", label: "Area / city", v: d.society.city }]} />}
    {adding && <AddForm testid="sim-tower-form" onSave={add} onCancel={() => setAdding(false)} fields={[{ k: "names", label: "Tower name or range", ph: "T1–T6", focus: true }]} />}
    <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">{d.towers.map((t) => <Link key={t.id} to={`/add/towers/${t.id}`} className="glass block rounded-[22px] p-5 transition-transform duration-200 hover:-translate-y-0.5" data-testid={`sim-tower-${t.code}`}>
      <div className="font-serif text-2xl text-ink">{t.hidden ? "Homes without a tower" : `Tower ${t.code}`}</div><div className="text-xs text-ink/55">{plural(t.flats, "flat")}</div></Link>)}
      {!d.towers.length && <p className="text-sm text-ink/60">No towers yet — add one or a range like T1–T6.</p>}</div>
    <Uploads kind="project" id={sid} items={d.uploads} onChange={load} note="Applies to all towers and flats in this society" testid="sim-society-uploads" />
    <SpecificPanel kind="project" id={sid} testid="spec-society" />
  </div>;
}

export function Tower() {
  const { tid } = useParams();
  const { user } = useAuth();
  const [d, setD] = useState(null);
  const [edit, setEdit] = useState(false);
  const nav = useNavigate();
  const load = useCallback(() => api.get(`/sim/towers/${tid}`).then((r) => setD(r.data)).catch((e) => setD({ error: errMsg(e) })), [tid]);
  useEffect(() => { load(); }, [load]);
  if (!d) return <div className="p-8"><LgBubbles label="Loading tower" /></div>;
  if (d.error) return VIEWER.includes(user?.role) ? <SpecReadOnly kind="tower" id={tid} /> : <NoAccess msg={d.error} />;
  const rename = async (v) => { try { await api.patch(`/sim/towers/${tid}`, v); setEdit(false); load(); } catch (e) { toast.error(errMsg(e)); } };
  const hidden = d.tower.hidden;
  return <div className="space-y-6" data-testid="sim-tower-page">
    <PageHead eyebrow={hidden && d.tower.builtin ? <Link to="/add/societies" className="underline" data-testid="sim-back-societies">Societies</Link> : <Link to={`/add/societies/${d.society.id}`} className="underline" data-testid="sim-back-society">{d.society.name}</Link>}
      title={hidden ? (d.tower.builtin ? d.society.name : `${d.society.name} · homes`) : `Tower ${d.tower.code}`} testid="sim-tower-head">
      <div className="flex flex-wrap gap-2"><PrimaryButton onClick={() => nav(`/add/towers/${tid}/flats/new`)} data-testid="sim-add-flat"><Plus className="h-4 w-4" />{hidden ? "Add home" : "Add flat"}</PrimaryButton>
        {!hidden && <><QuietButton onClick={() => setEdit(true)} data-testid="sim-edit-tower"><Pencil className="h-4 w-4" />Rename</QuietButton>
        <QuietButton onClick={() => archive("tower", tid, `Tower ${d.tower.code}`, (gone) => (gone ? nav(`/add/societies/${d.society.id}`) : load()))} data-testid="sim-delete-tower"><Trash2 className="h-4 w-4" />Delete</QuietButton></>}</div>
    </PageHead>
    {edit && <AddForm testid="sim-tower-edit" onSave={rename} onCancel={() => setEdit(false)} fields={[{ k: "names", label: "Tower name", v: d.tower.code }]} />}
    <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">{d.flats.map((f) => <div key={f.id} className="glass flex flex-col rounded-[22px] transition-transform duration-200 hover:-translate-y-0.5">
      <Link to={`/add/flats/${f.id}`} className="block flex-1 rounded-t-[22px] p-4 pb-2" data-testid={`sim-flat-${f.code}`}>
        <div className="font-serif text-2xl text-ink">{f.code}{f.plan_name && <span className="text-base text-ink/60" data-testid={`sim-flat-plan-${f.code}`}> · {f.plan_name}</span>}</div>
        <div className="text-sm text-ink/65">{f.rooms}</div><div className="text-xs text-ink/50">{f.uploads ? `${f.uploads} own uploads` : (hidden ? "Uses the shared uploads" : "Uses the tower uploads")}</div></Link>
      <div className="flex justify-end border-t border-white/60 px-3 py-2"><PresentButton unitId={f.id} code={f.code} small /></div></div>)}
      {!d.flats.length && <p className="text-sm text-ink/60">No flats yet.</p>}</div>
    <Uploads kind="tower" id={tid} items={d.uploads} onChange={load} note={hidden ? "Applies to all homes here" : "Applies to all flats in this tower"} testid="sim-tower-uploads" />
    <SpecificPanel kind="tower" id={tid} testid="spec-tower" />
  </div>;
}
