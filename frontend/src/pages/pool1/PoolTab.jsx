import { useCallback, useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { Heart, Tv, X } from "lucide-react";
import { toast } from "sonner";
import { api, BASE, errMsg } from "../../lib/api";
import { heartBoard } from "../insp1/BoardGallery";
import { PresentGallery } from "../insp1/PresentInspiration";

const VIEWS = [["all", "All"], ["boards", "Boards"], ["pictures", "Pictures"]];
const GROUPS = [["category", "Category"], ["room", "Room"], ["style", "Style"], ["level", "Level"], ["source", "Source"]];
const src = (u) => (u?.startsWith("/api/") ? `${BASE}${u}` : u);

async function heartPick(fam, x, on) {
  if (x.kind === "board") return heartBoard(fam, { ...x, room: x.room || "" }, on);
  const h = (await api.get(`/insp2/families/${fam.id}/hearts`, { params: { unit_id: fam.unit_id } })).data;
  if (h.version == null || !h.unit_id) throw new Error("Link a flat to this family to save hearts");
  const v = x.source === "home" ? { kind: "specific", id: x.id } : { kind: "picture", id: x.key, picture_id: x.key.startsWith("pic:") ? x.id : undefined };
  await api.patch(`/families/${fam.id}/selection`, { unit_id: h.unit_id, version: h.version, op: "insp_heart", note: on ? undefined : "off",
    value: JSON.stringify({ ...v, title: x.title, asset_id: x.asset_id, img: x.asset_id ? undefined : x.large }) });
  toast.success(on ? `Saved to ${fam.name}` : `Removed from ${fam.name}`);
}

// POOL1: one pool picture full screen — heart, Show on TV (picture + caption only); the place line is staff-only and never on the TV
function PoolViewer({ x, fam, sid, onClose, onHeart }) {
  const [tv, setTv] = useState(false);
  const mirror = (on) => api.patch(`/present/${sid}`, { viewer: on ? { asset_id: x.asset_id, caption: x.title } : {} }).catch(() => {});
  const close = () => { if (tv) mirror(false); onClose(); };
  return createPortal(<div className="fixed inset-0 z-[70] flex flex-col bg-[#17140f]/95 text-paper backdrop-blur-xl" data-testid="pool-viewer">
    <div className="flex justify-end p-4"><button type="button" onClick={close} className="rounded-full bg-white/10 p-3 hover:bg-white/20" aria-label="Close" data-testid="pool-viewer-close"><X className="h-4 w-4" /></button></div>
    <div className="flex min-h-0 flex-1 items-center justify-center px-3"><img src={src(x.large)} alt={x.title} className="max-h-full max-w-full rounded-2xl object-contain" data-testid="pool-viewer-img" /></div>
    <div className="flex flex-wrap items-end justify-between gap-3 px-5 pb-5 pt-3">
      <div className="min-w-0"><div className="font-serif text-2xl" data-testid="pool-viewer-title">{x.title}</div>
        <div className="text-sm text-paper/65" data-testid="pool-viewer-label">{[x.label, x.room, x.level_label].filter(Boolean).join(" · ")}</div>
        {x.credit && <div className="text-xs text-paper/45" data-testid="pool-viewer-credit">{x.credit}</div>}
        {x.staff?.place && <div className="mt-1 text-[11px] uppercase tracking-[0.16em] text-paper/40" data-testid="pool-viewer-staff">Staff only · {x.staff.place}</div>}</div>
      <div className="flex gap-2">
        {x.asset_id && <button type="button" onClick={() => { mirror(!tv); setTv(!tv); }} className={`flex min-h-[44px] items-center gap-2 rounded-full px-4 text-sm font-semibold ${tv ? "bg-[#F6F1E8] text-[#1F1A14]" : "bg-white/10"}`} data-testid="pool-viewer-tv"><Tv className="h-4 w-4" />{tv ? "On the TV" : "Show on TV"}</button>}
        <button type="button" onClick={() => onHeart(x, !x.hearted)} className={`flex min-h-[44px] items-center gap-2 rounded-full px-4 text-sm font-semibold ${x.hearted ? "bg-[#F6F1E8] text-[#1F1A14]" : "bg-white/10"}`} data-testid="pool-viewer-heart">
          <Heart className="h-4 w-4" fill={x.hearted ? "#e11d48" : "none"} color={x.hearted ? "#e11d48" : "currentColor"} />{x.hearted ? "Hearted" : "Heart"}</button></div>
    </div>
  </div>, document.body);
}

// POOL1 REQ-1424/1425: Inspirational = every approved VV asset not in this flat's Specific — All (default) · Boards · Pictures, chips with counts, search, Show more
export function PoolTab({ fam, role, sid, onViewing }) {
  const [view, setView] = useState("all");
  const [f, setF] = useState({});
  const [typed, setTyped] = useState("");
  const [q, setQ] = useState("");
  useEffect(() => { const t = setTimeout(() => setQ(typed.trim()), 300); return () => clearTimeout(t); }, [typed]);  // debounce search
  const seq = useRef(0);
  const [d, setD] = useState(null);
  const [items, setItems] = useState([]);
  const [page, setPage] = useState(0);
  const [open, setOpen] = useState(null);
  const load = useCallback((pg) => {
    if (!fam.unit_id) return setD({ total: 0, counts: {}, category_ids: [] });
    const n = ++seq.current;
    api.get(`/pool/flats/${fam.unit_id}`, { params: { family_id: fam.id, view, page: pg, per: 24, q: q || undefined, ...f } })
      .then((r) => { if (n !== seq.current) return; setD(r.data); setItems((xs) => (pg ? [...xs, ...r.data.items] : r.data.items)); setPage(pg); }).catch((e) => toast.error(errMsg(e)));
  }, [fam.unit_id, fam.id, view, f, q]);
  useEffect(() => { if (view !== "boards") load(0); }, [load, view]);
  const set = (k, v) => setF((o) => ({ ...o, [k]: o[k] === v ? undefined : v }));
  const heart = async (x, on) => { try { await heartPick(fam, x, on); const up = (y) => (y.key === x.key ? { ...y, hearted: on } : y); setItems((xs) => xs.map(up)); setOpen((o) => o && up(o)); } catch (e) { toast.error(errMsg(e)); } };
  const label = (k, v) => (k === "source" ? d?.labels?.[v] : k === "level" ? d?.levels?.[v] || v : k === "category" ? v : v);
  const catId = (name) => d?.category_ids?.find((c) => c.name === name)?.id;
  return <div className="space-y-5" data-testid="pool-tab">
    <div className="flex flex-wrap items-center gap-2">{VIEWS.map(([k, l]) => <button key={k} type="button" onClick={() => setView(k)} data-testid={`pool-view-${k}`}
      className={`rounded-full px-4 py-2 text-sm font-semibold transition-colors duration-200 ${view === k ? "bg-ink text-paper" : "text-ink/65 hover:bg-white/60"}`}>{l}</button>)}
      {view !== "boards" && <input value={typed} onChange={(e) => setTyped(e.target.value)} placeholder="Search pictures" className="ml-auto h-10 w-56 rounded-full border border-ink/15 bg-white/70 px-4 text-sm" data-testid="pool-search" />}</div>
    {view === "boards" ? <PresentGallery fam={fam} role={role} onViewing={onViewing} /> : <>
      {d && <div className="space-y-2" data-testid="pool-filters">{GROUPS.map(([k, l]) => Object.keys(d.counts?.[k] || {}).length > 0 && <div key={k} className="flex items-center gap-2 overflow-x-auto pb-1" data-testid={`pool-chips-${k}`}>
        <span className="w-16 shrink-0 text-[11px] font-semibold uppercase tracking-[0.18em] text-ink/45">{l}</span>
        {Object.entries(d.counts[k]).map(([v, n]) => { const val = k === "category" ? catId(v) : v; const on = f[k] === val;
          return <button key={v} type="button" onClick={() => set(k, val)} aria-pressed={on} data-testid={`pool-chip-${k}-${String(val).replace(/\s+/g, "-")}`}
            className={`shrink-0 rounded-full border px-3 py-1 text-xs transition-colors duration-200 ${on ? "border-ink bg-ink text-paper" : "border-ink/15 bg-white/60 text-ink/75"}`}>{label(k, v)} <span className="opacity-50">{n}</span></button>; })}</div>)}</div>}
      {!d ? <div className="columns-2 gap-4 lg:columns-4">{[...Array(8)].map((_, i) => <div key={i} className="lg-skeleton mb-4 h-56 rounded-[20px]" />)}</div>
        : !items.length ? <p className="py-12 text-center text-ink/60" data-testid="pool-empty">Nothing matches these filters.</p>
          : <div className="columns-2 gap-4 lg:columns-3 xl:columns-4" data-testid="pool-grid">{items.map((x, i) => <figure key={x.key} className="mb-4 break-inside-avoid overflow-hidden rounded-[20px] bg-white/70 shadow-[0_18px_40px_-30px_rgba(31,26,20,0.4)]" data-testid={`pool-card-${i}`}>
            <button type="button" onClick={() => setOpen(x)} className="block w-full cursor-zoom-in" data-testid={`pool-card-${i}-open`}><img src={src(x.thumb)} alt={x.title} loading={i < 8 ? "eager" : "lazy"} className="h-auto w-full" /></button>
            <figcaption className="flex items-start justify-between gap-2 px-3 py-2.5"><div className="min-w-0"><div className="line-clamp-2 text-sm text-ink" data-testid={`pool-card-${i}-title`}>{x.title}</div>
              <div className="text-[11px] text-ink/50" data-testid={`pool-card-${i}-label`}>{[x.label, x.room].filter(Boolean).join(" · ")}</div></div>
              {x.hearted && <Heart className="mt-0.5 h-4 w-4 shrink-0 text-rose-500" fill="currentColor" data-testid={`pool-card-${i}-hearted`} />}</figcaption></figure>)}</div>}
      {d && items.length < d.total && <div className="text-center"><button type="button" onClick={() => load(page + 1)} className="rounded-full border border-ink/20 px-6 py-2.5 text-sm font-semibold text-ink/80 hover:border-ink/50" data-testid="pool-more">Show more · {d.total - items.length} left</button></div>}
    </>}
    {open && <PoolViewer x={open} fam={fam} sid={sid} onClose={() => setOpen(null)} onHeart={heart} />}
  </div>;
}
