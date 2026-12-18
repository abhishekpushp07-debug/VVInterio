import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api } from "../../lib/api";
import { useAuth } from "../../lib/auth";
import { Chip, PageHead, Photo, PrimaryButton, QuietButton } from "../../components/glass";
import { inp, run } from "./Societies";
import { FilterTokens } from "../../components/kit";
import { VibeBest, VibeSection, VibeViewer } from "../vibe1/HomeVibe";

const DOT = { Ready: "bg-sky", Draft: "bg-blush-edge", Missing: "bg-white ring-1 ring-forest/20" };

function StyleCard({ s, owner, onSaved }) {
  const [ed, setEd] = useState(false);
  const [v, setV] = useState({ name: s.name, story: s.story, anchor: s.anchor });
  const save = () => run(() => api.patch(`/indesign-styles/${s.id}`, v), "Style saved").then((r) => { if (r) { setEd(false); onSaved(); } });
  return <div className="rounded-[22px] glass p-4" data-testid={`style-card-${s.id}`}>
    <div className="flex items-center justify-between text-[10px] font-semibold uppercase tracking-[0.16em] text-ink/50"><span data-testid={`style-number-${s.id}`}>{s.code || `Style ${s.order}`}{s.status && ` · ${s.status}`}{s.anchor && ` · anchor ${s.anchor}`}{s.editorial_board && <> · <span className="text-ink/70" data-testid={`style-editorial-${s.id}`}>editorial {s.editorial_board.name}</span></>}</span><span className="inline-flex gap-1">{s.palette.map((h) => <span key={h} className="h-3 w-3 rounded-full ring-1 ring-black/10" style={{ background: h }} />)}</span></div>
    {ed ? <div className="mt-2 space-y-2"><input className={`${inp} w-full`} value={v.name} onChange={(e) => setV({ ...v, name: e.target.value })} aria-label="Style name" data-testid={`style-name-${s.id}`} />
      {[0, 1].map((i) => <input key={i} className={`${inp} w-full`} value={v.story[i] || ""} onChange={(e) => setV({ ...v, story: v.story.map((x, j) => (j === i ? e.target.value : x)) })} aria-label={`Story line ${i + 1}`} data-testid={`style-story-${i}-${s.id}`} />)}
      <input className={`${inp} w-full`} value={v.anchor} onChange={(e) => setV({ ...v, anchor: e.target.value.toUpperCase() })} aria-label="Anchor board code" data-testid={`style-anchor-${s.id}`} />
      <div className="flex gap-2"><PrimaryButton onClick={save} data-testid={`style-save-${s.id}`}>Save</PrimaryButton><QuietButton onClick={() => setEd(false)}>Cancel</QuietButton></div></div>
      : <><div className="mt-1 font-serif text-2xl text-forest" data-testid={`style-title-${s.id}`}>{s.name}</div>{s.story.map((l) => <p key={l} className="text-xs text-ink/65">{l}</p>)}
        {owner && <button type="button" onClick={() => setEd(true)} className="mt-2 text-xs font-semibold text-brass underline" data-testid={`style-edit-${s.id}`}>Edit</button>}</>}
  </div>;
}

export function InDesign() {
  const { user } = useAuth();
  const [st, setSt] = useState(null);
  const [m, setM] = useState(null);
  const [areas, setAreas] = useState(["living", "master_bedroom", "kitchen", "dining", "bedroom", "puja"]);
  const load = useCallback(() => { api.get("/indesign-styles").then((r) => setSt(r.data)); api.get("/room-recipes").then((r) => setM(r.data)); }, []);
  useEffect(() => { load(); }, [load]);
  const [best, setBest] = useState({});
  const [vibe, setVibe] = useState(null);
  useEffect(() => { api.get("/vibe/best-all").then((r) => setBest(r.data.best)).catch(() => {}); }, []);
  if (!st || !m) return <div className="h-96 lg-skeleton rounded-3xl" />;
  return (
    <div className="space-y-10" data-testid="indesign-page">
      <PageHead eyebrow="Masters" title="InDesign styles" testid="indesign-title"><Chip tone="ok" data-testid="recipes-ready">{m.counts.Ready}/{m.styles.length * 20} recipes ready</Chip></PageHead>
      {st.categories.map((c) => <section key={c.code} className="space-y-3" data-testid={`indesign-cat-${c.code}`}><h2 className="display text-3xl">{c.label}</h2>
        <div className="grid gap-3 md:grid-cols-3 xl:grid-cols-5">{c.styles.map((s) => <div key={s.id} className="space-y-2"><StyleCard s={s} owner={user?.role === "Owner"} onSaved={load} />
          <VibeBest v={best[s.id]} onOpen={setVibe} testid={`vibe-best-${s.id}`} /></div>)}</div></section>)}
      {vibe && <VibeViewer vibe={vibe} staff onClose={() => setVibe(null)} />}
      <VibeSection staff />
      {m.distinctness.length > 0 && <div className="rounded-2xl border border-blush-edge bg-blush p-4 text-xs" data-testid="distinctness-flags"><b>Distinctness</b>{m.distinctness.map((f) => <div key={`${f.theme}-${f.area_type}-${f.item_key}`}>{f.message}</div>)}</div>}
      <section className="space-y-3"><h2 className="display text-3xl">Room recipes</h2><p className="text-sm text-ink/60">Area type × style. Blue = Ready · pink = Draft · empty = Missing. Open a cell to edit its slots. Choose the area types to show:</p>
        <FilterTokens value={areas} onChange={setAreas} suggestions={m.rows.map((r) => r.area_type)} label={(x) => m.rows.find((r) => r.area_type === x)?.name || x} testid="recipe-area-tokens" />
        <div className="overflow-x-auto rounded-3xl glass p-3"><table className="text-xs" data-testid="recipe-matrix"><thead><tr><th />{st.categories.map((c) => <th key={c.code} colSpan={m.styles.filter((x) => x.theme === c.code).length || 5} className="px-1 pb-1 text-left text-[11px] uppercase tracking-[0.16em] text-brass">{c.label}</th>)}</tr><tr><th />{m.styles.map((s) => <th key={s.id} className="px-1 pb-2 text-left align-bottom font-semibold text-ink/60"><div className="line-clamp-2 w-16 break-words leading-tight" title={s.name}>{s.code ? `${s.code} ` : ""}{s.name}</div></th>)}</tr></thead>
          <tbody>{m.rows.filter((r) => !areas.length || areas.includes(r.area_type)).map((r) => <tr key={r.area_type}><td className="whitespace-nowrap pr-3 font-semibold text-forest">{r.name}</td>{r.cells.map((c) => <td key={c.id} className="p-0.5"><Link to={`/indesign/recipes/${c.id}`} title={`${c.status}${c.missing.length ? ` — missing ${c.missing.join(", ")}` : ""}`} className="flex h-8 w-16 items-center justify-center rounded-lg hover:bg-teal" aria-label={`${r.name} · ${c.id.split(":")[0]} · ${c.status}`} data-testid={`recipe-${c.id}`}><span className={`h-3 w-3 rounded-full ${DOT[c.status]}`} /></Link></td>)}</tr>)}</tbody></table></div></section>
    </div>
  );
}

export function RecipeEditor() {
  const { id } = useParams();
  const [r, setR] = useState(null);
  const [pick, setPick] = useState(null);
  const [opts, setOpts] = useState([]);
  const [looks, setLooks] = useState(null);
  const [sel, setSel] = useState([]);
  const load = useCallback(() => { api.get(`/room-recipes/${id}`).then((x) => setR(x.data)); api.get(`/room-recipes/${id}/looks`).then((x) => setLooks(x.data)); }, [id]);
  useEffect(() => { load(); }, [load]);
  const open = (s) => { setPick(s); api.get(`/room-recipes/${id}/options`, { params: { families: s.families.join(",") } }).then((x) => setOpts(x.data.items)); };
  const body = (s) => ({ id: s.id, name: s.name, families: s.families, required: s.required, count: s.count, unit: s.unit, pieces_per_set: s.pieces_per_set, size_rule: s.size_rule, rate_ref: s.rate_ref, kind: s.kind, components: s.components, included: s.included });
  const choose = (key) => run(() => api.post(`/room-recipes/${id}/slots`, { ...body(pick), included: { item_key: key, variant_id: null } }), "Default changed — looks using this recipe now show Update available").then((x) => { if (x) { setPick(null); load(); } });
  const apply = () => run(() => api.post(`/room-recipes/${id}/apply`, { package_ids: sel }), (x) => `${x.data.applied.length} looks got a new draft revision`).then((x) => { if (x) { setSel([]); load(); } });
  if (!r) return <div className="h-96 lg-skeleton rounded-3xl" />;
  return (
    <div className="space-y-8" data-testid="recipe-editor">
      <PageHead eyebrow={<Link to="/indesign" className="underline">{r.theme_label} · {r.style.name}</Link>} title={r.area.name} testid="recipe-title"><Chip tone={r.status === "Ready" ? "ok" : "pink"} data-testid="recipe-status">{r.status}{r.missing.length ? ` — ${r.missing.join(", ")}` : ""} · v{r.version}</Chip></PageHead>
      <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">{r.slots.map((s) => <div key={s.id} className="flex gap-3 rounded-[22px] glass p-3" data-testid={`recipe-slot-${s.id}`}>
        <div className="w-20 shrink-0"><Photo id={s.included_item?.hero_asset} variant="card" ratio="aspect-square" className="rounded-xl" /></div>
        <div className="min-w-0 flex-1 text-xs"><div className="flex items-center gap-1 font-semibold text-forest">{s.name}{s.required && <Chip tone="pink" className="!py-0 text-[10px]">Required</Chip>}</div>
          <div className="truncate text-ink/70">{s.included_item?.title || "No default"}</div>
          <div className="text-ink/55">{s.count} {s.unit} · {s.example_size.rule} ({s.example_size.basis}) · {s.alternatives} alternatives</div>
          <button type="button" onClick={() => open(s)} className="mt-1 font-semibold text-brass underline" data-testid={`recipe-change-${s.id}`}>Change default</button></div></div>)}</div>
      {pick && <div className="glass space-y-3 rounded-[26px] p-5" data-testid="recipe-options"><div className="flex items-center justify-between"><div className="eyebrow">{pick.name} — approved for {r.theme_label} and suited to {r.area.name}</div><button type="button" onClick={() => setPick(null)} className="text-xs underline">Close</button></div>
        <div className="grid grid-cols-3 gap-2 sm:grid-cols-6">{opts.map((o) => <button type="button" key={o.key} onClick={() => choose(o.key)} className={`overflow-hidden rounded-xl border text-left text-[11px] ${o.key === pick.included?.item_key ? "border-blush-edge bg-blush" : "border-sand bg-white"}`} data-testid={`recipe-option-${o.key}`}><Photo id={o.hero_asset} variant="card" ratio="aspect-square" /><div className="truncate p-1.5">{o.title}</div></button>)}</div></div>}
      {looks && <section className="space-y-3"><div className="flex flex-wrap items-center gap-3"><h2 className="display text-3xl">Looks using this recipe</h2><Chip tone={looks.updates_available ? "pink" : "ok"} data-testid="recipe-updates">{looks.updates_available} with update available</Chip>
        {sel.length > 0 && <PrimaryButton onClick={apply} data-testid="recipe-apply-btn">Apply to {sel.length} selected as new drafts</PrimaryButton>}</div>
        <div className="max-h-[380px] overflow-auto rounded-3xl glass"><table className="w-full text-sm"><tbody>{looks.looks.map((l) => <tr key={l.package_id} className="border-t border-sand" data-testid={`recipe-look-${l.layout_key}`}>
          <td className="p-2.5"><input type="checkbox" checked={sel.includes(l.package_id)} disabled={!l.update_available} onChange={(e) => setSel(e.target.checked ? [...sel, l.package_id] : sel.filter((x) => x !== l.package_id))} aria-label={`Select ${l.layout_key}`} data-testid={`recipe-look-check-${l.layout_key}`} /></td>
          <td className="p-2.5 font-semibold text-forest"><Link to={`/packages/${l.package_id}`} className="underline">{l.flat_type}</Link></td><td className="p-2.5 text-xs">{l.society}</td><td className="p-2.5 text-xs">rev {l.rev} · {l.status}</td>
          <td className="p-2.5">{l.update_available ? <Chip tone="pink">Update available</Chip> : <Chip tone="ok">Up to date</Chip>}{l.overrides_kept > 0 && <span className="ml-2 text-xs text-ink/60">{l.overrides_kept} override kept</span>}</td></tr>)}</tbody></table></div></section>}
    </div>
  );
}
