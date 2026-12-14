import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router-dom";
import { toast } from "sonner";
import { api, errMsg } from "../lib/api";
import { useAuth } from "../lib/auth";
import { Chip, PageHead, Photo, PrimaryButton, QuietButton } from "../components/glass";
import { Dialog, DialogContent, DialogTitle } from "../components/ui/dialog";
import CategoryForm from "../components/CategoryForm";
import UploadTray from "../components/UploadTray";
import { inputCls, Label } from "./People";
import { isEditor } from "./DesignStudio";

const cap = (s) => (s ? s[0].toUpperCase() + s.slice(1) : s);
const emptyField = { label: "", type: "text", unit: "", min: "", max: "", options: "", condition_field: "", condition_value: "", internal: false, required_quote: false };

function Matrix({ c, meta }) {
  const cell = (t, r) => {
    const p = c.placements.find((x) => x.theme === t);
    if (!p || p.rooms_exclude.includes(r) || (p.rooms_include.length && !p.rooms_include.includes(r))) return "hidden";
    return c.design_count ? "visible" : "empty";
  };
  const tone = { visible: "bg-forest text-paper", hidden: "bg-paper-2 text-ink/40", empty: "bg-brass-tint text-brass" };
  return (
    <div className="overflow-x-auto rounded-2xl border border-sand bg-white/60" data-testid="placement-matrix">
      <table className="w-full min-w-[760px] text-xs">
        <thead><tr><th className="p-2 text-left">Theme</th>{meta.rooms.map((r) => <th key={r} className="p-2">{r}</th>)}</tr></thead>
        <tbody>{meta.themes.map((t) => (
          <tr key={t} className="border-t border-sand"><td className="p-2 font-semibold text-forest">{cap(t)}</td>
            {meta.rooms.map((r) => { const v = cell(t, r); return <td key={r} className="p-1"><div className={`rounded-lg px-1 py-2 text-center font-semibold ${tone[v]}`} data-testid={`matrix-${t}-${r.toLowerCase()}`}>{v}</div></td>; })}
          </tr>))}</tbody>
      </table>
    </div>
  );
}

function Fields({ c, onSaved, canEdit }) {
  const [f, setF] = useState(emptyField);
  const [error, setError] = useState("");
  const save = async () => {
    setError("");
    const body = { ...f, unit: f.unit || null, min: f.min === "" ? null : Number(f.min), max: f.max === "" ? null : Number(f.max),
      options: f.options ? f.options.split(",").map((x) => x.trim()).filter(Boolean) : [], condition_field: f.condition_field || null, condition_value: f.condition_value || null };
    try { await api.post(`/studio/categories/${c.id}/fields`, body); setF(emptyField); toast.success("Field added — new field version saved"); onSaved(); } catch (e) { setError(errMsg(e)); }
  };
  const del = async (id) => { await api.delete(`/studio/categories/${c.id}/fields/${id}`); onSaved(); };
  return (
    <section className="space-y-4" data-testid="fields-editor">
      <div className="flex items-center gap-3"><h2 className="display text-3xl">Design form fields</h2><Chip tone="soft">version {c.fields_version}</Chip></div>
      <div className="space-y-2">{c.fields.map((x) => (
        <div key={x.id} className="flex flex-wrap items-center gap-2 rounded-2xl border border-sand bg-white/60 px-4 py-3" data-testid={`field-row-${x.key}`}>
          <span className="font-semibold text-forest">{x.label}</span><Chip tone="soft">{x.type}{x.unit ? ` · ${x.unit}` : ""}{x.min != null ? ` · min ${x.min}` : ""}{x.max != null ? ` · max ${x.max}` : ""}</Chip>
          {x.condition_field && <Chip tone="line">when {c.fields.find((y) => y.id === x.condition_field)?.label} = {x.condition_value}</Chip>}
          {x.internal && <Chip tone="danger">Internal</Chip>}{x.required_quote && <Chip tone="brass">Required before firm quote</Chip>}
          {canEdit && <button type="button" onClick={() => del(x.id)} className="ml-auto min-h-[44px] px-3 text-xs font-semibold text-red-800" data-testid={`field-delete-${x.key}`}>Remove</button>}
        </div>))}</div>
      {canEdit && (
        <div className="grid gap-3 rounded-2xl border border-dashed border-forest/20 p-4 md:grid-cols-4">
          <input className={inputCls} placeholder="Field label" value={f.label} onChange={(e) => setF({ ...f, label: e.target.value })} data-testid="field-label-input" aria-label="Field label" />
          <select className={inputCls} value={f.type} onChange={(e) => setF({ ...f, type: e.target.value })} data-testid="field-type-select" aria-label="Field type">
            <option value="text">Text</option><option value="choice">Choice list</option><option value="number">Number</option><option value="switch">Switch</option></select>
          {f.type === "choice" && <input className={`${inputCls} md:col-span-2`} placeholder="Choices, comma separated" value={f.options} onChange={(e) => setF({ ...f, options: e.target.value })} data-testid="field-options-input" aria-label="Choices" />}
          {f.type === "number" && <>
            <input className={inputCls} placeholder="Unit (mm)" value={f.unit} onChange={(e) => setF({ ...f, unit: e.target.value })} data-testid="field-unit-input" aria-label="Unit" />
            <input type="number" className={inputCls} placeholder="Min" value={f.min} onChange={(e) => setF({ ...f, min: e.target.value })} data-testid="field-min-input" aria-label="Minimum" />
            <input type="number" className={inputCls} placeholder="Max" value={f.max} onChange={(e) => setF({ ...f, max: e.target.value })} data-testid="field-max-input" aria-label="Maximum" />
          </>}
          <select className={inputCls} value={f.condition_field} onChange={(e) => setF({ ...f, condition_field: e.target.value })} data-testid="field-condition-select" aria-label="Show only when">
            <option value="">Always shown</option>{c.fields.filter((x) => ["choice", "switch"].includes(x.type)).map((x) => <option key={x.id} value={x.id}>Only when {x.label} =</option>)}</select>
          {f.condition_field && <select className={inputCls} value={f.condition_value} onChange={(e) => setF({ ...f, condition_value: e.target.value })} data-testid="field-condition-value" aria-label="Condition value">
            <option value="">Choose value</option>{(() => { const cf = c.fields.find((x) => x.id === f.condition_field); return cf?.type === "switch" ? [<option key="t" value="true">On</option>, <option key="f" value="false">Off</option>] : cf?.options.map((o) => <option key={o}>{o}</option>); })()}</select>}
          <label className="flex min-h-[44px] items-center gap-2 text-sm"><input type="checkbox" checked={f.internal} onChange={(e) => setF({ ...f, internal: e.target.checked })} data-testid="field-internal-check" /> Internal (never shown to clients)</label>
          <label className="flex min-h-[44px] items-center gap-2 text-sm"><input type="checkbox" checked={f.required_quote} onChange={(e) => setF({ ...f, required_quote: e.target.checked })} data-testid="field-required-check" /> Required before firm quote</label>
          <QuietButton onClick={save} disabled={!f.label.trim()} data-testid="field-add-btn">Add field</QuietButton>
          {error && <div role="alert" className="text-sm text-red-800 md:col-span-4" data-testid="field-error">{error}</div>}
        </div>)}
    </section>
  );
}

export default function CategoryPage() {
  const { id } = useParams();
  const [sp, setSp] = useSearchParams();
  const nav = useNavigate();
  const { user } = useAuth();
  const [c, setC] = useState(null);
  const [meta, setMeta] = useState(null);
  const [cats, setCats] = useState([]);
  const [edit, setEdit] = useState(false);
  const [dlg, setDlg] = useState(null);
  const [impact, setImpact] = useState(null);
  const [mergeInto, setMergeInto] = useState("");
  const [title, setTitle] = useState("");
  const [error, setError] = useState("");
  const canEdit = isEditor(user);
  const load = useCallback(() => api.get(`/studio/categories/${id}`).then((r) => setC(r.data)).catch((e) => setError(errMsg(e))), [id]);
  useEffect(() => { load(); api.get("/studio/meta").then((r) => setMeta(r.data)); api.get("/studio/categories").then((r) => setCats(r.data.categories)); }, [load]);
  useEffect(() => { if (sp.get("add") === "1") { setDlg("add"); setSp({}, { replace: true }); } }, [sp, setSp]);
  if (error) return <div className="rounded-2xl border border-red-200 bg-red-50 p-5 text-red-800">{error}</div>;
  if (!c || !meta) return <div className="h-96 animate-pulse rounded-3xl bg-paper-2" />;
  const p0 = c.placements[0];
  const ctx = `Theme: ${p0 ? cap(p0.theme) : "—"} · Room: ${p0?.rooms_include?.[0] || "—"}`;
  const act = async (fn, msg) => { try { await fn(); toast.success(msg); } catch (e) { toast.error(errMsg(e)); } };
  const clone = () => act(async () => { const { data } = await api.post(`/studio/categories/${c.id}/clone`); nav(`/design-studio/category/${data.id}`); }, "Draft copy created");
  const openRetire = async () => { setImpact((await api.get(`/studio/categories/${c.id}/impact`)).data); setDlg("retire"); };
  const retire = () => act(async () => { await api.post(`/studio/categories/${c.id}/retire`); setDlg(null); nav("/design-studio"); }, "Category retired");
  const merge = () => act(async () => { const { data } = await api.post(`/studio/categories/${c.id}/merge`, { into: mergeInto }); setDlg(null); nav(`/design-studio/category/${data.id}`); }, "Categories merged — old ID kept as alias");

  return (
    <div className="space-y-12">
      <div>
        <div className="mb-3 font-mono text-xs text-brass" data-testid="category-page-breadcrumb"><Link to="/design-studio" className="hover:underline">Design studio</Link>{c.parents.map((p) => <span key={p.id}> / <Link to={`/design-studio/category/${p.id}`} className="hover:underline">{p.name}</Link></span>)} / {c.name}</div>
        {c.resolved_from && <div className="mb-3 text-sm text-ink/60" data-testid="alias-resolved">Opened through merged alias {c.resolved_from}</div>}
        <PageHead eyebrow={`${c.choice_type} · ${c.segment} · ${c.supply}`} title={c.name} testid="category-title">
          <Chip tone={c.state === "Draft" ? "brass" : "soft"} data-testid="category-state">{c.state}</Chip>
          <span className="text-sm text-ink/60" data-testid="category-design-count">{c.design_count} designs</span>
          {canEdit && c.state !== "Retired" && <PrimaryButton onClick={() => setDlg("add")} data-testid="add-design-btn">{c.design_count ? "Add design" : "Add first design"}</PrimaryButton>}
        </PageHead>
        {canEdit && <div className="flex flex-wrap gap-2">
          <QuietButton onClick={() => setEdit(true)} data-testid="edit-category-btn">Edit category</QuietButton>
          <QuietButton onClick={clone} data-testid="clone-category-btn">Clone branch</QuietButton>
          <QuietButton onClick={() => setDlg("merge")} data-testid="merge-category-btn">Merge into…</QuietButton>
          <QuietButton onClick={() => setDlg("batch")} data-testid="batch-upload-btn">Batch upload</QuietButton>
          <QuietButton onClick={openRetire} className="text-red-800" data-testid="retire-category-btn">Retire</QuietButton>
        </div>}
        <div className="mt-4 flex flex-wrap gap-2 text-xs">{c.placements.map((p) => <Chip key={p.theme} tone="line" data-testid={`placement-chip-${p.theme}`}>{cap(p.theme)}: {p.label || c.name} · #{p.sequence}</Chip>)}
          {c.units.map((u) => <Chip key={u} tone="soft">{u}</Chip>)}{c.legacy_family && <Chip tone="brass">Legacy family · items linked, not copied</Chip>}</div>
      </div>
      <section><h2 className="display mb-4 text-3xl">Placement matrix</h2><Matrix c={c} meta={meta} /></section>
      <section>
        <h2 className="display mb-4 text-3xl">Designs</h2>
        <div className="grid grid-cols-2 gap-5 md:grid-cols-4 xl:grid-cols-6" data-testid="category-designs">
          {c.designs.map((d) => (
            <Link key={d.key} to={d.source === "studio" ? `/design-studio/design/${encodeURIComponent(d.key)}` : `/library/item/${encodeURIComponent(d.key)}`} data-testid={`category-design-${d.key}`}>
              <Photo id={d.hero_asset} ratio="aspect-[4/5]" className="rounded-2xl" />
              <div className="mt-2 truncate font-serif text-lg text-forest">{d.title || "Untitled draft"}</div>
              <div className="flex flex-wrap gap-1"><Chip tone={d.status === "draft" ? "brass" : "soft"}>{d.status}</Chip>{d.image_count > 0 && <Chip tone="soft">{d.image_count} views</Chip>}
                {d.missing_required.length > 0 && <Chip tone="danger" data-testid={`missing-flag-${d.key}`}>Missing: {d.missing_required.join(", ")}</Chip>}</div>
            </Link>))}
        </div>
      </section>
      <Fields c={c} onSaved={load} canEdit={canEdit} />
      <CategoryForm open={edit} onOpenChange={setEdit} meta={meta} cats={cats} initial={c} onSaved={load} />
      <Dialog open={!!dlg} onOpenChange={(o) => !o && setDlg(null)}>
        <DialogContent className="max-h-[92vh] max-w-2xl overflow-y-auto border-0 bg-paper p-6 sm:p-8" data-testid={`dialog-${dlg}`}>
          {dlg === "add" && <>
            <DialogTitle className="display text-3xl">Add design to {c.name}</DialogTitle>
            <div className="text-sm text-ink/65" data-testid="add-design-context">{ctx}</div>
            <div><Label htmlFor="d-title">Title (leave empty to keep as Draft)</Label><input id="d-title" className={inputCls} value={title} onChange={(e) => setTitle(e.target.value)} data-testid="design-title-input" /></div>
            <UploadTray categoryId={c.id} single title={title} testid="single-upload" onDone={(m) => { setDlg(null); setTitle(""); if (m[0]) nav(`/design-studio/design/${encodeURIComponent(m[0].key)}`); }} />
          </>}
          {dlg === "batch" && <>
            <DialogTitle className="display text-3xl">Batch upload</DialogTitle>
            <p className="text-sm text-ink/65">Files sharing a design code (FLI-01_hero.jpg, FLI-01_detail.jpg…) become views of one design.</p>
            <UploadTray categoryId={c.id} onDone={() => { setDlg(null); load(); }} />
          </>}
          {dlg === "retire" && impact && <>
            <DialogTitle className="display text-3xl">Retire {c.name}?</DialogTitle>
            <div className="space-y-2 text-sm" data-testid="impact-list">
              <div><b>{impact.design_count}</b> designs affected{impact.designs.length ? `: ${impact.designs.slice(0, 8).map((d) => d.title).join(", ")}` : ""}</div>
              <div><b>{impact.placements.length}</b> placements: {impact.placements.join(", ") || "none"}</div>
              <div><b>{impact.children.length}</b> sub-categories{impact.children.length ? `: ${impact.children.join(", ")}` : ""}</div>
              <div><b>{impact.ideas}</b> saved ideas</div>
            </div>
            <QuietButton onClick={retire} className="text-red-800" data-testid="retire-confirm-btn">Retire category</QuietButton>
          </>}
          {dlg === "merge" && <>
            <DialogTitle className="display text-3xl">Merge {c.name} into…</DialogTitle>
            <select className={inputCls} value={mergeInto} onChange={(e) => setMergeInto(e.target.value)} data-testid="merge-target-select" aria-label="Merge target">
              <option value="">Choose the category to keep</option>{cats.filter((x) => x.id !== c.id).map((x) => <option key={x.id} value={x.id}>{x.name}</option>)}</select>
            <QuietButton onClick={merge} disabled={!mergeInto} data-testid="merge-confirm-btn">Merge — keep old ID as alias</QuietButton>
          </>}
        </DialogContent>
      </Dialog>
    </div>
  );
}
