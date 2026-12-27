import { useCallback, useEffect, useState } from "react";
import { toast } from "sonner";
import { Check, ImagePlus } from "lucide-react";
import { api, errWithRef } from "../lib/api";
import { SafeImg } from "../components/SafeImg";
import { Dialog, DialogContent, DialogHeader, DialogTitle } from "../components/ui/dialog";
import { Input } from "../components/ui/input";
import { src } from "./cards/Card";

// SEL1: the room plan under each Heart room — hearted wins, the vibe fills the rest (untick = Not included, with Undo).
export const TONE = { hearted: "bg-[#A2384B] text-white", upload: "bg-[#8A4F0E] text-white", swapped: "bg-[#17628D] text-white", vibe: "bg-ink/80 text-white", default: "bg-white text-ink/70 ring-1 ring-ink/15", off: "bg-paper-2 text-ink/50", skipped: "bg-paper-2 text-ink/50" };
const fresh = (at) => at && Date.now() - new Date(at).getTime() < 10000;

export function useRoomPlan(sid, dep) {
  const [plan, setPlan] = useState(null);
  const load = useCallback(() => api.get(`/roomplan/${sid}`).then((r) => setPlan(r.data)).catch(() => setPlan(null)), [sid]);
  useEffect(() => { load(); }, [load, dep]);
  return { plan, setPlan, load };
}

// VB1: the room's vibe board as a thumbnail with where it comes from (this room's own board or the Whole home one)
export function VibeHead({ room, testid }) {
  if (!room?.vibe) return null;
  const v = room.vibe;
  return <div className="flex items-center gap-3" data-testid={testid}>
    {v.asset_id ? <SafeImg src={src(`/api/media/${v.asset_id}/card`)} alt="" title={v.title} small className="h-14 w-11 shrink-0 rounded-lg object-cover ring-1 ring-ink/10" /> : <span className="h-14 w-11 shrink-0 rounded-lg bg-paper-2" />}
    <span className="min-w-0"><span className="block text-[10px] font-semibold uppercase tracking-[0.16em] text-ink/45">{v.whole_home ? "Whole home vibe" : "This room's vibe"}</span>
      <span className="block truncate font-serif text-lg text-ink">{v.title}</span></span>
  </div>;
}

const replacing = (p, room) => (p.source === "hearted" || p.source === "upload") && p.replaces && (room.vibe?.planner === "vb1" || fresh(p.at));

function Row({ p, room, sid, setPlan }) {
  const toggle = (on) => api.post(`/roomplan/${sid}/${on ? "tick" : "skip"}`, { room_id: room.id, category: p.category, item_ref: p.item_ref || "" })
    .then((r) => {
      setPlan(r.data);
      toast.success(on ? `${p.title} is back in the plan` : `${p.title} — not included`, { duration: 10000, action: { label: "Undo", onClick: () => api.post(`/roomplan/${sid}/${on ? "skip" : "tick"}`, { room_id: room.id, category: p.category, item_ref: p.item_ref || "" }).then((x) => setPlan(x.data)).catch((e) => toast.error(errWithRef(e, "Couldn't undo"))) } });
    }).catch((e) => toast.error(errWithRef(e, "Couldn't save")));
  const tickable = p.source === "vibe" || p.source === "skipped";
  const [, redraw] = useState(0);
  useEffect(() => {  // "Replaces …" shows for 10 s after hearting, then goes
    if (!fresh(p.at)) return undefined;
    const t = setTimeout(() => redraw((x) => x + 1), 10000 - (Date.now() - new Date(p.at).getTime()) + 50);
    return () => clearTimeout(t);
  }, [p.at]);
  return <li className="flex items-center gap-3 py-2" data-testid={`plan-${room.id}-${p.category.replace(/\s+/g, "-")}`}>
    {p.asset_id ? <SafeImg src={src(`/api/media/${p.asset_id}/card`)} alt="" className="h-11 w-11 shrink-0 rounded-xl object-cover" />
      : p.board_item ? <PickPicture p={p} sid={sid} setPlan={setPlan} />
        : <span className="h-11 w-11 shrink-0 rounded-xl bg-paper-2" />}
    <span className="min-w-0 flex-1"><span className="block text-[11px] tracking-[0.02em] text-ink/50">{p.category_label || p.category}</span>
      <span className={`block truncate text-sm ${p.source === "skipped" || p.source === "off" ? "text-ink/40 line-through" : "text-ink"}`}>{p.title}</span>
      {p.credit?.name && <span className="block text-[10px] text-ink/45" data-testid="plan-credit">Photo: {p.credit.name}{p.credit.licence ? ` · ${p.credit.licence}` : ""}</span>}
      {replacing(p, room) && <span className="text-xs font-semibold text-[#A2384B]" data-testid="plan-replaces">Replaces {p.replaces}</span>}</span>
    <span className={`shrink-0 rounded-full px-2.5 py-1 text-[11px] font-semibold ${TONE[p.source]}`} data-testid="plan-label">{p.label}</span>
    {tickable && <button type="button" onClick={() => toggle(p.source === "skipped")} aria-label={p.source === "skipped" ? "Include" : "Leave out"}
      className={`grid h-9 w-9 shrink-0 place-items-center rounded-full border transition-colors ${p.source === "skipped" ? "border-ink/20 text-transparent hover:text-ink/40" : "border-ink bg-ink text-white"}`} data-testid="plan-tick"><Check className="h-4 w-4" /></button>}
  </li>;
}

// SEL1: a board's vibe item with no picture → staff pick one from WoA (same category); stored per board for everyone, with Undo
function PickPicture({ p, sid, setPlan }) {
  const [open, setOpen] = useState(false);
  const [q, setQ] = useState("");
  const [res, setRes] = useState(null);
  useEffect(() => {
    if (!open) return undefined;
    const t = setTimeout(() => api.get(`/roomplan/${sid}/pictures`, { params: { category: p.category, q } }).then((r) => setRes(r.data)).catch(() => setRes({ items: [], failed: true })), 250);
    return () => clearTimeout(t);
  }, [open, q, sid, p.category]);
  const pick = (it) => api.post(`/roomplan/${sid}/board-pick`, { board: p.board, board_item: p.board_item, item_key: it.key }).then((r) => {
    setPlan(r.data); setOpen(false);
    toast.success(`${p.board_item} now shows ${it.title}`, { duration: 10000, action: { label: "Undo", onClick: () => api.post(`/roomplan/${sid}/board-pick`, { board: p.board, board_item: p.board_item, undo: true }).then((x) => setPlan(x.data)).catch((e) => toast.error(errWithRef(e, "Couldn't undo"))) } });
  }).catch((e) => toast.error(errWithRef(e, "Couldn't save the picture")));
  return <>
    <button type="button" onClick={() => setOpen(true)} title="Pick a picture" className="grid h-11 w-11 shrink-0 place-items-center rounded-xl bg-paper-2 text-ink/40 ring-1 ring-dashed ring-ink/20 transition-colors hover:bg-white hover:text-ink" data-testid="plan-pick-picture"><ImagePlus className="h-4 w-4" /></button>
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogContent className="max-w-3xl" data-testid="pick-picture-dialog">
        <DialogHeader><DialogTitle>Pick a picture for "{p.board_item}"</DialogTitle></DialogHeader>
        <p className="text-sm text-ink/60">From WoA{res && !res.same_category ? " — no WoA items of this kind yet, showing everything" : ` · ${p.category}`}. It shows for this board everywhere.</p>
        <Input autoFocus value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search WoA…" data-testid="pick-picture-search" />
        <div className="grid max-h-[55vh] grid-cols-3 gap-3 overflow-y-auto sm:grid-cols-4" data-testid="pick-picture-results">
          {res === null ? <p className="col-span-full py-8 text-center text-sm text-ink/50">Searching…</p>
            : res.items.length === 0 ? <p className="col-span-full py-8 text-center text-sm text-ink/50">{res.failed ? "Couldn't search — try again" : "Nothing found — try another word"}</p>
              : res.items.map((it) => <button key={it.key} type="button" onClick={() => pick(it)} className="group text-left" data-testid={`pick-picture-${it.key}`}>
                <SafeImg src={src(`/api/media/${it.asset_id}/card`)} alt="" className="aspect-square w-full rounded-xl object-cover ring-1 ring-ink/10 transition-transform group-hover:scale-[1.02]" />
                <span className="mt-1 block truncate text-xs text-ink/75">{it.title}</span></button>)}
        </div>
      </DialogContent>
    </Dialog>
  </>;
}

export function PlanStrip({ room, sid, setPlan }) {
  if (!room || (!room.products.length && !room.vibe)) return null;
  return <div className="rounded-3xl bg-white/70 px-5 py-3 ring-1 ring-ink/5" data-testid={`plan-room-${room.id}`}>
    {room.vibe?.planner === "vb1" ? <div className="flex flex-wrap items-center justify-between gap-2 pb-2"><VibeHead room={room} testid={`plan-vibe-${room.id}`} />{room.pattern && <span className="text-xs text-ink/55">Pattern: {room.pattern.title}</span>}</div>
      : <p className="text-xs text-ink/55">Room plan{room.vibe ? ` · vibe: ${room.vibe.title}${room.vibe.whole_home ? " (Whole home)" : ""}` : ""}{room.pattern?.title ? ` · pattern: ${room.pattern.title}` : ""}</p>}
    <ul className="divide-y divide-ink/5">{room.products.map((p, i) => <Row key={`${p.category}${i}`} p={p} room={room} sid={sid} setPlan={setPlan} />)}</ul>
  </div>;
}
