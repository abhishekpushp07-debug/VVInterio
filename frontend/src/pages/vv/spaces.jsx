import { useState } from "react";
import { ArrowDown, ArrowUp, Plus, Trash2 } from "lucide-react";
import { toast } from "sonner";
import { api, errMsg } from "../../lib/api";
import { VvButton, VvQuiet, cx } from "./kit";
import { FtIn } from "../../components/FtIn";
import { asFt, ftin } from "../../lib/ftin";

const FT = 0.3048;
// MEAS1: typed in ft + in, saved as decimal ft; an old metre row shows converted and becomes ft only when edited
const toFt = (s, patch) => ({ size_l: asFt(s.size_l, s.unit), size_w: asFt(s.size_w, s.unit), ...patch, unit: "ft" });
export const bothUnits = (s) => {
  if (!s.size_l || !s.size_w) return "";
  const [l, w] = s.unit === "m" ? [s.size_l / FT, s.size_w / FT] : [s.size_l, s.size_w];
  return `${ftin(l)} × ${ftin(w)} · ${(l * FT).toFixed(2)} × ${(w * FT).toFixed(2)} m`;
};

function Suggest({ suggestions, onAdd }) {
  const [on, setOn] = useState(new Set())  /* FIX1: suggestions start outlined (not added) */;
  const [extra, setExtra] = useState("");
  const [more, setMore] = useState([]);
  const flip = (n) => setOn((s) => { const x = new Set(s); x.has(n) ? x.delete(n) : x.add(n); return x; });
  return <div className="vv-rise space-y-4" data-testid="vv-space-suggest">
    <div className="flex flex-wrap gap-2">
      {[...suggestions, ...more].map((n) => <button key={n} type="button" onClick={() => flip(n)} data-on={on.has(n)} className="vv-chip rounded-full px-4 py-2 text-sm font-semibold" data-testid={`vv-space-chip-${n}`}>{n}</button>)}
    </div>
    <form className="flex gap-2" onSubmit={(e) => { e.preventDefault(); const n = extra.trim(); if (n && !more.includes(n)) { setMore([...more, n]); setOn((s) => new Set(s).add(n)); } setExtra(""); }}>
      <input value={extra} onChange={(e) => setExtra(e.target.value)} placeholder="Add another" maxLength={40} className="glass min-h-[44px] w-48 rounded-2xl px-4 text-sm text-ink" data-testid="vv-space-another" />
      <VvQuiet type="submit" data-testid="vv-space-another-add"><Plus className="h-4 w-4" />Add</VvQuiet>
    </form>
    <VvButton onClick={() => onAdd([...suggestions, ...more].filter((n) => on.has(n)))} disabled={!on.size} data-testid="vv-space-suggest-save">Add {on.size} space{on.size === 1 ? "" : "s"}</VvButton>
  </div>;
}

function Row({ s, i, n, canEdit, set, move, drop }) {
  return <li className="flex flex-wrap items-center gap-3 px-5 py-3" data-testid={`vv-space-${i}`}>
    {canEdit ? <input value={s.name} onChange={(e) => set({ name: e.target.value })} maxLength={40} className="min-h-[40px] w-44 rounded-xl border border-forest/10 bg-white/80 px-3 text-sm font-semibold text-ink" data-testid={`vv-space-name-${i}`} />
      : <span className="w-44 text-sm font-semibold">{s.name}</span>}
    {canEdit ? <span className="flex flex-wrap items-center gap-1.5 text-sm text-ink/60">
      <FtIn value={asFt(s.size_l, s.unit)} onChange={(v) => set(toFt(s, { size_l: v === "" ? null : v }))} label="Length" ids={[`vv-space-l-${i}`, `vv-space-l-in-${i}`]} />×
      <FtIn value={asFt(s.size_w, s.unit)} onChange={(v) => set(toFt(s, { size_w: v === "" ? null : v }))} label="Width" ids={[`vv-space-w-${i}`, `vv-space-w-in-${i}`]} />
    </span> : null}
    <span className="text-xs text-ink/55" data-testid={`vv-space-size-${i}`}>{bothUnits(s)}</span>
    {canEdit && <span className="ml-auto flex items-center gap-1">
      <button type="button" disabled={!i} onClick={() => move(-1)} className="rounded-full p-2 hover:bg-white disabled:opacity-30" aria-label="Move up" data-testid={`vv-space-up-${i}`}><ArrowUp className="h-4 w-4" /></button>
      <button type="button" disabled={i === n - 1} onClick={() => move(1)} className="rounded-full p-2 hover:bg-white disabled:opacity-30" aria-label="Move down" data-testid={`vv-space-down-${i}`}><ArrowDown className="h-4 w-4" /></button>
      <button type="button" onClick={drop} className="rounded-full p-2 hover:bg-white" aria-label="Remove" data-testid={`vv-space-remove-${i}`}><Trash2 className="h-4 w-4" /></button>
    </span>}
  </li>;
}

export function Spaces({ m, onSaved }) {
  const [rows, setRows] = useState(m.spaces);
  const [adding, setAdding] = useState(!m.spaces.length && m.can_edit);
  const [dirty, setDirty] = useState(false);
  const save = async (list) => {
    try { const r = await api.put(`/vv/models/${m.id}/spaces`, { spaces: list.map(({ id, name, size_l, size_w, unit }) => ({ id, name, size_l, size_w, unit: unit || "ft" })) }); setRows(r.data.spaces); setDirty(false); setAdding(false); onSaved(r.data); toast.success("Spaces saved"); }
    catch (e) { toast.error(errMsg(e)); }
  };
  const edit = (list) => { setRows(list); setDirty(true); };
  const left = m.suggestions.filter((n) => !rows.some((r) => r.name.toLowerCase() === n.toLowerCase()));
  return <section id="vv-target-spaces" className="glass rounded-[24px] p-6" data-testid="vv-spaces">
    <div className="mb-4 flex items-center justify-between gap-3"><h2 className="text-base font-semibold md:text-lg">Spaces <span className="text-sm font-normal text-ink/45">{rows.length}</span></h2>
      {m.can_edit && !adding && <VvQuiet onClick={() => setAdding(true)} data-testid="vv-space-add-btn"><Plus className="h-4 w-4" />Add spaces</VvQuiet>}</div>
    {adding && <Suggest suggestions={left} onAdd={(names) => save([...rows, ...names.map((name) => ({ name, unit: "ft" }))])} />}
    {!!rows.length && <ul className="mt-2 divide-y divide-forest/10 rounded-2xl bg-white/40">
      {rows.map((s, i) => <Row key={s.id || s.name} s={s} i={i} n={rows.length} canEdit={m.can_edit}
        set={(p) => edit(rows.map((x, j) => (j === i ? { ...x, ...p } : x)))}
        move={(d) => { const x = [...rows]; [x[i], x[i + d]] = [x[i + d], x[i]]; edit(x); }}
        drop={() => edit(rows.filter((_, j) => j !== i))} />)}
    </ul>}
    {dirty && <VvButton className="mt-4" onClick={() => save(rows)} data-testid="vv-spaces-save">Save spaces</VvButton>}
  </section>;
}
