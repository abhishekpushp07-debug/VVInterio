import { useCallback, useEffect, useState } from "react";
import { EyeOff, Eye } from "lucide-react";
import { toast } from "sonner";
import { api, errWithRef, media } from "../../lib/api";

// DRM1 P14 — Studio → Image library → "From meetings": what staff uploaded in meetings, already live in WoA / the Vibe Board.
const inp = "min-h-[36px] w-full rounded-lg bg-white px-2 text-sm text-ink ring-1 ring-ink/15 focus:outline-none focus:ring-2 focus:ring-[#5AB4E5]/50";
const ROOMS = ["Living room", "Dining", "Kitchen", "Master bedroom", "Bedroom", "Kids room", "Guest bedroom", "Study", "Puja", "Balcony", "Foyer", "Washroom", "Utility", "Whole home"];

function Row({ it, cats, change }) {
  const [title, setTitle] = useState(it.title || "");
  useEffect(() => setTitle(it.title || ""), [it.title]);
  return <li className={`grid grid-cols-[72px_1fr] gap-3 rounded-2xl bg-white p-3 ring-1 ring-ink/10 ${it.hidden ? "opacity-55" : ""}`} data-testid={`drm1-studio-item-${it.id}`}>
    <div className="h-[72px] w-[72px] overflow-hidden rounded-xl bg-paper-2">{it.asset_id && <img src={media(it.asset_id, "thumb")} alt="" className="h-full w-full object-cover" />}</div>
    <div className="min-w-0 space-y-2">
      <div className="flex items-center gap-2"><input value={title} onChange={(e) => setTitle(e.target.value)} onBlur={() => title.trim() && title !== it.title && change(it, { title })} maxLength={120} className={inp} aria-label="Title" data-testid={`drm1-studio-title-${it.id}`} />
        <button type="button" onClick={() => change(it, { hidden: !it.hidden })} className="inline-flex min-h-[36px] shrink-0 items-center gap-1.5 rounded-full px-3 text-xs font-semibold text-ink ring-1 ring-ink/15 hover:bg-paper-2" data-testid={`drm1-studio-hide-${it.id}`}>
          {it.hidden ? <><Eye className="h-3.5 w-3.5" />Show</> : <><EyeOff className="h-3.5 w-3.5" />Hide</>}</button></div>
      <div className="grid gap-2 sm:grid-cols-2">
        {it.kind === "product" && <select value={it.category || ""} onChange={(e) => change(it, { category: e.target.value })} className={inp} aria-label="Category" data-testid={`drm1-studio-cat-${it.id}`}>
          {cats.map((g) => <optgroup key={g.group} label={g.group}>{g.categories.map((c) => <option key={c.key} value={c.key}>{c.label}</option>)}</optgroup>)}</select>}
        <select value={ROOMS.find((r) => r.toLowerCase().startsWith((it.room || "").toLowerCase().slice(0, 5))) || ""} onChange={(e) => change(it, { room: e.target.value })} className={inp} aria-label="Room" data-testid={`drm1-studio-room-${it.id}`}>
          <option value="">Room…</option>{ROOMS.map((r) => <option key={r}>{r}</option>)}</select></div>
      <p className="truncate text-xs text-ink/55">From “{it.from}” · {it.by}{it.kind === "product" ? (it.woa ? " · live in WoA" : it.hidden ? " · hidden" : " · waiting for 6") : ""}{it.needs_review ? " · Needs review" : ""}</p>
    </div>
  </li>;
}

export function FromMeetings({ cats }) {
  const [kind, setKind] = useState("product");
  const [d, setD] = useState(null);
  const load = useCallback(() => api.get("/drm1/studio/items", { params: { kind } }).then((r) => setD(r.data)).catch((e) => setD({ error: errWithRef(e, "Couldn't load meeting uploads") })), [kind]);
  useEffect(() => { setD(null); load(); }, [load]);
  const change = (it, body) => api.post(`/drm1/studio/items/${it.id}`, { kind: it.kind, ...body }).then((r) => {
    load();
    toast.success("Saved", { duration: 10000, action: { label: "Undo", onClick: () => api.post("/drm1/studio/changes/undo", { undo_id: r.data.undo_id }).then(load).catch((e) => toast.error(errWithRef(e, "Couldn't undo"))) } });
  }).catch((e) => toast.error(errWithRef(e, "Couldn't save")));
  return <section className="space-y-4" data-testid="drm1-studio">
    <div className="flex gap-2">{[["product", "World of Aesthetics"], ["vibe", "Vibe Board"]].map(([k, l]) => <button key={k} type="button" onClick={() => setKind(k)} aria-pressed={kind === k}
      className={`min-h-[36px] rounded-full px-4 text-sm ${kind === k ? "bg-ink text-white" : "bg-white text-ink ring-1 ring-ink/15"}`} data-testid={`drm1-studio-kind-${k}`}>{l}</button>)}</div>
    {!d && <div className="h-40 animate-pulse rounded-3xl bg-paper-2" />}
    {d?.error && <p className="text-sm text-[#A2384B]" role="alert">{d.error}</p>}
    {d?.items && (d.items.length ? <ul className="grid gap-3 lg:grid-cols-2" data-testid="drm1-studio-list">{d.items.map((it) => <Row key={it.id} it={it} cats={cats} change={change} />)}</ul>
      : <p className="rounded-3xl bg-white/60 px-6 py-10 text-center text-ink/60" data-testid="drm1-studio-empty">Nothing from meetings yet.</p>)}
  </section>;
}
