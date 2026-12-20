import { useCallback, useEffect, useState } from "react";
import { toast } from "sonner";
import { Check } from "lucide-react";
import { api, errWithRef } from "../lib/api";
import { SafeImg } from "../components/SafeImg";
import { src } from "./cards/Card";

// SEL1: the room plan under each Heart room — hearted wins, the vibe fills the rest (untick = Not included, with Undo).
export const TONE = { hearted: "bg-[#A2384B] text-white", swapped: "bg-[#17628D] text-white", vibe: "bg-ink/80 text-white", default: "bg-white text-ink/70 ring-1 ring-ink/15", off: "bg-paper-2 text-ink/50", skipped: "bg-paper-2 text-ink/50" };
const fresh = (at) => at && Date.now() - new Date(at).getTime() < 10000;

export function useRoomPlan(sid, dep) {
  const [plan, setPlan] = useState(null);
  const load = useCallback(() => api.get(`/roomplan/${sid}`).then((r) => setPlan(r.data)).catch(() => setPlan(null)), [sid]);
  useEffect(() => { load(); }, [load, dep]);
  return { plan, setPlan, load };
}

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
    {p.asset_id ? <SafeImg src={src(`/api/media/${p.asset_id}/card`)} alt="" className="h-11 w-11 shrink-0 rounded-xl object-cover" /> : <span className="h-11 w-11 shrink-0 rounded-xl bg-paper-2" />}
    <span className="min-w-0 flex-1"><span className="block text-[11px] uppercase tracking-[0.14em] text-ink/45">{p.category}</span>
      <span className={`block truncate text-sm ${p.source === "skipped" || p.source === "off" ? "text-ink/40 line-through" : "text-ink"}`}>{p.title}</span>
      {p.source === "hearted" && p.replaces && fresh(p.at) && <span className="text-xs font-semibold text-[#A2384B]" data-testid="plan-replaces">Replaces {p.replaces}</span>}</span>
    <span className={`shrink-0 rounded-full px-2.5 py-1 text-[11px] font-semibold ${TONE[p.source]}`} data-testid="plan-label">{p.label}</span>
    {tickable && <button type="button" onClick={() => toggle(p.source === "skipped")} aria-label={p.source === "skipped" ? "Include" : "Leave out"}
      className={`grid h-9 w-9 shrink-0 place-items-center rounded-full border transition-colors ${p.source === "skipped" ? "border-ink/20 text-transparent hover:text-ink/40" : "border-ink bg-ink text-white"}`} data-testid="plan-tick"><Check className="h-4 w-4" /></button>}
  </li>;
}

export function PlanStrip({ room, sid, setPlan }) {
  if (!room || (!room.products.length && !room.vibe)) return null;
  return <div className="rounded-3xl bg-white/70 px-5 py-3 ring-1 ring-ink/5" data-testid={`plan-room-${room.id}`}>
    <p className="text-xs text-ink/55">Room plan{room.vibe ? ` · vibe: ${room.vibe.title}${room.vibe.whole_home ? " (Whole home)" : ""}` : ""}{room.pattern ? ` · pattern: ${room.pattern.title}` : ""}</p>
    <ul className="divide-y divide-ink/5">{room.products.map((p, i) => <Row key={`${p.category}${i}`} p={p} room={room} sid={sid} setPlan={setPlan} />)}</ul>
  </div>;
}
