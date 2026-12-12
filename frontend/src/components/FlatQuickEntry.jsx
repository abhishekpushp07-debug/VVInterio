import { useEffect, useState } from "react";
import { toast } from "sonner";
import { ArrowRight, TriangleAlert } from "lucide-react";
import { api, errMsg } from "../lib/api";
import { Chip, QuietButton } from "./glass";

const inp = "glass h-11 rounded-xl px-3 text-sm";

export function FlatQuickEntry({ onOpen, projectId, testid = "quick-entry" }) {
  const [projects, setProjects] = useState([]);
  const [pid, setPid] = useState(projectId || "");
  const [towers, setTowers] = useState([]);
  const [tower, setTower] = useState("");
  const [num, setNum] = useState("");
  const [err, setErr] = useState("");
  useEffect(() => { api.get("/masters/projects").then((r) => { setProjects(r.data.projects); if (r.data.projects[0]) setPid((x) => x || r.data.projects[0].id); }); }, []); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => { if (pid) api.get(`/masters/projects/${pid}/towers`).then((r) => { setTowers(r.data.towers); setTower(r.data.towers[0]?.code || ""); }); }, [pid]);
  const go = async (e) => {
    e.preventDefault(); setErr("");
    try { onOpen((await api.get(`/masters/projects/${pid}/towers/${tower}/flats/${num.trim()}`)).data); } catch (x) { setErr(errMsg(x)); }
  };
  return (
    <form onSubmit={go} className="grid gap-2 sm:grid-cols-[1.3fr_1fr_1fr_auto]" data-testid={testid}>
      <select className={inp} value={pid} onChange={(e) => setPid(e.target.value)} aria-label="Project" data-testid={`${testid}-project`} disabled={!!projectId}>{projects.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}</select>
      <select className={inp} value={tower} onChange={(e) => setTower(e.target.value)} aria-label="Tower" data-testid={`${testid}-tower`}>{towers.map((t) => <option key={t.id} value={t.code}>Tower {t.code}{t.name && !t.name.startsWith("Tower") ? ` · ${t.name}` : ""}</option>)}</select>
      <input className={inp} value={num} onChange={(e) => setNum(e.target.value)} placeholder="Flat number e.g. 1102" inputMode="numeric" aria-label="Flat number" data-testid={`${testid}-number`} autoFocus />
      <button type="submit" disabled={!num || !tower} className="glow-primary flex h-11 items-center justify-center gap-2 rounded-xl px-5 text-sm font-semibold disabled:opacity-50" data-testid={`${testid}-open`}>Open<ArrowRight className="h-4 w-4" /></button>
      {err && <div className="text-sm font-semibold text-red-700 sm:col-span-4" role="alert" data-testid={`${testid}-error`}>{err}</div>}
    </form>
  );
}

function AreaRow({ a, fid, onSaved }) {
  const [L, setL] = useState(a.L);
  const [W, setW] = useState(a.W);
  const dirty = Number(L) !== a.L || Number(W) !== a.W;
  const save = async (reset) => { try { onSaved((await api.patch(`/masters/flats/${fid}/areas/${a.room_id}`, reset ? { reset: true } : { L: Number(L), W: Number(W) })).data); toast.success(reset ? "Back to flat-type size" : "Saved for this flat only"); } catch (e) { toast.error(errMsg(e)); } };
  return <tr className="border-t border-sand" data-testid={`profile-area-${a.room_id}`}>
    <td className="p-2.5"><div className="font-semibold text-forest">{a.name}</div><div className="text-[11px] text-ink/55">{a.area_name}</div></td>
    <td className="p-2.5"><div className="flex items-center gap-1"><input type="number" step="0.5" className="glass h-9 w-16 rounded-lg px-2 text-sm" value={L} onChange={(e) => setL(e.target.value)} aria-label={`${a.name} length`} data-testid={`profile-l-${a.room_id}`} /><span className="text-ink/40">×</span>
      <input type="number" step="0.5" className="glass h-9 w-16 rounded-lg px-2 text-sm" value={W} onChange={(e) => setW(e.target.value)} aria-label={`${a.name} width`} data-testid={`profile-w-${a.room_id}`} /><span className="text-xs text-ink/50">ft</span></div></td>
    <td className="p-2.5 tabular-nums">{a.sqft} sq ft</td>
    <td className="p-2.5">{a.differs && <Chip tone="pink" data-testid={`profile-differs-${a.room_id}`}>Differs from type · {a.type_size.L} × {a.type_size.W}</Chip>}</td>
    <td className="p-2.5 text-right">{dirty && <QuietButton onClick={() => save(false)} data-testid={`profile-save-${a.room_id}`}>Save</QuietButton>}{a.differs && !dirty && <button type="button" onClick={() => save(true)} className="text-xs font-semibold text-brass underline" data-testid={`profile-reset-${a.room_id}`}>Reset</button>}</td>
  </tr>;
}

export function FlatProfile({ p, onChange }) {
  if (!p.flat_type) return <div className="glass rounded-3xl p-6" data-testid="flat-profile"><div className="display text-4xl">{p.label}</div><p className="mt-2 text-sm">{p.message}</p></div>;
  const facts = [["Project", p.project.name], ["Tower", `Tower ${p.tower.code}`], ["Floor", p.floor ?? "—"], ["Flat", p.number.replace(/^0+/, "")], ["Flat type", `${p.flat_type.code} · ${p.flat_type.name}`], ["BHK", p.bhk],
    ["Carpet", `${p.carpet_sqft?.toLocaleString("en-IN")} sq ft`], ["Super built-up", p.super_sqft ? `${p.super_sqft.toLocaleString("en-IN")} sq ft` : "—"], ["Facing", p.facing || "—"], ["Ceiling height", p.ceiling_ft ? `${p.ceiling_ft} ft` : "—"], ["Status", p.status]];
  return (
    <div className="space-y-5" data-testid="flat-profile">
      <div className="flex flex-wrap items-end justify-between gap-3"><div><div className="eyebrow mb-1">Flat profile</div><div className="display text-5xl" data-testid="profile-label">{p.label}</div></div>
        <Chip tone={p.carpet_flag ? "pink" : "soft"} data-testid="profile-carpet-check">{p.carpet_flag && <TriangleAlert className="mr-1 inline h-3.5 w-3.5" />}Areas {p.areas_sqft.toLocaleString("en-IN")} sq ft vs carpet {p.carpet_sqft.toLocaleString("en-IN")} ({p.carpet_diff_pct > 0 ? "+" : ""}{p.carpet_diff_pct}%)</Chip></div>
      <dl className="grid grid-cols-2 gap-3 sm:grid-cols-4 lg:grid-cols-6">{facts.map(([k, v]) => <div key={k} className="rounded-2xl bg-teal/70 px-3 py-2.5"><dt className="text-[10px] uppercase tracking-[0.14em] text-ink/55">{k}</dt><dd className="mt-0.5 text-sm font-semibold text-forest" data-testid={`profile-${k.toLowerCase().replace(/\W+/g, "-")}`}>{v}</dd></div>)}</dl>
      <div className="overflow-x-auto rounded-3xl border border-sand bg-white/80"><table className="w-full min-w-[640px] text-sm"><thead className="bg-paper-2 text-left text-[11px] uppercase tracking-[0.14em] text-ink/55"><tr><th className="p-2.5">Area</th><th className="p-2.5">L × W</th><th className="p-2.5">Size</th><th className="p-2.5" /><th /></tr></thead>
        <tbody>{p.areas.map((a) => <AreaRow key={`${a.room_id}-${a.L}-${a.W}`} a={a} fid={p.id} onSaved={onChange} />)}</tbody></table></div>
    </div>
  );
}
