import { BASE as API_BASE } from "../../lib/api";
import { useCallback, useEffect, useRef, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { AlertTriangle, Archive, Check, Circle, Eye, FileText, Footprints, Images, Trash2, Upload } from "lucide-react";
import { toast } from "sonner";
import { api, errMsg, media } from "../../lib/api";
import { ItemActions } from "../../components/edit1/ItemActions";
import { Changes, InlineName, VvButton, VvQuiet, VvShell, WalkActions, cx } from "./kit";
import { Spaces } from "./spaces";
import { ModelPatterns } from "./patternRows";
import { CustomInDesigns } from "./boards";
import { ModelProducts } from "./products";
import { ModelPdfs } from "./pdfDrop";
import { CopyButton } from "./copy1";
import { RecentlyDeleted, SavedPill, StillToAdd, useItemsChanged } from "./fix1Parts";
import { LinkPreview, ModelGallery } from "./galStudio";
import { InDesignType } from "./ind2Parts";
import { HomeLinkBox } from "./homeLink";

function Walk({ m, onSaved, reload }) {
  const [url, setUrl] = useState(m.walkthrough?.url || "");
  const [mode, setMode] = useState(m.walkthrough?.default_mode || "auto_walk");
  const save = async (e) => {
    e.preventDefault();
    try { const r = await api.put(`/vv/models/${m.id}/walkthrough`, { url: url.trim(), default_mode: mode }); r.data.walkthrough?.ok ? toast.success("Walkthrough saved") : toast.warning(r.data.walkthrough?.message); onSaved(r.data); }
    catch (er) { toast.error(errMsg(er)); }
  };
  const w = m.walkthrough;
  const [pv, setPv] = useState(null);
  return <section id="vv-target-walkthrough" className="glass rounded-[24px] p-6" data-testid="vv-model-walk">
    <h2 className="mb-4 flex items-center gap-2 text-base font-semibold md:text-lg"><Footprints className="h-4 w-4 vv-text" />Walkthrough
      {w && <WalkActions canEdit={m.can_edit} path={`/vv/models/${m.id}/walkthrough`} testid="vv-model-walk" onDone={() => { setUrl(""); reload(); }} edit={() => document.querySelector('[data-testid="vv-model-walk-input"]')?.focus()} className="ml-auto" />}</h2>
    {m.can_edit && <form onSubmit={save} className="space-y-3">
      <input value={url} onChange={(e) => setUrl(e.target.value)} placeholder="https://… walkthrough link" className="glass min-h-[44px] w-full rounded-2xl px-4 text-sm text-ink" data-testid="vv-model-walk-input" />
      <div className="flex flex-wrap items-center gap-2"><span className="text-xs font-semibold text-ink/55">Opens in</span>
        {m.modes.map((x) => <button key={x.key} type="button" onClick={() => setMode(x.key)} className={cx("vv-quiet rounded-full px-3 py-1.5 text-xs font-semibold", mode === x.key && "vv-tab-on")} data-testid={`vv-model-mode-${x.key}`}>{x.label}</button>)}
        <VvButton type="submit" disabled={!url.trim()} className="ml-auto" data-testid="vv-model-walk-save">Save</VvButton></div>
    </form>}
    {w ? <div className="mt-4 flex flex-wrap gap-2">
      {!w.ok && <span className="vv-tint rounded-full border px-3 py-1.5 text-xs font-semibold" data-testid="vv-model-walk-warning">{w.message}</span>}
      <button type="button" onClick={() => setPv({ url: w.auto_walk, title: "Auto walk" })} className="vv-quiet inline-flex min-h-[44px] items-center gap-2 rounded-full px-4 text-sm font-semibold" data-testid="vv-model-walk-auto"><Footprints className="h-4 w-4" />Auto walk<Eye className="h-3.5 w-3.5 opacity-60" /></button>
      <button type="button" onClick={() => setPv({ url: w.gallery, title: "Gallery" })} className="vv-quiet inline-flex min-h-[44px] items-center gap-2 rounded-full px-4 text-sm font-semibold" data-testid="vv-model-walk-gallery"><Images className="h-4 w-4" />Gallery<Eye className="h-3.5 w-3.5 opacity-60" /></button>
    </div> : !m.can_edit && <p className="text-sm text-ink/50">No link yet.</p>}
    <LinkPreview url={pv?.url} title={pv?.title} onClose={() => setPv(null)} />
  </section>;
}

// EDIT1: Edit + Delete (Undo / History restores) for the gallery link and the 2D / 3D plans
function MediaActions({ m, what, name, reload, edit }) {
  return <ItemActions name={name} canEdit={m.can_edit} className="ml-auto" testid={`vv-model-${what}`} onEdit={edit}
    onDelete={async () => { const r = await api.delete(`/vv/models/${m.id}/media/${what}`); reload(); return r; }}
    onUndo={(r) => api.post(`/vv/changes/${r.data.undo_id}/undo`).then(reload)} />;
}

function Gallery({ m, onSaved, reload }) {
  const [url, setUrl] = useState(m.gallery_url || "");
  const [pv, setPv] = useState(false);
  const save = async (e) => { e.preventDefault(); try { const r = await api.put(`/vv/models/${m.id}/gallery`, { url }); toast.success("Gallery saved"); onSaved(r.data); } catch (er) { toast.error(errMsg(er)); } };
  return <section id="vv-target-gallery" className="glass rounded-[24px] p-6" data-testid="vv-model-gallery">
    <h2 className="mb-4 flex items-center gap-2 text-base font-semibold md:text-lg"><Images className="h-4 w-4 vv-text" />Gallery
      {m.gallery_url && <MediaActions m={m} what="gallery" name="the gallery link" reload={() => { setUrl(""); reload(); }} edit={() => document.querySelector('[data-testid="vv-model-gallery"] input')?.focus()} />}</h2>
    {m.can_edit ? <form onSubmit={save} className="flex gap-2">
      <input value={url} onChange={(e) => setUrl(e.target.value)} placeholder="https://… gallery link" className="glass min-h-[44px] min-w-0 flex-1 rounded-2xl px-4 text-sm text-ink" data-testid="vv-model-gallery-input" />
      <VvButton type="submit" data-testid="vv-model-gallery-save">Save</VvButton></form>
      : m.gallery_url ? <button type="button" onClick={() => setPv(true)} className="min-h-[44px] text-left text-sm vv-text underline" data-testid="vv-model-gallery-open">{m.gallery_url}</button> : <p className="text-sm text-ink/50">No link yet.</p>}
    {m.can_edit && m.gallery_url && <VvQuiet onClick={() => setPv(true)} className="mt-2 min-h-[44px]" data-testid="vv-model-gallery-preview"><Eye className="h-4 w-4" />Preview link</VvQuiet>}
    <LinkPreview url={pv ? m.gallery_url : null} title="Gallery link" onClose={() => setPv(false)} />
    <ModelGallery m={m} onChanged={reload} />
  </section>;
}

function Plan({ m, kind, onSaved, reload }) {
  const ref = useRef();
  const [busy, setBusy] = useState(false);
  const p = m[`plan${kind}`];
  const up = async (f) => {
    if (!f) return;
    setBusy(true);
    const fd = new FormData(); fd.append("file", f);
    try { const r = await api.post(`/vv/models/${m.id}/plans/${kind}`, fd); toast.success(`${kind.toUpperCase()} plan saved`); onSaved(r.data); } catch (e) { toast.error(errMsg(e)); } finally { setBusy(false); }
  };
  return <div id={`vv-target-plan${kind}`} className="rounded-2xl border border-forest/10 bg-white/50 p-4" data-testid={`vv-plan-${kind}`}>
    <div className="mb-3 flex items-center text-sm font-semibold">{kind.toUpperCase()} plan
      {p && <MediaActions m={m} what={`plan${kind}`} name={`the ${kind.toUpperCase()} plan`} reload={reload} edit={() => ref.current.click()} />}</div>
    {p ? <a href={`${API_BASE}/api${p.file}`} target="_blank" rel="noreferrer" className="block overflow-hidden rounded-xl bg-paper-2" data-testid={`vv-plan-${kind}-open`}>
      {p.asset_id ? <img src={media(p.asset_id, "card")} alt={p.name} className="aspect-[4/3] w-full object-cover" data-testid={`vv-plan-${kind}-thumb`} />
        : <div className="grid aspect-[4/3] place-items-center text-sm font-semibold text-ink/60" data-testid={`vv-plan-${kind}-model`}>3D model · {p.ext?.toUpperCase()}</div>}
      <div className="flex items-center gap-1.5 px-3 py-2 text-xs text-ink/60"><FileText className="h-3.5 w-3.5" />{p.name}</div></a>
      : <div className="grid aspect-[4/3] place-items-center rounded-xl border border-dashed border-forest/15 text-xs text-ink/40">None yet</div>}
    {m.can_edit && <><input ref={ref} type="file" accept={kind === "3d" ? ".png,.jpg,.jpeg,.webp,.pdf,.glb,.gltf" : ".png,.jpg,.jpeg,.webp,.pdf"} className="hidden" onChange={(e) => up(e.target.files[0])} data-testid={`vv-plan-${kind}-file`} />
      <VvQuiet onClick={() => ref.current.click()} disabled={busy} className="mt-3 w-full" data-testid={`vv-plan-${kind}-upload`}><Upload className="h-4 w-4" />{busy ? "Uploading…" : p ? "Replace" : "Upload"}</VvQuiet></>}
  </div>;
}

function Side({ m, onSaved, reload }) {
  const act = async (fn, ok) => { try { const r = await fn(); toast.success(ok); r?.data?.id ? onSaved(r.data) : reload(); } catch (e) { toast.error(errMsg(e)); } };
  return <aside className="space-y-5 lg:sticky lg:top-6 lg:self-start">
    <section className="glass rounded-[24px] p-6" data-testid="vv-checklist">
      <ul className="space-y-2.5">{m.checklist.map((c) => <li key={c.key} className={cx("flex items-center gap-2.5 text-sm", c.ok ? "text-ink/70" : "text-ink")} data-testid={`vv-check-${c.key}`}>
        {c.ok ? <Check className="h-4 w-4 vv-text" /> : c.attention ? <AlertTriangle className="h-4 w-4 vv-text" /> : <Circle className="h-4 w-4 text-ink/30" />}{c.ok ? { spaces: "Spaces", view: "Walkthrough or gallery", walkthrough: "Walkthrough", gallery: "Gallery", plan2d: "2D plan", plan3d: "3D plan", patterns: "Patterns", products: "Products" }[c.key] || c.key : c.missing}</li>)}</ul>
      <p className="mt-4 text-xs text-ink/55" data-testid="vv-ready-rule">Ready needs a space and a walkthrough or gallery. Everything else is advice.</p>
      {m.can_edit && m.status !== "confirmed" && <VvButton className="mt-3 w-full" onClick={() => act(() => api.post(`/vv/models/${m.id}/confirm`), "Marked ready")} data-testid="vv-model-confirm">Mark ready</VvButton>}
      {m.can_edit && m.status === "confirmed" && m.can_revert && <VvQuiet className="mt-3 w-full" onClick={() => act(() => api.post(`/vv/models/${m.id}/unconfirm`), "Back to In progress")} data-testid="vv-model-unconfirm">Back to In progress</VvQuiet>}
    </section>
    <section className="glass rounded-[24px] p-6" data-testid="vv-model-used">
      <div className="text-sm font-semibold" data-testid="vv-model-used-count">Used by {m.used.length} flat{m.used.length === 1 ? "" : "s"}</div>
      <div className="mt-3 flex flex-wrap gap-1.5">{m.used.map((c) => <span key={c} className="rounded-lg bg-white/70 px-2 py-1 text-xs">{c}</span>)}</div>
      {m.can_edit && <div className="mt-5 flex flex-wrap gap-2">
        <VvQuiet onClick={() => act(() => api.post(`/vv/models/${m.id}/archive`, { archived: !m.archived }), m.archived ? "Back in dropdowns" : "Archived")} className="min-h-[44px]" data-testid="vv-model-archive"><Archive className="h-4 w-4" />{m.archived ? "Unarchive" : "Archive"}</VvQuiet>
        <VvQuiet onClick={() => act(() => api.delete(`/vv/models/${m.id}`).then(() => { window.location.assign(`/vv/towers/${m.tower.id}`); }), "Deleted")} className="min-h-[44px]" data-testid="vv-model-delete"><Trash2 className="h-4 w-4" />Delete</VvQuiet>
      </div>}
    </section>
  </aside>;
}

export default function VvModel() {
  const { mid } = useParams();
  const [m, setM] = useState(null);
  const [err, setErr] = useState("");
  const load = useCallback(() => api.get(`/vv/models/${mid}`).then((r) => setM(r.data)).catch((e) => setErr(errMsg(e))), [mid]);
  useEffect(() => { load(); }, [load]);
  useItemsChanged(load);
  if (err) return <p className="glass rounded-[22px] p-6 text-ink/70" data-testid="vv-no-access">{err}</p>;
  if (!m) return null;
  const rename = async (name) => { try { setM((await api.patch(`/vv/models/${mid}`, { name })).data); toast.success("Name saved"); return true; } catch (e) { toast.error(errMsg(e)); return false; } };
  const badge = <span className="rounded-full bg-white/15 px-3 py-1.5 text-xs font-semibold" data-testid="vv-model-status">{m.archived ? "Archived" : m.status_label}</span>;
  return <VvShell back={`/vv/towers/${m.tower.id}`} title={<InlineName value={m.name} canEdit={m.can_edit} onSave={rename} testid="vv-model-name" />} sub={`${m.tower.name} · from flat ${m.ref_code}`} viewOnly={!m.can_edit} right={<div className="flex flex-wrap items-center justify-end gap-2">{m.can_edit && <SavedPill />}{badge}<CopyButton kind="model" id={m.id} siteId={m.site_id} canEdit={m.can_edit} /></div>} testid="vv-model-page">
    <StillToAdd gaps={m.gaps_list} />
    <div className="grid gap-6 lg:grid-cols-[1fr_320px]">
      <div className="space-y-6">
        <Spaces key={m.spaces.map((s) => s.id).join()} m={m} onSaved={setM} />
        <InDesignType m={m} />
        <ModelPatterns key={`p${m.spaces.map((s) => s.id + s.name).join()}`} mid={m.id} onChange={load} stamp={m.changes?.map((c) => c.id + (c.undone_at || "")).join()} />
        <CustomInDesigns key={`b${m.spaces.map((s) => s.id + s.name).join()}`} mid={m.id} stamp={m.changes?.map((c) => c.id + (c.undone_at || "")).join()} />
        <ModelProducts key={`r${m.spaces.map((s) => s.id + s.name).join()}`} mid={m.id} onChange={load} stamp={m.changes?.map((c) => c.id + (c.undone_at || "")).join()} />
        {m.can_edit && <RecentlyDeleted mid={m.id} />}
        {m.can_edit && <ModelPdfs mid={m.id} />}
        <Walk key={`w${m.walkthrough?.url}`} m={m} onSaved={setM} reload={load} />
        <HomeLinkBox key={`h${m.changes?.map((c) => c.id + (c.undone_at || "")).join()}`} m={m} />
        <Gallery key={`g${m.gallery_url}`} m={m} onSaved={setM} reload={load} />
        <section className="glass rounded-[24px] p-6" data-testid="vv-model-plans"><h2 className="mb-4 text-base font-semibold md:text-lg">Plans</h2>
          <div className="grid gap-4 sm:grid-cols-2"><Plan m={m} kind="2d" onSaved={setM} reload={load} /><Plan m={m} kind="3d" onSaved={setM} reload={load} /></div></section>
      </div>
      <Side m={m} onSaved={setM} reload={load} />
    </div>
    <Changes rows={m.changes} canEdit={m.can_edit} onUndone={load} testid="vv-model-changes" />
    <Link to={`/vv/towers/${m.tower.id}`} className="hidden" data-testid="vv-model-tower-link">{m.tower.name}</Link>
  </VvShell>;
}
