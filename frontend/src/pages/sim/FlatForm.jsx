import { useCallback, useEffect, useRef, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { Copy, Trash2 } from "lucide-react";
import { toast } from "sonner";
import { api, errMsg } from "../../lib/api";
import { LgBubbles, StatusPill } from "../../components/kit";
import { PageHead, PrimaryButton, QuietButton } from "../../components/glass";
import { Uploads, archive } from "../../components/sim/Uploads";
import { PresentButton } from "../../components/sim/PresentButton";
import { Suggested } from "../../components/asset1/Suggested";
import { useAuth } from "../../lib/auth";
import { SpecificPanel, SpecReadOnly } from "../../components/spec1/SpecificPanel";
import { PlanSelect, RoomsEditor, roomsBody, withKeys } from "../../components/sim/RoomsEditor";

const floorOf = (c) => { const s = (c || "").toUpperCase(); if (/^(G|UG|LG)/.test(s)) return 0; const d = s.replace(/\D/g, ""); return d.length >= 3 ? parseInt(d.slice(0, -2), 10) : 0; };

export default function FlatForm() {
  const { tid, fid } = useParams();
  const { user } = useAuth();
  const nav = useNavigate();
  const [d, setD] = useState(fid ? null : { rooms: [], inherited: [], own: [] });
  const [code, setCode] = useState("");
  const [floor, setFloor] = useState("");
  const [rooms, setRooms] = useState([]);
  const [like, setLike] = useState([]);
  const [ask, setAsk] = useState(null);
  const [copy, setCopy] = useState("");
  const [busy, setBusy] = useState(false);
  const [plans, setPlans] = useState([]);
  const [plan, setPlan] = useState(null);
  const [savePlan, setSavePlan] = useState(null);
  const refresh = useCallback(() => fid && api.get(`/sim/flats/${fid}`).then((r) => { setD(r.data); return r.data; }).catch((e) => setD({ error: errMsg(e) })), [fid]);
  const edited = useRef(false);  // once the user has typed, a late answer never replaces the form
  const load = useCallback((force) => refresh()?.then((x) => { if (!x || (edited.current && !force)) return; const t = Date.now(); setCode(x.code); setFloor(String(x.floor)); setRooms(x.rooms.map((y, i) => ({ ...y, k: `${t}-${i}` }))); }), [refresh]);
  useEffect(() => { load(); }, [load]);
  const towerId = tid || d?.tower?.id;
  useEffect(() => { if (towerId) api.get(`/sim/flats-like/${towerId}`).then((r) => setLike(r.data.flats)).catch(() => {}); }, [towerId]);
  useEffect(() => { if (!fid) api.get("/cus/plans").then((r) => setPlans(r.data.plans)).catch(() => {}); }, [fid]);
  useEffect(() => { if (!fid || !d || d.ready) return undefined; const t = setTimeout(refresh, 4000); return () => clearTimeout(t); }, [fid, d, refresh]);  // status only — never resets what is being typed
  if (!d) return <div className="p-8"><LgBubbles label="Loading flat" /></div>;
  if (d.error && fid && ["Consultant", "Front desk"].includes(user?.role)) return <SpecReadOnly kind="flat" id={fid} />;
  if (d.error) return <p className="glass rounded-[22px] p-6 text-ink/70" data-testid="sim-no-access">{d.error.replace(/\.?$/, ".")} Ask the Owner or a Designer.</p>;
  const touch = (x) => { edited.current = true; setRooms(x); };
  const save = async (scope) => {
    const bad = rooms.find((r) => !(r.L >= 2 && r.W >= 2));
    if (!code.trim()) return toast.error("Enter the flat number");
    if (!rooms.length) return toast.error("Tap a room above to add it");
    if (bad) return toast.error(`Enter the size of ${bad.name}`);
    if (savePlan !== null && !savePlan.trim()) return toast.error("Name the flat plan, e.g. 3 BHK Type 1");
    const body = { code: code.trim(), floor: floor === "" ? null : Number(floor), rooms: roomsBody(rooms), scope, ...(fid ? {} : { plan_id: plan?.id, save_plan: savePlan?.trim() || undefined }) };
    setBusy(true);
    try {
      if (!fid) { const r = await api.post(`/sim/towers/${tid}/flats`, body); toast.success(r.data.message); nav(`/add/flats/${r.data.id}`); return; }
      const r = await api.put(`/sim/flats/${fid}`, body);
      if (r.data.confirm) { setAsk(r.data); return; }
      setAsk(null); toast.success(r.data.message); edited.current = false; load(true);
    } catch (e) { toast.error(errMsg(e)); } finally { setBusy(false); }
  };
  const doCopy = async () => { try { const r = await api.post(`/sim/flats/${fid}/copy`, { codes: copy }); toast.success(`${r.data.created.length} flats created${r.data.skipped.length ? ` · already there: ${r.data.skipped.join(", ")}` : ""}`); setCopy(""); } catch (e) { toast.error(errMsg(e)); } };
  return <div className="space-y-6 pb-24" data-testid="sim-flat-page">
    <PageHead eyebrow={d.tower ? <Link to={`/add/towers/${d.tower.id}`} className="underline" data-testid="sim-back-tower">{d.society.name} · Tower {d.tower.code}</Link> : "New flat"} title={fid ? `Flat ${d.code}` : "Add flat"} testid="sim-flat-head">
      {fid && <div className="flex flex-wrap items-center gap-2">
        <StatusPill tone={d.ready ? "sky" : "amber"} data-testid="sim-flat-ready">{d.ready ? "Ready to present" : "Getting ready…"}</StatusPill>
        <PresentButton unitId={fid} code={d.code} />
        <QuietButton onClick={() => archive("flat", fid, `Flat ${d.code}`, (gone) => (gone ? nav(`/add/towers/${d.tower.id}`) : load()))} data-testid="sim-delete-flat"><Trash2 className="h-4 w-4" />Delete</QuietButton></div>}
    </PageHead>
    <div className="glass flex flex-wrap items-end gap-4 rounded-[24px] p-5">
      <label className="text-sm font-semibold text-ink/70">Flat number or house name<input value={code} onChange={(e) => { edited.current = true; setCode(e.target.value); setFloor(String(floorOf(e.target.value))); }} inputMode="numeric" autoFocus={!fid}
        className="glass mt-1 block h-12 w-36 rounded-2xl px-4 text-lg text-ink" placeholder="303" data-testid="sim-flat-code" /></label>
      <label className="text-sm font-semibold text-ink/70">Floor<input value={floor} onChange={(e) => { edited.current = true; setFloor(e.target.value.replace(/[^\d-]/g, "")); }} inputMode="numeric"
        className="glass mt-1 block h-12 w-24 rounded-2xl px-4 text-lg text-ink" data-testid="sim-flat-floor" /></label>
      {like.length > 0 && <label className="text-sm font-semibold text-ink/70">Same as flat<select onChange={(e) => { const f = like.find((x) => x.id === e.target.value); if (f) { setPlan(null); touch(withKeys(f.rooms, f.id)); } }}
        defaultValue="" className="glass mt-1 block h-12 rounded-2xl px-3 text-base" data-testid="sim-same-as"><option value="" disabled>Choose…</option>{like.filter((x) => x.id !== fid).map((x) => <option key={x.id} value={x.id}>{x.label}</option>)}</select></label>}
      {!fid && <PlanSelect plans={plans} value={plan?.id} onPick={(p) => { setPlan(p); touch(withKeys(p.rooms, p.id)); }} />}
    </div>
    <RoomsEditor rooms={rooms} onChange={(x) => touch(x)} />
    {!fid && <label className="flex min-h-[44px] flex-wrap items-center gap-3 text-sm font-semibold text-ink/70" data-testid="sim-save-plan">
      <input type="checkbox" className="h-5 w-5" checked={savePlan !== null} onChange={(e) => setSavePlan(e.target.checked ? (plan ? "" : "") : null)} data-testid="sim-save-plan-check" />Save as a flat plan
      {savePlan !== null && <input value={savePlan} onChange={(e) => setSavePlan(e.target.value)} placeholder="e.g. 3 BHK Type 1" className="glass h-11 min-w-[200px] rounded-xl px-3 text-sm font-normal" data-testid="sim-save-plan-name" />}</label>}
    <div className="sticky bottom-20 z-10 flex justify-start pr-44 sm:bottom-3"><PrimaryButton onClick={() => save()} loading={busy} className="min-h-[52px] px-8 text-base" data-testid="sim-flat-save">Save flat</PrimaryButton></div>
    {ask && <div className="glass space-y-3 rounded-[24px] p-5" role="dialog" data-testid="sim-shared-ask"><p className="text-base font-semibold text-ink">{ask.message}</p>
      <div className="flex flex-wrap gap-2"><PrimaryButton onClick={() => save("only")} data-testid="sim-shared-only">Only {d.code}</PrimaryButton><QuietButton onClick={() => save("all")} data-testid="sim-shared-all">All {ask.count} flats</QuietButton>
        <QuietButton onClick={() => setAsk(null)} data-testid="sim-shared-cancel">Cancel</QuietButton></div></div>}
    {fid && <>
      <Suggested fid={fid} owner={user?.role === "Owner"} />
      <Uploads kind="flat" id={fid} flatId={fid} items={d.own} inherited={d.inherited} onChange={refresh} note="Tower and society uploads show here automatically; hide any of them for this flat only." testid="sim-flat-uploads" />
      <SpecificPanel kind="flat" id={fid} testid="spec-flat" />
      <div className="glass flex flex-wrap items-center gap-2 rounded-[24px] p-5" data-testid="sim-copy">
        <span className="text-sm font-semibold text-ink/70">Copy to flats</span>
        <input value={copy} onChange={(e) => setCopy(e.target.value)} placeholder="403, 503–1503 step 100" className="glass min-h-[44px] min-w-[220px] flex-1 rounded-full px-4 text-sm" data-testid="sim-copy-codes" />
        <QuietButton onClick={doCopy} className="min-h-[44px]" data-testid="sim-copy-go"><Copy className="h-4 w-4" />Copy</QuietButton>
        <span className="w-full text-xs text-ink/55">Same rooms, sizes and own uploads; numbers that already exist are skipped.</span></div>
    </>}
  </div>;
}
