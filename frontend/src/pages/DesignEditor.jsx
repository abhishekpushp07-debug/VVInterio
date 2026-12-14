import { useCallback, useEffect, useRef, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft, ArrowUp, ArrowDown, Star } from "lucide-react";
import { toast } from "sonner";
import { api, errMsg } from "../lib/api";
import { useAuth } from "../lib/auth";
import { Chip, Photo, PrimaryButton, QuietButton, Segmented } from "../components/glass";
import { Dialog, DialogContent, DialogTitle } from "../components/ui/dialog";
import Approvals from "../components/Approvals";
import { inputCls, Label } from "./People";
import { isEditor } from "./DesignStudio";

const THEMES = ["minimal", "modern", "royal"];
const cap = (s) => (s ? s[0].toUpperCase() + s.slice(1) : s);

function AssetDialog({ id, onClose }) {
  const [a, setA] = useState(null);
  const [error, setError] = useState("");
  useEffect(() => { setError(""); if (id) api.get(`/studio/assets/${id}`).then((r) => setA(r.data)); }, [id]);
  const set = async (patch) => { setError(""); try { setA((await api.patch(`/studio/assets/${id}`, { rights: a.rights, audience: a.audience, ...patch })).data); } catch (e) { setError(errMsg(e)); } };
  return (
    <Dialog open={!!id} onOpenChange={(o) => !o && onClose()}>
      <DialogContent className="max-h-[92vh] max-w-xl overflow-y-auto border-0 bg-paper p-6" data-testid="asset-dialog">
        <DialogTitle className="display text-2xl">Image details</DialogTitle>
        {a && <div className="space-y-3 text-sm">
          <div data-testid="asset-filename"><b>File</b> {a.meta?.filename || a.source_key}</div>
          <div data-testid="asset-uploader"><b>Uploaded by</b> {a.meta?.uploader || "Legacy import"} · {a.uploaded_label}</div>
          <div className="break-all font-mono text-[11px]" data-testid="asset-hash"><b className="font-sans text-sm">SHA-256</b> {a.sha256}</div>
          <div><b>Original</b> {a.width} × {a.height} · original file stored privately</div>
          <div className="grid grid-cols-2 gap-3">
            <div><Label>Rights</Label><select className={inputCls} value={a.rights} onChange={(e) => set({ rights: e.target.value })} data-testid="asset-rights-select">{[...new Set([a.rights, "Own photo", "CC0", "Licensed", "Unknown"])].map((r) => <option key={r}>{r}</option>)}</select></div>
            <div><Label>Audience</Label><select className={inputCls} value={a.audience} onChange={(e) => set({ audience: e.target.value })} data-testid="asset-audience-select">{["Private", "Showroom", "Public"].map((r) => <option key={r}>{r}</option>)}</select></div>
          </div>
          {error && <div role="alert" className="rounded-2xl border border-red-200 bg-red-50 px-4 py-3 font-medium text-red-800" data-testid="asset-error">{error}</div>}
          <div data-testid="where-used"><b>Where used</b>{a.where_used.map((w, i) => <div key={i} className="mt-1 rounded-xl bg-paper-2 px-3 py-2">{w.title} <span className="font-mono text-[11px]">{w.key}</span> · {w.view_role}{w.variant ? ` · ${w.variant}` : ""} · {w.as}{w.placements.length ? ` · ${w.placements.join(", ")}` : ""}</div>)}</div>
        </div>}
      </DialogContent>
    </Dialog>
  );
}

function VersionDialog({ d, view, onClose, onSaved }) {
  const [themes, setThemes] = useState([]);
  const [error, setError] = useState("");
  if (!view) return null;
  const run = async (path, body) => { setError(""); try { await api.post(`/studio/designs/${encodeURIComponent(d.key)}/${path}`, { view_id: view.view_id, ...body }); onSaved(); onClose(); } catch (e) { setError(errMsg(e)); } };
  const crop = (label, ratio, id) => <div className="min-w-0"><div className="mb-1 text-[11px] font-semibold uppercase tracking-wider text-ink/55">{label}</div><Photo id={id} ratio={ratio} focal={view.focal} className="rounded-xl" /></div>;
  return (
    <Dialog open onOpenChange={(o) => !o && onClose()}>
      <DialogContent className="max-h-[94vh] max-w-4xl overflow-y-auto border-0 bg-paper p-6" data-testid="version-dialog">
        <DialogTitle className="display text-3xl">Photo versions</DialogTitle>
        {view.pending && <>
          <div className="grid grid-cols-2 gap-4" data-testid="compare-side-by-side">
            <div><div className="eyebrow mb-2">Current</div><Photo id={view.asset_id} ratio="aspect-[4/3]" fit="natural" className="rounded-xl bg-white" /></div>
            <div><div className="eyebrow mb-2">Replacement</div><Photo id={view.pending} ratio="aspect-[4/3]" fit="natural" className="rounded-xl bg-white" /></div>
          </div>
          <div className="grid grid-cols-[2fr_1fr_1.2fr] gap-3" data-testid="crop-previews">{crop("Client screen", "aspect-[16/10]", view.pending)}{crop("Phone", "aspect-[9/16]", view.pending)}{crop("PDF", "aspect-[1/1.414]", view.pending)}</div>
          <div className="flex flex-wrap items-center gap-2">{THEMES.map((t) => (
            <label key={t} className="flex min-h-[44px] items-center gap-2 rounded-xl border border-sand px-3 text-sm"><input type="checkbox" checked={themes.includes(t)} onChange={() => setThemes(themes.includes(t) ? themes.filter((x) => x !== t) : [...themes, t])} data-testid={`replace-theme-${t}`} />{cap(t)} placement</label>))}</div>
          <div className="flex flex-wrap gap-2">
            <QuietButton onClick={() => run("approve-replacement", { themes })} disabled={!themes.length} data-testid="approve-selected-btn">Approve for selected placements</QuietButton>
            <QuietButton onClick={() => run("approve-replacement", { all_placements: true })} data-testid="approve-all-btn">Approve everywhere</QuietButton>
          </div>
        </>}
        {Object.keys(view.overrides || {}).length > 0 && <div className="text-sm" data-testid="override-list">Placement-specific versions: {Object.keys(view.overrides).map(cap).join(", ")}</div>}
        <div><div className="eyebrow mb-2">History</div>
          <div className="flex flex-wrap gap-3" data-testid="version-history">{[...(view.history || []), ...Object.values(view.overrides || {})].map((h, i) => (
            <div key={`${h}-${i}`} className="w-36"><Photo id={h} variant="thumb" ratio="aspect-square" className="rounded-xl" />
              <QuietButton className="mt-2 w-full" onClick={() => run("restore-version", { asset_id: h })} data-testid={`restore-version-btn-${i}`}>Restore</QuietButton></div>))}
            {!view.history?.length && !Object.keys(view.overrides || {}).length && <span className="text-sm text-ink/55">No earlier versions</span>}</div>
        </div>
        {error && <div role="alert" className="text-sm text-red-800">{error}</div>}
      </DialogContent>
    </Dialog>
  );
}

export default function DesignEditor() {
  const { key } = useParams();
  const { user } = useAuth();
  const [d, setD] = useState(null);
  const [f, setF] = useState(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [assetId, setAssetId] = useState(null);
  const [verView, setVerView] = useState(null);
  const [variant, setVariant] = useState(null);
  const [newVar, setNewVar] = useState("");
  const repRef = useRef(null);
  const addRef = useRef(null);
  const repFor = useRef(null);
  const canEdit = isEditor(user);
  const load = useCallback(() => api.get(`/studio/designs/${encodeURIComponent(key)}`).then((r) => { setD(r.data); setF(r.data); }).catch((e) => setError(errMsg(e))), [key]);
  useEffect(() => { load(); }, [load]);
  if (!f) return error ? <div className="text-red-800">{error}</div> : <div className="h-96 animate-pulse rounded-3xl bg-paper-2" />;
  const fields = d.category.fields || [];
  const vals = f.field_values || {};
  const visible = (x) => { if (!x.condition_field) return true; const cf = fields.find((y) => y.id === x.condition_field); const v = cf?.type === "switch" ? !!vals[x.condition_field] : vals[x.condition_field] ?? ""; return String(v).toLowerCase() === String(x.condition_value ?? "").toLowerCase(); };
  const setImg = (i, p) => setF({ ...f, images: f.images.map((im, k) => (k === i ? { ...im, ...p } : im)) });
  const move = (i, j) => { const a = [...f.images]; const [x] = a.splice(i, 1); a.splice(j, 0, x); setF({ ...f, images: a }); };
  const save = async () => {
    setBusy(true); setError("");
    try {
      const body = { title: f.title, form: f.form, finish: f.finish, dimension_text: f.dimension_text, dimension_accuracy: f.dimension_accuracy, samples: f.samples,
        field_values: Object.fromEntries(Object.entries(vals).filter(([k]) => { const x = fields.find((y) => y.id === k); return x && visible(x); })),
        hidden_public: f.hidden_public, variants: f.variants, images: f.images };
      const { data } = await api.patch(`/studio/designs/${encodeURIComponent(key)}`, body); setD(data); setF(data); toast.success("Design saved");
    } catch (e) { setError(errMsg(e)); } finally { setBusy(false); }
  };
  const uploadOne = async (file) => { const fd = new FormData(); fd.append("file", file); return (await api.post("/studio/uploads", fd)).data; };
  const onAdd = async (files) => {
    try { const ups = []; for (const file of files) ups.push(await uploadOne(file));
      ups.filter((u) => u.duplicate).forEach((u) => toast.warning(`${u.filename}: Same file already in library`));
      await api.post(`/studio/designs/${encodeURIComponent(key)}/views`, { views: ups.map((u) => ({ asset_id: u.asset_id, role: "Detail" })) }); load();
    } catch (e) { toast.error(errMsg(e)); }
  };
  const onReplace = async (file) => {
    try { const u = await uploadOne(file); await api.post(`/studio/designs/${encodeURIComponent(key)}/replace`, { view_id: repFor.current, asset_id: u.asset_id });
      const { data } = await api.get(`/studio/designs/${encodeURIComponent(key)}`); setD(data); setF(data); setVerView(data.images.find((x) => x.view_id === repFor.current));
    } catch (e) { toast.error(errMsg(e)); }
  };
  const shown = f.images.map((im, i) => ({ im, i })).filter(({ im }) => !variant || im.variant_id === variant);
  const fixed = d.category.supply === "Fixed supply";

  return (
    <div className="space-y-10" data-testid="design-editor">
      <Link to={`/design-studio/category/${d.category.id}`} className="inline-flex min-h-[44px] items-center gap-2 text-sm font-semibold text-forest/70"><ArrowLeft className="h-4 w-4" /> {d.category.name}</Link>
      <div className="flex flex-wrap items-center gap-2">
        <Chip tone={f.status === "draft" ? "brass" : "soft"} data-testid="design-status">{cap(f.status)}</Chip>
        <Chip tone="line" data-testid="design-context">Theme: {cap(f.context?.theme) || "—"} · Room: {f.context?.room || "—"}</Chip>
        {f.hidden_public && <Chip tone="danger" data-testid="hidden-flag">Hidden from public search</Chip>}
        {d.missing_required.length > 0 && <Chip tone="danger" data-testid="design-missing">Missing: {d.missing_required.join(", ")}</Chip>}
      </div>
      <div className="grid gap-10 xl:grid-cols-[1.3fr_1fr]">
        <div className="space-y-5">
          <input className="w-full border-b border-sand bg-transparent pb-2 font-serif text-4xl text-forest outline-none placeholder:text-forest/30" placeholder="Untitled draft" value={f.title} onChange={(e) => setF({ ...f, title: e.target.value })} data-testid="design-title" aria-label="Design title" />
          <div className="grid gap-4 sm:grid-cols-2">
            <div><Label>Form description</Label><input className={inputCls} value={f.form} onChange={(e) => setF({ ...f, form: e.target.value })} data-testid="design-form-input" /></div>
            <div><Label>Finish</Label><input className={inputCls} value={f.finish} onChange={(e) => setF({ ...f, finish: e.target.value })} data-testid="design-finish-input" /></div>
            <div><Label>Dimensions</Label><input className={inputCls} value={f.dimension_text} onChange={(e) => setF({ ...f, dimension_text: e.target.value })} data-testid="design-dimension-input" /></div>
            <div><Label>Accuracy</Label><Segmented options={["Approximate", "Measured"]} value={f.dimension_accuracy} onChange={(v) => setF({ ...f, dimension_accuracy: v })} testid="dimension-accuracy" /></div>
          </div>
          {f.dimension_text && <Chip tone="brass" data-testid="dimension-chip">{f.dimension_text} · {f.dimension_accuracy}</Chip>}
          <div><Label>Material & sample references</Label>
            {f.samples.map((s, i) => (
              <div key={i} className="mb-2 flex flex-wrap items-center gap-2" data-testid={`sample-${i}`}>
                <input className={`${inputCls} max-w-xs`} value={s.ref} onChange={(e) => setF({ ...f, samples: f.samples.map((x, k) => (k === i ? { ...x, ref: e.target.value } : x)) })} aria-label="Sample reference" data-testid={`sample-ref-${i}`} />
                <label className="flex min-h-[44px] items-center gap-2 text-sm"><input type="checkbox" checked={s.verified} onChange={(e) => setF({ ...f, samples: f.samples.map((x, k) => (k === i ? { ...x, verified: e.target.checked } : x)) })} data-testid={`sample-verified-${i}`} /> Verified</label>
                {!s.verified && <Chip tone="danger" data-testid={`sample-unverified-${i}`}>Sample not verified</Chip>}
              </div>))}
            <QuietButton onClick={() => setF({ ...f, samples: [...f.samples, { ref: "", verified: false }] })} data-testid="add-sample-btn">Add sample reference</QuietButton>
          </div>
          {fields.length > 0 && <div className="grid gap-4 sm:grid-cols-2" data-testid="custom-fields">
            {fields.filter(visible).map((x) => (
              <div key={x.id} data-testid={`custom-field-${x.key}`}><Label>{x.label}{x.unit ? ` (${x.unit})` : ""}{x.internal ? " · Internal" : ""}{x.required_quote ? " · required before firm quote" : ""}</Label>
                {x.type === "choice" ? <select className={inputCls} value={vals[x.id] ?? ""} onChange={(e) => setF({ ...f, field_values: { ...vals, [x.id]: e.target.value } })} data-testid={`cf-input-${x.key}`}><option value="">—</option>{x.options.map((o) => <option key={o}>{o}</option>)}</select>
                  : x.type === "switch" ? <input type="checkbox" className="h-6 w-6" checked={!!vals[x.id]} onChange={(e) => setF({ ...f, field_values: { ...vals, [x.id]: e.target.checked } })} data-testid={`cf-input-${x.key}`} />
                    : <input type={x.type === "number" ? "number" : "text"} className={inputCls} value={vals[x.id] ?? ""} onChange={(e) => setF({ ...f, field_values: { ...vals, [x.id]: e.target.value } })} data-testid={`cf-input-${x.key}`} />}
              </div>))}
          </div>}
          <label className="flex min-h-[44px] items-center gap-2 text-sm"><input type="checkbox" checked={!!f.hidden_public} onChange={(e) => setF({ ...f, hidden_public: e.target.checked })} data-testid="hide-public-check" /> Hide from public search (staff still see it)</label>
          {error && <div role="alert" className="rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-medium text-red-800" data-testid="design-error">{error}</div>}
          {canEdit && <PrimaryButton onClick={save} loading={busy} data-testid="design-save-btn">Save design</PrimaryButton>}
        </div>
        <Approvals itemKey={key} onChange={load} />
      </div>
      <section className="space-y-4">
        <div className="flex flex-wrap items-center gap-3"><h2 className="display text-3xl">Photos & views</h2>
          {canEdit && <QuietButton onClick={() => addRef.current?.click()} data-testid="add-views-btn">Add photos</QuietButton>}
          <input ref={addRef} type="file" accept="image/*" multiple className="hidden" onChange={(e) => { onAdd(Array.from(e.target.files)); e.target.value = ""; }} data-testid="add-views-input" />
          <input ref={repRef} type="file" accept="image/*" className="hidden" onChange={(e) => { onReplace(e.target.files[0]); e.target.value = ""; }} data-testid="replace-input" />
        </div>
        <div className="flex flex-wrap items-center gap-2" data-testid="variants">
          <span className="text-sm text-ink/60">Variant preview</span>
          <button type="button" onClick={() => setVariant(null)} className={`min-h-[40px] rounded-full border px-3 text-xs font-semibold ${!variant ? "border-blush-edge bg-blush text-ink" : "border-sand"}`} data-testid="variant-all">All views</button>
          {f.variants.map((v) => <button key={v.id} type="button" onClick={() => setVariant(v.id)} className={`min-h-[40px] rounded-full border px-3 text-xs font-semibold ${variant === v.id ? "border-blush-edge bg-blush text-ink" : "border-sand"}`} data-testid={`variant-${v.name.toLowerCase()}`}>{v.name} · {v.kind}</button>)}
          {canEdit && <><input className="glass h-10 w-40 rounded-xl px-3 text-sm" placeholder="New variant e.g. Oak" value={newVar} onChange={(e) => setNewVar(e.target.value)} data-testid="variant-name-input" aria-label="Variant name" />
            <QuietButton onClick={() => { if (newVar.trim()) { setF({ ...f, variants: [...f.variants, { id: Math.random().toString(36).slice(2, 8), name: newVar.trim(), kind: "finish" }] }); setNewVar(""); } }} data-testid="variant-add-btn">Add finish variant</QuietButton></>}
        </div>
        <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 xl:grid-cols-3" data-testid="views-grid">
          {shown.map(({ im, i }) => (
            <div key={im.view_id} className="rounded-3xl border border-sand bg-white/60 p-3" data-testid={`view-${i}`}>
              <button type="button" className="block w-full cursor-crosshair" aria-label="Set focal point" data-testid={`focal-${i}`}
                onClick={(e) => { const r = e.currentTarget.getBoundingClientRect(); setImg(i, { focal: { x: Math.round(((e.clientX - r.left) / r.width) * 100), y: Math.round(((e.clientY - r.top) / r.height) * 100) } }); }}>
                <div className="relative"><Photo id={im.asset_id} ratio="aspect-[4/3]" fit="natural" className="rounded-2xl bg-white" />
                  <span className="pointer-events-none absolute h-4 w-4 -translate-x-1/2 -translate-y-1/2 rounded-full border-2 border-white bg-brass shadow" style={{ left: `${im.focal?.x ?? 50}%`, top: `${im.focal?.y ?? 50}%` }} /></div>
              </button>
              <div className="mt-2 grid grid-cols-[1fr_96px] gap-2"><Photo id={im.asset_id} ratio="aspect-[16/9]" focal={im.focal} className="rounded-lg" /><Photo id={im.asset_id} ratio="aspect-[9/16]" focal={im.focal} className="rounded-lg" testid={`phone-crop-${i}`} /></div>
              <div className="mt-3 flex flex-wrap items-center gap-1">
                {i === 0 ? <Chip tone="forest" data-testid={`hero-chip-${i}`}>Hero</Chip> : canEdit && <QuietButton onClick={() => move(i, 0)} data-testid={`make-hero-${i}`}><Star className="h-4 w-4" /> Make hero</QuietButton>}
                {canEdit && <><button type="button" aria-label="Move view earlier" onClick={() => i > 0 && move(i, i - 1)} className="flex h-11 w-11 items-center justify-center rounded-xl hover:bg-white" data-testid={`view-up-${i}`}><ArrowUp className="h-4 w-4" /></button>
                  <button type="button" aria-label="Move view later" onClick={() => i < f.images.length - 1 && move(i, i + 1)} className="flex h-11 w-11 items-center justify-center rounded-xl hover:bg-white" data-testid={`view-down-${i}`}><ArrowDown className="h-4 w-4" /></button></>}
                <QuietButton onClick={() => setAssetId(im.asset_id)} data-testid={`view-details-${i}`}>Details</QuietButton>
                {canEdit && !fixed && <QuietButton onClick={() => { repFor.current = im.view_id; repRef.current?.click(); }} data-testid={`view-replace-${i}`}>Replace</QuietButton>}
                <QuietButton onClick={() => setVerView(im)} data-testid={`view-versions-${i}`}>Versions{im.pending ? " · pending" : ""}</QuietButton>
              </div>
              <div className="mt-2 grid grid-cols-2 gap-2">
                <select className="glass h-11 rounded-xl px-2 text-sm" value={im.role} onChange={(e) => setImg(i, { role: e.target.value })} data-testid={`view-role-${i}`} aria-label="View role">{["Hero", "Opening", "Detail", "Context", "Raw", "Sample"].map((r) => <option key={r}>{r}</option>)}</select>
                <select className="glass h-11 rounded-xl px-2 text-sm" value={im.variant_id || ""} onChange={(e) => setImg(i, { variant_id: e.target.value || null })} data-testid={`view-variant-${i}`} aria-label="Variant"><option value="">All variants</option>{f.variants.map((v) => <option key={v.id} value={v.id}>{v.name}</option>)}</select>
                <input className="glass h-11 rounded-xl px-3 text-sm" placeholder="Caption" value={im.caption} onChange={(e) => setImg(i, { caption: e.target.value })} data-testid={`view-caption-${i}`} aria-label="Caption" />
                <input className="glass h-11 rounded-xl px-3 text-sm" placeholder="Alt text" value={im.alt} onChange={(e) => setImg(i, { alt: e.target.value })} data-testid={`view-alt-${i}`} aria-label="Alt text" />
              </div>
            </div>))}
        </div>
        {fixed && <div className="text-sm text-ink/60" data-testid="fixed-supply-note">Fixed supply — photos cannot be replaced.</div>}
      </section>
      <AssetDialog id={assetId} onClose={() => setAssetId(null)} />
      {verView && <VersionDialog d={d} view={verView} onClose={() => setVerView(null)} onSaved={load} />}
    </div>
  );
}
