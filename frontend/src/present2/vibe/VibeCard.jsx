import { Check, Home } from "lucide-react";
import { SafeImg } from "../../components/SafeImg";
import { src } from "../cards/Card";
import { sized } from "../../lib/imageCache";

// VB1 — one Vibe Board card: the board picture (or a palette's colours), its name, style and colours; "In use" when a room uses it.
export function Swatch({ palette, className = "h-2" }) {
  return <div className={`flex w-full overflow-hidden rounded-full ${className}`}>{(palette || []).map((p, i) => <span key={i} className="flex-1" style={{ background: p.hex }} />)}</div>;
}

export function VibeCard({ v, use, onOpen, size = "row", testid }) {
  const blur = size === "grid" ? "" : " backdrop-blur-md";  // VBL1: no backdrop blur on the Show All grid (25 at once)
  const wide = size === "row" ? "w-[78vw] max-w-[340px] sm:w-[300px] lg:w-[300px] xl:w-[316px]" : "w-full";
  return <article className={`group shrink-0 snap-start ${wide}`} data-testid={testid}>
    <button type="button" onClick={onOpen} className="relative block aspect-[4/5] w-full overflow-hidden rounded-[24px] bg-paper-2 text-left shadow-[0_20px_40px_-30px_rgba(31,42,55,0.55)] outline-none ring-ink/40 transition-shadow duration-300 hover:shadow-[0_28px_50px_-28px_rgba(31,42,55,0.6)] focus-visible:ring-2"
      aria-label={`Open ${v.title}`} data-testid={`${testid}-open`}>
      {v.colours_only ? <div className="flex h-full w-full flex-col">{v.palette.map((p, i) => <span key={i} className="flex-1" style={{ background: p.hex }} />)}</div>
        : <SafeImg src={sized(src(v.thumb_url), 480)} alt={v.title} title={v.title} loading={size === "grid" ? "eager" : "lazy"} decoding="async" className="h-full w-full object-cover transition-transform duration-700 group-hover:scale-[1.035]" />}
      <span className="pointer-events-none absolute inset-x-0 bottom-0 h-1/2 bg-gradient-to-t from-black/55 via-black/10 to-transparent" />
      {use && <span className="absolute left-3 top-3 inline-flex items-center gap-1 rounded-full bg-white/92 px-2.5 py-1 text-[11px] font-semibold text-ink shadow-sm" data-testid={`${testid}-in-use`}>
        <Check className="h-3 w-3" />{use}</span>}
      {v.looks > 1 && <span className={`absolute right-3 top-3 rounded-full bg-white/85 px-2.5 py-1 text-[11px] font-semibold text-ink${blur}`} data-testid={`${testid}-looks`}>{v.looks} looks</span>}
      {v.whole_home && !use && <span className={`absolute left-3 top-3 inline-flex items-center gap-1 rounded-full bg-black/35 px-2.5 py-1 text-[11px] font-medium text-white${blur}`}><Home className="h-3 w-3" />{v.rooms.length} rooms</span>}
      <span className="absolute inset-x-4 bottom-4 block">
        <span className="block font-serif text-[26px] font-semibold leading-[1.05] text-white drop-shadow-sm">{v.title}</span>
        {!v.colours_only && v.style && v.style !== v.title && <span className="mt-1 block text-xs text-white/80">{v.style}</span>}
      </span>
    </button>
    {!v.colours_only && <Swatch palette={v.palette} className="mt-3 h-1.5" />}
  </article>;
}
