import { useEffect, useState } from "react";
import { api } from "../../lib/api";
import { GlassSearch, Segmented } from "../glass";

// PRES1 REQ-740: find the family or flat by name, phone, or Project → Tower → Flat
export function FlatFinder({ value, onPick, allowFamilies = true }) {
  const [by, setBy] = useState("search");
  const [q, setQ] = useState("");
  const [res, setRes] = useState({ families: [], flats: [] });
  const [projects, setProjects] = useState([]);
  const [pid, setPid] = useState("");
  const [towers, setTowers] = useState([]);
  const [tid, setTid] = useState("");
  const [flats, setFlats] = useState([]);
  useEffect(() => {
    if (by !== "search" || q.trim().length < 2) { setRes({ families: [], flats: [] }); return undefined; }
    const t = setTimeout(() => api.get("/meetings/find", { params: { q } }).then((r) => setRes(r.data)).catch(() => {}), 220);
    return () => clearTimeout(t);
  }, [q, by]);
  useEffect(() => { if (by === "browse" && !projects.length) api.get("/meetings/projects").then((r) => setProjects(r.data.projects)); }, [by, projects.length]);
  useEffect(() => { setTowers([]); setTid(""); setFlats([]); if (pid) api.get(`/meetings/projects/${pid}/towers`).then((r) => setTowers(r.data.towers)); }, [pid]);
  useEffect(() => { setFlats([]); if (tid) api.get(`/meetings/towers/${tid}/flats`).then((r) => setFlats(r.data.flats)); }, [tid]);
  const sel = (x) => value && ((x.unit_id && value.unit_id === x.unit_id && !value.family_id) || (x.id && value.family_id === x.id));
  const row = (key, active, onClick, title, meta, testid) => <button key={key} type="button" onClick={onClick} data-testid={testid}
    className={`flex w-full items-center justify-between gap-3 rounded-2xl px-4 py-2.5 text-left transition-colors duration-200 ${active ? "pearl ring-2 ring-blush-edge" : "hover:bg-white/60"}`}>
    <span className="min-w-0"><span className="block truncate text-sm font-semibold text-ink">{title}</span><span className="block truncate text-xs text-ink/55">{meta}</span></span>{active && <span className="text-xs font-semibold text-ink/70">Selected</span>}</button>;
  const flatRow = (f, prefix) => row(`${prefix}-${f.unit_id}`, sel(f), () => onPick({ unit_id: f.unit_id, label: `${f.project} · ${f.tower || ""} · ${f.label}` }),
    `Flat ${f.label}`, [f.project, f.tower, f.families?.length > 1 ? `Families: ${f.families.join(", ")} (opens the latest; pick a family above to choose)` : f.family ? `Family: ${f.family.name}` : "No family yet", !f.has_flat_type && "No flat type"].filter(Boolean).join(" · "), `finder-flat-${f.unit_id}`);
  const selS = "glass w-full rounded-full px-4 py-2.5 text-sm text-ink";
  return (
    <div className="space-y-3" data-testid="flat-finder">
      <Segmented value={by} onChange={setBy} testid="finder-mode" options={[{ value: "search", label: allowFamilies ? "Name, phone or flat" : "Flat number" }, { value: "browse", label: "Project → Tower → Flat" }]} />
      {by === "search" ? <>
        <GlassSearch value={q} onChange={setQ} placeholder={allowFamilies ? "Family name, phone or flat number" : "Flat number"} testid="finder-search" />
        <div className="max-h-64 space-y-1 overflow-y-auto">
          {allowFamilies && res.families.map((f) => row(`f-${f.id}`, sel(f), () => onPick({ family_id: f.id, label: f.name }), f.name, [f.ref, f.phone, f.flats.join(", ")].filter(Boolean).join(" · "), `finder-family-${f.id}`))}
          {res.flats.map((f) => flatRow(f, "s"))}
          {q.trim().length >= 2 && !res.families.length && !res.flats.length && <p className="px-2 text-xs text-ink/55" data-testid="finder-none">Nothing found. Try the project and tower instead.</p>}
        </div></>
        : <div className="space-y-2">
          <select value={pid} onChange={(e) => setPid(e.target.value)} className={selS} data-testid="finder-project"><option value="">Project</option>{projects.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}</select>
          {pid && <select value={tid} onChange={(e) => setTid(e.target.value)} className={selS} data-testid="finder-tower"><option value="">Tower</option>{towers.map((t) => <option key={t.id} value={t.id}>{t.name}</option>)}</select>}
          {tid && <div className="max-h-56 space-y-1 overflow-y-auto">{flats.map((f) => flatRow(f, "b"))}</div>}
        </div>}
    </div>
  );
}
