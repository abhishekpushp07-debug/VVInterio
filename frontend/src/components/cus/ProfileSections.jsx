import { useCallback, useEffect, useRef, useState } from "react";
import { Download, Eye, FileText, Home as HomeIcon, Plus, Ruler, Star, Trash2, Upload } from "lucide-react";
import { toast } from "sonner";
import { api, errMsg, media } from "../../lib/api";
import { PrimaryButton, QuietButton } from "../glass";
import { StatusPill } from "../kit";
import { FtIn, ftin } from "../sim/RoomsEditor";

export const SECTIONS = [["overview", "Overview"], ["home", "Home & rooms"], ["designs", "Designs & choices"], ["measure", "Measurement"], ["docs", "Documents"], ["quotation", "Quotation"], ["payments", "Payments"], ["agreement", "Agreement"], ["timeline", "Timeline"]];
const card = "glass rounded-[26px] p-5";
export const Section = ({ id, title, children, right }) => <section id={`sec-${id}`} className="scroll-mt-28 space-y-4" data-testid={`profile-sec-${id}`}>
  <div className="flex flex-wrap items-center gap-3"><h2 className="font-serif text-3xl text-ink">{title}</h2>{right && <div className="ml-auto flex flex-wrap gap-2">{right}</div>}</div>{children}</section>;

export function SectionNav({ items }) {
  return <nav className="sticky top-16 z-20 -mx-1 flex gap-1 overflow-x-auto rounded-full bg-white/80 p-1 shadow-sm backdrop-blur-xl" data-testid="profile-nav">
    {items.map(([k, l]) => <button key={k} type="button" onClick={() => document.getElementById(`sec-${k}`)?.scrollIntoView({ behavior: "smooth", block: "start" })}
      className="min-h-[44px] shrink-0 rounded-full px-4 text-sm font-semibold text-ink/70 transition-colors duration-200 hover:bg-sky-50 hover:text-ink" data-testid={`profile-nav-${k}`}>{l}</button>)}
  </nav>;
}

const openBlob = async (url, name, download) => {
  try {
    const r = await api.get(url, { responseType: "blob" });
    const u = URL.createObjectURL(r.data);
    if (download) { const a = document.createElement("a"); a.href = u; a.download = name; a.click(); } else window.open(u, "_blank", "noopener");
    setTimeout(() => URL.revokeObjectURL(u), 60000);
  } catch (e) { toast.error(errMsg(e)); }
};

// ---------- Home & rooms ----------
export function HomeCards({ fid, homes, reload }) {
  const main = async (unit_id) => { try { await api.post(`/cus/families/${fid}/main`, { unit_id }); toast.success("Main home changed"); reload(); } catch (e) { toast.error(errMsg(e)); } };
  if (!homes.length) return <p className={`${card} text-ink/70`} data-testid="profile-no-home">No home yet — add it any time.</p>;
  return <div className="grid gap-3 lg:grid-cols-2">{homes.map((h, i) => <div key={h.unit_id} className={`${card} space-y-3`} data-testid={`home-card-${h.label}`}>
    <div className="flex flex-wrap items-start gap-3"><HomeIcon className="mt-1 h-5 w-5 text-sky-700" />
      <div className="min-w-0 flex-1"><div className="font-serif text-2xl text-ink">{h.personal ? h.code : `${h.tower ? `Tower ${h.tower} · ` : ""}${h.code}`}</div>
        <div className="text-sm text-ink/60">{[h.society, h.plan_name].filter(Boolean).join(" · ")}</div></div>
      {i === 0 ? <StatusPill tone="sky" data-testid="home-main-badge">Main home</StatusPill> : <QuietButton onClick={() => main(h.unit_id)} className="min-h-[44px]" data-testid={`home-make-main-${h.label}`}><Star className="h-4 w-4" />Make main</QuietButton>}</div>
    <ul className="grid grid-cols-1 gap-x-4 gap-y-1 text-sm text-ink/75 sm:grid-cols-2">{h.rooms.map((r) => <li key={r.room_id} data-testid={`home-room-${r.room_id}`}>{r.name} · {ftin(r.L)} × {ftin(r.W)}{r.edited && <span className="ml-1 text-xs font-semibold text-amber-800">their size</span>}</li>)}</ul>
    {h.media.length > 0 && <div className="flex flex-wrap gap-2" data-testid={`home-media-${h.label}`}>{h.media.map((m) => <span key={m.key} className="rounded-full bg-sky-50 px-3 py-1 text-xs font-semibold text-ink/75">{m.type} · {m.title}</span>)}</div>}
  </div>)}</div>;
}

// ---------- Designs & choices ----------
export function DesignsChoices({ fid, unitId, children }) {
  const [d, setD] = useState(null);
  useEffect(() => { if (unitId) api.get(`/families/${fid}/review`, { params: { unit_id: unitId } }).then((r) => setD(r.data)).catch(() => setD({})); }, [fid, unitId]);
  if (!unitId) return <p className={`${card} text-ink/70`}>Add their home to see designs and choices.</p>;
  if (!d) return <div className="lg-skeleton h-32 rounded-3xl" />;
  return <div className="space-y-3">
    <div className="grid gap-3 lg:grid-cols-3">
      <div className={card} data-testid="profile-chosen"><div className="eyebrow">Chosen design</div><div className="mt-1 font-serif text-2xl text-ink">{d.style?.name || "Not chosen yet"}</div>{d.style?.category && <div className="text-sm text-ink/60">{d.style.category}</div>}</div>
      <div className={card} data-testid="profile-loved"><div className="eyebrow">Designs they loved</div><div className="mt-2 flex flex-wrap gap-2">{(d.loved_designs || []).map((x) => <span key={x.style_id} className="rounded-full bg-pink-50 px-3 py-1 text-sm font-semibold text-ink">{x.name}</span>)}{!d.loved_designs?.length && <span className="text-sm text-ink/55">None yet</span>}</div></div>
      <div className={card} data-testid="profile-pdfs"><div className="eyebrow">Summary / Selection PDFs</div><div className="mt-2 space-y-1">{(d.versions || []).map((v) => <button key={v.ref} type="button" onClick={() => openBlob(`/families/${fid}/selections/${v.ref}/pdf`, `${v.ref}.pdf`, true)}
        className="flex min-h-[44px] w-full items-center gap-2 rounded-xl px-2 text-left text-sm font-semibold text-ink hover:bg-white/60" data-testid={`profile-pdf-${v.ref}`}><Download className="h-4 w-4" />{v.ref}<span className="ml-auto text-xs font-normal text-ink/55">{v.ist}</span></button>)}
        {!d.versions?.length && <span className="text-sm text-ink/55">No PDF yet</span>}</div></div>
    </div>
    {!!d.hearts?.length && <div className={card} data-testid="profile-hearts"><div className="eyebrow">Pictures they hearted</div><div className="mt-2 grid grid-cols-3 gap-2 sm:grid-cols-6">{d.hearts.map((h, i) => <figure key={i} className="overflow-hidden rounded-2xl bg-white/60">
      {h.asset_id ? <img src={media(h.asset_id, "card")} alt={h.title} className="aspect-[4/3] w-full object-cover" loading="lazy" /> : <div className="aspect-[4/3]" />}<figcaption className="truncate px-2 py-1 text-xs text-ink/70">{h.title}</figcaption></figure>)}</div></div>}
    {children}
  </div>;
}

// ---------- Measurement ----------
function MeasureForm({ fid, homes, onDone, onCancel, me }) {
  const [unit, setUnit] = useState(homes[0]?.unit_id || "");
  const h = homes.find((x) => x.unit_id === unit);
  const [v, setV] = useState({ date: new Date().toISOString().slice(0, 10), measured_by: me || "", notes: "" });
  const [sizes, setSizes] = useState({});
  const [photos, setPhotos] = useState([]);
  const [busy, setBusy] = useState(false);
  const file = useRef(null);
  const up = (rid, k, x) => setSizes((s) => ({ ...s, [rid]: { ...(s[rid] || {}), [k]: x } }));
  const addPhoto = async (fl) => { for (const f of fl) { const fd = new FormData(); fd.append("file", f); fd.append("category", "Photos"); try { const r = await api.post(`/cus/families/${fid}/docs`, fd); setPhotos((p) => [...p, r.data]); } catch (e) { toast.error(errMsg(e)); } } };
  const save = async () => {
    const rooms = (h?.rooms || []).filter((r) => sizes[r.room_id]?.L && sizes[r.room_id]?.W).map((r) => ({ room_id: r.room_id, name: r.name, L: sizes[r.room_id].L, W: sizes[r.room_id].W, H: sizes[r.room_id].H || undefined }));
    if (!rooms.length) return toast.error("Enter the length and width of at least one room");
    if (!v.measured_by.trim()) return toast.error("Who measured?");
    setBusy(true);
    try { const r = await api.post(`/cus/families/${fid}/measurements`, { unit_id: unit, ...v, rooms, photos: photos.map((p) => p.id) }); toast.success(r.data.message); onDone(); } catch (e) { toast.error(errMsg(e)); } finally { setBusy(false); }
  };
  return <div className={`${card} space-y-4`} data-testid="measure-form">
    <div className="flex flex-wrap gap-3">
      {homes.length > 1 && <label className="text-sm font-semibold text-ink/70">Home<select value={unit} onChange={(e) => { setUnit(e.target.value); setSizes({}); }} className="glass mt-1 block h-12 rounded-2xl px-3" data-testid="measure-home">{homes.map((x) => <option key={x.unit_id} value={x.unit_id}>{x.label}</option>)}</select></label>}
      <label className="text-sm font-semibold text-ink/70">Date<input type="date" value={v.date} onChange={(e) => setV({ ...v, date: e.target.value })} className="glass mt-1 block h-12 rounded-2xl px-3" data-testid="measure-date" /></label>
      <label className="text-sm font-semibold text-ink/70">Measured by<input value={v.measured_by} onChange={(e) => setV({ ...v, measured_by: e.target.value })} className="glass mt-1 block h-12 rounded-2xl px-3" data-testid="measure-by" /></label></div>
    <div className="space-y-2">{(h?.rooms || []).map((r) => <div key={`${unit}-${r.room_id}`} className="flex flex-wrap items-center gap-3 rounded-2xl bg-white/50 p-3" data-testid={`measure-room-${r.room_id}`}>
      <div className="w-40 font-semibold text-ink">{r.name}<div className="text-xs font-normal text-ink/55">plan {ftin(r.plan_L)} × {ftin(r.plan_W)}</div></div>
      <FtIn value={0} onChange={(x) => up(r.room_id, "L", x)} label="Length" ids={[`measure-${r.room_id}-lft`, `measure-${r.room_id}-lin`]} /><span className="text-ink/50">×</span>
      <FtIn value={0} onChange={(x) => up(r.room_id, "W", x)} label="Width" ids={[`measure-${r.room_id}-wft`, `measure-${r.room_id}-win`]} /><span className="text-ink/50">×</span>
      <FtIn value={0} onChange={(x) => up(r.room_id, "H", x)} label="Height" ids={[`measure-${r.room_id}-hft`, `measure-${r.room_id}-hin`]} /><span className="text-xs text-ink/50">(height optional)</span></div>)}</div>
    <textarea value={v.notes} onChange={(e) => setV({ ...v, notes: e.target.value })} placeholder="Notes (beams, windows, switches…)" className="glass min-h-[88px] w-full rounded-2xl p-3 text-sm" data-testid="measure-notes" />
    <div className="flex flex-wrap items-center gap-2"><input ref={file} type="file" accept="image/*" multiple hidden onChange={(e) => addPhoto([...e.target.files])} data-testid="measure-photo-input" />
      <QuietButton onClick={() => file.current?.click()} className="min-h-[44px]" data-testid="measure-photo-btn"><Upload className="h-4 w-4" />Add photos</QuietButton>{photos.map((p) => <span key={p.id} className="rounded-full bg-sky-50 px-3 py-1 text-xs">{p.name}</span>)}</div>
    <div className="flex gap-2"><PrimaryButton onClick={save} loading={busy} data-testid="measure-save">Save measurement</PrimaryButton><QuietButton onClick={onCancel} data-testid="measure-cancel">Cancel</QuietButton></div>
  </div>;
}

const diff = (x) => (x == null ? "" : Math.abs(x) < 0.01 ? "same" : `${x > 0 ? "+" : "−"}${ftin(Math.abs(x))}`);

export function Measurements({ fid, homes, reloadHomes, canFlat, me }) {
  const [rows, setRows] = useState(null);
  const [adding, setAdding] = useState(false);
  const [ask, setAsk] = useState(null);
  const load = useCallback(() => api.get(`/cus/families/${fid}/measurements`).then((r) => setRows(r.data.measurements)).catch(() => setRows([])), [fid]);
  useEffect(() => { load(); }, [load]);
  const use = async (m) => { try { const r = await api.post(`/cus/measurements/${m.id}/apply`); toast.success(r.data.message); load(); reloadHomes(); } catch (e) { toast.error(errMsg(e)); } };
  const flat = async (m, scope) => {  // "Also update the flat" → SIM1 shared-edit question
    try {
      const f = (await api.get(`/sim/flats/${m.unit_id}`)).data;
      const by = Object.fromEntries(m.rooms.map((r) => [r.name.toLowerCase(), r]));
      const rooms = f.rooms.map((r) => ({ tab: r.tab, name: r.name, L: by[r.name.toLowerCase()]?.L || r.L, W: by[r.name.toLowerCase()]?.W || r.W }));
      const r = await api.put(`/sim/flats/${m.unit_id}`, { code: f.code, floor: f.floor, rooms, scope });
      if (r.data.confirm) { setAsk({ m, ...r.data }); return; }
      setAsk(null); toast.success(`Flat updated · ${r.data.message}`); reloadHomes();
    } catch (e) { toast.error(errMsg(e)); }
  };
  return <div className="space-y-3">
    {adding ? <MeasureForm fid={fid} homes={homes} me={me} onDone={() => { setAdding(false); load(); }} onCancel={() => setAdding(false)} />
      : homes.length ? <QuietButton onClick={() => setAdding(true)} className="min-h-[44px]" data-testid="measure-add"><Ruler className="h-4 w-4" />Add site measurement</QuietButton> : <p className="text-sm text-ink/60">Add their home first.</p>}
    {ask && <div className={`${card} space-y-3`} role="dialog" data-testid="measure-shared-ask"><p className="text-base font-semibold text-ink">{ask.message}</p>
      <div className="flex flex-wrap gap-2"><PrimaryButton onClick={() => flat(ask.m, "only")} data-testid="measure-shared-only">Only this flat</PrimaryButton><QuietButton onClick={() => flat(ask.m, "all")} data-testid="measure-shared-all">All {ask.count} flats</QuietButton>
        <QuietButton onClick={() => setAsk(null)} data-testid="measure-shared-cancel">Cancel</QuietButton></div></div>}
    {(rows || []).map((m) => <div key={m.id} className={`${card} space-y-3`} data-testid={`measure-${m.id}`}>
      <div className="flex flex-wrap items-center gap-3"><div className="font-semibold text-ink">{m.date} · {m.measured_by}</div><span className="text-xs text-ink/55">{m.home} · saved by {m.created_by}</span>
        {m.applied_at && <StatusPill tone="sky" data-testid={`measure-applied-${m.id}`}>Sizes in use</StatusPill>}
        <div className="ml-auto flex flex-wrap gap-2"><PrimaryButton onClick={() => use(m)} className="min-h-[44px]" data-testid={`measure-use-${m.id}`}>Use these sizes</PrimaryButton>
          {canFlat && homes.find((x) => x.unit_id === m.unit_id)?.sim && <QuietButton onClick={() => flat(m)} className="min-h-[44px]" data-testid={`measure-flat-${m.id}`}>Also update the flat</QuietButton>}</div></div>
      <div className="overflow-x-auto"><table className="w-full min-w-[520px] text-sm"><thead className="text-left text-[11px] uppercase tracking-[0.14em] text-ink/55"><tr><th className="py-1">Room</th><th>Measured</th><th>Plan</th><th>Difference</th></tr></thead>
        <tbody>{m.rooms.map((r) => <tr key={r.room_id} className="border-t border-white/70"><td className="py-1.5 font-semibold">{r.name}</td><td>{ftin(r.L)} × {ftin(r.W)}{r.H ? ` × ${ftin(r.H)}` : ""}</td><td className="text-ink/60">{ftin(r.plan_L)} × {ftin(r.plan_W)}</td>
          <td className="text-amber-900" data-testid={`measure-diff-${m.id}-${r.room_id}`}>{diff(r.dL)} × {diff(r.dW)}</td></tr>)}</tbody></table></div>
      {m.notes && <p className="text-sm text-ink/70">{m.notes}</p>}
    </div>)}
    {rows && !rows.length && !adding && <p className="text-sm text-ink/55" data-testid="measure-empty">No site measurement yet.</p>}
  </div>;
}

// ---------- Documents ----------
const fmt = (n) => (n > 1048576 ? `${(n / 1048576).toFixed(1)} MB` : `${Math.max(1, Math.round(n / 1024))} KB`);

export function Documents({ fid }) {
  const [d, setD] = useState(null);
  const [cat, setCat] = useState("Other");
  const [busy, setBusy] = useState(false);
  const file = useRef(null);
  const load = useCallback(() => api.get(`/cus/families/${fid}/docs`).then((r) => setD(r.data)).catch((e) => setD({ error: errMsg(e) })), [fid]);
  useEffect(() => { load(); }, [load]);
  if (!d) return <div className="lg-skeleton h-24 rounded-3xl" />;
  if (d.error) return <p className="text-sm text-ink/60">{d.error}</p>;
  const upload = async (files) => {
    setBusy(true);
    for (const f of files) {
      if (f.size > d.max_mb * 1048576) { toast.error(`${f.name}: Too large (max 25 MB)`); continue; }
      const fd = new FormData(); fd.append("file", f); fd.append("category", cat);
      try { await api.post(`/cus/families/${fid}/docs`, fd); toast.success(`${f.name} uploaded`); } catch (e) { toast.error(`${f.name}: ${errMsg(e)}`); }
    }
    setBusy(false); load();
  };
  const patch = async (x, body) => { try { await api.patch(`/cus/docs/${x.id}`, body); load(); } catch (e) { toast.error(errMsg(e)); } };
  const del = async (x) => { try { const r = await api.post(`/cus/docs/${x.id}/delete`); load(); toast.success(r.data.message, { duration: 10000, action: { label: "Undo", onClick: async () => { await api.post(`/cus/docs/${x.id}/restore`); load(); } } }); } catch (e) { toast.error(errMsg(e)); } };
  const rename = (x) => { const n = window.prompt("Rename document", x.name); if (n && n.trim() && n !== x.name) patch(x, { name: n.trim() }); };
  return <div className="space-y-3">
    <div className={`${card} flex flex-wrap items-center gap-3`} data-testid="docs-upload">
      <select value={cat} onChange={(e) => setCat(e.target.value)} className="glass h-12 rounded-2xl px-3 text-sm" data-testid="docs-category">{d.categories.map((c) => <option key={c}>{c}</option>)}</select>
      <input ref={file} type="file" multiple hidden accept=".pdf,image/*,.doc,.docx,.xls,.xlsx,.ppt,.pptx,.odt,.ods,.csv,.txt,video/*" onChange={(e) => { upload([...e.target.files]); e.target.value = ""; }} data-testid="docs-file-input" />
      <PrimaryButton onClick={() => file.current?.click()} loading={busy} data-testid="docs-upload-btn"><Upload className="h-4 w-4" />Upload</PrimaryButton>
      <span className="text-xs text-ink/55">PDF, photos, Office files or video · up to 25 MB · staff only, never shared</span></div>
    {d.categories.map((c) => { const rows = d.docs.filter((x) => x.category === c); return rows.length > 0 && <div key={c} className="space-y-2" data-testid={`docs-cat-${c}`}><div className="eyebrow">{c}</div>
      {rows.map((x) => <div key={x.id} className="glass flex flex-wrap items-center gap-2 rounded-2xl px-4 py-2" data-testid={`doc-${x.id}`}><FileText className="h-4 w-4 text-sky-700" />
        <span className="min-w-0 flex-1 truncate font-semibold text-ink" data-testid={`doc-name-${x.id}`}>{x.name}</span><span className="text-xs text-ink/55">{fmt(x.size)} · {x.uploaded_by}</span>
        <select value={x.category} onChange={(e) => patch(x, { category: e.target.value })} className="h-11 rounded-xl bg-white/60 px-2 text-xs" aria-label="Category" data-testid={`doc-cat-${x.id}`}>{d.categories.map((k) => <option key={k}>{k}</option>)}</select>
        <QuietButton onClick={() => openBlob(`/cus/docs/${x.id}/file`, x.name, false)} className="min-h-[44px]" data-testid={`doc-view-${x.id}`}><Eye className="h-4 w-4" />View</QuietButton>
        <QuietButton onClick={() => openBlob(`/cus/docs/${x.id}/file?download=true`, x.name, true)} className="min-h-[44px]" data-testid={`doc-download-${x.id}`}><Download className="h-4 w-4" /></QuietButton>
        <QuietButton onClick={() => rename(x)} className="min-h-[44px]" data-testid={`doc-rename-${x.id}`}>Rename</QuietButton>
        <QuietButton onClick={() => del(x)} className="min-h-[44px]" data-testid={`doc-delete-${x.id}`}><Trash2 className="h-4 w-4" /></QuietButton></div>)}</div>; })}
    {!d.docs.length && <p className="text-sm text-ink/55" data-testid="docs-empty">No documents yet.</p>}
  </div>;
}

export const ComingSoon = ({ what }) => <div className={`${card} text-ink/70`} data-testid={`coming-${what}`}><div className="font-semibold text-ink">Coming in the next step</div><p className="text-sm">{what === "payments" ? "Deal value, payments and receipts will live here." : "The agreement will live here."}</p></div>;

export function TimelineNote({ fid, onDone }) {
  const [t, setT] = useState("");
  const add = async () => { if (!t.trim()) return; try { await api.post(`/cus/families/${fid}/notes`, { text: t.trim() }); setT(""); toast.success("Note added"); onDone(); } catch (e) { toast.error(errMsg(e)); } };
  return <div className="flex flex-wrap gap-2"><input value={t} onChange={(e) => setT(e.target.value)} onKeyDown={(e) => e.key === "Enter" && add()} placeholder="Add a note to the timeline" className="glass h-12 min-w-[240px] flex-1 rounded-2xl px-4 text-sm" data-testid="timeline-note-input" />
    <PrimaryButton onClick={add} data-testid="timeline-note-add"><Plus className="h-4 w-4" />Add note</PrimaryButton></div>;
}
