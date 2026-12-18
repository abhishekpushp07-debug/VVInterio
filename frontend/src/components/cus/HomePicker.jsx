import { useEffect, useState } from "react";
import { Plus, Search } from "lucide-react";
import { toast } from "sonner";
import { api, errMsg } from "../../lib/api";
import { PrimaryButton, QuietButton } from "../glass";
import { PlanSelect, RoomsEditor, badRoom, roomsBody, withKeys } from "../sim/RoomsEditor";

const NA = "__na";
const sel = "glass mt-1 block h-12 w-full rounded-2xl px-3 text-base";
const Lab = ({ children, label }) => <label className="block min-w-[200px] flex-1 text-sm font-semibold text-ink/70">{label}{children}</label>;

// CUS1 "+ Add their home" / "+ Add flat here": SIM1 rooms + sizes (or a flat plan) inline
function AddHome({ societyId, towerId, familyId, onDone, onCancel, personal }) {
  const [code, setCode] = useState("");
  const [rooms, setRooms] = useState([]);
  const [plans, setPlans] = useState([]);
  const [plan, setPlan] = useState(null);
  const [busy, setBusy] = useState(false);
  useEffect(() => { api.get("/cus/plans").then((r) => setPlans(r.data.plans)).catch(() => {}); }, []);
  const save = async () => {
    if (!code.trim()) return toast.error(personal ? "Enter the house name or number" : "Enter the flat number");
    if (!rooms.length) return toast.error("Tap a room to add it, or use a flat plan");
    const bad = badRoom(rooms);
    if (bad) return toast.error(`Enter the size of ${bad.name}`);
    setBusy(true);
    try {
      const r = await api.post("/cus/homes", { code: code.trim(), rooms: roomsBody(rooms), plan_id: plan?.id, society_id: societyId || undefined, tower_id: towerId || undefined, family_id: familyId || undefined });
      toast.success(r.data.message); onDone({ id: r.data.id, label: r.data.label, code: r.data.code });
    } catch (e) { toast.error(errMsg(e)); } finally { setBusy(false); }
  };
  return <div className="glass space-y-4 rounded-[24px] p-4" data-testid="home-add-form">
    <div className="eyebrow">{personal ? "Their home · Beautiful personal homes" : "Add flat here"}</div>
    <div className="flex flex-wrap items-end gap-4">
      <label className="text-sm font-semibold text-ink/70">{personal ? "House name or number" : "Flat number"}<input value={code} onChange={(e) => setCode(e.target.value)} placeholder={personal ? "e.g. Rose Villa, 14B" : "303"}
        className="glass mt-1 block h-12 w-56 rounded-2xl px-4 text-lg text-ink" data-testid="home-add-code" /></label>
      <PlanSelect plans={plans} value={plan?.id} onPick={(p) => { setPlan(p); setRooms(withKeys(p.rooms, p.id)); }} testid="home-add-plan" />
    </div>
    <RoomsEditor rooms={rooms} onChange={setRooms} prefix="home" />
    <div className="flex flex-wrap gap-2"><PrimaryButton onClick={save} loading={busy} data-testid="home-add-save">Save home</PrimaryButton><QuietButton onClick={onCancel} data-testid="home-add-cancel">Cancel</QuietButton></div>
  </div>;
}

// CUS1 "Their home": Society (or Not applicable) → Tower → Flat from a searchable list; nothing is ever pre-selected
export function HomePicker({ onPick, familyId, testid = "home-picker" }) {
  const [socs, setSocs] = useState(null);
  const [soc, setSoc] = useState("");
  const [towers, setTowers] = useState(null);
  const [tower, setTower] = useState("");
  const [flats, setFlats] = useState(null);
  const [q, setQ] = useState("");
  const [adding, setAdding] = useState(false);
  useEffect(() => {
    Promise.all([api.get("/cus/places/societies"), api.get("/vv/focus").catch(() => ({ data: {} }))]).then(([r, f]) => {
      const fs = f.data.active ? r.data.societies.find((x) => x.id === f.data.site_id) : null;  // VV1: Focus project ON → Veena Vatika first and chosen
      setSocs(fs ? [fs, ...r.data.societies.filter((x) => x.id !== fs.id)] : r.data.societies);
      if (fs) setSoc((cur) => cur || fs.id);
    }).catch((e) => toast.error(errMsg(e)));
  }, []);
  useEffect(() => {
    setTower(""); setTowers(null); setFlats(null); setAdding(false);
    if (soc && soc !== NA) api.get(`/cus/places/societies/${soc}/towers`).then((r) => setTowers(r.data.towers)).catch((e) => toast.error(errMsg(e)));
  }, [soc]);
  useEffect(() => {
    setFlats(null); setAdding(false); setQ("");
    if (soc && soc !== NA && tower) api.get("/cus/places/flats", { params: { society_id: soc, tower_id: tower === NA ? undefined : tower } }).then((r) => setFlats(r.data.flats)).catch((e) => toast.error(errMsg(e)));
  }, [soc, tower]);
  const shown = (flats || []).filter((f) => !q.trim() || `${f.code} ${f.plan_name || ""}`.toLowerCase().includes(q.trim().toLowerCase()));
  const done = (u) => { setAdding(false); onPick({ ...u, linked: !!familyId }); };
  return <div className="space-y-3" data-testid={testid}>
    <div className="flex flex-wrap gap-3">
      <Lab label="Society"><select value={soc} onChange={(e) => setSoc(e.target.value)} className={sel} data-testid={`${testid}-society`}>
        <option value="" disabled>Choose the society…</option><option value={NA}>Not applicable (a personal home)</option>
        {(socs || []).map((s) => <option key={s.id} value={s.id}>{s.name}{s.city ? ` · ${s.city}` : ""}</option>)}</select></Lab>
      {soc && soc !== NA && towers && <Lab label="Tower"><select value={tower} onChange={(e) => setTower(e.target.value)} className={sel} data-testid={`${testid}-tower`}>
        <option value="" disabled>Choose the tower…</option>{!towers.length && <option value={NA}>Not applicable (no towers)</option>}
        {towers.map((t) => <option key={t.id} value={t.id}>Tower {t.code}</option>)}</select></Lab>}
    </div>
    {soc === NA && (adding ? <AddHome personal familyId={familyId} onDone={done} onCancel={() => setAdding(false)} />
      : <QuietButton onClick={() => setAdding(true)} className="min-h-[44px]" data-testid={`${testid}-add-home`}><Plus className="h-4 w-4" />Add their home</QuietButton>)}
    {flats && <div className="space-y-2" data-testid={`${testid}-flats`}>
      <div className="glass flex h-11 items-center gap-2 rounded-full px-4"><Search className="h-4 w-4 text-ink/40" /><input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search flat number or plan" className="flex-1 bg-transparent text-sm outline-none" aria-label="Search flats" data-testid={`${testid}-search`} /></div>
      <div className="flex max-h-64 flex-wrap gap-2 overflow-y-auto p-1">{shown.map((f) => <button key={f.id} type="button" onClick={() => onPick({ id: f.id, label: f.label, code: f.code })}
        className="glass min-h-[44px] rounded-2xl px-4 text-sm font-semibold text-ink transition-transform duration-150 hover:-translate-y-0.5" data-testid={`${testid}-flat-${f.code}`}>{f.code}{f.plan_name ? <span className="font-normal text-ink/60"> · {f.plan_name}</span> : null}</button>)}
        {!shown.length && <p className="text-sm text-ink/60" data-testid={`${testid}-none`}>{flats.length ? "No flat matches." : "No flats here yet."}</p>}</div>
      {adding ? <AddHome societyId={soc} towerId={tower === NA ? null : tower} familyId={familyId} onDone={done} onCancel={() => setAdding(false)} />
        : <QuietButton onClick={() => setAdding(true)} className="min-h-[44px]" data-testid={`${testid}-add-flat`}><Plus className="h-4 w-4" />Add flat here</QuietButton>}
    </div>}
  </div>;
}
