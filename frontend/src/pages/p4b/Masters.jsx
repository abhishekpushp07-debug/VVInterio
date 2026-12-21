import { BASE as API_BASE } from "../../lib/api";
import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router-dom";
import { DemoChip } from "../../components/nav/DemoChip";
import { LayoutGrid, Search, Sparkles, Wand2 } from "lucide-react";
import { api } from "../../lib/api";
import { useAuth } from "../../lib/auth";
import { ShowOnWebsite } from "../p10/WebsiteAdmin";
import { Chip, PageHead, PrimaryButton, QuietButton, Segmented, Stat } from "../../components/glass";
import { FlatProfile, FlatQuickEntry } from "../../components/FlatQuickEntry";
import { FlatTypes, inp, run } from "./Societies";
import { Stepper } from "../../components/kit";
import { TrashButton, canEdit } from "../../components/TrashButton";
import { AddFlatsFromMaster, TowerFloors, FlatMediaButton } from "./MastersAdd";

const F = ({ label, children }) => <label className="grid gap-1 text-xs font-semibold text-ink/60">{label}{children}</label>;
const blankP = { name: "", city: "", developer: "", address: "", pin: "", aliases: [], possession: { status: "", date: "" }, status: "Active" };

function ProjectForm({ init, onSave, testid }) {
  const [v, setV] = useState({ ...blankP, ...init, aliases: init?.aliases || [] });
  const set = (k) => (e) => setV({ ...v, [k]: e.target.value });
  return <div className="glass grid gap-3 rounded-[26px] p-5 sm:grid-cols-3" data-testid={testid}>
    <F label="Society name"><input className={inp} value={v.name} onChange={set("name")} data-testid={`${testid}-name`} /></F>
    <F label="Developer"><input className={inp} value={v.developer} onChange={set("developer")} data-testid={`${testid}-developer`} /></F>
    <F label="Aliases (comma separated)"><input className={inp} value={v.aliases.join(", ")} onChange={(e) => setV({ ...v, aliases: e.target.value.split(",").map((x) => x.trim()) })} data-testid={`${testid}-aliases`} /></F>
    <F label="Address"><input className={inp} value={v.address} onChange={set("address")} data-testid={`${testid}-address`} /></F>
    <F label="City"><input className={inp} value={v.city} onChange={set("city")} data-testid={`${testid}-city`} /></F>
    <F label="PIN"><input className={inp} value={v.pin} onChange={set("pin")} inputMode="numeric" data-testid={`${testid}-pin`} /></F>
    <F label="Possession"><input className={inp} value={v.possession?.status || ""} onChange={(e) => setV({ ...v, possession: { ...v.possession, status: e.target.value } })} placeholder="e.g. Ready to move" data-testid={`${testid}-possession`} /></F>
    <F label="Possession date"><input type="month" className={inp} value={v.possession?.date || ""} onChange={(e) => setV({ ...v, possession: { ...v.possession, date: e.target.value } })} data-testid={`${testid}-possession-date`} /></F>
    <F label="Status"><select className={inp} value={v.status} onChange={set("status")} data-testid={`${testid}-status`}><option>Active</option><option>Archived</option></select></F>
    <div className="sm:col-span-3"><PrimaryButton onClick={() => onSave({ ...v, aliases: v.aliases.filter(Boolean) })} data-testid={`${testid}-save`}>Save society</PrimaryButton></div>
  </div>;
}

export function MastersHome() {
  const nav = useNavigate();
  const [rows, setRows] = useState(null);
  const [q, setQ] = useState("");
  const [hits, setHits] = useState(null);
  const [prof, setProf] = useState(null);
  const [sp] = useSearchParams();
  const [adding, setAdding] = useState(sp.get("new") === "1");
  useEffect(() => { if (sp.get("new") === "1") setAdding(true); }, [sp]);
  const load = () => api.get("/masters/projects").then((r) => setRows(r.data.projects));
  useEffect(() => { load(); }, []);
  const search = (e) => { e.preventDefault(); run(() => api.get("/masters/search", { params: { q } })).then((r) => r && setHits(r.data)); };
  const add = (v) => run(() => api.post("/masters/projects", v), "Society created").then((r) => r && nav(`/masters/${r.data.id}`));
  if (!rows) return <div className="h-96 lg-skeleton rounded-3xl" />;
  return (
    <div className="space-y-8 pb-24">
      <PageHead eyebrow="Societies & flats" title="Societies" testid="masters-title"><QuietButton onClick={() => setAdding(!adding)} data-testid="new-project-btn">New society</QuietButton>
        <Link to="/masters/flat-types"><QuietButton data-testid="open-flat-type-library">Flat-type library</QuietButton></Link><Link to="/recently-deleted"><QuietButton data-testid="open-recently-deleted">Recently deleted</QuietButton></Link></PageHead>
      {adding && <ProjectForm onSave={add} testid="new-project" />}
      <section className="glass space-y-4 rounded-[28px] p-6"><div className="eyebrow">Open a flat</div>
        <FlatQuickEntry onOpen={setProf} />
        <form onSubmit={search} className="flex items-center gap-2 rounded-xl glass px-3"><Search className="h-4 w-4 text-ink/40" />
          <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Or search: C-1102 · 1102 C · Green Meadows 1102" autoFocus={sp.get("find") === "1"} className="h-11 flex-1 bg-transparent text-sm outline-none" aria-label="Smart flat search" data-testid="smart-search-input" />
          <button type="submit" className="text-sm font-semibold text-brass" data-testid="smart-search-btn">Search</button></form>
        {hits && <div className="flex flex-wrap gap-2" data-testid="smart-search-results">{hits.flats.length ? hits.flats.map((h) => <button type="button" key={h.id} onClick={() => api.get(`/masters/flats/${h.id}/profile`).then((r) => setProf(r.data))} className="rounded-xl glass px-3 py-2 text-left text-xs hover:border-blush-edge" data-testid={`search-hit-${h.project.split(" ")[0].toLowerCase()}-${h.label}`}><b className="text-forest">{h.label}</b> · {h.project} · {h.flat_type || "unmapped"}</button>) : <span className="text-sm text-ink/60">No flat matches “{hits.query}”.</span>}</div>}
        {prof && <div className="rounded-3xl bg-white/70 p-5"><FlatProfile p={prof} onChange={setProf} />
          {prof.flat_type && <Link to={`/societies/${prof.project.id}/flats/${prof.label}`} className="mt-4 inline-block text-sm font-semibold text-brass underline" data-testid="profile-open-looks">See InDesign looks for {prof.label}</Link>}</div>}
      </section>
      <div className="grid gap-5 lg:grid-cols-2">{rows.map((s) => <Link key={s.id} to={`/masters/${s.id}`} className="glass group rounded-[28px] p-6 transition-transform duration-300 hover:-translate-y-0.5" data-testid={`project-card-${s.name.split(" ")[0].toLowerCase()}`}>
        <div className="flex items-start justify-between"><div><div className="eyebrow mb-2">{[s.developer, s.city].filter(Boolean).join(" · ")}</div><div className="display text-4xl">{s.name}</div></div><span className="flex items-center gap-2">{s.demo && <DemoChip testid={`society-demo-${s.id}`} />}<Chip tone={s.status === "Archived" ? "line" : "ok"}>{s.status || "Active"}</Chip></span></div>
        <div className="mt-6 grid grid-cols-3 gap-3">{[["Towers", s.towers], ["Flat types", s.flat_types], ["Flats", s.flats]].map(([l, v]) => <div key={l}><div className="font-serif text-3xl text-forest">{v.toLocaleString("en-IN")}</div><div className="text-xs text-ink/55">{l}</div></div>)}</div></Link>)}</div>
    </div>
  );
}

const blankT = { code: "", name: "", ground: false, floor_from: 1, floor_to: 10, skip: "", special: "", flats_per_floor: 4, pattern: "{floor}{flat:02}", stacks: {}, top_floor_type: "" };

function TowerForm({ s, init, onDone }) {
  const [v, setV] = useState(init ? { ...blankT, ...init.master, code: init.code, name: init.name, skip: (init.master?.skip || []).join(" "), special: (init.master?.special || []).map((x) => `${x.label}@${x.after}`).join(" "), top_floor_type: init.master?.top_floor_type || "" } : blankT);
  const [pv, setPv] = useState(null);
  const set = (k) => (e) => { setV({ ...v, [k]: e.target.type === "checkbox" ? e.target.checked : e.target.value }); setPv(null); };
  const body = (confirm) => ({ ...v, floor_from: Number(v.floor_from), floor_to: Number(v.floor_to), flats_per_floor: Number(v.flats_per_floor), skip: String(v.skip).split(/[ ,]+/).filter(Boolean).map(Number),
    special: String(v.special).split(/[ ,]+/).filter(Boolean).map((x) => ({ label: x.split("@")[0], after: Number(x.split("@")[1] || 0) })), top_floor_type: v.top_floor_type || null,
    stacks: Object.fromEntries(Object.entries(v.stacks).filter(([k, x]) => x && Number(k) <= Number(v.flats_per_floor))), confirm });
  const go = (confirm) => run(() => api.post(`/masters/projects/${s.id}/towers`, body(confirm)), confirm ? (r) => r.data.message : null).then((r) => { if (r) { setPv(r.data); if (confirm) onDone(); } });
  const stacks = Array.from({ length: Math.min(20, Number(v.flats_per_floor) || 0) }, (_, i) => String(i + 1).padStart(2, "0"));
  return <div className="glass space-y-4 rounded-[26px] p-5" data-testid="tower-form">
    <div className="eyebrow">{init ? `Regenerate Tower ${init.code}` : "New tower"}</div>
    <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
      <F label="Code"><input className={inp} value={v.code} onChange={set("code")} disabled={!!init} data-testid="tower-code" /></F>
      <F label="Display name"><input className={inp} value={v.name} onChange={set("name")} data-testid="tower-name" /></F>
      <F label="From floor"><Stepper value={Number(v.floor_from)} onChange={(x) => { setV({ ...v, floor_from: x }); setPv(null); }} min={0} max={120} label="From floor" testid="tower-from" /></F>
      <F label="To floor"><Stepper value={Number(v.floor_to)} onChange={(x) => { setV({ ...v, floor_to: x }); setPv(null); }} min={1} max={120} label="To floor" testid="tower-to" /></F>
      <F label="Skip floors"><input className={inp} value={v.skip} onChange={set("skip")} placeholder="13" data-testid="tower-skip" /></F>
      <F label="Special floors"><input className={inp} value={v.special} onChange={set("special")} placeholder="Ref@7" data-testid="tower-special" /></F>
      <F label="Flats / floor"><Stepper value={Number(v.flats_per_floor)} onChange={(x) => { setV({ ...v, flats_per_floor: x }); setPv(null); }} min={1} max={20} label="Flats per floor" testid="tower-per-floor" /></F>
      <F label="Number pattern"><input className={inp} value={v.pattern} onChange={set("pattern")} data-testid="tower-pattern" /></F>
    </div>
    <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={v.ground} onChange={set("ground")} data-testid="tower-ground" />Ground floor “G” has flats</label>
    <div className="space-y-2"><div className="text-xs font-semibold text-ink/60">Stack map — which flat type sits in each stack</div>
      <div className="flex flex-wrap gap-2">{stacks.map((k) => <label key={k} className="flex items-center gap-1 rounded-xl glass px-2 py-1 text-xs">Stack {k}
        <select className="bg-transparent font-semibold" value={v.stacks[k] || ""} onChange={(e) => { setV({ ...v, stacks: { ...v.stacks, [k]: e.target.value } }); setPv(null); }} data-testid={`tower-stack-${k}`}><option value="">—</option>{s.flat_types.map((f) => <option key={f.id} value={f.code}>{f.code}</option>)}</select></label>)}
        <label className="flex items-center gap-1 rounded-xl border border-blush-edge bg-blush px-2 py-1 text-xs">Top floor →<select className="bg-transparent font-semibold" value={v.top_floor_type} onChange={set("top_floor_type")} data-testid="tower-top-type"><option value="">same as stacks</option>{s.flat_types.map((f) => <option key={f.id} value={f.code}>{f.code}</option>)}</select></label></div></div>
    <div className="flex flex-wrap gap-2"><QuietButton onClick={() => go(false)} disabled={!v.code || !v.name} data-testid="tower-preview-btn">Preview</QuietButton>{pv && !pv.applied && <PrimaryButton onClick={() => go(true)} data-testid="tower-confirm-btn">Confirm — {init ? "apply changes" : `create ${pv.total} flats`}</PrimaryButton>}</div>
    {pv && <div className="rounded-2xl glass p-4 text-sm" data-testid="tower-preview"><b data-testid="tower-preview-message">{pv.message}</b>
      <div className="mt-1 text-xs text-ink/60">Floors: {pv.floors.join(" · ")}</div>
      {pv.diff && <div className="mt-2 text-xs" data-testid="tower-diff">+{pv.diff.add} new · {pv.diff.retype} change type · −{pv.diff.remove} removed · {pv.diff.unchanged} unchanged · {pv.diff.conflicts.length} conflicts
        {pv.diff.conflicts.map((c) => <div key={c.label} className="text-red-800" data-testid={`tower-conflict-${c.label}`}>{c.label} — {c.reason}</div>)}</div>}</div>}
  </div>;
}

function Towers({ s, onDone }) {
  const [rows, setRows] = useState([]);
  const [edit, setEdit] = useState(null);
  const { user } = useAuth();
  const load = useCallback(() => api.get(`/masters/projects/${s.id}/towers`).then((r) => setRows(r.data.towers)), [s.id]);
  useEffect(() => { load(); }, [load]);
  const done = () => { load(); onDone(); setEdit(null); };
  return <div className="space-y-4">
    <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">{rows.map((t) => <button type="button" key={t.id} onClick={() => setEdit(t)} className={`flex h-full flex-col rounded-2xl border p-4 text-left ${edit?.id === t.id ? "border-blush-edge bg-blush" : "border-sand bg-white/70"}`} data-testid={`tower-card-${t.code}`}>
      <div className="flex items-start justify-between gap-2"><span className="font-serif text-3xl leading-none text-forest">Tower {t.code}</span><span className="text-xs text-ink/55">{t.name}</span></div>
      <div className="mt-1 text-xs text-ink/60">{t.flats} flats{t.floor_range ? ` · floors ${t.floor_range}` : t.master ? ` · floors ${t.master.ground ? "G, " : ""}${t.master.floor_from}–${t.master.floor_to}` : ""}{t.master?.inferred ? " · inferred" : ""}</div>
      {t.master && <div className="mt-2 flex flex-wrap gap-1">{Object.entries(t.master.stacks).map(([k, x]) => <Chip key={k} tone="soft">{k}→{x}</Chip>)}{t.master.top_floor_type && <Chip tone="pink">Top→{t.master.top_floor_type}</Chip>}</div>}</button>)}</div>
    {canEdit(user) && <TowerForm key={edit?.id || "new"} s={s} init={edit} onDone={done} />}
    {edit && <div className="flex flex-wrap items-center gap-3"><TrashButton kind="tower" id={edit.id} label={`Tower ${edit.code}`} onDone={done} testid="tower-delete-btn" />
      <button type="button" onClick={() => setEdit(null)} className="text-xs font-semibold text-brass underline">Add a new tower instead</button></div>}
    {edit && <TowerFloors tower={edit} />}
    <AddFlatsFromMaster s={s} towers={rows} onDone={done} />
  </div>;
}

function Flats({ s, tower = "" }) {
  const [f, setF] = useState({ tower, status: "", flat_type: "", q: "" });
  const [d, setD] = useState(null);
  const [csv, setCsv] = useState("");
  const [imp, setImp] = useState(null);
  const load = useCallback(() => api.get(`/masters/projects/${s.id}/flats`, { params: Object.fromEntries(Object.entries(f).filter(([, x]) => x)) }).then((r) => setD(r.data)), [s.id, f]);
  useEffect(() => { load(); }, [load]);
  const setStatus = (id, status) => run(() => api.patch(`/masters/flats/${id}`, { status }), "Status saved").then((r) => r && load());
  const doImp = (confirm) => run(() => api.post(`/masters/projects/${s.id}/flats/import`, { csv, confirm }), confirm ? (r) => `${r.data.imported} flats imported` : null).then((r) => { if (r) { setImp(r.data); if (confirm) load(); } });
  return <div className="space-y-4">
    <div className="grid gap-2 sm:grid-cols-4">
      <select className={inp} value={f.tower} onChange={(e) => setF({ ...f, tower: e.target.value })} aria-label="Tower" data-testid="flats-tower">{[["", "All towers"], ...s.blocks.map((b) => [b.code, `Tower ${b.code}`])].map(([k, l]) => <option key={k} value={k}>{l}</option>)}</select>
      <select className={inp} value={f.status} onChange={(e) => setF({ ...f, status: e.target.value })} aria-label="Status" data-testid="flats-status">{["", ...(d?.statuses || [])].map((x) => <option key={x} value={x}>{x || "Any status"}</option>)}</select>
      <select className={inp} value={f.flat_type} onChange={(e) => setF({ ...f, flat_type: e.target.value })} aria-label="Flat type" data-testid="flats-type">{["", ...s.flat_types.map((x) => x.code)].map((x) => <option key={x} value={x}>{x || "Any flat type"}</option>)}</select>
      <input className={inp} value={f.q} onChange={(e) => setF({ ...f, q: e.target.value })} placeholder="Label contains…" aria-label="Search flats" data-testid="flats-q" />
    </div>
    {d && <div className="text-xs text-ink/60" data-testid="flats-total">{d.total} {d.total === 1 ? "flat" : "flats"}{d.total > d.flats.length ? ` · showing ${d.flats.length}` : ""} · <a href={`${API_BASE}/api/masters/projects/${s.id}/flats.csv`} className="font-semibold text-brass underline" data-testid="flats-export">Export CSV</a></div>}
    <div className="max-h-[420px] overflow-auto rounded-3xl glass"><table className="w-full text-sm"><thead className="sticky top-0 bg-paper-2 text-left text-[11px] uppercase tracking-[0.14em] text-ink/55"><tr><th className="p-2.5">Flat</th><th className="p-2.5">Floor</th><th className="p-2.5">Flat type</th><th className="p-2.5">Exceptions</th><th className="p-2.5">Status</th><th className="p-2.5"><span className="sr-only">Delete</span></th></tr></thead>
      <tbody>{d?.flats.map((u) => <tr key={u.id} className="border-t border-sand" data-testid={`flat-row-${u.label}`}><td className="p-2.5 font-semibold text-forest">{u.label}</td><td className="p-2.5">{u.floor ?? "—"}</td><td className="p-2.5">{u.flat_type || <Chip tone="line">Unmapped</Chip>}</td>
        <td className="p-2.5 text-xs">{[u.type_override && `type → ${u.type_override}`, u.mirrored && "mirrored", u.altered && "altered", u.has_overrides && "sizes differ"].filter(Boolean).join(" · ")}</td>
        <td className="p-2.5"><select className="rounded-lg glass px-2 py-1 text-xs" value={u.status} onChange={(e) => setStatus(u.id, e.target.value)} aria-label={`Status of ${u.label}`} data-testid={`flat-status-${u.label}`}>{d.statuses.map((x) => <option key={x}>{x}</option>)}</select></td>
        <td className="flex items-center p-1.5"><FlatMediaButton u={u} /><TrashButton kind="flat" id={u.id} label={u.label} onDone={load} compact testid={`flat-delete-${u.label}`} /></td></tr>)}</tbody></table></div>
    <div className="glass space-y-2 rounded-[26px] p-5"><div className="eyebrow">CSV import — columns: tower, floor, number, flat_type, status</div>
      <textarea className="glass min-h-[110px] w-full rounded-xl p-3 font-mono text-xs" value={csv} onChange={(e) => { setCsv(e.target.value); setImp(null); }} placeholder={"tower,floor,number,flat_type,status\nC,2,201,3C,Available"} aria-label="CSV" data-testid="csv-input" />
      <div className="flex gap-2"><QuietButton onClick={() => doImp(false)} disabled={!csv.trim()} data-testid="csv-preview-btn">Preview</QuietButton>{imp && !imp.imported && imp.valid.length > 0 && <PrimaryButton onClick={() => doImp(true)} data-testid="csv-confirm-btn">Import {imp.valid.length} valid rows</PrimaryButton>}</div>
      {imp && <div className="text-xs" data-testid="csv-result"><b>{imp.message}</b>{imp.errors.map((e) => <div key={e.line} className="text-red-800" data-testid={`csv-error-${e.line}`}>Line {e.line}: {e.reason}</div>)}</div>}</div>
  </div>;
}

function ActionBar({ s, owner, go }) {
  const b = "flex min-h-[44px] items-center rounded-full glass px-4 text-sm font-semibold text-ink transition-colors hover:border-[#9CCBE6] hover:bg-white";
  return <div className="flex flex-wrap items-center gap-2" data-testid="society-actions">
    <button type="button" className={b} onClick={() => go("towers", "tower-code")} data-testid="action-add-tower">Add tower</button>
    <button type="button" className={b} onClick={() => go("towers", "tower-preview-btn")} data-testid="action-generate-flats">Generate flats</button>
    <button type="button" className={b} onClick={() => go("types", "flat-type-table")} data-testid="action-add-flat-type">Add flat type</button>
    <button type="button" className={b} onClick={() => go("flats", "csv-input")} data-testid="action-import-csv">Import CSV</button>
    {owner && s.kind === "development" ? <ShowOnWebsite id={s.id} value={s.show_on_website} /> : <span className="text-xs text-ink/55" data-testid="action-website-state">Website: {s.show_on_website ? "shown" : "hidden"} (Owner sets this)</span>}
  </div>;
}

export function ProjectMaster() {
  const { id } = useParams();
  const { user } = useAuth();
  const [s, setS] = useState(null);
  const [sp] = useSearchParams();
  const [tab, setTab] = useState(["details", "towers", "flats", "types"].includes(sp.get("tab")) ? sp.get("tab") : "towers");
  useEffect(() => { const t = sp.get("tab"); if (["details", "towers", "flats", "types"].includes(t)) setTab(t); }, [sp, id]);
  const [rep, setRep] = useState(null);
  const [areas, setAreas] = useState([]);
  const load = useCallback(() => api.get(`/societies/${id}`).then((r) => setS(r.data)), [id]);
  useEffect(() => { load(); api.get("/area-types").then((r) => setAreas(r.data.area_types)); }, [load]);
  if (!s) return <div className="h-96 lg-skeleton rounded-3xl" />;
  const pub = ["Owner", "Publisher"].includes(user?.role);
  const gen = () => run(() => api.post(`/societies/${id}/looks`), (r) => `${r.data.created} created · ${r.data.skipped} skipped · ${r.data.incomplete} incomplete`).then((r) => r && setRep({ kind: "gen", ...r.data }));
  const act = () => run(() => api.post(`/societies/${id}/looks/activate`), (r) => r.data.message).then((r) => r && setRep({ kind: "act", ...r.data }));
  const save = (v) => run(() => api.put(`/masters/projects/${id}`, v), "Society saved").then((r) => r && load());
  const jump = (t, el) => { setTab(t); setTimeout(() => { const n = document.querySelector(`[data-testid="${el}"]`); if (n) { n.scrollIntoView({ behavior: "smooth", block: "center" }); n.focus?.(); } }, 250); };
  return (
    <div className="space-y-8" data-testid="project-master">
      <PageHead eyebrow={<span className="flex items-center gap-2"><Link to="/masters" className="underline">Societies</Link>{s.demo && <DemoChip testid="society-demo-chip" />}</span>} title={s.name} testid="project-name">
        <Link to={`/societies/${id}/looks`}><PrimaryButton data-testid="open-matrix-btn"><LayoutGrid className="h-4 w-4" />InDesign matrix</PrimaryButton></Link>
        <QuietButton onClick={gen} data-testid="gen-society-looks-btn"><Wand2 className="h-4 w-4" />Create looks for every flat type</QuietButton>
        {pub && <QuietButton onClick={act} data-testid="bulk-activate-btn"><Sparkles className="h-4 w-4" />Activate ready looks</QuietButton>}
      </PageHead>
      <div className="grid grid-cols-2 gap-3 md:grid-cols-4"><Stat label="Towers" value={s.blocks.length} testid="stat-towers" /><Stat label="Flat types" value={s.flat_types.length} testid="stat-flat-types" />
        <Stat label="Flats" value={s.totals.flats.toLocaleString("en-IN")} testid="stat-flats" /><Stat label="Unmapped" value={s.totals.unmapped} testid="stat-unmapped" /></div>
      {rep && <div className="rounded-2xl border border-blush-edge bg-blush p-4 text-sm" data-testid="society-report"><b>{rep.kind === "gen" ? `${rep.created} created · ${rep.skipped} skipped · ${rep.incomplete} incomplete (${rep.seconds}s)` : rep.message}</b>
        {(rep.kind === "gen" ? rep.looks.filter((x) => x.incomplete) : rep.not_ready).map((x) => <div key={x.package_id} className="text-xs" data-testid={`report-row-${x.flat_type}-${x.style_id}`}>{x.flat_type} · {x.style}: {x.reasons.join("; ")}</div>)}
        <button type="button" onClick={() => setRep(null)} className="mt-1 text-xs font-semibold text-brass underline">Dismiss</button></div>}
      <ActionBar s={s} owner={user?.role === "Owner"} go={jump} />
      <Segmented value={tab} onChange={setTab} testid="project-tabs" options={[{ value: "details", label: "Society details" }, { value: "towers", label: "Towers" }, { value: "flats", label: "Flats" }, { value: "types", label: "Flat types" }]} />
      {tab === "details" && <><ProjectForm init={s} onSave={save} testid="edit-project" /><TrashButton kind="project" id={s.id} label={s.name} onDone={() => window.location.assign("/masters")} testid="project-delete-btn" /></>}
      {tab === "towers" && <Towers s={s} onDone={load} />}
      {tab === "flats" && <Flats key={`${s.id}-${sp.get("tower") || ""}`} s={s} tower={sp.get("tower") || ""} />}
      {tab === "types" && <FlatTypes s={s} areas={areas} onDone={load} />}
    </div>
  );
}
