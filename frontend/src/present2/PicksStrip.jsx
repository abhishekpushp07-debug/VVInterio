import { useEffect, useState } from "react";
import { Heart } from "lucide-react";
import { api } from "../lib/api";
import { src } from "./cards/Card";
import { SafeImg } from "../components/SafeImg";

// PRE3 — hearts from Inspiration (patterns / products, per room) flow into Choose items and Summary as a calm strip. No prices.
const picks = new Map();  // INSP5: fetched when the meeting opens, so the strip is there on first paint (no layout shift)
export const loadPicks = (sid) => api.get(`/card1/${sid}/selections`)
  .then((r) => { const v = r.data.selections.filter((x) => ["pattern", "product"].includes(x.kind) || x.source); picks.set(sid, v); return v; }).catch(() => []);

export function PicksStrip({ sid, testid }) {
  const [rows, setRows] = useState(() => picks.get(sid) || null);
  useEffect(() => { loadPicks(sid).then(setRows); }, [sid]);
  if (!rows?.length) return null;
  const by = rows.reduce((m, x) => ({ ...m, [x.room || "Whole home"]: [...(m[x.room || "Whole home"] || []), x] }), {});
  return <section className="mb-8 space-y-3" data-testid={testid}>
    <p className="flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.16em] text-ink/45"><Heart className="h-3.5 w-3.5 text-[#A2384B]" fill="currentColor" />Your picks</p>
    <div className="flex gap-6 overflow-x-auto pb-1">{Object.entries(by).map(([room, xs]) => <div key={room} className="shrink-0" data-testid={`${testid}-room`}>
      <p className="mb-1.5 text-sm font-semibold text-ink">{room}</p>
      <div className="flex gap-2">{xs.map((x) => <div key={x.id} className="relative w-16" title={x.title} data-testid={`${testid}-pick-${x.id}`}>
        {x.asset_id || x.img ? <SafeImg src={src(x.asset_id ? `/api/media/${x.asset_id}/card` : x.img)} retry={x.img ? src(x.img) : undefined} alt={x.title || ""} title={x.title || x.room} small testid={`${testid}-img-${x.id}`}
          className={`h-16 w-16 rounded-2xl bg-paper-2 object-cover ${x.unavailable ? "opacity-40 grayscale" : ""}`} /> : <span className="block h-16 w-16 rounded-2xl bg-paper-2" />}
        {(x.source || x.look) && <p className="mt-1 truncate text-[10px] text-ink/55" data-testid={`${testid}-source-${x.id}`}>{[x.look && "Look", x.source].filter(Boolean).join(" · ")}</p>}
        {x.unavailable && <span className="absolute inset-x-0 bottom-0 rounded-b-2xl bg-white/85 px-1 text-center text-[9px] font-semibold text-ink/70">No longer available</span>}
      </div>)}</div></div>)}</div>
  </section>;
}
