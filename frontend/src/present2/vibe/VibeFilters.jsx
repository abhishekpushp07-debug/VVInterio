import { memo, useMemo } from "react";
import { Search, X } from "lucide-react";

// VB2 — Vibe Board search + filter chips (colour family, room, style). Counts follow the other active filters; Clear all resets.
export const FAM_HEX = { burgundy: "#6B1F2E", red: "#B3261E", terracotta: "#C0643F", rust: "#C8642A", mustard: "#D4A537", beige: "#D8C3A0", cream: "#F1E8D4", white: "#FAFAF7",
  grey: "#9B9B95", charcoal: "#2B2B2B", sage: "#9AA483", green: "#3E7B4F", teal: "#2D7D7A", blue: "#3F6FB5", navy: "#1F2E4D", pink: "#E7B7B5", purple: "#6E4B8C", brown: "#7A5232" };

const cache = new WeakMap();
const words = (v) => { if (!cache.has(v)) cache.set(v, text(v)); return cache.get(v); };
const text = (v) => [v.title, v.style, v.code, v.story, ...(v.mood_words || []), ...(v.room_kinds || []), ...(v.colour_families || []), ...(v.palette || []).map((p) => p.name)]
  .filter(Boolean).join(" ").toLowerCase();

export function matches(v, f, skip) {
  if (f.q) {
    const w = words(v);
    if (!f.q.toLowerCase().split(/\s+/).filter(Boolean).every((t) => w.includes(t))) return false;
  }
  if (skip !== "colour" && f.colour && !(v.colour_families || []).includes(f.colour)) return false;
  if (skip !== "room" && f.room && !(v.room_kinds || []).includes(f.room)) return false;
  if (skip !== "style" && f.style && !(f.style === "whole" ? v.whole_home : v.family === f.style)) return false;
  return true;
}

function Chip({ on, label, count, dot, onClick, testid }) {
  return <button type="button" onClick={onClick} aria-pressed={on} data-testid={testid}
    className={`inline-flex min-h-[36px] shrink-0 items-center gap-2 rounded-full border px-3 text-[13px] transition-colors duration-200 ${on ? "border-ink bg-ink text-white" : "border-ink/12 bg-white text-ink/75 hover:border-ink/30"}`}>
    {dot && <span className="h-3 w-3 rounded-full ring-1 ring-black/10" style={{ background: dot }} />}{label}<span className={`tabular-nums text-[11px] ${on ? "text-white/70" : "text-ink/40"}`}>{count}</span></button>;
}

// VB2: a search word that names a colour family ("burgundy", "wine", "sage", "olive") lights up that chip too
export const colourOfQuery = (q, chips) => {
  const t = (q || "").toLowerCase().split(/\s+/).filter((x) => x.length > 2);
  return (chips || []).find((c) => t.some((w) => c.key === w || c.label.toLowerCase().split(/[\s/]+/).includes(w)))?.key || null;
};

function ChipRow({ name, k, chips, f, set, all }) {
  const lit = k === "colour" ? colourOfQuery(f.q, chips) : null;
  const list = useMemo(() => chips.map((c) => ({ ...c, n: all.filter((v) => matches(v, f, k) && (k === "colour" ? (v.colour_families || []).includes(c.key) : k === "room" ? (v.room_kinds || []).includes(c.key) : c.key === "whole" ? v.whole_home : v.family === c.key)).length }))
    .filter((c) => c.n || f[k] === c.key), [chips, f, all, k]);
  if (!list.length) return null;
  return <div className="flex items-center gap-3" data-testid={`vb-chips-${k}`}>
    <span className="w-14 shrink-0 text-[11px] font-semibold uppercase tracking-[0.18em] text-ink/40">{name}</span>
    <div className="-mx-1 flex gap-2 overflow-x-auto px-1 pb-1 [scrollbar-width:none]">
      {list.map((c) => <Chip key={c.key} on={f[k] === c.key || lit === c.key} label={c.label} count={c.n} dot={k === "colour" ? FAM_HEX[c.key] : null} testid={`vb-chip-${k}-${c.key.replace(/\s+/g, "-").toLowerCase()}`}
        onClick={() => set({ ...f, [k]: f[k] === c.key ? null : c.key })} />)}
    </div>
  </div>;
}

export const VibeFilters = memo(function VibeFilters({ chips, f, set, all, shown }) {
  const active = f.q || f.colour || f.room || f.style;
  return <div className="mb-10 space-y-3" data-testid="vb-filters">
    <div className="flex flex-wrap items-center gap-3">
      <label className="relative flex min-w-[240px] flex-1 items-center sm:max-w-md">
        <Search className="pointer-events-none absolute left-4 h-4 w-4 text-ink/40" />
        <input value={f.q} onChange={(e) => set({ ...f, q: e.target.value })} placeholder="Search by name, style, colour or code" aria-label="Search vibes"
          className="min-h-[44px] w-full rounded-full border border-ink/12 bg-white pl-11 pr-10 text-sm text-ink outline-none transition-shadow focus:border-ink/30 focus:shadow-[0_0_0_3px_rgba(31,42,55,0.08)]" data-testid="vb-search" />
        {f.q && <button type="button" onClick={() => set({ ...f, q: "" })} className="absolute right-3 rounded-full p-1 text-ink/50 hover:text-ink" aria-label="Clear search" data-testid="vb-search-clear"><X className="h-4 w-4" /></button>}
      </label>
      {active && <span className="text-sm text-ink/60" data-testid="vb-filter-count">{shown} {shown === 1 ? "vibe" : "vibes"}</span>}
      {active && <button type="button" onClick={() => set({ q: "", colour: null, room: null, style: null })} className="min-h-[40px] rounded-full px-3 text-sm font-semibold text-ink underline-offset-4 hover:underline" data-testid="vb-clear-all">Clear all</button>}
    </div>
    <ChipRow name="Colour" k="colour" chips={chips.colour || []} f={f} set={set} all={all} />
    <ChipRow name="Room" k="room" chips={chips.room || []} f={f} set={set} all={all} />
    <ChipRow name="Style" k="style" chips={chips.style || []} f={f} set={set} all={all} />
  </div>;
});
