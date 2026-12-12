import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { toast } from "sonner";
import { api, errMsg } from "../../lib/api";
import { Chip, GlassSearch, PageHead, PrimaryButton, QuietButton } from "../../components/glass";

const inp = "glass h-11 rounded-xl px-3 text-sm";

export function Sites() {
  const [q, setQ] = useState("");
  const [sites, setSites] = useState([]);
  const [num, setNum] = useState("");
  const [hit, setHit] = useState(null);
  useEffect(() => { const t = setTimeout(() => api.get("/sites", { params: { q } }).then((r) => setSites(r.data.sites)), 150); return () => clearTimeout(t); }, [q]);
  const [site, setSite] = useState("");
  const find = async (tower) => { try { setHit((await api.get("/units/search", { params: { number: num, tower, site_id: site || undefined } })).data); } catch (e) { toast.error(errMsg(e)); } };
  return (
    <div className="space-y-10">
      <PageHead eyebrow="Interior work" title="Sites" testid="sites-title" />
      <div className="grid gap-6 lg:grid-cols-2">
        <div className="space-y-3"><GlassSearch value={q} onChange={setQ} placeholder="Search sites by name or alias (e.g. AH)" testid="site-search" />
          {sites.map((s) => <Link key={s.id} to={`/sites/${s.id}`} className="glass flex items-center justify-between rounded-2xl px-5 py-4" data-testid={`site-row-${s.name.toLowerCase().replace(/\s+/g, "-")}`}>
            <span><span className="block font-serif text-2xl text-forest">{s.name}</span><span className="text-xs text-ink/55">{s.kind}{s.aliases?.length ? ` · aka ${s.aliases.join(", ")}` : ""}</span></span>
            <span className="flex gap-2">{s.test_only && <Chip tone="brass">Test only</Chip>}<Chip tone="soft">{s.unit_count} {s.unit_count === 1 ? "unit" : "units"}</Chip></span></Link>)}</div>
        <div className="glass space-y-3 rounded-[26px] p-5" data-testid="unit-search">
          <div className="eyebrow">Find a flat</div>
          <select className={inp} value={site} onChange={(e) => { setSite(e.target.value); setHit(null); }} aria-label="Society" data-testid="unit-search-society">{sites.filter((s) => s.kind === "development").map((s, i) => <option key={s.id} value={i === 0 ? "" : s.id}>{s.name}</option>)}</select>
          <div className="flex gap-2"><input className={`${inp} flex-1`} value={num} onChange={(e) => setNum(e.target.value)} placeholder="Unit number e.g. 502" data-testid="unit-search-input" aria-label="Unit number" /><QuietButton onClick={() => find()} data-testid="unit-search-btn">Find</QuietButton></div>
          {hit?.needs_tower && <div className="space-y-2" data-testid="choose-tower"><div className="text-sm font-semibold text-brass">Flat {num} exists in blocks {hit.towers.join(", ")} — choose a block</div><div className="flex flex-wrap gap-2">{hit.towers.map((t) => <QuietButton key={t} onClick={() => find(t)} data-testid={`choose-tower-${t}`}>Block {t}</QuietButton>)}</div></div>}
          {hit?.units?.map((u) => <UnitCard key={u.id} u={u} />)}
          {hit && !hit.needs_tower && !hit.units.length && <div className="text-sm text-ink/55">No unit found.</div>}
        </div>
      </div>
    </div>
  );
}

function UnitCard({ u, onChange }) {
  const flag = async (body) => { try { await api.patch(`/units/${u.id}`, body); onChange?.(); toast.success("Unit updated"); } catch (e) { toast.error(errMsg(e)); } };
  return (
    <div className="rounded-2xl border border-sand bg-white/70 p-4" data-testid={`unit-card-${u.label}`}>
      <div className="flex flex-wrap items-center gap-2"><span className="font-serif text-xl text-forest">{u.label}</span><span className="font-mono text-xs" data-testid={`unit-number-${u.label}`}>{u.number ?? "no flat number"}</span>
        {u.layout_key ? <Link to={`/layouts/${u.layout_key}`}><Chip tone="forest">{u.layout_key} rev {u.layout_rev}</Chip></Link> : <Chip tone="line">Unmapped</Chip>}
        {u.needs_verification && <Chip tone="danger" data-testid={`unit-needs-verify-${u.label}`}>Mirrored/altered — packages unavailable until verified</Chip>}</div>
      <div className="mt-2 flex flex-wrap gap-2">
        <QuietButton onClick={() => (u.mirrored || window.confirm(`Mark ${u.label} as mirrored? Packages stay unavailable until it is verified.`)) && flag({ mirrored: !u.mirrored })} data-testid={`unit-mirror-${u.label}`}>{u.mirrored ? "Unmark mirrored" : "Mark mirrored"}</QuietButton>
        {u.needs_verification && <QuietButton onClick={() => flag({ verified: true })} data-testid={`unit-verify-${u.label}`}>Verify for packages</QuietButton>}
      </div>
    </div>
  );
}

export function SiteDetail() {
  const { id } = useParams();
  const [s, setS] = useState(null);
  const [tower, setTower] = useState(null);
  const [floor, setFloor] = useState(null);
  const [units, setUnits] = useState([]);
  const load = useCallback(() => api.get(`/sites/${id}`).then((r) => { setS(r.data); setTower((t) => t || r.data.towers[0]?.id); }), [id]);
  useEffect(() => { load(); }, [load]);
  const openFloor = useCallback((f) => { setFloor(f); api.get(`/floors/${f}/units`).then((r) => setUnits(r.data.units)); }, []);
  if (!s) return <div className="h-96 animate-pulse rounded-3xl bg-paper-2" />;
  const t = s.towers.find((x) => x.id === tower);
  return (
    <div className="space-y-8" data-testid="site-detail">
      <PageHead eyebrow={s.kind} title={s.name} testid="site-name">
        <Chip tone="forest" data-testid="site-coverage">{s.coverage.mapped} mapped + {s.coverage.unmapped} unmapped = {s.coverage.total}</Chip>
      </PageHead>
      {!s.towers.length && <div className="space-y-3" data-testid="standalone-site"><p className="text-sm text-ink/60">Standalone {s.kind} — no block or flat number needed.</p>{s.standalone_units.map((u) => <UnitCard key={u.id} u={{ ...u, needs_verification: false }} />)}</div>}
      {s.towers.length > 0 && <>
        <div className="flex gap-2">{s.towers.map((x) => <button key={x.id} type="button" onClick={() => { setTower(x.id); setFloor(null); setUnits([]); }} className={`min-h-[44px] rounded-full border px-5 text-sm font-semibold ${tower === x.id ? "border-blush-edge bg-blush text-ink" : "border-sand"}`} data-testid={`tower-tab-${x.code}`}>{x.name.startsWith("Tower") ? `Block ${x.code}` : `${x.code} · ${x.name}`}</button>)}</div>
        <div className="grid gap-6 lg:grid-cols-[220px_1fr]">
          <ol className="max-h-[560px] space-y-1 overflow-y-auto" data-testid="floor-list">{t?.floors.map((f) => <li key={f.id}><button type="button" onClick={() => openFloor(f.id)} className={`flex min-h-[44px] w-full items-center justify-between rounded-xl px-3 text-sm ${floor === f.id ? "bg-blush text-ink ring-1 ring-blush-edge" : "hover:bg-white"}`} data-testid={`floor-${f.label}`}><span>Floor {f.label}</span>{f.kind === "refuge" && <span className="text-[10px] uppercase">refuge</span>}</button></li>)}</ol>
          <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3" data-testid="unit-grid">{units.map((u) => <UnitCard key={u.id} u={u} onChange={() => openFloor(floor)} />)}{!units.length && <div className="text-sm text-ink/55">Choose a floor.</div>}</div>
        </div></>}
    </div>
  );
}

export function NewProject() {
  const [v, setV] = useState({ name: "", unit: "B-502", theme: "modern" });
  const [rows, setRows] = useState([]);
  const [busy, setBusy] = useState(false);
  useEffect(() => { api.get("/projects").then((r) => setRows(r.data.projects)); }, []);
  const create = async () => { setBusy(true); try { const { data } = await api.post("/projects", v); window.location.assign(`/projects/${data.id}`); } catch (e) { toast.error(errMsg(e)); } finally { setBusy(false); } };
  return (
    <div className="space-y-8">
      <PageHead eyebrow="Interior work" title="Family selections" testid="projects-title" />
      <div className="glass grid gap-3 rounded-[26px] p-5 md:grid-cols-[2fr_1fr_1fr_auto]" data-testid="new-project-form">
        <input className={inp} placeholder="Family selection name e.g. Sharma family" value={v.name} onChange={(e) => setV({ ...v, name: e.target.value })} data-testid="project-name-input" aria-label="Family selection name" />
        <input className={inp} placeholder="Flat e.g. B-502" value={v.unit} onChange={(e) => setV({ ...v, unit: e.target.value })} data-testid="project-unit-input" aria-label="Unit" />
        <select className={inp} value={v.theme} onChange={(e) => setV({ ...v, theme: e.target.value })} data-testid="project-theme-select" aria-label="Theme">{[["minimal", "Minimal"], ["modern", "Modern"], ["royal", "Luxe"]].map(([t, l]) => <option key={t} value={t}>{l}</option>)}</select>
        <PrimaryButton onClick={create} loading={busy} data-testid="create-project-btn">New family selection</PrimaryButton>
      </div>
      <div className="space-y-2">{rows.map((p) => <Link key={p.id} to={`/projects/${p.id}`} className="glass flex flex-wrap items-center justify-between gap-2 rounded-2xl px-5 py-3" data-testid={`project-row-${p.id}`}>
        <span className="font-serif text-xl text-forest">{p.name}</span><span className="flex gap-2 text-xs"><Chip tone="soft">{p.unit_label}</Chip><Chip tone="line">{p.theme} · package rev {p.package_rev}</Chip>{p.flags > 0 && <Chip tone="danger">Review needed</Chip>}</span></Link>)}</div>
    </div>
  );
}
