import { useCallback, useEffect, useMemo, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { ArrowDown, ArrowUp, GripVertical, Plus } from "lucide-react";
import { toast } from "sonner";
import { api, errMsg } from "../lib/api";
import { useAuth } from "../lib/auth";
import { Chip, Empty, PageHead, Photo, PrimaryButton, QuietButton, Segmented } from "../components/glass";
import CategoryForm from "../components/CategoryForm";

const THEMES = [{ value: "all", label: "All" }, { value: "minimal", label: "Minimal" }, { value: "modern", label: "Modern" }, { value: "royal", label: "Luxe" }];
const VIEWS = [{ value: "tree", label: "Tree" }, { value: "preview", label: "Client preview" }, { value: "versions", label: "Versions" }];
export const isEditor = (u) => ["Owner", "Designer"].includes(u?.role);

function Row({ c, depth, theme, siblings, onMove, drag, canEdit }) {
  const p = c.placements?.find((x) => x.theme === theme);
  return (
    <div draggable={canEdit} onDragStart={() => drag.set(c.id)} onDragOver={(e) => e.preventDefault()} onDrop={() => drag.drop(c, siblings)}
      className="flex flex-wrap items-center gap-3 border-b border-sand py-3 last:border-0" style={{ paddingLeft: depth * 24 }} data-testid={`tree-row-${c.key}`}>
      {canEdit && <GripVertical className="h-4 w-4 cursor-grab text-ink/30" aria-hidden />}
      <Link to={`/design-studio/category/${c.id}`} className="min-w-[75%] flex-1 font-serif text-xl text-forest hover:underline sm:min-w-0" data-testid={`tree-name-${c.key}`}>{p?.label || c.name}</Link>
      <Chip tone={c.state === "Draft" ? "brass" : "soft"} data-testid={`tree-state-${c.key}`}>{c.state}</Chip>
      <span className="text-xs text-ink/55" data-testid={`tree-count-${c.key}`}>{c.design_count} designs</span>
      {c.segment !== "Home" && <Chip tone="line">{c.segment}</Chip>}
      {c.design_count === 0 && canEdit && <Link to={`/design-studio/category/${c.id}?add=1`} className="inline-flex min-h-[44px] items-center rounded-xl px-3 text-sm font-semibold text-brass hover:bg-white" data-testid={`add-first-design-${c.key}`}>Add first design</Link>}
      {canEdit && <>
        <button type="button" aria-label={`Move ${c.name} up`} onClick={() => onMove(c, siblings, -1)} className="flex h-11 w-11 items-center justify-center rounded-xl hover:bg-white" data-testid={`move-up-${c.key}`}><ArrowUp className="h-4 w-4" /></button>
        <button type="button" aria-label={`Move ${c.name} down`} onClick={() => onMove(c, siblings, 1)} className="flex h-11 w-11 items-center justify-center rounded-xl hover:bg-white" data-testid={`move-down-${c.key}`}><ArrowDown className="h-4 w-4" /></button>
      </>}
    </div>
  );
}

function Preview() {
  const [theme, setTheme] = useState("modern");
  const [segment, setSegment] = useState("Home");
  const [d, setD] = useState(null);
  const [variant, setVariant] = useState({});
  useEffect(() => { api.get("/client/preview", { params: { theme, segment } }).then((r) => setD(r.data)).catch(() => {}); }, [theme, segment]);
  return (
    <div data-testid="client-preview">
      <div className="mb-6 flex flex-wrap gap-3">
        <Segmented options={THEMES.slice(1)} value={theme} onChange={setTheme} testid="preview-theme" />
        <Segmented options={["Home", "Office"]} value={segment} onChange={setSegment} testid="preview-segment" />
      </div>
      {d && !d.categories.length && <Empty title="Nothing released for this client view yet" testid="preview-empty"><p className="text-sm text-ink/60">Only placed, non-draft categories with designs approved for this theme appear to clients.</p></Empty>}
      <div className="space-y-10">
        {d?.categories.map((c) => (
          <section key={c.id} data-testid={`preview-cat-${c.id}`}>
            <h3 className="display mb-4 text-3xl">{c.label}</h3>
            <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 xl:grid-cols-4">
              {c.designs.map((x) => {
                const v = variant[x.key];
                const imgs = x.images.filter((im) => !v || im.variant_id === v);
                return (
                  <div key={x.key} data-testid={`preview-design-${x.key}`}>
                    <Photo id={imgs[0]?.asset_id} alt={imgs[0]?.alt || x.title} focal={imgs[0]?.focal} ratio="aspect-[4/5]" className="rounded-2xl" />
                    <div className="mt-2 font-serif text-xl text-forest">{x.title}</div>
                    {x.variants.length > 0 && <div className="mt-2 flex flex-wrap gap-1.5">{x.variants.map((vv) => (
                      <button key={vv.id} type="button" onClick={() => setVariant({ ...variant, [x.key]: v === vv.id ? null : vv.id })} data-testid={`preview-variant-${vv.name.toLowerCase()}`}
                        className={`min-h-[36px] rounded-full border px-3 text-xs font-semibold ${v === vv.id ? "border-blush-edge bg-blush text-ink" : "border-sand"}`}>{vv.name}</button>))}</div>}
                    <div className="mt-1 text-xs text-ink/50" data-testid={`preview-viewcount-${x.key}`}>{imgs.length} {imgs.length === 1 ? "view" : "views"}</div>
                  </div>);
              })}
            </div>
          </section>
        ))}
      </div>
    </div>
  );
}

function Versions({ canEdit }) {
  const [d, setD] = useState(null);
  const load = () => api.get("/studio/tree/versions").then((r) => setD(r.data));
  useEffect(() => { load(); }, []);
  const publish = async () => { const { data } = await api.post("/studio/tree/publish"); toast.success(`Tree v${data.number} published`); load(); };
  const restore = async (n) => { await api.post(`/studio/tree/versions/${n}/restore`); toast.success(`Tree v${n} is current again`); load(); };
  return (
    <div data-testid="tree-versions">
      {canEdit && <QuietButton onClick={publish} data-testid="publish-tree-btn">Publish tree as new version</QuietButton>}
      <div className="mt-6 space-y-2">
        {d?.versions.map((v) => (
          <div key={v.number} className="flex flex-wrap items-center gap-3 rounded-2xl border border-sand bg-white/55 px-5 py-3" data-testid={`tree-version-${v.number}`}>
            <span className="font-serif text-2xl text-forest">v{v.number}</span>
            <span className="flex-1 text-sm text-ink/60">{v.count} categories · {v.by} · {v.label}</span>
            {d.current_version === v.number ? <Chip tone="ok" data-testid={`tree-version-current-${v.number}`}>Current</Chip>
              : canEdit && <QuietButton onClick={() => restore(v.number)} data-testid={`restore-version-${v.number}`}>Restore v{v.number}</QuietButton>}
          </div>
        ))}
      </div>
    </div>
  );
}

export default function DesignStudio() {
  const { user } = useAuth();
  const [sp, setSp] = useSearchParams();
  const theme = sp.get("theme") || "all";
  const view = sp.get("view") || "tree";
  const [meta, setMeta] = useState(null);
  const [cats, setCats] = useState([]);
  const [open, setOpen] = useState(false);
  const [dragId, setDragId] = useState(null);
  const canEdit = isEditor(user);
  const load = useCallback(() => api.get("/studio/categories").then((r) => setCats(r.data.categories)), []);
  useEffect(() => { api.get("/studio/meta").then((r) => setMeta(r.data)); load(); }, [load]);
  const set = (k, v) => { const n = new URLSearchParams(sp); n.set(k, v); setSp(n, { replace: true }); };

  const shown = useMemo(() => cats.filter((c) => c.state !== "Retired" && (theme === "all" || c.placements?.some((p) => p.theme === theme))), [cats, theme]);
  const kids = (pid) => shown.filter((c) => c.parent_id === pid).sort((a, b) => (a.order ?? 0) - (b.order ?? 0));
  const saveOrder = async (ids) => { try { await api.post("/studio/categories/order", { ids }); load(); } catch (e) { toast.error(errMsg(e)); } };
  const onMove = (c, sib, dir) => {
    const ids = sib.map((x) => x.id); const i = ids.indexOf(c.id); const j = i + dir;
    if (j < 0 || j >= ids.length) return;
    [ids[i], ids[j]] = [ids[j], ids[i]]; saveOrder(ids);
  };
  const drag = { set: setDragId, drop: (target, sib) => {
    if (!dragId || dragId === target.id || !sib.some((x) => x.id === dragId)) return;
    const ids = sib.map((x) => x.id).filter((x) => x !== dragId); ids.splice(ids.indexOf(target.id), 0, dragId); saveOrder(ids);
  } };
  const render = (pid, depth) => { const sib = kids(pid); return sib.map((c) => (
    <div key={c.id}><Row c={c} depth={depth} theme={theme} siblings={sib} onMove={onMove} drag={drag} canEdit={canEdit} />{render(c.id, depth + 1)}</div>)); };
  const roots = shown.filter((c) => !c.parent_id || !shown.some((x) => x.id === c.parent_id)).sort((a, b) => (a.order ?? 0) - (b.order ?? 0));

  return (
    <div>
      <PageHead eyebrow="Owner · design studio" title="Categories & designs" testid="studio-tree-title">
        {canEdit && <PrimaryButton onClick={() => setOpen(true)} data-testid="add-category-btn"><Plus className="h-4 w-4" /> Add category</PrimaryButton>}
      </PageHead>
      <div className="mb-8 flex flex-col gap-3 md:flex-row">
        <Segmented options={VIEWS} value={view} onChange={(v) => set("view", v)} testid="studio-view" />
        {view === "tree" && <Segmented options={THEMES} value={theme} onChange={(v) => set("theme", v)} testid="studio-theme" />}
      </div>
      {view === "tree" && (
        <div className="rounded-3xl border border-sand bg-white/50 px-5" data-testid="category-tree">
          {roots.length ? roots.map((c) => <div key={c.id}><Row c={c} depth={0} theme={theme} siblings={roots} onMove={onMove} drag={drag} canEdit={canEdit} />{render(c.id, 1)}</div>)
            : <div className="py-10 text-center text-ink/60">No categories placed in this theme yet.</div>}
        </div>
      )}
      {view === "preview" && <Preview />}
      {view === "versions" && <Versions canEdit={canEdit} />}
      <CategoryForm open={open} onOpenChange={setOpen} meta={meta} cats={cats} theme={theme === "all" ? null : theme} onSaved={load} />
    </div>
  );
}
