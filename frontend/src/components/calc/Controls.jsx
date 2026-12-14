import { Minus, Plus } from "lucide-react";
import { cn } from "../../lib/utils";

export const FieldLabel = ({ children, hint, htmlFor }) => (
  <label htmlFor={htmlFor} className="mb-2 flex items-baseline justify-between gap-3 text-[13px] font-semibold text-forest">
    <span>{children}</span>{hint && <span className="text-[11px] font-medium text-ink/45">{hint}</span>}
  </label>
);

export const FieldError = ({ children, testid }) => children ? <div role="alert" className="mt-2 text-[13px] font-medium text-red-800" data-testid={testid}>{children}</div> : null;

export function NumberField({ id, label, value, onChange, unit, error, hint, step = "any", min, testid }) {
  return (
    <div>
      <FieldLabel htmlFor={id} hint={hint}>{label}</FieldLabel>
      <div className={cn("glass flex min-h-[52px] items-center rounded-2xl px-4 transition-[box-shadow] focus-within:shadow-[0_8px_30px_rgba(90,180,229,0.18)]", error && "ring-2 ring-red-300")}>
        <input id={id} type="number" inputMode="decimal" step={step} min={min} value={value ?? ""} data-testid={testid}
          onChange={(e) => onChange(e.target.value === "" ? "" : Number(e.target.value))}
          className="h-12 w-full min-w-0 bg-transparent font-serif text-2xl text-forest outline-none" aria-invalid={!!error} />
        {unit && <span className="shrink-0 text-sm font-semibold text-ink/50">{unit}</span>}
      </div>
      <FieldError testid={testid && `${testid}-error`}>{error}</FieldError>
    </div>
  );
}

export function Toggle({ label, sub, checked, onChange, testid }) {
  return (
    <button type="button" role="switch" aria-checked={!!checked} onClick={() => onChange(!checked)} data-testid={testid}
      className={cn("glass flex min-h-[56px] w-full items-center justify-between gap-4 rounded-2xl px-4 py-3 text-left transition-[background-color,box-shadow] duration-200",
        checked && "bg-white/85 shadow-[0_8px_26px_rgba(31,42,55,0.10)]")}>
      <span><span className="block text-sm font-semibold text-forest">{label}</span>{sub && <span className="block text-xs text-ink/55">{sub}</span>}</span>
      <span className={cn("relative h-7 w-12 shrink-0 rounded-full transition-colors duration-200", checked ? "droplet-sky" : "glass-well")}>
        <span className={cn("pearl absolute top-1 h-5 w-5 rounded-full transition-transform duration-300", checked ? "translate-x-6" : "translate-x-1")} />
      </span>
    </button>
  );
}

export function Counter({ label, sub, value = 0, onChange, max = 10, testid }) {
  return (
    <div className="glass flex min-h-[56px] items-center justify-between gap-3 rounded-2xl px-4 py-2" data-testid={testid}>
      <span><span className="block text-sm font-semibold text-forest">{label}</span>{sub && <span className="block text-xs text-ink/55">{sub}</span>}</span>
      <span className="flex items-center gap-1">
        <button type="button" aria-label={`Fewer ${label}`} onClick={() => onChange(Math.max(0, (value || 0) - 1))} disabled={!value}
          className="flex h-11 w-11 items-center justify-center rounded-xl text-forest hover:bg-white disabled:opacity-30" data-testid={`${testid}-minus`}><Minus className="h-4 w-4" /></button>
        <span className="w-6 text-center font-serif text-xl text-forest" data-testid={`${testid}-value`}>{value || 0}</span>
        <button type="button" aria-label={`More ${label}`} onClick={() => onChange(Math.min(max, (value || 0) + 1))}
          className="flex h-11 w-11 items-center justify-center rounded-xl text-forest hover:bg-white" data-testid={`${testid}-plus`}><Plus className="h-4 w-4" /></button>
      </span>
    </div>
  );
}

export function Tiles({ options, value, onChange, testid, cols = "sm:grid-cols-2 lg:grid-cols-4" }) {
  return (
    <div role="radiogroup" className={cn("grid grid-cols-2 gap-3", cols)} data-testid={testid}>
      {options.map((o) => (
        <button key={o.value} type="button" role="radio" aria-checked={value === o.value} onClick={() => onChange(o.value)}
          data-testid={`${testid}-${o.value}`}
          className={cn("glass group flex min-h-[88px] flex-col items-start justify-between gap-2 rounded-3xl p-4 text-left transition-[background-color,box-shadow,transform] duration-200 hover:-translate-y-0.5",
            value === o.value ? "droplet-pill" : "")}>
          {o.icon}
          <span><span className="block font-serif text-xl leading-tight text-forest">{o.label}</span>{o.sub && <span className="mt-1 block text-xs text-ink/55">{o.sub}</span>}</span>
        </button>
      ))}
    </div>
  );
}

export const Section = ({ title, children, sub }) => (
  <section className="space-y-4">
    <div><h3 className="font-serif text-2xl text-forest">{title}</h3>{sub && <p className="mt-1 text-sm text-ink/55">{sub}</p>}</div>
    {children}
  </section>
);
