import { useEffect, useRef, useState } from "react";
import { Minus, Plus, X } from "lucide-react";
import { cn } from "../lib/utils";
import { GlintRing, useLiquid } from "../lib/lg";

export const GlassPanel = ({ className, children, ...p }) => <div className={cn("glass rounded-[28px] p-6", className)} {...p}>{children}</div>;
export const LgSurface = ({ t = 2, solid, className, children, ...p }) => <div className={cn("lg-glass", `lg-t${t}`, solid && "lg-noblur", t === 1 ? "rounded-2xl" : t === 2 ? "rounded-[20px]" : "rounded-[28px]", className)} {...p}>{children}</div>;
export const LgBubbles = ({ label = "Loading", testid = "lg-bubbles" }) => <span role="status" aria-label={label} className="lg-bubbles" data-testid={testid}><i /><i /><i /></span>;
export const LgSkeleton = ({ className }) => <div aria-hidden className={cn("lg-skeleton", className)} />;
export const GlassCard = ({ className, children, ...p }) => <div className={cn("glass rounded-[20px] p-4", className)} {...p}>{children}</div>;

export const PillButton = ({ tone = "primary", className, children, ...p }) => (
  <button type="button" {...p} className={cn("ripple inline-flex min-h-[46px] items-center justify-center gap-2 rounded-full px-6 text-sm font-semibold transition-transform duration-200 hover:-translate-y-px active:scale-[.98] disabled:opacity-50",
    tone === "primary" ? "glow-primary" : "droplet-teal", className)}>{children}</button>
);

export const IconAction = ({ active, label, children, className, ...p }) => (
  <button type="button" aria-label={label} aria-pressed={!!active} {...p}
    className={cn("ripple inline-flex h-11 w-11 items-center justify-center rounded-full transition-transform duration-200 hover:-translate-y-px", active ? "droplet-sky text-white" : "glass text-ink", className)}>{children}</button>
);

export const StatusPill = ({ tone = "sky", children, className, ...p }) => {
  const dot = { sky: "bg-[var(--vv-sky-aa-1)]", pink: "bg-[var(--vv-rose)]", amber: "bg-[#C98A1B]", red: "bg-[#B42318]", ink: "bg-ink/40" }[tone];
  return <span {...p} className={cn("glass inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-[11px] font-semibold text-ink", className)}><span className={cn("h-1.5 w-1.5 rounded-full", dot)} />{children}</span>;
};

export function Toggle({ checked, onChange, label, testid }) {
  const knob = useLiquid(checked, checked ? 1 : -1);
  return (
    <button type="button" role="switch" aria-checked={checked} aria-label={label} onClick={() => onChange(!checked)} data-testid={testid}
      className="lg-track lg-glint relative h-8 w-14 rounded-full transition-[background] duration-300">
      <GlintRing />
      <span ref={knob} className={cn("lg-knob lg-refract absolute top-[3px] h-6 w-7 rounded-full transition-[left] duration-[380ms]", checked ? "left-[23px]" : "left-[3px]")} style={{ transitionTimingFunction: "var(--lg-spring)" }} />
    </button>
  );
}

export const Slider = ({ value, onChange, min = 0, max = 100, label, testid }) => {
  const pct = ((value - min) / (max - min)) * 100;
  return <label className="block"><span className="sr-only">{label}</span>
    <input type="range" min={min} max={max} value={value} onChange={(e) => onChange(Number(e.target.value))} data-testid={testid} aria-label={label}
      className="vv-slider h-2 w-full cursor-pointer appearance-none rounded-full" style={{ background: `linear-gradient(90deg, var(--vv-sky-1), var(--vv-sky-2) ${pct}%, rgba(31,42,55,.08) ${pct}%)` }} /></label>;
};

export function FilterTokens({ value, onChange, suggestions = [], label = (x) => x, testid = "filter-tokens" }) {
  return <div className="flex flex-wrap gap-1.5" data-testid={testid}>
    {value.map((v) => <span key={v} className="droplet-pill inline-flex items-center gap-1 rounded-full py-1 pl-3 pr-1.5 text-xs font-semibold text-ink">{label(v)}
      <button type="button" aria-label={`Remove ${label(v)}`} onClick={() => onChange(value.filter((x) => x !== v))} className="rounded-full p-0.5 hover:bg-white/70" data-testid={`${testid}-remove-${v}`}><X className="h-3 w-3" /></button></span>)}
    {suggestions.filter((s) => !value.includes(s)).map((s) => <button type="button" key={s} onClick={() => onChange([...value, s])} className="glass inline-flex items-center gap-1 rounded-full px-3 py-1 text-xs text-ink/75 hover:text-ink" data-testid={`${testid}-add-${s}`}><Plus className="h-3 w-3" />{label(s)}</button>)}
  </div>;
}

export function CodeInput({ length = 6, value, onChange, testid = "code-input" }) {
  const refs = useRef([]);
  const set = (i, ch) => { const d = value.split(""); d[i] = ch; const v = d.join("").slice(0, length); onChange(v); if (ch && i < length - 1) refs.current[i + 1]?.focus(); };
  return <div className="flex items-center gap-2" data-testid={testid}>{Array.from({ length }, (_, i) => <span key={i} className="contents">
    {i === length / 2 && <span className="h-0.5 w-3 rounded bg-ink/20" />}
    <input ref={(el) => { refs.current[i] = el; }} inputMode="numeric" maxLength={1} value={value[i] || ""} aria-label={`Digit ${i + 1}`} data-testid={`${testid}-${i}`}
      onChange={(e) => set(i, e.target.value.replace(/\D/g, "").slice(-1))} onKeyDown={(e) => { if (e.key === "Backspace" && !value[i] && i) refs.current[i - 1]?.focus(); }}
      className="glass h-14 w-11 rounded-2xl text-center font-serif text-2xl text-ink outline-none transition-shadow focus:shadow-[0_0_0_3px_rgba(90,180,229,.35),0_0_24px_rgba(90,180,229,.35)]" /></span>)}</div>;
}

export function WheelPicker({ items, value, onChange, testid = "wheel" }) {
  const ref = useRef(null);
  const H = 40;
  useEffect(() => { const i = items.indexOf(value); if (ref.current && i >= 0) ref.current.scrollTop = i * H; }, []); // eslint-disable-line react-hooks/exhaustive-deps
  const onScroll = () => { const i = Math.round(ref.current.scrollTop / H); if (items[i] !== undefined && items[i] !== value) onChange(items[i]); };
  return <div className="glass relative h-[200px] w-40 overflow-hidden rounded-[22px]" data-testid={testid}>
    <div className="droplet-pill pointer-events-none absolute inset-x-2 top-[80px] h-10 rounded-full" />
    <div ref={ref} onScroll={onScroll} className="scrollbar-none relative h-full snap-y snap-mandatory overflow-y-scroll py-[80px]" style={{ maskImage: "linear-gradient(transparent, #000 30%, #000 70%, transparent)" }}>
      {items.map((x) => <div key={x} className={cn("flex h-10 snap-center items-center justify-center text-sm transition-[opacity,transform]", x === value ? "font-semibold text-ink" : "text-ink/45")}>{x}</div>)}</div></div>;
}

export const Stepper = ({ value, onChange, min = 0, max = 999, label, testid }) => (
  <div className="glass-well inline-flex w-fit items-center gap-1 justify-self-start rounded-full p-1" data-testid={testid}>
    <button type="button" aria-label={`Decrease ${label}`} disabled={value <= min} onClick={() => onChange(Math.max(min, value - 1))} className="ripple flex h-9 w-9 items-center justify-center rounded-full hover:bg-white disabled:opacity-40" data-testid={testid && `${testid}-minus`}><Minus className="h-4 w-4" /></button>
    <input value={value} onChange={(e) => { const n = Number(e.target.value.replace(/\D/g, "")); if (!Number.isNaN(n)) onChange(Math.min(max, n)); }} aria-label={label} inputMode="numeric"
      className="pearl h-9 w-14 rounded-full text-center text-sm font-semibold text-ink outline-none" data-testid={testid && `${testid}-value`} />
    <button type="button" aria-label={`Increase ${label}`} disabled={value >= max} onClick={() => onChange(Math.min(max, value + 1))} className="ripple flex h-9 w-9 items-center justify-center rounded-full hover:bg-white disabled:opacity-40" data-testid={testid && `${testid}-plus`}><Plus className="h-4 w-4" /></button>
  </div>
);

export const ProgressRing = ({ value, size = 64, label, testid }) => {
  const r = size / 2 - 6, c = 2 * Math.PI * r, pct = Math.max(0, Math.min(100, value));
  return <div className="pearl relative inline-flex items-center justify-center rounded-full" style={{ width: size, height: size }} data-testid={testid} role="img" aria-label={`${label || "Progress"} ${Math.round(pct)}%`}>
    <svg width={size} height={size} className="absolute inset-0 -rotate-90"><defs><linearGradient id="vvring" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor="#6BC0EC" /><stop offset="1" stopColor="#E8A9BC" /></linearGradient></defs>
      <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke="rgba(31,42,55,.07)" strokeWidth="5" />
      <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke="url(#vvring)" strokeWidth="5" strokeLinecap="round" strokeDasharray={c} strokeDashoffset={c * (1 - pct / 100)} style={{ transition: "stroke-dashoffset .6s ease" }} /></svg>
    <span className="relative text-[13px] font-semibold text-ink">{Math.round(pct)}%</span>
    <span aria-hidden className="pointer-events-none absolute left-[22%] top-[14%] h-[22%] w-[30%] rounded-full bg-white/70 blur-[2px]" /></div>;
};

export const EditorialSummary = ({ strong, rest, className, testid }) => (
  <p className={cn("font-serif text-3xl leading-snug text-ink/45 sm:text-4xl", className)} data-testid={testid}><span className="text-ink">{strong}</span> {rest}</p>
);

export function LiquidBlock({ label, hours = 2, onChange, testid = "liquid-block" }) {
  const [drag, setDrag] = useState(null);
  return <div className="droplet-pill relative select-none rounded-[22px] px-4 py-3 text-sm font-semibold text-ink transition-[height] duration-300" style={{ height: 36 + hours * 22 }} data-testid={testid}>
    {label}<div className="text-xs font-normal text-ink/60">{hours} h</div>
    <span role="slider" tabIndex={0} aria-label="Resize" aria-valuenow={hours} onKeyDown={(e) => { if (e.key === "ArrowDown") onChange?.(Math.min(8, hours + 1)); if (e.key === "ArrowUp") onChange?.(Math.max(1, hours - 1)); }}
      onPointerDown={(e) => { e.currentTarget.setPointerCapture(e.pointerId); setDrag(e.clientY); }} onPointerMove={(e) => { if (drag !== null && Math.abs(e.clientY - drag) > 22) { onChange?.(Math.max(1, Math.min(8, hours + Math.sign(e.clientY - drag)))); setDrag(e.clientY); } }}
      onPointerUp={() => setDrag(null)} className="absolute inset-x-6 bottom-1 h-1.5 cursor-ns-resize rounded-full bg-white/80" /></div>;
}

export const PillRow = ({ name, meta, right, testid }) => (
  <div className="pearl flex items-center gap-3 rounded-full py-2 pl-2 pr-4" data-testid={testid}>
    <span className="droplet-sky flex h-9 w-9 shrink-0 items-center justify-center rounded-full text-xs font-semibold text-white">{name.split(" ").map((w) => w[0]).slice(0, 2).join("")}</span>
    <div className="min-w-0 flex-1"><div className="truncate text-sm font-semibold text-ink">{name}</div>{meta && <div className="truncate text-xs text-ink/55">{meta}</div>}</div>{right}</div>
);
