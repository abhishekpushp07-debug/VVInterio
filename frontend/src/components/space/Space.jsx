import { useState } from "react";
import { toast } from "sonner";
import { api, errMsg } from "../../lib/api";
import { Toggle } from "../kit";

// SPACE1: Present "Room by room" layers — engine sizes and spacing on the to-scale sketch (no prices, no quantities)
const TONE = { blue: "bg-[#E6EEF7] text-[#1F4E86]", amber: "bg-[#F7EBD3] text-[#8A5A12]", red: "bg-[#F6DEDB] text-[#9B2C22]" };

export const layered = (o, { sizes, spacing }) => ((sizes || spacing) && !o.picture ? { ...o, picture: null, source: null, sketch: `${o.sketch}?sizes=${+sizes}&spacing=${+spacing}` } : o);

export function SpaceToggles({ layers, onChange }) {
  return <div className="flex flex-wrap items-center gap-5 text-sm text-ink/75" data-testid="space-toggles">
    {[["sizes", "Product sizes"], ["spacing", "Spacing"]].map(([k, label]) => <label key={k} className="flex items-center gap-2">
      <Toggle checked={layers[k]} onChange={(v) => onChange({ ...layers, [k]: v })} label={label} testid={`space-toggle-${k}`} />{label}</label>)}
  </div>;
}

export function SpaceNote({ o, layers, testid }) {
  const s = o.space;
  if (!s || !(layers.sizes || layers.spacing)) return null;
  return <div className="space-y-1.5 border-t border-ink/10 pt-2" data-testid={testid}>
    {layers.spacing && <>
      <span className={`inline-flex rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${TONE[s.colour]}`} data-testid={`${testid}-status`}>{s.status}</span>
      <p className="text-ink/65" data-testid={`${testid}-summary`}>Floor {s.built_sqft} sq ft · free {s.free_sqft} sq ft ({s.free_pct}%){s.narrowest ? ` · narrowest ${s.narrowest.gap} (${s.narrowest.gap_mm} mm), needs ${s.narrowest.need}` : ""}</p>
    </>}
    {layers.sizes && <ul className="space-y-0.5 text-ink/65" data-testid={`${testid}-sizes`}>
      {s.items.map((it) => <li key={it.name}><span className="font-medium text-ink/80">{it.name}</span> · {it.size} · {it.size_mm}</li>)}
    </ul>}
  </div>;
}

// SPACE1 S1.5: private quantity basis per item — Owner / Consultant only (the API refuses everyone else); never on the meeting, TV or PDF
export function Quantities({ o, testid }) {
  const [rows, setRows] = useState(null);
  const load = () => api.get(`/fit/options/${o.id}/quantities`).then((r) => setRows(r.data.rows)).catch((e) => toast.error(errMsg(e)));
  if (!rows) return <button type="button" onClick={load} className="min-h-[36px] self-start text-xs font-semibold text-brass underline-offset-2 hover:underline" data-testid={`${testid}-show`}>Quantities (private)</button>;
  return <table className="w-full text-[11px] text-ink/70" data-testid={testid}><tbody>
    {rows.map((q) => <tr key={q.itemId}><td className="pr-2">{q.itemId}</td><td className="pr-2 text-right font-semibold">{q.quantity}</td><td>{q.basis}</td></tr>)}
  </tbody></table>;
}
