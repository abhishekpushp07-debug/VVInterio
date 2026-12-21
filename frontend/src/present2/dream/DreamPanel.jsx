import { useCallback, useEffect, useRef, useState } from "react";
import { FileText, ImagePlus, Trash2 } from "lucide-react";
import { toast } from "sonner";
import { api, errWithRef, media } from "../../lib/api";
import { DreamFile } from "./DreamFile";
import { DreamReview } from "./DreamReview";

// DRM1 — "Upload your dream", right above Confirm (Heart) and in Summary: drop what the family brings; each file becomes company library + their choice.
const OK = /^(image\/(jpeg|png|webp|heic|heif)|application\/pdf)$/;

function Saving({ t }) {  // the tile at once: local preview + shimmer + progress, until the server answers
  return <li className="relative overflow-hidden rounded-[20px] bg-white ring-1 ring-ink/10" data-testid="drm1-saving">
    <div className="relative aspect-[4/3] overflow-hidden bg-paper-2">{t.preview ? <img src={t.preview} alt="" className="h-full w-full object-cover opacity-80" /> : <div className="grid h-full place-items-center text-ink/55"><FileText className="h-9 w-9" strokeWidth={1.25} /></div>}
      <div className="absolute inset-0 animate-pulse bg-white/30" /><div className="absolute inset-x-0 bottom-0 h-1.5 bg-ink/10"><div className="h-full bg-[#5AB4E5] transition-[width] duration-200" style={{ width: `${t.pct}%` }} data-testid="drm1-saving-progress" /></div></div>
    <div className="space-y-1 p-3"><p className="line-clamp-2 text-sm font-semibold leading-snug text-ink">{t.caption}</p>
      <p className="truncate text-xs text-ink/65">{[t.room, t.category_label].filter(Boolean).join(" · ")}</p><p className="text-[11px] font-semibold text-ink/60">Saving…</p></div></li>;
}

function Saved({ u, onRemove, onOpen, onPages, canEdit, preview }) {
  const sub = [u.room, u.kind === "product" ? u.category_label : u.kind === "vibe" ? "Vibe" : "PDF"].filter(Boolean).join(" · ");
  return <li className="group relative overflow-hidden rounded-[20px] bg-white ring-1 ring-ink/10" data-testid={`drm1-upload-${u.id}`}>
    <button type="button" onClick={() => onOpen(u)} className="block w-full text-left" data-testid={`drm1-upload-open-${u.id}`}>
      <div className="aspect-[4/3] bg-paper-2">{u.asset_id ? <img src={preview || media(u.asset_id)} alt={u.caption} loading="lazy" className="h-full w-full object-cover" />
        : <div className="grid h-full place-items-center text-ink/55"><FileText className="h-9 w-9" strokeWidth={1.25} /></div>}</div>
      <div className="space-y-1 p-3"><p className="line-clamp-2 text-sm font-semibold leading-snug text-ink">{u.caption}</p>
        <p className="truncate text-xs text-ink/65" data-testid={`drm1-upload-sub-${u.id}`}>{sub}</p>
        <p className="flex flex-wrap gap-1"><span className="rounded-full bg-[#8A4F0E] px-2 py-0.5 text-[10px] font-semibold text-white">Your upload</span>
          {u.kind === "pdf" && <span className="rounded-full bg-paper-2 px-2 py-0.5 text-[10px] font-semibold text-ink/70" data-testid={`drm1-upload-status-${u.id}`}>{u.status === "reading" ? "Reading…" : u.status === "review" ? "Ready to review" : u.status === "added" ? "Products added" : "Couldn't read — add by hand"}</span>}
          {u.lib?.woa === "waiting for 6" && <span className="rounded-full bg-paper-2 px-2 py-0.5 text-[10px] text-ink/70" title="Its aisle shows once the category has 6 cards; it already counts for this family">Library · waiting for 6</span>}</p></div>
    </button>
    {u.kind === "pdf" && ["review", "added"].includes(u.status) && <button type="button" onClick={() => onPages(u)} className="absolute bottom-3 right-3 rounded-full bg-white px-3 py-1 text-[11px] font-semibold text-ink ring-1 ring-ink/15 hover:bg-paper-2" data-testid={`drm1-upload-pages-${u.id}`}>Pages</button>}
    {canEdit && <button type="button" onClick={() => onRemove(u)} aria-label={`Remove ${u.caption}`} className="absolute right-2 top-2 rounded-full bg-white/90 p-2 text-ink/70 shadow-sm transition-opacity hover:text-[#A2384B] sm:opacity-0 sm:group-hover:opacity-100 sm:focus:opacity-100"
      data-testid={`drm1-upload-remove-${u.id}`}><Trash2 className="h-4 w-4" /></button>}
  </li>;
}

export function DreamPanel({ sid, onChanged, onOpen, onPages }) {
  const [p, setP] = useState(null);
  const [files, setFiles] = useState([]);
  const [over, setOver] = useState(false);
  const [saving, setSaving] = useState([]);
  const [review, setReview] = useState(null);
  const previews = useRef({});
  const pick = useRef(null);
  const load = useCallback(() => api.get(`/drm1/${sid}`).then((r) => setP(r.data)).catch((e) => setP({ error: errWithRef(e, "Couldn't load dream uploads") })), [sid]);
  useEffect(() => { load(); }, [load]);
  useEffect(() => () => Object.values(previews.current).forEach((u) => URL.revokeObjectURL(u)), []);
  useEffect(() => {  // PDFs being read: poll their status every 3 s
    if (!p?.uploads?.some((u) => u.status === "reading")) return;
    const t = setInterval(() => Promise.all(p.uploads.filter((u) => u.status === "reading").map((u) => api.get(`/drm1/${sid}/uploads/${u.id}/status`)))
      .then((rs) => { if (rs.some((r) => r.data.status !== "reading")) load(); }).catch(() => {}), 3000);
    return () => clearInterval(t);
  }, [p, sid, load]);
  if (!p) return <div className="h-40 animate-pulse rounded-[28px] bg-paper-2" data-testid="drm1-loading" />;
  if (p.error) return <p className="text-sm text-[#A2384B]" role="alert" data-testid="drm1-load-error">{p.error}</p>;
  const add = (list) => {
    const room = p.limits.per_home - p.count - files.length;
    const fs = [...list];
    fs.forEach((f, i) => {
      const pdf = f.type === "application/pdf" || /\.pdf$/i.test(f.name);
      if (!OK.test(f.type) && !pdf && !/\.hei[cf]$/i.test(f.name)) toast.error(`${f.name}: a jpg, png, webp, heic picture or a PDF`);
      else if (f.size > (pdf ? p.limits.pdf_mb : p.limits.image_mb) * 1024 * 1024) toast.error(`${f.name} is too large`, { description: `Pictures up to ${p.limits.image_mb} MB, PDFs up to ${p.limits.pdf_mb} MB` });
      else if (i >= room) toast.error(`Up to ${p.limits.per_home} dream uploads per home — remove one to add more`);
      else setFiles((x) => [...x, { key: `${f.name}-${f.size}-${Date.now()}-${i}`, file: f, url: pdf ? null : URL.createObjectURL(f) }]);
    });
  };
  const send = async (f, fd, meta) => {
    setFiles((x) => x.filter((y) => y.key !== f.key));
    setSaving((x) => [{ key: f.key, preview: f.url, pct: 0, ...meta }, ...x]);
    try {
      const r = await api.post(`/drm1/${sid}/upload`, fd, { onUploadProgress: (e) => setSaving((x) => x.map((t) => (t.key === f.key ? { ...t, pct: Math.round((e.loaded / (e.total || 1)) * 100) } : t))) });
      if (f.url) previews.current[r.data.id] = f.url;
      setSaving((x) => x.filter((t) => t.key !== f.key));
      done(r.data);
    } catch (e) {
      const m = e?.response?.data?.error?.message || "";
      setSaving((x) => x.filter((t) => t.key !== f.key));
      setFiles((x) => [{ ...f, err: e?.response?.status === 413 || /too large|Up to 40|caption|Choose/.test(m) ? errWithRef(e) : errWithRef(e, `Couldn't upload ${f.file.name} — try again`) }, ...x]);
    }
  };
  const done = (u) => {
    setP((x) => ({ ...x, uploads: [u, ...x.uploads], count: x.count + 1 }));
    onChanged?.();
    toast.success(u.kind === "pdf" ? `${u.caption} — reading the PDF` : `${u.caption} added to ${u.room}`, { description: u.kind === "product" ? `${u.category_label} · in World of Aesthetics now` : u.kind === "vibe" ? "The room's vibe · in the Vibe Board now" : undefined });
  };
  const remove = async (u) => {
    try {
      const r = await api.post(`/drm1/${sid}/uploads/${u.id}/remove`);
      setP((x) => ({ ...x, uploads: x.uploads.filter((y) => y.id !== u.id), count: x.count - 1 })); onChanged?.();
      toast(`Removed ${u.caption}`, { description: "The library copy stays", duration: 10000, action: { label: "Undo", onClick: () => api.post(`/drm1/${sid}/undo`, { undo_id: r.data.undo_id }).then(() => { load(); onChanged?.(); }).catch((e) => toast.error(errWithRef(e, "Couldn't undo"))) } });
    } catch (e) { toast.error(errWithRef(e, `Couldn't remove ${u.caption}`)); }
  };
  return <section className="rounded-[28px] bg-[#FBF7EF] p-5 ring-1 ring-ink/10 sm:p-8" data-testid="drm1-panel">
    <div className="flex flex-wrap items-end justify-between gap-3"><div><p className="text-[11px] font-semibold uppercase tracking-[0.22em] text-ink/55">From the family</p>
      <h3 className="mt-1 font-serif text-3xl text-ink">Upload your dream</h3>
      <p className="mt-1 max-w-xl text-sm text-ink/65">Pictures and PDFs they bring become their choice in that room — and join our library.</p></div>
      <span className="text-xs text-ink/60" data-testid="drm1-count">{p.count} of {p.limits.per_home}</span></div>
    {p.can_edit && <div onDragOver={(e) => { e.preventDefault(); setOver(true); }} onDragLeave={() => setOver(false)} onDrop={(e) => { e.preventDefault(); setOver(false); add(e.dataTransfer.files); }}
      className={`mt-5 flex flex-col items-center justify-center gap-3 rounded-[22px] border-2 border-dashed px-6 py-8 text-center transition-colors ${over ? "border-[#5AB4E5] bg-[#5AB4E5]/10" : "border-ink/15 bg-white/60"}`} data-testid="drm1-drop">
      <ImagePlus className="h-8 w-8 text-ink/55" strokeWidth={1.25} />
      <p className="text-sm text-ink/70">Drop pictures or PDFs here</p>
      <button type="button" onClick={() => pick.current?.click()} className="min-h-[44px] rounded-full bg-ink px-6 text-sm font-semibold text-white" data-testid="drm1-choose">Choose files</button>
      <input ref={pick} type="file" multiple accept="image/jpeg,image/png,image/webp,image/heic,image/heif,.heic,.heif,application/pdf" className="hidden" onChange={(e) => { add(e.target.files); e.target.value = ""; }} data-testid="drm1-file-input" />
      <p className="text-[11px] text-ink/55">jpg · png · webp · heic up to {p.limits.image_mb} MB · PDF up to {p.limits.pdf_mb} MB</p></div>}
    {files.length > 0 && <ul className="mt-5 space-y-3" data-testid="drm1-files">{files.map((f, i) => <DreamFile key={f.key} f={f} i={i} panel={p} onSave={(fd, meta) => send(f, fd, meta)} onDrop={() => setFiles((x) => x.filter((y) => y.key !== f.key))} />)}</ul>}
    {(p.uploads.length > 0 || saving.length > 0) && <ul className="mt-6 grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4" data-testid="drm1-uploads">{saving.map((t) => <Saving key={t.key} t={t} />)}{p.uploads.map((u) => <Saved key={u.id} u={u} preview={previews.current[u.id]} canEdit={p.can_edit} onRemove={remove}
      onOpen={(x) => (x.kind === "pdf" ? ["review", "added"].includes(x.status) && setReview(x) : onOpen?.(x, p.uploads))}
      onPages={(x) => api.get(`/drm1/${sid}/uploads/${x.id}/pages`).then((r) => onPages?.(x, r.data.pages)).catch((e) => toast.error(errWithRef(e, "Couldn't open the PDF")))} />)}</ul>}
    {review && <DreamReview sid={sid} upload={review} onClose={() => { setReview(null); load(); }} onAdded={() => onChanged?.()} />}
    {!p.uploads.length && !files.length && !p.can_edit && <p className="mt-4 text-sm text-ink/60" data-testid="drm1-empty">No dream uploads yet</p>}
  </section>;
}
