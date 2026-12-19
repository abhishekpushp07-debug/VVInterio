import { useEffect, useState } from "react";
import { createPortal } from "react-dom";
import { toast } from "sonner";
import { Home, Flag, X } from "lucide-react";
import { api, errMsg, BASE } from "../../lib/api";
import { useAuth } from "../../lib/auth";

// VIBE1: Home vibe boards — the whole home in one style. Shared by Studio, Present (Designs, Inspiration) and the Board library.
let codesP = null;
export const vibeCodes = () => (codesP ||= api.get("/vibe/codes").then((r) => new Set(r.data.codes)).catch(() => { codesP = null; return new Set(); }));
const LEVELS = [["minimal", "Minimal"], ["modern", "Modern"], ["royal", "Luxe"]];  // the same names as Present's level tabs
const who = (c) => { const n = c?.name || c?.text || ""; return /^\d+$/.test(n) || !n ? "Pixabay contributor" : n; };
const url = (p) => (p ? `${BASE}${p}` : null);

export function VibeViewer({ vibe, onClose, staff }) {
  const { user } = useAuth();
  const role = user?.role;
  const [d, setD] = useState(null);
  useEffect(() => { api.get(`/vibe/boards/${vibe.id}`).then((r) => setD(r.data)).catch((e) => { toast.error(errMsg(e)); onClose(); }); }, [vibe.id]); // eslint-disable-line react-hooks/exhaustive-deps
  const [level, setLevel] = useState(vibe.level);
  useEffect(() => {  // capture phase: keys stop here, so the board viewer underneath neither closes nor pages
    const k = (e) => { if (["Escape", "ArrowLeft", "ArrowRight"].includes(e.key)) { e.stopImmediatePropagation(); e.preventDefault(); if (e.key === "Escape") onClose(); } };
    window.addEventListener("keydown", k, true); return () => window.removeEventListener("keydown", k, true);
  }, [onClose]);
  const canMove = ["Owner", "Designer"].includes(role);
  const move = async (to) => {
    try {
      const r = await api.post(`/vibe/boards/${vibe.id}/move`, { level: to });
      setLevel(to);
      toast.success(r.data.message, { action: { label: "Undo", onClick: () => api.post(`/vibe/moves/${r.data.move.id}/undo`).then((u) => { setLevel(r.data.move.old); toast.success(u.data.message); }).catch((e) => toast.error(errMsg(e))) } });
    } catch (e) { toast.error(errMsg(e)); }
  };
  const report = () => {
    const note = window.prompt("What looks wrong on this Home vibe board?");
    if (note === null) return;  // cancelled: nothing is sent
    api.post(`/vibe/boards/${vibe.id}/report`, { note: note || null }).then((r) => toast.success(r.data.message)).catch((e) => toast.error(errMsg(e)));
  };
  return createPortal(<div className="fixed inset-0 z-[200] overflow-y-auto bg-[#F4EFE8] p-4 sm:p-8" role="dialog" aria-label={vibe.title} data-testid="vibe-viewer" onClick={onClose}>
    <div className="mx-auto grid max-w-6xl gap-8 lg:grid-cols-[minmax(0,1.3fr)_minmax(0,1fr)]" onClick={(e) => e.stopPropagation()}>
      <img src={url(vibe.large_url)} alt={`${vibe.title} — the whole home`} className="w-full rounded-[18px] shadow-[0_30px_80px_-40px_rgba(31,26,20,.5)]" data-testid="vibe-viewer-img" />
      <aside className="h-fit space-y-4 lg:sticky lg:top-6">
        <div className="flex items-start justify-between gap-3"><div><p className="eyebrow">Home vibe · {LEVELS.find((x) => x[0] === level)?.[1]}</p>
          <h2 className="font-serif text-4xl text-ink" data-testid="vibe-viewer-title">{vibe.title}</h2>{vibe.subtitle && <p className="font-serif text-xl italic text-ink/60">{vibe.subtitle}</p>}</div>
          <button type="button" onClick={onClose} className="glass fixed right-4 top-4 z-[210] grid h-12 w-12 shrink-0 place-items-center rounded-full bg-white/90 shadow lg:static lg:bg-transparent lg:shadow-none" aria-label="Close" data-testid="vibe-viewer-close"><X className="h-4 w-4" /></button></div>
        <p className="text-sm text-ink/70">{vibe.rooms.join(" · ")}</p>
        {vibe.story && <p className="font-serif text-lg text-ink/80">{vibe.story}</p>}
        {staff && <div className="flex flex-wrap gap-2" data-testid="vibe-staff-actions">
          {canMove && <select defaultValue="" onChange={(e) => { if (e.target.value) move(e.target.value); e.target.value = ""; }} className="glass h-11 rounded-full px-4 text-sm" data-testid="vibe-move-select">
            <option value="" disabled>Re-file (staff)</option>{LEVELS.filter((x) => x[0] !== level).map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select>}
          <button type="button" onClick={report} className="glass inline-flex h-11 items-center gap-2 rounded-full px-4 text-sm" data-testid="vibe-report-btn"><Flag className="h-4 w-4" />Report</button></div>}
        {d && <details className="text-xs text-ink/60" data-testid="vibe-credits"><summary className="cursor-pointer font-semibold">Photo credits</summary>
          <ul className="mt-2 space-y-1">{d.rows.flatMap((r) => r.pictures.map((p) => <li key={p.picture_id}>{r.room}: {who(p.credit)}{p.licence?.label ? ` · ${p.licence.label}` : p.source ? ` · ${p.source}` : ""}</li>))}</ul></details>}
      </aside></div></div>, document.body);
}

export function VibeCard({ v, onOpen, testid, heartSlot }) {
  return <div className="relative"><button type="button" onClick={() => onOpen(v)} className="group block w-full overflow-hidden rounded-[22px] bg-[#F5F0E8] text-left transition-transform duration-300 hover:-translate-y-1" data-testid={testid || `vibe-card-${v.id}`}>
    <div className="aspect-[3/5] overflow-hidden"><img src={url(v.thumb_url)} alt={v.title} loading="lazy" className="h-full w-full object-cover object-top" /></div>
    <div className="space-y-1 p-4"><p className="font-serif text-2xl text-ink">{v.title}</p><p className="text-xs text-ink/60">{v.rooms.length} rooms · from the {v.source_room.toLowerCase()}</p>
      <div className="flex gap-1">{v.palette.slice(0, 5).map((c) => <span key={c.hex} className="h-3 w-3 rounded-full border border-black/10" style={{ background: c.hex }} />)}</div></div></button>
    {heartSlot && <div className="absolute right-3 top-3">{heartSlot(v)}</div>}</div>;
}

export function VibeSection({ staff, onOpen, heartSlot }) {
  const [f, setF] = useState({});
  const [d, setD] = useState(null);
  const [open, setOpen] = useState(null);
  useEffect(() => { api.get("/vibe/boards", { params: f }).then((r) => setD(r.data)).catch(() => setD({ items: [], count: 0, total: 0, facets: {} })); }, [f]);
  const show = (v) => { setOpen(v); onOpen?.(v?.id || null); };
  const sel = (k, opts, label) => <select value={f[k] || ""} onChange={(e) => setF((x) => ({ ...x, [k]: e.target.value || undefined }))} className="glass h-10 rounded-full px-4 text-sm" data-testid={`vibe-filter-${k}`}>
    <option value="">{label}</option>{(opts || []).map((o) => <option key={o} value={o}>{k === "level" ? LEVELS.find((x) => x[0] === o)?.[1] || o : o}</option>)}</select>;
  if (!d) return <div className="lg-skeleton h-72 rounded-3xl" />;
  return <section className="space-y-5" data-testid="vibe-section">
    <div className="flex flex-wrap items-end justify-between gap-3"><div><p className="eyebrow">The whole home in one style</p><h2 className="font-serif text-4xl text-ink">Home vibe</h2></div>
      <span className="text-sm text-ink/60" data-testid="vibe-count">{d.count} of {d.total} home vibe{d.total === 1 ? "" : "s"}</span></div>
    {d.total > 0 && <div className="flex flex-wrap gap-2">{sel("level", d.facets.levels, "All levels")}{sel("style", d.facets.styles, "All styles")}{sel("room", d.facets.rooms, "Any room of origin")}{sel("colour", d.facets.colours, "Any colour")}</div>}
    {d.items.length > 0 && <div className="grid grid-cols-2 gap-4 md:grid-cols-3 xl:grid-cols-4">{d.items.map((v) => <VibeCard key={v.id} v={v} onOpen={show} heartSlot={heartSlot} />)}</div>}
    {d.note && <div className="grid place-items-center rounded-[22px] border border-dashed border-[#C9BBA6] px-6 py-10 text-center" data-testid="vibe-coming"><Home className="mb-2 h-6 w-6 text-ink/40" />
      <p className="font-serif text-2xl text-ink/70">More home vibes coming</p><p className="text-sm text-ink/50">Each one is checked by eye before it appears here.</p></div>}
    {open && <VibeViewer vibe={open} staff={staff} onClose={() => show(null)} />}
  </section>;
}

export function VibeBest({ v, onOpen, testid }) {
  if (!v) return null;
  return <button type="button" onClick={() => onOpen(v)} className="pearl flex w-full items-center gap-3 rounded-2xl p-2 text-left" data-testid={testid || "vibe-best"}>
    <img src={url(v.thumb_url)} alt="" className="h-16 w-12 rounded-lg object-cover object-top" /><span className="text-sm"><span className="eyebrow block">Home vibe</span><b className="font-serif text-lg">{v.title}</b></span></button>;
}

export function SeeWholeHome({ code, staff, onOpen }) {
  const [v, setV] = useState(null);
  const [open, setOpen] = useState(false);
  useEffect(() => { let on = true; vibeCodes().then((s) => { if (on && s.has(String(code).split("-v")[0])) api.get(`/vibe/by-board/${code}`).then((r) => on && setV(r.data.vibe)); }); return () => { on = false; }; }, [code]);
  if (!v) return null;
  return <><button type="button" onClick={() => { setOpen(true); onOpen?.(v.id); }} className="inline-flex min-h-[44px] items-center gap-2 rounded-full bg-[#1F1A14] px-5 text-sm text-[#F7F3EC] transition-colors hover:bg-black" data-testid={`see-whole-home-${code}`}><Home className="h-4 w-4" />See the whole home</button>
    {open && <VibeViewer vibe={v} staff={staff} onClose={() => { setOpen(false); onOpen?.(null); }} />}</>;
}
