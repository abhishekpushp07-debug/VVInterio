import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { ArrowDown, ArrowUp } from "lucide-react";
import { toast } from "sonner";
import { api, errMsg } from "../../lib/api";
import { Chip, PageHead, QuietButton } from "../../components/glass";
import PlanCanvas from "../../components/PlanCanvas";
import { FtIn } from "../../components/FtIn";
import { ftin } from "../../lib/ftin";

const inp = "glass h-11 rounded-xl px-3 text-sm";
const run = async (fn, ok) => { try { const r = await fn(); if (ok) toast.success(ok); return r; } catch (e) { toast.error(errMsg(e)); return null; } };

export function Layouts() {
  const [g, setG] = useState([]);
  useEffect(() => { api.get("/layouts").then((r) => setG(r.data.groups)); }, []);
  return (
    <div className="space-y-8">
      <PageHead eyebrow="Projects" title="Layouts" testid="layouts-title"><Link to="/packages"><QuietButton data-testid="open-grid-btn">Layout × theme grid</QuietButton></Link></PageHead>
      {g.map((x) => <section key={x.bhk} data-testid={`bhk-group-${x.bhk.replace(/\s+/g, "-")}`}><h2 className="display mb-3 text-3xl">{x.bhk}</h2>
        <div className="grid gap-3 sm:grid-cols-3 lg:grid-cols-6">{x.layouts.map((l) => <Link key={l.id} to={`/layouts/${l.key}`} className="glass rounded-2xl p-4" data-testid={`layout-card-${l.key}`}>
          <div className="font-serif text-2xl text-forest">{l.key}</div><div className="text-xs text-ink/55">rev {l.current_rev} · {l.coverage} units</div></Link>)}</div></section>)}
    </div>
  );
}

export function LayoutDetail() {
  const { key } = useParams();
  const nav = useNavigate();
  const [l, setL] = useState(null);
  const [sel, setSel] = useState(null);
  const [f, setF] = useState({});
  const [assign, setAssign] = useState(null);
  const load = useCallback((rev) => api.get(`/layouts/${key}`, { params: { rev } }).then((r) => setL(r.data)), [key]);
  useEffect(() => { load(); }, [load]);
  if (!l) return <div className="h-96 lg-skeleton rounded-3xl" />;
  const r = l.revision;
  const base = `/layouts/${key}/revisions/${r.rev}`;
  const room = r.rooms.find((x) => x.id === sel);
  const tour = (i, d) => { const o = r.rooms.map((x) => x.id); [o[i], o[i + d]] = [o[i + d], o[i]]; run(() => api.put(`${base}/tour`, { order: o })).then((x) => x && setL(x.data)); };
  const upload = async (file) => { const fd = new FormData(); fd.append("file", file); const up = await run(() => api.post("/studio/uploads", fd)); if (up) { await run(() => api.post(`/layouts/${key}/revisions`, { asset_id: up.data.asset_id, orientation: "North up", provisional: true }), "New plan revision created"); load(); } };
  return (
    <div className="space-y-8" data-testid="layout-detail">
      <PageHead eyebrow={`${l.bhk} · ${l.name}`} title={`${l.key} · revision ${r.rev}`} testid="layout-title">
        <Chip tone="forest" data-testid="layout-coverage">{l.coverage} units</Chip>
        <QuietButton onClick={() => run(() => api.post(`/layouts/${key}/variants`, { project_name: "project" }), "Variant created — parent unchanged").then((x) => x && nav(`/layouts/${x.data.key}`))} data-testid="create-variant-btn">Create project variant</QuietButton>
        <label className="inline-flex min-h-[44px] cursor-pointer items-center rounded-full border border-sand px-4 text-sm font-semibold text-forest" data-testid="upload-plan-label">Upload plan revision<input type="file" accept="image/*" className="hidden" onChange={(e) => e.target.files[0] && upload(e.target.files[0])} data-testid="upload-plan-input" /></label>
      </PageHead>
      {(l.parent_key || l.variants?.length > 0) && <div className="flex flex-wrap gap-2 text-sm" data-testid="variant-links">{l.parent_key && <Link to={`/layouts/${l.parent_key}`} className="font-semibold text-brass underline" data-testid="parent-link">Parent layout {l.parent_key}</Link>}
        {l.variants?.map((v) => <Link key={v.key} to={`/layouts/${v.key}`} className="font-semibold text-brass underline" data-testid={`variant-link-${v.key}`}>Variant {v.key}</Link>)}</div>}
      {l.provisional_banner && <div className="rounded-2xl border border-brass/30 bg-brass-tint px-5 py-3 font-semibold text-brass" data-testid="provisional-banner">{l.provisional_banner}</div>}
      <div className="flex flex-wrap gap-2 text-sm"><Chip tone="line" data-testid="plan-source">Source: {r.plan.source}</Chip><Chip tone="line" data-testid="plan-orientation">Orientation: {r.plan.orientation}</Chip>
        {l.revisions.map((x) => <button key={x.rev} type="button" onClick={() => load(x.rev)} className={`min-h-[36px] rounded-full border px-3 text-xs font-semibold ${x.rev === r.rev ? "border-blush-edge bg-blush text-ink" : "border-sand"}`} data-testid={`layout-rev-${x.rev}`}>rev {x.rev} · {x.coverage} units</button>)}</div>
      <div className="grid gap-6 xl:grid-cols-[1.5fr_1fr]">
        <div className="space-y-2">
          <PlanCanvas rooms={r.rooms} planAsset={r.plan.asset_id} selected={sel} onPick={setSel}
            onPlace={(p) => run(() => api.patch(`${base}/rooms/${sel}`, { pin: p }), "Pin placed").then(() => load(r.rev))} />
          <p className="text-xs text-ink/55">Select a room, then click the plan to move its pin. Positions are stored as plan fractions, so zoom never moves them.</p>
        </div>
        <div className="space-y-4">
          <div className="max-h-[440px] space-y-1 overflow-y-auto" data-testid="room-list">{r.rooms.map((x, i) => (
            <div key={x.id} className={`flex items-center gap-2 rounded-xl px-3 py-1 ${sel === x.id ? "bg-white shadow" : ""}`} data-testid={`room-row-${x.id}`}>
              <button type="button" onClick={() => setSel(x.id)} className="min-h-[40px] flex-1 text-left text-sm"><b className="font-mono">{x.id}</b> · {x.display_name}{x.display_name !== x.name && <span className="text-xs text-ink/45"> (was {x.name})</span>}</button>
              <button type="button" aria-label="Earlier in tour" disabled={!i} onClick={() => tour(i, -1)} className="flex h-10 w-10 items-center justify-center rounded-lg hover:bg-paper-2 disabled:opacity-30" data-testid={`tour-up-${x.id}`}><ArrowUp className="h-4 w-4" /></button>
              <button type="button" aria-label="Later in tour" disabled={i === r.rooms.length - 1} onClick={() => tour(i, 1)} className="flex h-10 w-10 items-center justify-center rounded-lg hover:bg-paper-2 disabled:opacity-30" data-testid={`tour-down-${x.id}`}><ArrowDown className="h-4 w-4" /></button>
            </div>))}</div>
          {room && <div className="glass space-y-2 rounded-2xl p-4" data-testid="room-editor">
            <div className="eyebrow">{room.id} — stable ID</div>
            <div className="flex gap-2"><input className={`${inp} flex-1`} value={f.name ?? room.display_name} onChange={(e) => setF({ ...f, name: e.target.value })} data-testid="room-rename-input" aria-label="Room name for household" />
              <QuietButton onClick={() => run(() => api.patch(`${base}/rooms/${room.id}`, { display_name: f.name }), "Renamed — ID unchanged").then(() => { setF({}); load(r.rev); })} data-testid="room-rename-btn">Rename</QuietButton></div>
          </div>}
        </div>
      </div>
      <div className="grid gap-6 lg:grid-cols-2">
        <section className="space-y-3" data-testid="walls-section"><h2 className="display text-3xl">Shared walls</h2>
          {r.walls.map((w) => <div key={w.id} className="rounded-2xl glass p-3 text-sm" data-testid={`wall-${w.id}`}><b>{w.id}</b> {w.label} · rooms {w.rooms.join(" + ")}
            {w.variances.map((v, i) => <div key={i} className="text-xs text-brass" data-testid={`variance-${w.id}-${i}`}>{v.mm > 0 ? "+" : ""}{v.mm} mm {v.note} — {v.author}</div>)}
            <div className="mt-2 flex gap-2"><input type="number" className={`${inp} w-28`} placeholder="± mm" value={f[`v-${w.id}`] ?? ""} onChange={(e) => setF({ ...f, [`v-${w.id}`]: e.target.value })} data-testid={`variance-input-${w.id}`} aria-label="Variance in mm" />
              <QuietButton onClick={() => run(() => api.post(`${base}/walls/${w.id}/variances`, { mm: Number(f[`v-${w.id}`]), note: "site difference" }), "Variance recorded").then(() => { setF({ ...f, [`v-${w.id}`]: "" }); load(r.rev); })} data-testid={`variance-add-${w.id}`}>Record variance</QuietButton></div></div>)}
          <div className="flex flex-wrap gap-2"><input className={inp} placeholder="Rooms e.g. LIV,DIN" value={f.wallRooms ?? ""} onChange={(e) => setF({ ...f, wallRooms: e.target.value })} data-testid="wall-rooms-input" aria-label="Rooms sharing the wall" />
            <QuietButton onClick={() => run(() => api.post(`${base}/walls`, { label: "Shared wall", rooms: (f.wallRooms || "").split(",").map((s) => s.trim().toUpperCase()).filter(Boolean) }), "Wall added").then(() => load(r.rev))} data-testid="wall-add-btn">Add shared wall</QuietButton></div>
        </section>
        <section className="space-y-3" data-testid="measurements-section"><h2 className="display text-3xl">Measurements</h2>
          {r.measurements.map((m) => <div key={m.id} className="flex flex-wrap items-center gap-2 rounded-2xl glass p-3 text-sm" data-testid={`measure-${m.id}`}>
            <b>{m.target}</b> {m.label} {m.unit === "ft" ? ftin(m.value) : `${m.value} ${m.unit}`} <Chip tone={m.status === "Measured" ? "forest" : "brass"} data-testid={`measure-status-${m.id}`}>{m.status}</Chip><span className="text-xs text-ink/50">{m.author}{m.confirmed_by ? ` · confirmed by ${m.confirmed_by}` : ""}</span>
            {m.status !== "Measured" && <QuietButton onClick={() => run(() => api.post(`${base}/measurements/${m.id}/confirm`), "Confirmed as measured").then(() => load(r.rev))} data-testid={`confirm-measure-${m.id}`}>Confirm as measured</QuietButton>}</div>)}
          <div className="flex flex-wrap gap-2"><input className={`${inp} w-24`} placeholder="Room/wall" value={f.mt ?? ""} onChange={(e) => setF({ ...f, mt: e.target.value })} data-testid="measure-target-input" aria-label="Measured room or wall" />
            {f.mu ? <><input type="number" className={`${inp} w-28`} placeholder="Width" value={f.mv ?? ""} onChange={(e) => setF({ ...f, mv: e.target.value })} data-testid="measure-value-input" aria-label="Width value" />
              <select className={inp} value={f.mu} onChange={(e) => setF({ ...f, mu: e.target.value })} data-testid="measure-unit-select" aria-label="Unit">{["mm", "cm", "m", "in"].map((u) => <option key={u}>{u}</option>)}</select></>
              : <FtIn key={f.k || 0} value={f.mv} onChange={(v) => setF({ ...f, mv: v })} label="Width" testid="measure-value" />}
            <button type="button" onClick={() => setF({ ...f, mu: f.mu ? undefined : "mm", mv: "", k: (f.k || 0) + 1 })} className="min-h-[40px] text-xs font-semibold text-ink/60 underline" data-testid="measure-other-unit">{f.mu ? "Feet + inches" : "Other unit"}</button>
            <QuietButton onClick={() => run(() => api.post(`${base}/measurements`, { target: (f.mt || "").toUpperCase(), label: "Width", value: Number(f.mv), unit: f.mu || "ft" }), "Saved as Estimated").then(() => { setF({ ...f, mt: "", mv: "", k: (f.k || 0) + 1 }); load(r.rev); })} data-testid="measure-add-btn">Save estimated width</QuietButton></div>
        </section>
      </div>
      <section className="glass space-y-3 rounded-[26px] p-5" data-testid="assign-section"><h2 className="display text-3xl">Assign units</h2>
        <div className="flex flex-wrap gap-2"><input className={inp} placeholder="Unit e.g. A-1203" value={f.unit ?? ""} onChange={(e) => setF({ ...f, unit: e.target.value })} data-testid="assign-unit-input" aria-label="Unit label" />
          <QuietButton onClick={() => run(() => api.post(`/units/${f.unit}/assign`, { layout_key: key, rev: r.rev })).then((x) => x && setAssign(x.data))} data-testid="assign-preview-btn">Preview change</QuietButton></div>
        {assign && <div className="text-sm" data-testid="assign-preview">Before: {assign.before.layout || "unmapped"} rev {assign.before.rev ?? "—"} → After: {assign.after.layout} rev {assign.after.rev}. {assign.message}
          {!assign.applied && <QuietButton className="ml-2" onClick={() => run(() => api.post(`/units/${f.unit}/assign`, { layout_key: key, rev: r.rev, confirm: true }), "Unit assigned").then(() => { setAssign(null); load(r.rev); })} data-testid="assign-confirm-btn">Confirm</QuietButton>}</div>}
      </section>
    </div>
  );
}
