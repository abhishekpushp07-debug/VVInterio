import { useCallback, useEffect, useState } from "react";
import { toast } from "sonner";
import { Plus, Trash2 } from "lucide-react";
import { api, errMsg } from "../../lib/api";
import { Chip, PageHead, PrimaryButton, QuietButton } from "../../components/glass";
import { DateField, ddmm } from "../../components/DateField";

const field = "glass h-11 min-w-0 rounded-xl px-3 text-sm";
const DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
const BLANK = { name: "", address: "", city: "", hours: [...Array(6).fill({ open: "10:00", close: "19:00" }), null], holidays: [], rooms: [], active: true };

function Durations() {
  const [d, setD] = useState(null);
  useEffect(() => { api.get("/visit-settings").then((r) => setD(r.data.durations)); }, []);
  if (!d) return null;
  const save = async () => { try { setD((await api.put("/visit-settings", d)).data.durations); toast.success("Durations saved"); } catch (e) { toast.error(errMsg(e)); } };
  return (
    <section className="glass space-y-3 rounded-3xl p-5" data-testid="durations-form"><h2 className="display text-2xl">Visit durations (minutes)</h2>
      <div className="flex flex-wrap gap-3">{["showroom", "site", "video"].map((k) => <label key={k} className="text-xs font-semibold capitalize text-ink/60">{k}<input type="number" step="15" min="15" max="240" value={d[k]} onChange={(e) => setD({ ...d, [k]: Number(e.target.value) })} className={`${field} mt-1 block w-28`} data-testid={`duration-${k}`} /></label>)}</div>
      <QuietButton onClick={save} data-testid="durations-save">Save durations</QuietButton>
    </section>
  );
}

function Hours({ hours, set, a = "open", z = "close", testid }) {
  return (
    <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-4" data-testid={testid}>{hours.map((h, i) => (
      <div key={DAYS[i]} className="flex items-center gap-2 rounded-xl bg-white/60 px-2 py-1 text-sm">
        <label className="flex w-16 items-center gap-1 font-semibold"><input type="checkbox" checked={!!h} onChange={(e) => set(hours.map((x, j) => (j === i ? (e.target.checked ? { [a]: "10:00", [z]: "19:00" } : null) : x)))} data-testid={`${testid}-${i}-on`} />{DAYS[i]}</label>
        {h ? <><input type="time" value={h[a]} onChange={(e) => set(hours.map((x, j) => (j === i ? { ...x, [a]: e.target.value } : x)))} className="h-10 rounded-lg bg-white px-1" aria-label={`${DAYS[i]} from`} data-testid={`${testid}-${i}-from`} />
          <input type="time" value={h[z]} onChange={(e) => set(hours.map((x, j) => (j === i ? { ...x, [z]: e.target.value } : x)))} className="h-10 rounded-lg bg-white px-1" aria-label={`${DAYS[i]} to`} data-testid={`${testid}-${i}-to`} /></>
          : <span className="text-ink/45">Closed</span>}
      </div>))}</div>
  );
}

function DateList({ items, set, add, label, testid }) {
  const [x, setX] = useState(add);
  return (
    <div className="space-y-2" data-testid={testid}>
      <div className="flex flex-wrap gap-2">{items.map((h, i) => <Chip key={i} tone="line">{h.date ? ddmm(h.date) : `${ddmm(h.from)} → ${ddmm(h.to)}`} · {h.label || h.note}<button type="button" onClick={() => set(items.filter((_, j) => j !== i))} aria-label="Remove" data-testid={`${testid}-remove-${i}`}><Trash2 className="h-3 w-3" /></button></Chip>)}</div>
      <div className="flex flex-wrap gap-2">{Object.keys(add).map((k) => (k === "label" || k === "note"
        ? <input key={k} value={x[k]} onChange={(e) => setX({ ...x, [k]: e.target.value })} placeholder={k} aria-label={`${label} ${k}`} className={field} data-testid={`${testid}-${k}`} />
        : <DateField key={k} value={x[k]} onChange={(v) => setX({ ...x, [k]: v })} label={`${label} ${k}`} testid={`${testid}-${k}`} />))}
        <QuietButton onClick={() => { set([...items, x]); setX(add); }} data-testid={`${testid}-add`}><Plus className="h-4 w-4" />{label}</QuietButton></div>
    </div>
  );
}

function BranchEditor({ b, done }) {
  const [x, setX] = useState(b);
  useEffect(() => setX(b), [b]);
  const save = async () => { try { if (x.id) await api.put(`/branches/${x.id}`, x); else await api.post("/branches", x); toast.success("Branch saved"); done(); } catch (e) { toast.error(errMsg(e)); } };
  return (
    <section className="glass space-y-4 rounded-3xl p-5" data-testid="branch-editor">
      <div className="flex flex-wrap items-center gap-2"><h2 className="display text-2xl">{x.id ? x.name : "New branch"}</h2>{x.test && <Chip tone="brass">TEST — replace with your real branch</Chip>}</div>
      <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-4">{[["name", "Branch name"], ["address", "Address"], ["city", "City"], ["map_url", "Map link (https://)"]].map(([k, ph]) => <input key={k} value={x[k] || ""} onChange={(e) => setX({ ...x, [k]: e.target.value })} placeholder={ph} aria-label={ph} className={field} data-testid={`branch-${k}`} />)}</div>
      <h3 className="text-sm font-semibold">Business hours</h3><Hours hours={x.hours} set={(hours) => setX({ ...x, hours })} testid="branch-hours" />
      <h3 className="text-sm font-semibold">Holidays (no visits; also pause the call-back timer)</h3>
      <DateList items={x.holidays} set={(holidays) => setX({ ...x, holidays })} add={{ date: "", label: "" }} label="Holiday" testid="branch-holidays" />
      <h3 className="text-sm font-semibold">Meeting rooms</h3>
      <div className="flex flex-wrap gap-2" data-testid="branch-rooms">{x.rooms.map((r, i) => <div key={r.id || i} className="flex items-center gap-1"><input value={r.name} onChange={(e) => setX({ ...x, rooms: x.rooms.map((y, j) => (j === i ? { ...y, name: e.target.value } : y)) })} aria-label="Room name" className={field} data-testid={`branch-room-${i}`} />
        <button type="button" onClick={() => setX({ ...x, rooms: x.rooms.filter((_, j) => j !== i) })} aria-label="Remove room" className="h-11 w-11 rounded-xl text-red-800 hover:bg-white/60"><Trash2 className="mx-auto h-4 w-4" /></button></div>)}
        <QuietButton onClick={() => setX({ ...x, rooms: [...x.rooms, { name: `Meeting room ${x.rooms.length + 1}` }] })} data-testid="branch-room-add"><Plus className="h-4 w-4" />Room</QuietButton></div>
      <PrimaryButton onClick={save} data-testid="branch-save">Save branch</PrimaryButton>
    </section>
  );
}

function Person({ p, branches, done }) {
  const [x, setX] = useState({ branch_id: p.branch_id || branches[0]?.id, weekly: p.weekly, leave: p.leave });
  const save = async () => { try { await api.put(`/availability/${p.user_id}`, x); toast.success(`${p.name}: availability saved`); done(); } catch (e) { toast.error(errMsg(e)); } };
  return (
    <div className="space-y-3 rounded-3xl border border-sand bg-white/60 p-4" data-testid={`avail-${p.user_id}`}>
      <div className="flex flex-wrap items-center gap-2"><b>{p.name}</b><Chip tone="soft">{p.role}</Chip>{p.test && <Chip tone="brass">TEST</Chip>}
        <select value={x.branch_id} onChange={(e) => setX({ ...x, branch_id: e.target.value })} className={field} aria-label="Branch" data-testid={`avail-branch-${p.user_id}`}>{branches.map((b) => <option key={b.id} value={b.id}>{b.name}</option>)}</select></div>
      <Hours hours={x.weekly} set={(weekly) => setX({ ...x, weekly })} a="from" z="to" testid={`avail-week-${p.user_id}`} />
      <DateList items={x.leave} set={(leave) => setX({ ...x, leave })} add={{ from: "", to: "", note: "" }} label="Leave" testid={`avail-leave-${p.user_id}`} />
      <QuietButton onClick={save} data-testid={`avail-save-${p.user_id}`}>Save availability</QuietButton>
    </div>
  );
}

export default function Branches() {
  const [br, setBr] = useState(null);
  const [sel, setSel] = useState(null);
  const [people, setPeople] = useState([]);
  const load = useCallback(() => { api.get("/branches").then((r) => { setBr(r.data.branches); setSel((s) => s ?? r.data.branches[0]?.id ?? "new"); }); api.get("/availability").then((r) => setPeople(r.data.people)); }, []);
  useEffect(() => { load(); }, [load]);
  if (!br) return <div className="h-96 animate-pulse rounded-3xl bg-paper-2" />;
  const b = sel === "new" ? BLANK : br.find((x) => x.id === sel) || BLANK;
  return (
    <div className="space-y-8" data-testid="branches-page">
      <PageHead eyebrow="Studio" title="Branches & visits" testid="branches-title">
        <select value={sel || ""} onChange={(e) => setSel(e.target.value)} className={field} aria-label="Branch" data-testid="branch-select">{br.map((x) => <option key={x.id} value={x.id}>{x.name}</option>)}<option value="new">+ New branch</option></select>
      </PageHead>
      <Durations />
      <BranchEditor b={b} done={load} />
      <section className="space-y-3"><h2 className="display text-2xl">Consultant availability & leave</h2>{people.map((p) => <Person key={p.user_id} p={p} branches={br} done={load} />)}</section>
    </div>
  );
}
