import { useState } from "react";
import { join, split } from "../lib/ftin";

export function Num({ value, onChange, label, testid, onBlur }) {
  return <label className="flex items-center gap-1 text-xs text-ink/55"><input inputMode="decimal" value={value} onChange={(e) => onChange(e.target.value.replace(/[^\d.]/g, ""))} onBlur={onBlur}
    className="glass h-12 w-16 rounded-xl px-2 text-center text-base text-ink" aria-label={label} data-testid={testid} />{label.endsWith("ft") ? "ft" : "in"}</label>;
}

// ft + in boxes for one size; calls onChange(feet as a decimal). Inches of 12+ roll into feet on blur
export function FtIn({ value, onChange, label, testid, ids, error }) {
  const [f, i] = split(value);
  const [v, setV] = useState({ f, i });
  const up = (k, x) => { const n = { ...v, [k]: x }; setV(n); onChange(n.f === "" && n.i === "" ? "" : join(n.f, n.i)); };
  const roll = () => { const n = Number(v.i) || 0; if (n >= 12) setV({ f: (Number(v.f) || 0) + Math.floor(n / 12), i: Math.round((n % 12) * 100) / 100 || "" }); };
  return <span className="inline-flex flex-col gap-1"><span className="flex items-center gap-2"><Num value={v.f} onChange={(x) => up("f", x)} onBlur={roll} label={`${label} ft`} testid={ids ? ids[0] : `${testid}-ft`} />
    <Num value={v.i} onChange={(x) => up("i", x)} onBlur={roll} label={`${label} in`} testid={ids ? ids[1] : `${testid}-in`} /></span>
    {error && <span className="text-xs text-red-700" data-testid={`${testid || ids?.[0]}-error`}>{error}</span>}</span>;
}

// labelled FtIn for forms (calculators, Your flat)
export function FtInField({ label, value, onChange, testid, error }) {
  return <div><div className="mb-1 text-sm font-semibold text-ink">{label}</div><FtIn value={value} onChange={onChange} label={label} testid={testid} error={error} /></div>;
}
