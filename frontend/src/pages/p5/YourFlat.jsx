import { BASE as API_BASE } from "../../lib/api";
import { FtIn } from "../../components/FtIn";
import { useCallback, useEffect, useState } from "react";
import { WalkthroughSection } from "../../components/fm1/Walkthrough";
import { toast } from "sonner";
import { api, errMsg, media } from "../../lib/api";
import { QuietButton, Segmented } from "../../components/glass";
import { Toggle } from "../../components/kit";
import { CinemaPlayer } from "../../components/meeting/Cinema";
import { FlatFinder } from "../../components/meeting/FlatFinder";
import { useViewer } from "../../components/viewer/Viewer";
import { Reveal } from "./Stage";

// PRES1 REQ-756 / Q-732: an edit that fails keeps the typed value, says "Not saved — tap to retry", and survives a reload (kept on this tablet until saved)
const PKEY = (fid) => `vv-pending-edits-${fid}`;
const pending = (fid) => { try { return JSON.parse(localStorage.getItem(PKEY(fid)) || "{}"); } catch { return {}; } };
const setPending = (fid, m) => localStorage.setItem(PKEY(fid), JSON.stringify(m));

function useSaver(fid, onSaved) {
  const [st, setSt] = useState({});
  const send = useCallback(async (key, req) => {
    setSt((x) => ({ ...x, [key]: "saving" }));
    setPending(fid, { ...pending(fid), [key]: req });
    try {
      const r = await api.request(req);
      const m = pending(fid); delete m[key]; setPending(fid, m);
      setSt((x) => ({ ...x, [key]: "saved" }));
      onSaved(r.data);
      return true;
    } catch (e) {
      if (e.response && e.response.status < 500) { const m = pending(fid); delete m[key]; setPending(fid, m); setSt((x) => ({ ...x, [key]: "error" })); toast.error(errMsg(e)); return false; }
      setSt((x) => ({ ...x, [key]: "failed" }));
      return false;
    }
  }, [fid, onSaved]);
  useEffect(() => {
    const retry = () => Object.entries(pending(fid)).forEach(([k, req]) => send(k, req));
    retry();
    window.addEventListener("online", retry);
    return () => window.removeEventListener("online", retry);
  }, [fid]); // eslint-disable-line react-hooks/exhaustive-deps
  return { st, send, typed: (key) => pending(fid)[key]?.typed };
}

function Field({ label, value, k, saver, req, testid, type = "text", className = "", suffix }) {
  const [v, setV] = useState(saver.typed(k) ?? (value ?? ""));
  useEffect(() => { if (saver.st[k] !== "failed" && saver.typed(k) === undefined) setV(value ?? ""); }, [value]); // eslint-disable-line react-hooks/exhaustive-deps
  const go = () => { if (String(v) !== String(value ?? "") || saver.st[k] === "failed") saver.send(k, { ...req(v), typed: v }); };
  const s = saver.st[k];
  return <label className={`block min-w-0 ${className}`}>
    {label && <span className="mb-1 block text-[11px] font-semibold uppercase tracking-[0.14em] text-ink/50">{label}</span>}
    <span className="flex items-center gap-1.5"><input type={type} value={v} onChange={(e) => setV(e.target.value)} onBlur={go} onKeyDown={(e) => e.key === "Enter" && e.currentTarget.blur()}
      inputMode={type === "number" ? "decimal" : undefined} className={`w-full min-w-0 rounded-xl border border-ink/10 bg-white/75 px-3 py-2 text-sm text-ink outline-none ring-blush-edge transition-shadow duration-200 focus:ring-2 ${s === "failed" ? "ring-2 ring-rose-300" : ""}`} data-testid={testid} />
      {suffix && <span className="shrink-0 text-xs text-ink/50">{suffix}</span>}</span>
    {s === "failed" && <button type="button" onClick={go} className="mt-1 text-xs font-semibold text-rose-600 underline" data-testid={`${testid}-retry`}>Not saved — tap to retry</button>}
    {s === "saving" && <span className="mt-1 block text-[11px] text-ink/45" data-testid={`${testid}-saving`}>Saving…</span>}
    {s === "saved" && <span className="mt-1 block text-[11px] text-ink/45" data-testid={`${testid}-saved`}>Saved for this family</span>}
  </label>;
}

export function FilmsSection({ films, level, setLevel, playing, onPlay, tv }) {
  if (!films?.length) return null;  // REQ-753: no film → no section at all
  const cur = films.find((x) => x.level === level) || films[0];
  return <section className="space-y-4" data-testid="home-films">
    <div className="flex flex-wrap items-center justify-between gap-3"><h2 className={`font-serif text-ink ${tv ? "text-4xl" : "text-3xl"}`}>Your home films</h2>
      {films.length > 1 && !tv && <Segmented value={cur.level} onChange={setLevel} testid="home-films-tabs" options={films.map((x) => ({ value: x.level, label: x.label }))} />}
      {films.length > 1 && tv && <span className="text-xl text-ink/60">{cur.label}</span>}</div>
    <CinemaPlayer key={cur.film.id} film={{ ...cur.film, level_label: films.length > 1 ? null : cur.label }} playing={playing} onPlay={onPlay} tv={tv} testid="home-film" />
  </section>;
}

export function PlansSection({ plans, src = (id) => media(id, "large"), tv }) {
  const { open } = useViewer();
  if (!plans || (!plans.plan2d && !(plans.views3d || []).length)) return null;  // REQ-760: nothing uploaded → nothing rendered
  const p2 = plans.plan2d;
  const v3 = plans.views3d || [];
  const all = [...(p2 ? [{ asset_id: p2.asset_id, caption: p2.label || "2D plan" }] : []), ...v3.map((v, i) => ({ asset_id: v.asset_id, caption: v.caption || `3D view ${i + 1}` }))];
  const view = (i) => !tv && open(all.map((x) => ({ asset_id: x.asset_id, src: src(x.asset_id), caption: x.caption })), i);
  return <section className="space-y-4" data-testid="home-plans">
    <h2 className={`font-serif text-ink ${tv ? "text-4xl" : "text-3xl"}`}>Plans</h2>
    <div className={`grid gap-4 ${p2 && v3.length ? "lg:grid-cols-[3fr_2fr]" : ""}`}>
      {p2 && <figure className="pearl overflow-hidden rounded-[30px] p-3" data-testid="plan-2d">
        <button type="button" onClick={() => view(0)} className="block w-full overflow-hidden rounded-[22px] bg-white"><img src={src(p2.asset_id)} alt={p2.label || "2D plan"} className="max-h-[70vh] w-full object-contain" style={p2.mirrored ? { transform: "scaleX(-1)" } : undefined} data-testid="plan-2d-img" /></button>
        <figcaption className="flex items-center justify-between gap-3 px-2 pt-2 text-sm text-ink/65"><span data-testid="plan-2d-label">{p2.label || "2D plan"}{p2.mirrored && <span className="ml-2 text-xs text-ink/45">(labels on the drawing read mirrored)</span>}</span>
          {p2.pdf && !tv && <a href={`${API_BASE}/api/plans/${p2.id}/pdf`} target="_blank" rel="noreferrer" className="font-semibold underline" data-testid="plan-2d-pdf">Open PDF</a>}</figcaption></figure>}
      {v3.length > 0 && <div className={`grid gap-3 ${p2 ? "content-start" : "sm:grid-cols-2 lg:grid-cols-3"}`} data-testid="plan-3d">{v3.map((v, i) => <button key={v.asset_id} type="button" onClick={() => view(p2 ? i + 1 : i)}
        className="glass overflow-hidden rounded-[24px] p-2" data-testid={`plan-3d-${i}`}><img src={src(v.asset_id)} alt={v.caption || `3D view ${i + 1}`} className="aspect-[4/3] w-full rounded-[18px] object-cover" />{v.caption && <span className="block px-1 pt-1 text-left text-xs text-ink/60">{v.caption}</span>}</button>)}</div>}
    </div>
  </section>;
}

function PlanUpload({ fid, unitId, onDone }) {
  const [kind, setKind] = useState("2d");
  const [mine, setMine] = useState([]);
  const list = useCallback(() => api.get("/plans", { params: { family_id: fid } }).then((r) => setMine(r.data.plans.filter((p) => p.unit_id === unitId))), [fid, unitId]);
  useEffect(() => { list(); }, [list]);
  const del = async (p) => { try { await api.delete(`/plans/${p.id}`); toast.success("Removed. The usual plan shows again"); list(); onDone(); } catch (e) { toast.error(errMsg(e)); } };
  const send = async (file) => {
    if (!file) return;
    const fd = new FormData(); fd.append("kind", kind); fd.append("family_id", fid); fd.append("unit_id", unitId); fd.append("file", file);
    try { await api.post("/plans", fd); toast.success(kind === "2d" ? "2D plan added for this family's flat" : "3D view added for this family's flat"); onDone(); list(); } catch (e) { toast.error(errMsg(e)); }
  };
  return <div className="flex flex-wrap items-center gap-2 text-xs" data-testid="family-plan-upload"><Segmented value={kind} onChange={setKind} testid="family-plan-kind" options={[{ value: "2d", label: "2D plan" }, { value: "3d", label: "3D view" }]} />
    <label className="glass cursor-pointer rounded-full px-4 py-2 font-semibold text-ink/75">Add for this family<input type="file" accept=".jpg,.jpeg,.png,.webp,.pdf" className="hidden" onChange={(e) => { send(e.target.files[0]); e.target.value = ""; }} data-testid="family-plan-input" /></label>
    {mine.map((p) => <span key={p.id} className="flex items-center gap-1.5 rounded-full bg-white/70 px-3 py-1.5" data-testid={`family-plan-${p.id}`}>{p.kind === "2d" ? "2D plan" : "3D view"}
      <button type="button" onClick={() => del(p)} className="font-semibold underline" data-testid={`family-plan-remove-${p.id}`}>Remove</button></span>)}</div>;
}

function Details({ f, flat, saver }) {
  const fam = f.family;
  const ft = flat?.flat_type;
  const P = (body) => (v) => ({ method: "patch", url: `/families/${f.id}`, data: body(v) });
  return <section className="glass space-y-4 rounded-[30px] p-5" data-testid="flat-details">
    <div className="eyebrow">Details · saved to this family only</div>
    <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
      <Field label="Family name" value={f.guest ? "" : fam.name} k="name" saver={saver} req={P((v) => ({ name: v }))} testid="edit-family-name" />
      <Field label="Phone" value={fam.mobile} k="mobile" saver={saver} req={P((v) => ({ mobile: v }))} type="tel" testid="edit-family-phone" />
      <div><span className="mb-1 block text-[11px] font-semibold uppercase tracking-[0.14em] text-ink/50">Meeting at</span>
        <Segmented value={fam.place || "Home"} onChange={(v) => saver.send("place", { method: "patch", url: `/families/${f.id}`, data: { place: v }, typed: v })} testid="edit-place" options={[{ value: "Home", label: "Home" }, { value: "Office", label: "Office" }]} /></div>
      {flat && <div className="grid grid-cols-2 gap-2">
        <Field label="BHK" value={ft?.bhk} k="bhk" saver={saver} req={(v) => ({ method: "patch", url: `/families/${f.id}/flats/${flat.unit_id}`, data: { bhk: v } })} testid="edit-bhk" />
        <Field label="Carpet" value={ft?.carpet_sqft} k="carpet" saver={saver} type="number" suffix="sq ft" req={(v) => ({ method: "patch", url: `/families/${f.id}/flats/${flat.unit_id}`, data: { carpet_sqft: Number(v) } })} testid="edit-carpet" /></div>}
    </div>
  </section>;
}

// MEAS1: a room length in ft + in; saves (decimal ft) when focus leaves both boxes
function Len({ label, value, k, saver, req, testid }) {
  const [v, setV] = useState(value ?? "");
  const go = (e) => { if (e.currentTarget.contains(e.relatedTarget) || v === "") return; if (Math.abs(Number(v) - Number(value || 0)) > 1e-9 || saver.st[k] === "failed") saver.send(k, { ...req(v), typed: v }); };
  const s = saver.st[k];
  return <div onBlur={go} className="min-w-0" data-testid={testid}><span className="mb-1 block text-[11px] font-semibold uppercase tracking-[0.14em] text-ink/50">{label}</span>
    <FtIn value={value} onChange={setV} label={label} testid={`${testid}-box`} />
    {s === "failed" && <span className="mt-1 block text-xs font-semibold text-rose-600" data-testid={`${testid}-retry`}>Not saved — change it again to retry</span>}
    {s === "saved" && <span className="mt-1 block text-[11px] text-ink/45" data-testid={`${testid}-saved`}>Saved for this family</span>}</div>;
}
function Rooms({ f, flat, saver }) {
  if (!flat?.rooms?.length) return null;
  const R = (r, body) => (v) => ({ method: "patch", url: `/families/${f.id}/rooms`, data: { unit_id: flat.unit_id, room_id: r.room_id, ...body(v) } });
  const total = flat.rooms.reduce((a, r) => a + (r.L || 0) * (r.W || 0), 0) || 1;
  return <section className="space-y-3" data-testid="flat-rooms"><h2 className="font-serif text-3xl text-ink">Rooms</h2>
    <div className="flex flex-wrap gap-3">{flat.rooms.map((r) => <div key={r.room_id} style={{ flexGrow: Math.max(1, Math.round(((r.L * r.W) / total) * 40)) }}
      className={`min-w-[230px] space-y-2.5 rounded-[26px] p-4 ${r.scope === "in" ? "pearl" : "glass border-2 border-dashed !border-ink/20"}`} data-testid={`flat-room-${r.room_id}`}>
      <div className={`font-serif text-2xl ${r.scope === "in" ? "text-ink" : "text-ink/60"}`}>{r.name}</div>
      <div className="space-y-2"><Len label="Length" value={r.L} k={`L-${r.room_id}`} saver={saver} req={R(r, (v) => ({ L: Number(v) }))} testid={`edit-room-L-${r.room_id}`} />
        <Len label="Width" value={r.W} k={`W-${r.room_id}`} saver={saver} req={R(r, (v) => ({ W: Number(v) }))} testid={`edit-room-W-${r.room_id}`} /></div>
      <Segmented value={r.scope} onChange={(v) => saver.send(`scope-${r.room_id}`, { ...R(r, () => ({ scope: v }))(v), typed: v })} testid={`edit-room-scope-${r.room_id}`}
        options={[{ value: "in", label: "Now" }, { value: "deferred", label: "Later" }, { value: "out", label: "Not doing" }]} />
      <Field value={r.retained} k={`kept-${r.room_id}`} saver={saver} req={R(r, (v) => ({ retained: v }))} testid={`edit-room-kept-${r.room_id}`} label="They keep" />
    </div>)}</div></section>;
}

export function LinkFlat({ sid, hasFlat, onLinked }) {
  const [on, setOn] = useState(false);
  const [pick, setPick] = useState(null);
  const link = async () => { try { await api.post(`/present/${sid}/link-flat`, { unit_id: pick.unit_id }); toast.success("Flat linked. Everything chosen so far stays"); setOn(false); onLinked(); } catch (e) { toast.error(errMsg(e)); } };
  return <section className="glass space-y-3 rounded-[26px] p-4" data-testid="link-flat">
    <label className="flex items-center justify-between gap-3 text-sm font-semibold text-ink">{hasFlat ? "Another flat from our records" : "Bring the flat from our records"}<Toggle checked={on} onChange={setOn} label="Bring the flat from our records" testid="link-flat-toggle" /></label>
    {on && <><FlatFinder value={pick} onPick={setPick} allowFamilies={false} /><QuietButton disabled={!pick} onClick={link} data-testid="link-flat-go">Link this flat</QuietButton></>}
  </section>;
}

export default function YourFlat({ f, flat, sid, setF, reload, focus, hideWalk }) {
  const [d, setD] = useState(null);
  const [level, setLevel] = useState(null);
  const [playing, setPlaying] = useState(false);
  const load = useCallback(() => api.get(`/families/${f.id}/your-flat`, { params: { unit_id: flat?.unit_id } }).then((r) => setD(r.data)).catch(() => setD({ films: [], plans: null })), [f.id, flat?.unit_id]);
  useEffect(() => { load(); }, [load]);
  useEffect(() => { focus({ film_level: level || d?.films?.[0]?.level || null, film_playing: playing }); }, [level, playing, d]); // eslint-disable-line react-hooks/exhaustive-deps
  const saver = useSaver(f.id, setF);
  const ft = flat?.flat_type;
  return <div className="space-y-10" data-testid="chapter-flat-live">
    <div className="space-y-2"><Reveal text={flat ? `Flat ${flat.label}` : "Your flat"} className="text-5xl xl:text-6xl" />
      {flat && <p className="text-lg text-ink/60" data-testid="flat-line">{[flat.project?.name, ft?.bhk, ft?.carpet_sqft && `${Number(ft.carpet_sqft).toLocaleString("en-IN")} sq ft carpet`].filter(Boolean).join(" · ")}</p>}</div>
    {d && <FilmsSection films={d.films} level={level} setLevel={(x) => { setLevel(x); setPlaying(false); }} playing={false} onPlay={() => setPlaying(true)} />}
    {d && !hideWalk && <WalkthroughSection tours={d.tours} sid={sid} />}
    {d && <PlansSection plans={d.plans} />}
    <Details f={f} flat={flat} saver={saver} />
    <Rooms f={f} flat={flat} saver={saver} />
    <div className="grid gap-4 lg:grid-cols-2">
      <LinkFlat sid={sid} hasFlat={!!flat} onLinked={() => { reload(); }} />
      {flat && <section className="glass space-y-2 rounded-[26px] p-4"><div className="text-sm font-semibold text-ink">Plans for this family's flat</div><p className="text-xs text-ink/55">Overrides the usual plans for this family only.</p><PlanUpload fid={f.id} unitId={flat.unit_id} onDone={load} /></section>}
    </div>
  </div>;
}
