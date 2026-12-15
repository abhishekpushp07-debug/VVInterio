import { useCallback, useEffect, useRef, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { Copy, Plus, Trash2, X } from "lucide-react";
import { toast } from "sonner";
import { api, errMsg } from "../../lib/api";
import { LgBubbles, StatusPill } from "../../components/kit";
import { PageHead, PrimaryButton, QuietButton } from "../../components/glass";
import { Uploads, archive } from "../../components/sim/Uploads";
import { PresentButton } from "../../components/sim/PresentButton";

const TABS = [["living", "Living"], ["dining", "Dining"], ["living_dining", "Living + Dining"], ["kitchen", "Kitchen"], ["master", "Master bedroom"], ["bedroom", "Bedroom"],
  ["kids", "Kids room"], ["study", "Study"], ["pooja", "Pooja"], ["foyer", "Foyer"], ["balcony", "Balcony"], ["utility", "Utility"], ["bath", "Bath"], ["store", "Store"], ["other", "Other"]];
const NAME = { living_dining: "Living and Dining", kids: "Kids room" };
const BEDS = ["master", "bedroom", "kids"];
const floorOf = (c) => { const s = (c || "").toUpperCase(); if (/^(G|UG|LG)/.test(s)) return 0; const d = s.replace(/\D/g, ""); return d.length >= 3 ? parseInt(d.slice(0, -2), 10) : 0; };
const split = (x) => { let ft = Math.floor(x || 0); let inch = Math.round(((x || 0) - ft) * 12); if (inch === 12) { ft += 1; inch = 0; } return [ft || "", inch || ""]; };
const join = (ft, inch) => (Number(ft) || 0) + (Number(inch) || 0) / 12;

function autoName(rooms, tab) {
  const label = NAME[tab] || TABS.find((t) => t[0] === tab)[1];
  if (tab === "bedroom") return `Bedroom ${rooms.filter((r) => BEDS.includes(r.tab)).length + 1}`;
  const n = rooms.filter((r) => r.tab === tab).length;
  return n ? `${label} ${n + 1}` : label;
}

function Num({ value, onChange, label, testid }) {
  return <label className="flex items-center gap-1 text-xs text-ink/55"><input inputMode="decimal" value={value} onChange={(e) => onChange(e.target.value.replace(/[^\d.]/g, ""))}
    className="glass h-12 w-16 rounded-xl px-2 text-center text-base text-ink" aria-label={label} data-testid={testid} />{label.endsWith("ft") ? "ft" : "in"}</label>;
}

function RoomRow({ r, i, set, remove }) {
  const [lf, li] = split(r.L);
  const [wf, wi] = split(r.W);
  const [v, setV] = useState({ lf, li, wf, wi });
  const up = (k, x) => { const n = { ...v, [k]: x }; setV(n); set({ ...r, L: join(n.lf, n.li), W: join(n.wf, n.wi) }); };
  return <div className="glass flex flex-wrap items-center gap-3 rounded-[20px] p-3" data-testid={`sim-room-${i}`}>
    <input value={r.name} onChange={(e) => set({ ...r, name: e.target.value })} className="glass h-12 w-full min-w-[150px] flex-1 rounded-xl px-3 text-base font-semibold text-ink sm:w-auto" aria-label="Room name" data-testid={`sim-room-${i}-name`} />
    <div className="flex flex-wrap items-center gap-2"><span className="flex items-center gap-2"><Num value={v.lf} onChange={(x) => up("lf", x)} label="Length ft" testid={`sim-room-${i}-lft`} /><Num value={v.li} onChange={(x) => up("li", x)} label="Length in" testid={`sim-room-${i}-lin`} /></span>
      <span className="px-1 text-ink/50">×</span><span className="flex items-center gap-2"><Num value={v.wf} onChange={(x) => up("wf", x)} label="Width ft" testid={`sim-room-${i}-wft`} /><Num value={v.wi} onChange={(x) => up("wi", x)} label="Width in" testid={`sim-room-${i}-win`} /></span></div>
    <button type="button" onClick={remove} className="rounded-full p-2 text-ink/55 hover:bg-white" aria-label={`Remove ${r.name}`} data-testid={`sim-room-${i}-remove`}><X className="h-4 w-4" /></button>
  </div>;
}

export default function FlatForm() {
  const { tid, fid } = useParams();
  const nav = useNavigate();
  const [d, setD] = useState(fid ? null : { rooms: [], inherited: [], own: [] });
  const [code, setCode] = useState("");
  const [floor, setFloor] = useState("");
  const [rooms, setRooms] = useState([]);
  const [like, setLike] = useState([]);
  const [ask, setAsk] = useState(null);
  const [copy, setCopy] = useState("");
  const [busy, setBusy] = useState(false);
  const refresh = useCallback(() => fid && api.get(`/sim/flats/${fid}`).then((r) => { setD(r.data); return r.data; }).catch((e) => setD({ error: errMsg(e) })), [fid]);
  const edited = useRef(false);  // once the user has typed, a late answer never replaces the form
  const load = useCallback((force) => refresh()?.then((x) => { if (!x || (edited.current && !force)) return; const t = Date.now(); setCode(x.code); setFloor(String(x.floor)); setRooms(x.rooms.map((y, i) => ({ ...y, k: `${t}-${i}` }))); }), [refresh]);
  useEffect(() => { load(); }, [load]);
  const towerId = tid || d?.tower?.id;
  useEffect(() => { if (towerId) api.get(`/sim/flats-like/${towerId}`).then((r) => setLike(r.data.flats)).catch(() => {}); }, [towerId]);
  useEffect(() => { if (!fid || !d || d.ready) return undefined; const t = setTimeout(refresh, 4000); return () => clearTimeout(t); }, [fid, d, refresh]);  // status only — never resets what is being typed
  if (!d) return <div className="p-8"><LgBubbles label="Loading flat" /></div>;
  if (d.error) return <p className="glass rounded-[22px] p-6 text-ink/70" data-testid="sim-no-access">{d.error.replace(/\.?$/, ".")} Ask the Owner or a Designer.</p>;
  const touch = (x) => { edited.current = true; setRooms(x); };
  const addRoom = (tab) => touch([...rooms, { tab, name: autoName(rooms, tab), L: 0, W: 0, k: Date.now() }]);
  const save = async (scope) => {
    const bad = rooms.find((r) => !(r.L >= 2 && r.W >= 2));
    if (!code.trim()) return toast.error("Enter the flat number");
    if (!rooms.length) return toast.error("Tap a room above to add it");
    if (bad) return toast.error(`Enter the size of ${bad.name}`);
    const body = { code: code.trim(), floor: floor === "" ? null : Number(floor), rooms: rooms.map(({ tab, name, L, W }) => ({ tab, name, L, W })), scope };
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
      <label className="text-sm font-semibold text-ink/70">Flat number<input value={code} onChange={(e) => { edited.current = true; setCode(e.target.value); setFloor(String(floorOf(e.target.value))); }} inputMode="numeric" autoFocus={!fid}
        className="glass mt-1 block h-12 w-36 rounded-2xl px-4 text-lg text-ink" placeholder="303" data-testid="sim-flat-code" /></label>
      <label className="text-sm font-semibold text-ink/70">Floor<input value={floor} onChange={(e) => { edited.current = true; setFloor(e.target.value.replace(/[^\d-]/g, "")); }} inputMode="numeric"
        className="glass mt-1 block h-12 w-24 rounded-2xl px-4 text-lg text-ink" data-testid="sim-flat-floor" /></label>
      {like.length > 0 && <label className="text-sm font-semibold text-ink/70">Same as flat<select onChange={(e) => { const f = like.find((x) => x.id === e.target.value); if (f) { const t = Date.now(); touch(f.rooms.map((x, i) => ({ ...x, k: `${f.id}-${t}-${i}` }))); } }}
        defaultValue="" className="glass mt-1 block h-12 rounded-2xl px-3 text-base" data-testid="sim-same-as"><option value="" disabled>Choose…</option>{like.filter((x) => x.id !== fid).map((x) => <option key={x.id} value={x.id}>{x.label}</option>)}</select></label>}
    </div>
    <div className="flex flex-wrap gap-2" data-testid="sim-room-tabs">{TABS.map(([k, l]) => <button key={k} type="button" onClick={() => addRoom(k)} data-testid={`sim-tab-${k}`}
      className="glass inline-flex min-h-[44px] items-center gap-1 rounded-full px-4 text-sm font-semibold text-ink transition-transform duration-150 active:scale-95"><Plus className="h-3.5 w-3.5" />{l}</button>)}</div>
    <div className="space-y-3">{rooms.map((r, i) => <RoomRow key={r.k} r={r} i={i} set={(x) => touch(rooms.map((y, j) => (j === i ? x : y)))} remove={() => touch(rooms.filter((_, j) => j !== i))} />)}
      {!rooms.length && <p className="text-sm text-ink/60" data-testid="sim-rooms-empty">Tap the rooms this flat has — each one adds its own size boxes.</p>}</div>
    <div className="sticky bottom-20 z-10 flex justify-start pr-44 sm:bottom-3"><PrimaryButton onClick={() => save()} loading={busy} className="min-h-[52px] px-8 text-base" data-testid="sim-flat-save">Save flat</PrimaryButton></div>
    {ask && <div className="glass space-y-3 rounded-[24px] p-5" role="dialog" data-testid="sim-shared-ask"><p className="text-base font-semibold text-ink">{ask.message}</p>
      <div className="flex flex-wrap gap-2"><PrimaryButton onClick={() => save("only")} data-testid="sim-shared-only">Only {d.code}</PrimaryButton><QuietButton onClick={() => save("all")} data-testid="sim-shared-all">All {ask.count} flats</QuietButton>
        <QuietButton onClick={() => setAsk(null)} data-testid="sim-shared-cancel">Cancel</QuietButton></div></div>}
    {fid && <>
      <Uploads kind="flat" id={fid} flatId={fid} items={d.own} inherited={d.inherited} onChange={refresh} note="Tower and society uploads show here automatically; hide any of them for this flat only." testid="sim-flat-uploads" />
      <div className="glass flex flex-wrap items-center gap-2 rounded-[24px] p-5" data-testid="sim-copy">
        <span className="text-sm font-semibold text-ink/70">Copy to flats</span>
        <input value={copy} onChange={(e) => setCopy(e.target.value)} placeholder="403, 503–1503 step 100" className="glass min-h-[44px] min-w-[220px] flex-1 rounded-full px-4 text-sm" data-testid="sim-copy-codes" />
        <QuietButton onClick={doCopy} className="min-h-[44px]" data-testid="sim-copy-go"><Copy className="h-4 w-4" />Copy</QuietButton>
        <span className="w-full text-xs text-ink/55">Same rooms, sizes and own uploads; numbers that already exist are skipped.</span></div>
    </>}
  </div>;
}
