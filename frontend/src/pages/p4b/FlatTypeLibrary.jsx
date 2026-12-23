import { useCallback, useEffect, useState } from "react";
import { toast } from "sonner";
import { Copy, Plus, Search } from "lucide-react";
import { api, errMsg } from "../../lib/api";
import { PageHead, PrimaryButton, QuietButton } from "../../components/glass";
import { StatusPill } from "../../components/kit";
import { TrashButton, canEdit, plural } from "../../components/TrashButton";
import { useAuth } from "../../lib/auth";
import { MediaPanel } from "../../components/fm1/MediaPanel";
import { PlanManager, PlanPicker, plansNote, uploadPlans } from "../../components/meeting/PlanManager";
import { Sheet, SheetContent, SheetHeader, SheetTitle } from "../../components/ui/sheet";
import { AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent, AlertDialogDescription, AlertDialogFooter, AlertDialogHeader, AlertDialogTitle } from "../../components/ui/alert-dialog";
import { FtIn } from "../../components/FtIn";
import { ftin } from "../../lib/ftin";

const inp = "rounded-xl glass px-3 py-2 text-sm";

function Detail({ id, onChanged, close }) {
  const [d, setD] = useState(null);
  const [sizes, setSizes] = useState({});
  const [warn, setWarn] = useState(null);
  const [dup, setDup] = useState(null);
  const { user } = useAuth();
  const may = canEdit(user);
  const load = useCallback(() => api.get(`/flat-type-library/${id}`).then((r) => { setD(r.data); setSizes({}); }), [id]);
  useEffect(() => { load(); }, [load]);
  if (!d) return <div className="h-60 lg-skeleton rounded-2xl" />;
  const body = (confirm) => ({ sizes: Object.entries(sizes).map(([room_id, v]) => ({ room_id, ...v })), confirm });
  const check = async () => { try { const r = await api.patch(`/flat-type-library/${id}/rooms`, body(false)); setWarn(r.data.warning); } catch (e) { toast.error(errMsg(e)); } };
  const save = async () => { try { const r = await api.patch(`/flat-type-library/${id}/rooms`, body(true)); toast.success(r.data.message); setWarn(null); load(); onChanged(); } catch (e) { toast.error(errMsg(e)); } };
  const copy = async () => { try { const r = await api.post(`/flat-type-library/${id}/duplicate`, dup); toast.success(`${r.data.code} created as a new flat type`); setDup(null); onChanged(); } catch (e) { toast.error(errMsg(e)); } };
  const set = (rid, k, v) => setSizes((s) => ({ ...s, [rid]: { ...(s[rid] || { L: d.rooms.find((x) => x.id === rid).L, W: d.rooms.find((x) => x.id === rid).W }), [k]: Number(v) } }));
  return <div className="space-y-5" data-testid="flat-type-detail">
    <div className="text-sm text-ink/60">{d.bhk} · {d.carpet_sqft} sq ft carpet · plan revision {d.rev} · first used in <b>{d.first_used_in}</b></div>
    <div className="glass rounded-2xl p-4" data-testid="flat-type-usage"><div className="eyebrow">Used by {plural(d.usage.flats, "flat")} in {plural(d.usage.projects, "project")}</div>
      {d.usage.list.map((x) => <div key={`${x.project_id}-${x.tower}`} className="mt-1 text-sm"><b>{x.project}</b> · Tower {x.tower}: {x.flats.join(", ")}</div>)}</div>
    <div className="space-y-1" data-testid="flat-type-rooms"><div className="eyebrow">Rooms (ft + in)</div>
      {d.rooms.map((r) => <div key={r.id} className="flex flex-wrap items-center gap-2 text-sm"><span className="flex-1">{r.name}</span>
        {may ? <FtIn value={Number(sizes[r.id]?.L ?? r.L)} onChange={(x) => set(r.id, "L", x)} label={`${r.name} length`} ids={[`room-L-${r.id}`, `room-L-in-${r.id}`]} /> : <span data-testid={`room-L-${r.id}`}>{ftin(r.L)}</span>}×
        {may ? <FtIn value={Number(sizes[r.id]?.W ?? r.W)} onChange={(x) => set(r.id, "W", x)} label={`${r.name} width`} ids={[`room-W-${r.id}`, `room-W-in-${r.id}`]} /> : <span data-testid={`room-W-${r.id}`}>{ftin(r.W)}</span>}</div>)}
      {may && <PrimaryButton disabled={!Object.keys(sizes).length} onClick={check} data-testid="flat-type-save-sizes">Save room sizes</PrimaryButton>}</div>
    {may && <div className="flex flex-wrap gap-2">
      <QuietButton onClick={() => setDup({ code: `${d.code}-B`, name: `${d.name} (copy)` })} data-testid="flat-type-duplicate"><Copy className="h-4 w-4" />Duplicate as new type</QuietButton>
      <TrashButton kind="flat_type" id={d.id} label={d.code} onDone={() => { onChanged(); close(); }} testid="flat-type-delete" /></div>}
    {dup && <div className="glass space-y-2 rounded-2xl p-4" data-testid="flat-type-dup-form">
      <input className={`${inp} w-full`} value={dup.code} onChange={(e) => setDup({ ...dup, code: e.target.value })} aria-label="New code" data-testid="dup-code" />
      <input className={`${inp} w-full`} value={dup.name} onChange={(e) => setDup({ ...dup, name: e.target.value })} aria-label="New name" data-testid="dup-name" />
      <PrimaryButton onClick={copy} data-testid="dup-save">Create copy</PrimaryButton></div>}
    {may && <PlanManager layoutId={d.id} testid="flat-type-plans" />}
    {may && <MediaPanel kind="flat_type" targetId={d.id} hint="Ticked items play in meetings for every flat of this type, in every project (a single flat can override)." testid="flat-type-media" />}
    <AlertDialog open={!!warn} onOpenChange={(o) => !o && setWarn(null)}><AlertDialogContent data-testid="flat-type-warning"><AlertDialogHeader><AlertDialogTitle>{warn}</AlertDialogTitle>
      <AlertDialogDescription>The change is saved as a new plan revision. Flats keep their current revision and chosen designs are not touched; new flats and fitted options use the new sizes.</AlertDialogDescription></AlertDialogHeader>
      <AlertDialogFooter><AlertDialogCancel>Cancel</AlertDialogCancel><AlertDialogAction onClick={save} data-testid="flat-type-warning-confirm">Save new revision</AlertDialogAction></AlertDialogFooter></AlertDialogContent></AlertDialog>
  </div>;
}

function NewType({ onDone }) {
  const [areas, setAreas] = useState([]);
  const [f, setF] = useState({ code: "", name: "", bhk: "2 BHK", carpet_sqft: 750, rooms: [{ name: "", area_type: "living", L: 14, W: 11 }] });
  useEffect(() => { api.get("/area-types").then((r) => setAreas(r.data.area_types)); }, []);
  const room = (i, k, v) => setF({ ...f, rooms: f.rooms.map((r, j) => (j === i ? { ...r, [k]: k === "L" || k === "W" ? Number(v) : v } : r)) });
  const [pl, setPl] = useState(null);
  const save = async () => {
    try {
      const r = await api.post("/flat-type-library", f);
      const res = pl ? await uploadPlans({ layoutId: r.data.id, ...pl }) : { n: 0, failed: [] };
      if (res.failed.length) toast.warning(`${r.data.code} added to the library · ${plansNote(res)}`, { duration: 9000 });
      else toast.success(`${r.data.code} added to the library${plansNote(res)}`);
      onDone();
    } catch (e) { toast.error(errMsg(e)); }
  };
  return <div className="glass grid gap-2 rounded-[26px] p-5 sm:grid-cols-4" data-testid="new-flat-type-form">
    <input className={inp} value={f.code} onChange={(e) => setF({ ...f, code: e.target.value })} placeholder="Code, e.g. 3BHK-L" aria-label="Code" data-testid="nft-code" />
    <input className={inp} value={f.name} onChange={(e) => setF({ ...f, name: e.target.value })} placeholder="Name" aria-label="Name" data-testid="nft-name" />
    <select className={inp} value={f.bhk} onChange={(e) => setF({ ...f, bhk: e.target.value })} aria-label="BHK" data-testid="nft-bhk">{["1 BHK", "2 BHK", "2.5 BHK", "3 BHK", "3.5 BHK", "4 BHK", "5 BHK", "Villa", "Office"].map((x) => <option key={x}>{x}</option>)}</select>
    <input type="number" className={inp} value={f.carpet_sqft} onChange={(e) => setF({ ...f, carpet_sqft: Number(e.target.value) })} aria-label="Carpet sq ft" data-testid="nft-carpet" />
    {f.rooms.map((r, i) => <div key={i} className="col-span-full grid grid-cols-[1fr_1fr_80px_80px] gap-2">
      <select className={inp} value={r.area_type} onChange={(e) => room(i, "area_type", e.target.value)} aria-label="Area type" data-testid={`nft-room-type-${i}`}>{areas.map((a) => <option key={a.code} value={a.code}>{a.name}</option>)}</select>
      <input className={inp} value={r.name} onChange={(e) => room(i, "name", e.target.value)} placeholder="Room name (optional)" aria-label="Room name" data-testid={`nft-room-name-${i}`} />
      <input type="number" className={inp} value={r.L} onChange={(e) => room(i, "L", e.target.value)} aria-label="Length ft" data-testid={`nft-room-L-${i}`} />
      <input type="number" className={inp} value={r.W} onChange={(e) => room(i, "W", e.target.value)} aria-label="Width ft" data-testid={`nft-room-W-${i}`} /></div>)}
    <PlanPicker value={pl} onChange={setPl} testid="nft-plans" />
    <div className="col-span-full flex gap-2"><button type="button" onClick={() => setF({ ...f, rooms: [...f.rooms, { name: "", area_type: "bedroom", L: 11, W: 10 }] })} data-testid="nft-add-room"
        className="flex items-center gap-1.5 rounded-full border border-ink/25 bg-white px-4 py-2 text-sm font-semibold text-ink transition-colors hover:bg-paper-2"><Plus className="h-4 w-4" />Add room</button>
      <PrimaryButton onClick={save} data-testid="nft-save">Add to library</PrimaryButton></div>
  </div>;
}

export default function FlatTypeLibrary() {
  const [q, setQ] = useState("");
  const [bhk, setBhk] = useState("");
  const [d, setD] = useState(null);
  const [open, setOpen] = useState(null);
  const [adding, setAdding] = useState(false);
  const [tests, setTests] = useState(false);
  const { user } = useAuth();
  const load = useCallback(() => api.get("/flat-type-library", { params: { q, bhk } }).then((r) => setD(r.data)).catch((e) => toast.error(errMsg(e))), [q, bhk]);
  const rows = (d?.flat_types || []).filter((x) => tests || !x.test_only);
  useEffect(() => { const t = setTimeout(load, 150); return () => clearTimeout(t); }, [load]);
  return <div className="space-y-6" data-testid="flat-type-library">
    <PageHead eyebrow="Masters" title="Flat-type library" testid="flat-type-library-title">{canEdit(user) && <PrimaryButton onClick={() => setAdding(!adding)} data-testid="new-flat-type-btn"><Plus className="h-4 w-4" />New flat type</PrimaryButton>}</PageHead>
    {adding && <NewType onDone={() => { setAdding(false); load(); }} />}
    <div className="grid gap-2 sm:grid-cols-[1fr_200px]"><div className="glass flex h-11 items-center gap-2 rounded-full px-4"><Search className="h-4 w-4 text-ink/40" /><input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search name, code, BHK, area or project" className="flex-1 bg-transparent text-sm outline-none" aria-label="Search flat types" data-testid="ftl-search" /></div>
      <select value={bhk} onChange={(e) => setBhk(e.target.value)} className="glass h-11 rounded-full px-3 text-sm" aria-label="BHK" data-testid="ftl-bhk"><option value="">Any BHK</option>{d?.bhks.map((x) => <option key={x}>{x}</option>)}</select></div>
    <div className="flex flex-wrap items-center gap-4 text-xs text-ink/55"><span data-testid="ftl-count">{d ? plural(rows.length, "flat type") : "…"}</span>
      <label className="flex items-center gap-1.5"><input type="checkbox" checked={tests} onChange={(e) => setTests(e.target.checked)} data-testid="ftl-show-tests" />Show test types</label></div>
    <div className="glass overflow-x-auto rounded-[26px]"><table className="w-full min-w-[640px] text-sm"><thead className="bg-paper-2 text-left text-[11px] uppercase tracking-[0.14em] text-ink/55"><tr><th className="p-3">Code · name</th><th className="p-3">BHK</th><th className="p-3">Carpet</th><th className="p-3">First used in</th><th className="p-3">Used by</th></tr></thead>
      <tbody>{rows.map((x) => <tr key={x.id} onClick={() => setOpen(x)} className="cursor-pointer border-t border-sand transition-colors hover:bg-white/70" data-testid={`ftl-row-${x.id}`} data-code={x.code}>
        <td className="p-3"><b>{x.code}</b> · {x.name}</td><td className="p-3">{x.bhk}</td><td className="p-3">{x.carpet_sqft} sq ft</td><td className="p-3 text-ink/70">{x.first_used_in}</td>
        <td className="p-3">{x.usage.flats ? `${plural(x.usage.flats, "flat")} · ${plural(x.usage.projects, "project")}` : <StatusPill tone="ink">Not used yet</StatusPill>}</td></tr>)}</tbody></table></div>
    <Sheet open={!!open} onOpenChange={(o) => !o && setOpen(null)}><SheetContent side="right" className="w-full overflow-y-auto sm:max-w-xl" data-testid="ftl-sheet">
      <SheetHeader><SheetTitle>{open?.code} · {open?.name}</SheetTitle></SheetHeader>{open && <div className="mt-4"><Detail key={open.id} id={open.id} onChanged={load} close={() => setOpen(null)} /></div>}</SheetContent></Sheet>
  </div>;
}
