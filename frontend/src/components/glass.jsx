import { useEffect, useRef, useState } from "react";
import { Search, X, Loader2 } from "lucide-react";
import { media } from "../lib/api";
import { cn } from "../lib/utils";
import { ViewTrigger } from "./viewer/Viewer";
import { GlintRing, liquidMove } from "../lib/lg";

export function Segmented({ options, value, onChange, testid, className }) {
  const track = useRef(null);
  const [pill, setPill] = useState(null);
  const pillEl = useRef(null);
  const prev = useRef(null);
  useEffect(() => {
    const el = track.current?.querySelector('[aria-selected="true"]');
    if (el) setPill({ left: el.offsetLeft, width: el.offsetWidth, top: el.offsetTop, height: el.offsetHeight });
    if (prev.current !== null && el && prev.current !== el.offsetLeft) liquidMove(pillEl.current, el.offsetLeft > prev.current ? 1 : -1);
    prev.current = el ? el.offsetLeft : null;
  }, [value, options.length]);
  return (
    <div role="tablist" data-testid={testid} ref={track}
      className={cn("glass-well lg-glint relative inline-flex max-w-full items-center gap-1 overflow-x-auto rounded-full p-1 scrollbar-none", className)}>
      <GlintRing />
      {pill && <span ref={pillEl} aria-hidden className="droplet-pill seg-pill lg-refract pointer-events-none absolute rounded-full" style={{ left: pill.left, width: pill.width, top: pill.top, height: pill.height }} />}
      {options.map((o) => {
        const v = typeof o === "string" ? o : o.value;
        const label = typeof o === "string" ? o : o.label;
        const active = v === value;
        return (
          <button key={v} role="tab" aria-selected={active} type="button" onClick={() => onChange(v)}
            data-testid={`${testid}-${String(v).toLowerCase().replace(/[^a-z0-9]+/g, "-")}`}
            className={cn("ripple relative z-[1] min-h-[44px] shrink-0 whitespace-nowrap rounded-full px-3 text-[13px] font-semibold tracking-wide transition-colors duration-200 sm:px-4",
              active ? "text-ink" : "text-ink/65 hover:text-ink")}>
            {label}
          </button>
        );
      })}
    </div>
  );
}

export const GlassSearch = ({ value, onChange, placeholder, testid = "glass-search-input", className }) => (
  <label className={cn("glass group flex min-h-[48px] items-center gap-3 rounded-2xl px-4 transition-[box-shadow,background-color] duration-200 focus-within:shadow-[0_0_0_3px_rgba(90,180,229,0.28)]", className)}>
    <Search className="h-4 w-4 shrink-0 text-forest/55" aria-hidden />
    <input value={value} onChange={(e) => onChange(e.target.value)} placeholder={placeholder} data-testid={testid}
      className="h-11 w-full min-w-0 bg-transparent text-[15px] text-ink outline-none placeholder:text-forest/40" />
    {value && (
      <button type="button" onClick={() => onChange("")} aria-label="Clear search" data-testid={`${testid}-clear`}
        className="-mr-2 flex h-11 w-11 items-center justify-center rounded-xl text-forest/60 hover:bg-white/60">
        <X className="h-4 w-4" />
      </button>
    )}
  </label>
);

export const PrimaryButton = ({ children, loading, className, ...p }) => (
  <button {...p} disabled={p.disabled || loading}
    className={cn("glow-primary ripple lg-glint inline-flex min-h-[48px] items-center justify-center gap-2 rounded-full px-6 text-sm font-semibold tracking-wide", className)}>
    <GlintRing />
    {loading && <Loader2 className="h-4 w-4 animate-spin" />}
    {children}
  </button>
);

export const QuietButton = ({ children, loading, className, ...p }) => (
  <button {...p} disabled={p.disabled || loading}
    className={cn("droplet-teal ripple inline-flex min-h-[44px] items-center justify-center gap-2 rounded-full px-5 text-sm font-semibold transition-[transform,box-shadow] duration-200 hover:-translate-y-px disabled:cursor-not-allowed disabled:opacity-50", className)}>
    {loading && <Loader2 className="h-4 w-4 animate-spin" />}
    {children}
  </button>
);

const CHIP = {
  brass: "bg-brass-tint text-brass border-brass/25",
  forest: "droplet-sky text-white border-transparent",
  soft: "bg-paper-2 text-forest/80 border-sand",
  line: "bg-white/70 text-forest border-forest/15",
  danger: "bg-red-50 text-red-800 border-red-200",
  ok: "bg-sky-tint text-ink border-sky/50",
  pink: "bg-blush text-ink border-blush-edge",
};
export const Chip = ({ tone = "soft", children, className, ...p }) => (
  <span {...p} className={cn("inline-flex items-center gap-1 whitespace-nowrap rounded-full border px-2.5 py-1 text-[11px] font-semibold tracking-wide", CHIP[tone], className)}>
    {children}
  </span>
);

function PhotoFrame({ view, id, alt, className, testid, children }) {
  if (!view || !id) return <div className={className} data-testid={testid}>{children}</div>;
  const items = view.items || [{ asset_id: id, src: media(id, "large"), thumb: media(id, "thumb"), caption: view.caption || alt, credit: view.credit, label: view.label, actions: view.actions }];
  return <ViewTrigger items={items} index={view.index || 0} className={cn("w-full", className)} testid={view.testid || testid} label={`Open ${view.caption || alt || "image"} full screen`}>{children}</ViewTrigger>;
}

export function Photo({ id, variant = "card", alt, ratio = "aspect-[4/5]", fit = "object-cover", className, imgClass, testid, eager, focal, view }) {
  const [loaded, setLoaded] = useState(false);
  const [failed, setFailed] = useState(false);
  const src = media(id, variant);
  return (
    <PhotoFrame view={view} id={src && !failed ? id : null} alt={alt} className={cn("relative overflow-hidden bg-paper-2", ratio, className)} testid={testid}>
      {src && !failed ? (
        <img src={src} alt={alt || ""} loading={eager ? "eager" : "lazy"} decoding="async"
          onLoad={() => setLoaded(true)} onError={() => setFailed(true)} style={focal ? { objectPosition: `${focal.x}% ${focal.y}%` } : undefined}
          className={cn("img-fade absolute inset-0", fit === "natural" ? "m-auto max-h-full max-w-full object-contain" : `h-full w-full ${fit}`, loaded && "loaded", imgClass)} />
      ) : (
        <div className="absolute inset-0 flex items-center justify-center text-xs text-forest/40">No image</div>
      )}
    </PhotoFrame>
  );
}

export const PageHead = ({ eyebrow, title, children, testid }) => (
  <header className="mb-8 flex flex-col gap-5 md:mb-10 md:flex-row md:items-end md:justify-between">
    <div className="animate-rise">
      {eyebrow && <div className="eyebrow mb-3">{eyebrow}</div>}
      <h1 data-testid={testid} className="display text-4xl leading-[1.05] sm:text-5xl">{title}</h1>
    </div>
    {children && <div className="flex flex-wrap items-center gap-3">{children}</div>}
  </header>
);

export const Empty = ({ title, children, testid }) => (
  <div data-testid={testid} className="flex flex-col items-start gap-4 rounded-3xl border border-dashed border-forest/20 bg-white/40 p-10 md:items-center md:text-center">
    <div className="display text-2xl">{title}</div>
    {children}
  </div>
);

export function useInView(cb, deps) {
  const ref = useRef(null);
  useEffect(() => {
    const el = ref.current;
    if (!el) return undefined;
    const io = new IntersectionObserver((es) => es.some((e) => e.isIntersecting) && cb(), { rootMargin: "600px" });
    io.observe(el);
    return () => io.disconnect();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);
  return ref;
}

export const Stat = ({ label, value, testid, tone }) => (
  <div className="rounded-2xl border border-sand bg-white/55 px-5 py-4" data-testid={testid}>
    <div className="break-words text-[11px] font-semibold uppercase tracking-[0.1em] text-forest/55">{label}</div>
    <div className={cn("mt-1 font-serif text-3xl font-medium", tone || "text-forest")}>{value}</div>
  </div>
);
