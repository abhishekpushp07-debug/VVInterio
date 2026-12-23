import { useState } from "react";
import { FtIn } from "../FtIn";
import { Plus, X } from "lucide-react";

export const TABS = [["living", "Living"], ["dining", "Dining"], ["living_dining", "Living + Dining"], ["kitchen", "Kitchen"], ["master", "Master bedroom"], ["bedroom", "Bedroom"],
  ["kids", "Kids room"], ["study", "Study"], ["pooja", "Pooja"], ["foyer", "Foyer"], ["balcony", "Balcony"], ["utility", "Utility"], ["bath", "Bath"], ["store", "Store"], ["other", "Other"]];
const NAME = { living_dining: "Living and Dining", kids: "Kids room" };
const BEDS = ["master", "bedroom", "kids"];
export { ftin, join, split } from "../../lib/ftin";
export { FtIn, Num } from "../FtIn";
export const withKeys = (rooms, tag = "r") => { const t = Date.now(); return rooms.map((x, i) => ({ ...x, k: `${tag}-${t}-${i}` })); };
export const roomsBody = (rooms) => rooms.map(({ tab, name, L, W }) => ({ tab, name, L, W }));
export const badRoom = (rooms) => rooms.find((r) => !(r.L >= 2 && r.W >= 2));

function autoName(rooms, tab) {
  const label = NAME[tab] || TABS.find((t) => t[0] === tab)[1];
  if (tab === "bedroom") return `Bedroom ${rooms.filter((r) => BEDS.includes(r.tab)).length + 1}`;
  const n = rooms.filter((r) => r.tab === tab).length;
  return n ? `${label} ${n + 1}` : label;
}

function RoomRow({ r, i, set, remove, prefix }) {
  return <div className="glass flex flex-wrap items-center gap-3 rounded-[20px] p-3" data-testid={`${prefix}-room-${i}`}>
    <input value={r.name} onChange={(e) => set({ ...r, name: e.target.value })} className="glass h-12 w-full min-w-[150px] flex-1 rounded-xl px-3 text-base font-semibold text-ink sm:w-auto" aria-label="Room name" data-testid={`${prefix}-room-${i}-name`} />
    <div className="flex flex-wrap items-center gap-2"><FtIn value={r.L} onChange={(L) => set({ ...r, L })} label="Length" ids={[`${prefix}-room-${i}-lft`, `${prefix}-room-${i}-lin`]} /><span className="px-1 text-ink/50">×</span><FtIn value={r.W} onChange={(W) => set({ ...r, W })} label="Width" ids={[`${prefix}-room-${i}-wft`, `${prefix}-room-${i}-win`]} /></div>
    <button type="button" onClick={remove} className="inline-flex h-11 w-11 items-center justify-center rounded-full text-ink/55 hover:bg-white" aria-label={`Remove ${r.name}`} data-testid={`${prefix}-room-${i}-remove`}><X className="h-4 w-4" /></button>
  </div>;
}

// SIM1 room tabs + ft / in sizes, shared by the flat form, flat plans and "+ Add their home"
export function RoomsEditor({ rooms, onChange, prefix = "sim" }) {
  const add = (tab) => onChange([...rooms, { tab, name: autoName(rooms, tab), L: 0, W: 0, k: `${Date.now()}` }]);
  return <div className="space-y-4">
    <div className="flex flex-wrap gap-2" data-testid={`${prefix}-room-tabs`}>{TABS.map(([k, l]) => <button key={k} type="button" onClick={() => add(k)} data-testid={`${prefix}-tab-${k}`}
      className="glass inline-flex min-h-[44px] items-center gap-1 rounded-full px-4 text-sm font-semibold text-ink transition-transform duration-150 active:scale-95"><Plus className="h-3.5 w-3.5" />{l}</button>)}</div>
    <div className="space-y-3">{rooms.map((r, i) => <RoomRow key={r.k} r={r} i={i} prefix={prefix} set={(x) => onChange(rooms.map((y, j) => (j === i ? x : y)))} remove={() => onChange(rooms.filter((_, j) => j !== i))} />)}
      {!rooms.length && <p className="text-sm text-ink/60" data-testid={`${prefix}-rooms-empty`}>Tap the rooms this home has — each one adds its own size boxes.</p>}</div>
  </div>;
}

// "Use a flat plan": search + grouped by BHK; fills the rooms from a saved plan (still editable)
export function PlanSelect({ plans, value, onPick, testid = "sim-use-plan" }) {
  const [q, setQ] = useState("");
  if (!plans?.length) return null;
  const t = q.toLowerCase().replace(/\s+/g, "");
  const shown = plans.filter((p) => !t || `${p.name}${p.summary}${p.where}${p.bhk || ""}`.toLowerCase().replace(/\s+/g, "").includes(t) || p.id === value);
  const groups = [...new Set(shown.map((p) => p.bhk || "Other"))].sort((a, b) => (parseInt(a, 10) || 99) - (parseInt(b, 10) || 99) || a.localeCompare(b));
  return <div className="text-sm font-semibold text-ink/70"><span>Use a flat plan</span>
    <div className="mt-1 flex flex-wrap gap-2"><input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search plans" className="glass h-12 w-40 rounded-2xl px-3 text-sm font-normal" aria-label="Search flat plans" data-testid={`${testid}-search`} />
      <select value={value || ""} onChange={(e) => { const p = plans.find((x) => x.id === e.target.value); if (p) onPick(p); }} className="glass block h-12 max-w-[300px] rounded-2xl px-3 text-base" aria-label="Use a flat plan" data-testid={testid}>
        <option value="" disabled>{shown.length ? `Choose… (${shown.length})` : "No plan matches"}</option>
        {groups.map((g) => <optgroup key={g} label={g}>{shown.filter((p) => (p.bhk || "Other") === g).map((p) => <option key={p.id} value={p.id}>{p.name} · {p.summary}{p.cus ? "" : ` · ${p.where}`}</option>)}</optgroup>)}</select></div></div>;
}
