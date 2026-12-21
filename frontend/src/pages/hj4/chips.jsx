import { useState } from "react";

// HJ4: tag chips from the Home Jewels lists — room / material up to 3, style / placement / size one each. Tap a chip to choose, tap again to clear.
export const MULTI = { room: 3, material: 3 };
const GROUPS = [["room", "Room"], ["style", "Style"], ["material", "Material"], ["placement", "Placement"], ["size", "Size"]];

export const emptyTags = () => ({ room: [], style: null, material: [], placement: null, size: null });

const chip = (on) => `min-h-[36px] rounded-full px-3 text-xs font-semibold transition-colors duration-200 ${on ? "bg-ink text-white" : "bg-white/70 text-ink/70 ring-1 ring-ink/10 hover:bg-white"}`;

export function TagChips({ vocab, tags, onChange, testid }) {
  const [more, setMore] = useState(false);
  const flip = (k, v) => {
    if (MULTI[k]) {
      const has = tags[k].includes(v);
      if (!has && tags[k].length >= MULTI[k]) return;
      onChange({ ...tags, [k]: has ? tags[k].filter((x) => x !== v) : [...tags[k], v] });
    } else onChange({ ...tags, [k]: tags[k] === v ? null : v });
  };
  const shown = more ? GROUPS : GROUPS.slice(0, 3);
  return <div className="space-y-2" data-testid={testid}>
    {shown.map(([k, label]) => <div key={k} className="flex flex-wrap items-center gap-1.5">
      <span className="w-20 shrink-0 text-[11px] font-semibold uppercase tracking-wider text-ink/45">{label}{MULTI[k] ? ` · ${MULTI[k]}` : ""}</span>
      {(vocab?.[k] || []).map((v) => {
        const on = MULTI[k] ? tags[k].includes(v) : tags[k] === v;
        return <button key={v} type="button" onClick={() => flip(k, v)} className={chip(on)} aria-pressed={on} data-testid={`${testid}-${k}-${v.toLowerCase().replace(/[^a-z0-9]+/g, "-")}`}>{v}</button>;
      })}
    </div>)}
    <button type="button" onClick={() => setMore(!more)} className="text-xs font-semibold text-ink/55 underline-offset-2 hover:underline" data-testid={`${testid}-more`}>{more ? "Fewer tags" : "Placement and size"}</button>
  </div>;
}

export function Palette({ colours, testid }) {
  if (!colours?.length) return null;
  return <div className="flex items-center gap-1" data-testid={testid}>
    {colours.map((c) => <span key={c.hex} title={`${c.name} ${Math.round((c.share || 0) * 100)}%`} className="h-5 w-5 rounded-full ring-1 ring-ink/10" style={{ background: c.hex }} />)}
  </div>;
}

export function CategorySelect({ cats, value, onChange, testid }) {
  return <select value={value || ""} onChange={(e) => onChange(e.target.value || null)} className={`glass min-h-[40px] w-full rounded-full px-4 text-sm font-semibold ${value ? "" : "text-red-700"}`} data-testid={testid}>
    <option value="">Choose a category</option>
    {cats.map((c) => <option key={c.key} value={c.key}>{c.name}</option>)}
  </select>;
}
