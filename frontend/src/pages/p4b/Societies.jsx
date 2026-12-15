import { useState } from "react";
import { PlanPicker, plansNote, uploadPlans } from "../../components/meeting/PlanManager";
import { Link } from "react-router-dom";
import { toast } from "sonner";
import { api, errMsg } from "../../lib/api";
import { PrimaryButton, QuietButton } from "../../components/glass";

export const inp = "glass h-11 rounded-xl px-3 text-sm";
export const run = async (fn, ok) => { try { const r = await fn(); if (ok) toast.success(typeof ok === "function" ? ok(r) : ok); return r; } catch (e) { toast.error(errMsg(e)); return null; } };
export const sqft = (n) => (n ? `${Number(n).toLocaleString("en-IN")} sq ft` : "—");

export function NewFlatType({ s, areas, onDone }) {
  const blank = { name: "", area_type: "living", L: 14, W: 12 };
  const [v, setV] = useState({ code: "", name: "", bhk: "3 BHK", carpet_sqft: 1400, super_sqft: "", rooms: [{ ...blank }] });
  const setRoom = (i, k, x) => setV({ ...v, rooms: v.rooms.map((r, j) => (j === i ? { ...r, [k]: x } : r)) });
  const [pl, setPl] = useState(null);
  const save = () => run(() => api.post(`/societies/${s.id}/flat-types`, { ...v, carpet_sqft: Number(v.carpet_sqft), super_sqft: v.super_sqft ? Number(v.super_sqft) : null, rooms: v.rooms.map((r) => ({ ...r, name: r.name || areas.find((a) => a.code === r.area_type)?.name, L: Number(r.L), W: Number(r.W) })) }), "Flat type created").then(async (r) => { if (!r) return; if (pl && (pl.plan2d || pl.views3d.length)) { const res = await uploadPlans({ layoutId: r.data.id, ...pl }); if (res.failed.length) toast.warning(plansNote(res), { duration: 9000 }); } onDone(r.data); });
  return <div className="glass space-y-3 rounded-[26px] p-5" data-testid="new-flat-type-form">
    <div className="eyebrow">New flat type in {s.name}</div>
    <div className="grid gap-2 sm:grid-cols-6">
      <input className={inp} placeholder="Code e.g. 3C" value={v.code} onChange={(e) => setV({ ...v, code: e.target.value })} aria-label="Flat type code" data-testid="ft-code-input" />
      <input className={`${inp} sm:col-span-2`} placeholder="Name e.g. 3 BHK Type C" value={v.name} onChange={(e) => setV({ ...v, name: e.target.value })} aria-label="Flat type name" data-testid="ft-name-input" />
      <input className={inp} placeholder="BHK" value={v.bhk} onChange={(e) => setV({ ...v, bhk: e.target.value })} aria-label="BHK" data-testid="ft-bhk-input" />
      <input className={inp} placeholder="Facing e.g. East" value={v.facing || ""} onChange={(e) => setV({ ...v, facing: e.target.value })} aria-label="Facing" data-testid="ft-facing-input" />
      <input type="number" className={inp} placeholder="Carpet sq ft" value={v.carpet_sqft} onChange={(e) => setV({ ...v, carpet_sqft: e.target.value })} aria-label="Carpet area" data-testid="ft-carpet-input" />
    </div>
    <div className="space-y-2">{v.rooms.map((r, i) => <div key={i} className="grid gap-2 sm:grid-cols-[1fr_1fr_80px_80px_auto]" data-testid={`ft-room-row-${i}`}>
      <select className={inp} value={r.area_type} onChange={(e) => setRoom(i, "area_type", e.target.value)} aria-label="Area type" data-testid={`ft-room-area-${i}`}>{areas.map((a) => <option key={a.code} value={a.code}>{a.name}</option>)}</select>
      <input className={inp} placeholder="Room name (optional)" value={r.name} onChange={(e) => setRoom(i, "name", e.target.value)} aria-label="Room name" data-testid={`ft-room-name-${i}`} />
      <input type="number" className={inp} value={r.L} onChange={(e) => setRoom(i, "L", e.target.value)} aria-label="Length ft" data-testid={`ft-room-l-${i}`} />
      <input type="number" className={inp} value={r.W} onChange={(e) => setRoom(i, "W", e.target.value)} aria-label="Width ft" data-testid={`ft-room-w-${i}`} />
      <QuietButton onClick={() => setV({ ...v, rooms: v.rooms.filter((_, j) => j !== i) })} disabled={v.rooms.length < 2} data-testid={`ft-room-remove-${i}`}>Remove</QuietButton></div>)}</div>
    <PlanPicker value={pl} onChange={setPl} testid="ft-plans" />
    <div className="flex gap-2"><QuietButton onClick={() => setV({ ...v, rooms: [...v.rooms, { ...blank, area_type: "bedroom", L: 12, W: 11 }] })} data-testid="ft-add-room-btn">Add room</QuietButton><PrimaryButton onClick={save} disabled={!v.code || !v.name} data-testid="ft-save-btn">Create flat type</PrimaryButton></div>
  </div>;
}

export function FlatTypes({ s, areas, onDone }) {
  const [open, setOpen] = useState(false);
  return <div className="space-y-4">
    <div className="overflow-x-auto rounded-3xl glass"><table className="w-full min-w-[720px] text-sm" data-testid="flat-type-table">
      <thead className="bg-paper-2 text-left text-[11px] uppercase tracking-[0.14em] text-ink/55"><tr><th className="p-3">Code</th><th className="p-3">Name</th><th className="p-3">BHK</th><th className="p-3">Carpet</th><th className="p-3">Super built-up</th><th className="p-3">Rooms</th><th className="p-3">Flats</th><th className="p-3">Blocks</th></tr></thead>
      <tbody>{s.flat_types.map((f) => <tr key={f.id} className="border-t border-sand" data-testid={`ft-row-${f.code}`}><td className="p-3"><Link to={`/flat-types/${f.id}`} className="font-mono font-semibold text-forest underline" data-testid={`ft-link-${f.code}`}>{f.code}</Link></td>
        <td className="p-3">{f.name}</td><td className="p-3">{f.bhk}</td><td className="p-3">{sqft(f.carpet_sqft)}</td><td className="p-3">{sqft(f.super_sqft)}</td><td className="p-3">{f.rooms}</td><td className="p-3 font-semibold" data-testid={`ft-count-${f.code}`}>{f.flat_count}</td><td className="p-3 text-xs">{f.blocks.join(" ")}</td></tr>)}</tbody>
    </table></div>
    {open ? <NewFlatType s={s} areas={areas} onDone={(f) => { setOpen(false); onDone(); window.location.assign(`/flat-types/${f.id}`); }} /> : <QuietButton onClick={() => setOpen(true)} data-testid="new-flat-type-btn">New flat type</QuietButton>}
  </div>;
}

