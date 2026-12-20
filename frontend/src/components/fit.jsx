import { BASE } from "../lib/api";
import { PicImg } from "../pages/id1/common";

// FIT1: a fitted option shows its matched picture, else its clean to-scale sketch card (never an empty box)
export const absPic = (p) => (p && p.vv ? { ...p, display: Object.fromEntries(Object.entries(p.display).map(([k, v]) => [k, `${BASE}${v}`])) } : p);
export const sketchUrl = (o, tvToken) => `${BASE}${o.sketch}${tvToken ? `?t=${tvToken}` : ""}`;

export const LABELLED = ["VV visualisation", "Similar look"];
export const sourceLabel = (s) => (s === "Similar look" ? "Similar look — sized for your room" : s);  // FM2b-R plain label  // FM2b REQ-935: labelled in the meeting and on the TV

export function FitVisual({ o, className = "", testid }) {
  if (o.picture) return <span className={`relative block ${className}`} data-testid={testid}>
    <PicImg p={absPic(o.picture)} className="h-full w-full" alt={o.caption} />
    {LABELLED.includes(o.source) && <span className="absolute left-2 top-2 rounded-full bg-white/90 px-2.5 py-0.5 text-[11px] font-semibold text-ink" data-testid={o.source === "Similar look" ? `${testid}-similar` : `${testid}-vv`}>{sourceLabel(o.source)}</span>}
  </span>;
  return <span className={`relative flex items-center justify-center bg-[#FBF8F3] ${className}`} data-testid={testid} data-kind="sketch">
    <img src={sketchUrl(o)} alt={`To-scale sketch: ${o.caption}`} loading="lazy" className="h-full w-full object-contain p-2" />
    <span className="absolute left-2 top-2 rounded-full bg-white/90 px-2.5 py-0.5 text-[11px] font-semibold text-ink/70">To-scale sketch · Staff only</span>
  </span>;
}

export function FitOptionCard({ o, onOpen, staff, children, testid }) {
  return (
    <div className="glass flex w-[260px] shrink-0 snap-start flex-col overflow-hidden rounded-[22px]" data-testid={testid}>
      <button type="button" onClick={() => onOpen && onOpen(o)} className="block text-left" aria-label={`Open ${o.caption}`} data-testid={`${testid}-open`}>
        <FitVisual o={o} className="aspect-[4/3] w-full" testid={`${testid}-visual`} />
      </button>
      <div className="flex flex-1 flex-col gap-1.5 p-3 text-xs">
        <div className="flex items-center justify-between gap-2"><span className="font-semibold uppercase tracking-[0.14em] text-brass">{o.level_label}</span><span className="text-ink/45">#{o.n}</span></div>
        <p className="text-sm font-semibold leading-snug text-ink" data-testid={`${testid}-caption`}>{o.caption}</p>
        {staff && o.spec && <p className="line-clamp-3 text-ink/60">{o.spec}</p>}
        {staff && <p className="text-ink/50" data-testid={`${testid}-source`}>{o.source ? `Picture: ${sourceLabel(o.source)}` : "No true match yet: sketch"}{o.reason ? ` · ${o.reason}` : ""}</p>}
        {children}
      </div>
    </div>
  );
}
