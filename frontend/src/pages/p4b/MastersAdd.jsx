import { useCallback, useEffect, useState } from "react";
import { toast } from "sonner";
import { Check, Clapperboard, Plus, X } from "lucide-react";
import { Sheet, SheetContent, SheetHeader, SheetTitle } from "../../components/ui/sheet";
import { api, errMsg } from "../../lib/api";
import { PrimaryButton } from "../../components/glass";
import { TrashButton, canEdit, plural } from "../../components/TrashButton";
import { useAuth } from "../../lib/auth";
import { inp } from "./Societies";
import { MediaPanel } from "../../components/fm1/MediaPanel";
import { PlanManager } from "../../components/meeting/PlanManager";

const expand = (t) => [...new Set(t.split(/[\s,]+/).flatMap((p) => { const m = p.match(/^(\d+)(?:-(\d+))?$/); if (!m) return []; const a = +m[1], z = +(m[2] || m[1]); return z >= a && z - a <= 60 ? Array.from({ length: z - a + 1 }, (_, i) => String(a + i)) : []; }))];

// MAS1 REQ-860/861: add flats to a tower by picking a flat type from the master library (any project), with a mirror flag per flat
export function AddFlatsFromMaster({ s, towers, onDone }) {
  const [f, setF] = useState({ tower: "", floor: "", numbers: "", layout_id: "", mirrored: [] });
  const [q, setQ] = useState("");
  const [types, setTypes] = useState([]);
  const [added, setAdded] = useState([]);
  const [one, setOne] = useState("");
  const { user } = useAuth();
  useEffect(() => { const t = setTimeout(() => api.get("/flat-type-library", { params: { q } }).then((r) => setTypes(r.data.flat_types.slice(0, 30))), 150); return () => clearTimeout(t); }, [q]);
  const nums = expand(f.numbers);
  const pick = types.find((x) => x.id === f.layout_id);
  if (!canEdit(user)) return null;
  const add = async () => {
    try { const r = await api.post(`/towers/${f.tower}/flats`, { layout_id: f.layout_id, floor: f.floor, numbers: f.numbers, mirrored: f.mirrored }); toast.success(r.data.message); setAdded(r.data.flats); setOne(""); setF({ ...f, numbers: "", mirrored: [] }); onDone(); } catch (e) { toast.error(errMsg(e)); }
  };
  return <div className="glass space-y-3 rounded-[26px] p-5" data-testid="add-flats-from-master"><div className="eyebrow">Add flats from the flat-type library</div>
    <div className="grid gap-2 sm:grid-cols-3">
      <select className={inp} value={f.tower} onChange={(e) => setF({ ...f, tower: e.target.value })} aria-label="Tower" data-testid="afm-tower"><option value="">Tower…</option>{towers.map((t) => <option key={t.id} value={t.id}>Tower {t.code}</option>)}</select>
      <input className={inp} value={f.floor} onChange={(e) => setF({ ...f, floor: e.target.value })} placeholder="Floor, e.g. 5" aria-label="Floor" data-testid="afm-floor" />
      <input className={inp} value={f.numbers} onChange={(e) => setF({ ...f, numbers: e.target.value, mirrored: [] })} placeholder="Flat numbers, e.g. 501-504" aria-label="Flat numbers" data-testid="afm-numbers" /></div>
    <input className={`${inp} w-full`} value={q} onChange={(e) => setQ(e.target.value)} placeholder="Find a flat type in the library (any project) — code, name, BHK" aria-label="Find flat type" data-testid="afm-type-search" />
    <div className="flex max-h-40 flex-wrap gap-1.5 overflow-y-auto" data-testid="afm-types">{types.map((x) => <button key={x.id} type="button" onClick={() => setF({ ...f, layout_id: x.id })} data-testid={`afm-type-${x.id}`} data-code={x.code}
      className={`rounded-full px-3 py-1.5 text-xs font-semibold transition-colors ${f.layout_id === x.id ? "droplet-pill text-ink" : "glass text-ink/70"}`}>{x.code} · {x.bhk} · {x.first_used_in}</button>)}</div>
    {nums.length > 0 && <div className="flex flex-wrap items-center gap-2 text-xs" data-testid="afm-mirror"><span className="font-semibold text-ink/60">Mirrored:</span>{nums.map((n) => <label key={n} className="flex items-center gap-1">
      <input type="checkbox" checked={f.mirrored.includes(n)} onChange={(e) => setF({ ...f, mirrored: e.target.checked ? [...f.mirrored, n] : f.mirrored.filter((x) => x !== n) })} data-testid={`afm-mirror-${n}`} />{n}</label>)}</div>}
    <PrimaryButton disabled={!f.tower || !f.floor || !nums.length || !f.layout_id} onClick={add} data-testid="afm-add"><Plus className="h-4 w-4" />Add {nums.length ? plural(nums.length, "flat") : "flats"}{pick ? ` · ${pick.code}` : ""}</PrimaryButton>
    {f.layout_id && <MediaPanel kind="flat_type" targetId={f.layout_id} title={`Films & walkthroughs · ${pick?.code || "this flat type"}`} hint="These play for every flat of this type." testid="afm-media" />}
    {added.length > 0 && <div className="space-y-2" data-testid="afm-added"><div className="text-xs font-semibold text-ink/60">Just added — give one flat its own film or walkthrough:</div>
      <div className="flex flex-wrap gap-1.5">{added.map((x) => <button key={x.id} type="button" onClick={() => setOne(one === x.id ? "" : x.id)} data-testid={`afm-added-${x.label}`}
        className={`rounded-full px-3 py-1.5 text-xs font-semibold transition-colors ${one === x.id ? "droplet-pill text-ink" : "glass text-ink/70"}`}>{x.label}</button>)}</div>
      {one && <PlanManager key={`p-${one}`} unitId={one} title={`Plan of flat ${added.find((x) => x.id === one)?.label} only`} testid="afm-flat-plans" />}
      {one && <MediaPanel key={one} kind="flat" targetId={one} title={`Only flat ${added.find((x) => x.id === one)?.label}`} hint="A tick here wins over the flat type for this flat only." testid="afm-flat-media" />}</div>}
  </div>;
}

function FloorChip({ x, tower, load, may }) {
  const [edit, setEdit] = useState(null);
  const save = async () => {
    if (!edit.trim() || edit.trim().toUpperCase() === x.label) return setEdit(null);
    try { await api.patch(`/floors/${x.id}`, { label: edit }); toast.success(`Floor renamed to ${edit.trim().toUpperCase()}`); setEdit(null); load(); } catch (e) { toast.error(errMsg(e)); }
  };
  if (edit !== null) return <span className="glass flex items-center gap-1 rounded-full py-1 pl-2 pr-1 text-xs" data-testid={`floor-${x.label}`}>
    <input autoFocus value={edit} onChange={(e) => setEdit(e.target.value)} onKeyDown={(e) => { if (e.key === "Enter") save(); if (e.key === "Escape") setEdit(null); }} className="w-16 rounded-lg glass px-2 py-0.5" aria-label={`New label for floor ${x.label}`} data-testid={`floor-edit-input-${x.label}`} />
    <button type="button" onClick={save} aria-label="Save floor label" data-testid={`floor-edit-save-${x.label}`} className="rounded-full p-1 hover:bg-paper-2"><Check className="h-3.5 w-3.5" /></button>
    <button type="button" onClick={() => setEdit(null)} aria-label="Cancel" data-testid={`floor-edit-cancel-${x.label}`} className="rounded-full p-1 hover:bg-paper-2"><X className="h-3.5 w-3.5" /></button></span>;
  return <span className="glass flex items-center gap-1 rounded-full py-1 pl-3 pr-1 text-xs" data-testid={`floor-${x.label}`}>
    {may ? <button type="button" onClick={() => setEdit(x.label)} className="underline-offset-2 hover:underline" data-testid={`floor-edit-${x.label}`}>Floor {x.label}</button> : <span>Floor {x.label}</span>} · {plural(x.flats, "flat")}
    <TrashButton kind="floor" id={x.id} label={`Floor ${x.label} of Tower ${tower.code}`} onDone={load} compact testid={`floor-delete-${x.label}`} /></span>;
}

export function TowerFloors({ tower }) {
  const [rows, setRows] = useState([]);
  const { user } = useAuth();
  const load = useCallback(() => api.get(`/towers/${tower.id}/floors`).then((r) => setRows(r.data.floors)), [tower.id]);
  useEffect(() => { load(); }, [load]);
  if (!rows.length) return null;
  return <div className="flex flex-wrap gap-2" data-testid="tower-floors">{rows.map((x) => <FloorChip key={x.id} x={x} tower={tower} load={load} may={canEdit(user)} />)}</div>;
}

// FM1 REQ-891: a single flat's own films & walkthroughs (override of its flat type / tower / project)
export function FlatMediaButton({ u }) {
  const [open, setOpen] = useState(false);
  const { user } = useAuth();
  if (!canEdit(user)) return null;
  return <>
    <button type="button" onClick={() => setOpen(true)} aria-label={`Films & walkthroughs for ${u.label}`} className="rounded-full p-2 text-ink/60 hover:bg-paper-2 hover:text-ink" data-testid={`flat-media-${u.label}`}><Clapperboard className="h-4 w-4" /></button>
    <Sheet open={open} onOpenChange={setOpen}><SheetContent className="w-full overflow-y-auto sm:max-w-2xl" data-testid={`flat-media-sheet-${u.label}`}>
      <SheetHeader><SheetTitle>Flat {u.label} · plan, films & walkthroughs</SheetTitle></SheetHeader>
      <div className="mt-4 space-y-4">{open && <PlanManager unitId={u.id} title="Plan of this flat only" testid="flat-plans" />}{open && <MediaPanel kind="flat" targetId={u.id} title="Only this flat" hint="A tick here wins over the flat type, tower and project for this flat only." testid="flat-media-panel" />}</div>
    </SheetContent></Sheet>
  </>;
}
