import { useCallback, useEffect, useState } from "react";
import { Copy, Pencil, Plus, Search, Trash2 } from "lucide-react";
import { toast } from "sonner";
import { api, errMsg } from "../../lib/api";
import { LgBubbles } from "../../components/kit";
import { PageHead, PrimaryButton, QuietButton } from "../../components/glass";
import { RoomsEditor, badRoom, ftin, roomsBody, withKeys } from "../../components/sim/RoomsEditor";
import { archive } from "../../components/sim/Uploads";
import { useAuth } from "../../lib/auth";

function PlanForm({ plan, onDone, onCancel }) {
  const [name, setName] = useState(plan?.name || "");
  const [rooms, setRooms] = useState(plan ? withKeys(plan.rooms, plan.id) : []);
  const [busy, setBusy] = useState(false);
  const save = async () => {
    if (!name.trim()) return toast.error("Name the plan, e.g. 3 BHK Type 1");
    if (!rooms.length) return toast.error("Tap a room to add it");
    const bad = badRoom(rooms);
    if (bad) return toast.error(`Enter the size of ${bad.name}`);
    setBusy(true);
    try { const body = { name: name.trim(), rooms: roomsBody(rooms) }; const r = plan ? await api.put(`/cus/plans/${plan.id}`, body) : await api.post("/cus/plans", body); toast.success(r.data.message); onDone(); }
    catch (e) { toast.error(errMsg(e)); } finally { setBusy(false); }
  };
  return <div className="glass space-y-4 rounded-[26px] p-5" data-testid="plan-form">
    <label className="block text-sm font-semibold text-ink/70">Plan name<input value={name} onChange={(e) => setName(e.target.value)} placeholder="3 BHK Type 1" autoFocus
      className="glass mt-1 block h-12 w-full max-w-md rounded-2xl px-4 text-lg text-ink" data-testid="plan-name" /></label>
    {plan?.made > 0 && <p className="rounded-2xl bg-sky-50 px-4 py-3 text-sm text-ink/75" data-testid="plan-keeps-note">Flats already made from this plan keep their sizes.</p>}
    <RoomsEditor rooms={rooms} onChange={setRooms} prefix="plan" />
    <div className="flex flex-wrap gap-2"><PrimaryButton onClick={save} loading={busy} data-testid="plan-save">Save plan</PrimaryButton><QuietButton onClick={onCancel} data-testid="plan-cancel">Cancel</QuietButton></div>
  </div>;
}

function PlanCard({ p, onEdit, reload }) {
  const dup = async () => { const name = window.prompt("Name for the copy", `${p.name} (copy)`); if (!name) return; try { const r = await api.post(`/cus/plans/${p.id}/duplicate`, { name }); toast.success(r.data.message); reload(); } catch (e) { toast.error(errMsg(e)); } };
  return <div className="glass flex flex-col gap-3 rounded-[24px] p-5" data-testid={`plan-card-${p.id}`}>
    <div><div className="font-serif text-2xl text-ink">{p.name}</div><div className="text-sm text-ink/60">{p.summary}{p.cus ? "" : ` · ${p.where}`}{p.made ? ` · ${p.made} flat${p.made === 1 ? "" : "s"} made from it` : ""}</div></div>
    <ul className="grid grid-cols-2 gap-x-4 gap-y-1 text-xs text-ink/70">{p.rooms.slice(0, 8).map((r, i) => <li key={i} className="truncate">{r.name} · {ftin(r.L)} × {ftin(r.W)}</li>)}{p.rooms.length > 8 && <li>+{p.rooms.length - 8} more</li>}</ul>
    <div className="mt-auto flex flex-wrap gap-2">
      <QuietButton onClick={() => onEdit(p)} className="min-h-[44px]" data-testid={`plan-edit-${p.id}`}><Pencil className="h-4 w-4" />Edit</QuietButton>
      <QuietButton onClick={dup} className="min-h-[44px]" data-testid={`plan-dup-${p.id}`}><Copy className="h-4 w-4" />Duplicate</QuietButton>
      <QuietButton onClick={() => archive("flat_type", p.id, p.name, reload)} className="min-h-[44px]" data-testid={`plan-delete-${p.id}`}><Trash2 className="h-4 w-4" />Delete</QuietButton></div>
  </div>;
}

export default function FlatPlans() {
  const { user } = useAuth();
  const [d, setD] = useState(null);
  const [q, setQ] = useState("");
  const [form, setForm] = useState(null);
  const load = useCallback(() => api.get("/cus/plans", { params: { q } }).then((r) => setD(r.data)).catch((e) => setD({ error: errMsg(e) })), [q]);
  useEffect(() => { load(); }, [load]);
  if (user && !["Owner", "Designer"].includes(user.role)) return <p className="glass rounded-[22px] p-6 text-ink/70" data-testid="plans-no-access">Only the owner or a designer can manage flat plans.</p>;
  if (!d) return <div className="p-8"><LgBubbles label="Loading flat plans" /></div>;
  if (d.error) return <p className="glass rounded-[22px] p-6 text-ink/70" data-testid="plans-no-access">{d.error}</p>;
  const mine = d.plans.filter((p) => p.cus);
  const lib = d.plans.filter((p) => !p.cus);
  const grid = (rows) => <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">{rows.map((p) => <PlanCard key={p.id} p={p} onEdit={(x) => setForm({ plan: x })} reload={load} />)}</div>;
  return <div className="space-y-6 pb-24" data-testid="plans-page">
    <PageHead eyebrow="Societies & flats" title="Flat plans" testid="plans-head"><PrimaryButton onClick={() => setForm({})} data-testid="plan-add"><Plus className="h-4 w-4" />Add flat plan</PrimaryButton></PageHead>
    <p className="max-w-2xl text-sm text-ink/65">Save the rooms and sizes of a flat you see again and again — then pick it with <b>Use a flat plan</b> when you add a flat or a family's home.</p>
    {form && <PlanForm key={form.plan?.id || "new"} plan={form.plan} onDone={() => { setForm(null); load(); }} onCancel={() => setForm(null)} />}
    <div className="glass flex h-11 max-w-md items-center gap-2 rounded-full px-4"><Search className="h-4 w-4 text-ink/40" /><input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search plans" className="flex-1 bg-transparent text-sm outline-none" aria-label="Search plans" data-testid="plans-search" /></div>
    <section className="space-y-3"><div className="eyebrow">Saved flat plans</div>{mine.length ? grid(mine) : <p className="text-sm text-ink/60" data-testid="plans-empty">No saved plans yet — add one, or tick "Save as a flat plan" when you add a flat.</p>}</section>
    {lib.length > 0 && <section className="space-y-3"><div className="eyebrow">From the classic flat-type screens</div>{grid(lib)}</section>}
  </div>;
}
