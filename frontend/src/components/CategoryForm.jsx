import { useEffect, useMemo, useState } from "react";
import { toast } from "sonner";
import { api, errMsg } from "../lib/api";
import { Chip, PrimaryButton, QuietButton, Segmented } from "./glass";
import { Dialog, DialogContent, DialogTitle } from "./ui/dialog";
import { inputCls, Label } from "../pages/People";
import { cn } from "../lib/utils";

const cap = (s) => (s ? s[0].toUpperCase() + s.slice(1) : s);
const blank = (theme) => ({ name: "", parent_id: null, aliases: [], icon: "", choice_type: "Single choice", segment: "Home", supply: "Configurable",
  units: ["Piece"], depends_on: [], excludes: [], placements: theme ? [{ theme, label: "", sequence: 0, rooms_include: [], rooms_exclude: [] }] : [] });

const Toggle = ({ on, children, onClick, testid, tone }) => (
  <button type="button" onClick={onClick} data-testid={testid}
    className={cn("min-h-[40px] rounded-xl border px-3 text-[12px] font-semibold transition-colors", on ? (tone || "border-blush-edge bg-blush text-ink") : "border-sand bg-white/70 text-ink/70 hover:border-forest/30")}>{children}</button>
);

export default function CategoryForm({ open, onOpenChange, meta, cats, theme, initial, onSaved }) {
  const [f, setF] = useState(blank(theme));
  const [sim, setSim] = useState([]);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  useEffect(() => { if (open) { setF(initial ? { ...blank(), ...initial } : blank(theme)); setError(""); setSim([]); } }, [open]); // eslint-disable-line
  useEffect(() => {
    if (!open || initial || f.name.trim().length < 3) { setSim([]); return undefined; }
    const t = setTimeout(() => api.get("/studio/categories/similar", { params: { name: f.name } }).then((r) => setSim(r.data.similar)).catch(() => {}), 250);
    return () => clearTimeout(t);
  }, [f.name, open, initial]);
  const parent = cats.find((c) => c.id === f.parent_id);
  const p0 = f.placements[0];
  const crumb = [p0 && cap(p0.theme), p0?.rooms_include?.[0], parent?.name, f.name || "New category"].filter(Boolean).join(" / ");
  const setP = (theme, patch) => setF({ ...f, placements: f.placements.map((p) => (p.theme === theme ? { ...p, ...patch } : p)) });
  const toggleTheme = (t) => setF({ ...f, placements: f.placements.some((p) => p.theme === t) ? f.placements.filter((p) => p.theme !== t)
    : [...f.placements, { theme: t, label: "", sequence: 0, rooms_include: [...(p0?.rooms_include || [])], rooms_exclude: [...(p0?.rooms_exclude || [])] }] });
  const cycleRoom = (p, r) => {
    const inc = p.rooms_include.includes(r), exc = p.rooms_exclude.includes(r);
    setP(p.theme, inc ? { rooms_include: p.rooms_include.filter((x) => x !== r), rooms_exclude: [...p.rooms_exclude, r] }
      : exc ? { rooms_exclude: p.rooms_exclude.filter((x) => x !== r) } : { rooms_include: [...p.rooms_include, r] });
  };
  const save = async (confirm_new = false) => {
    setBusy(true); setError("");
    const body = { ...f, confirm_new, placements: f.placements.map((p) => ({ ...p, label: p.label || null, sequence: Number(p.sequence) || 0 })) };
    try {
      const { data } = initial ? await api.put(`/studio/categories/${initial.id}`, body) : await api.post("/studio/categories", body);
      toast.success(initial ? "Category saved" : `${data.name} created as ${data.state}`);
      onOpenChange(false); onSaved?.(data);
    } catch (e) { setError(errMsg(e)); } finally { setBusy(false); }
  };
  const parents = useMemo(() => cats.filter((c) => c.id !== initial?.id && c.state !== "Retired"), [cats, initial]);
  if (!meta) return null;
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-h-[92vh] max-w-2xl overflow-y-auto border-0 bg-paper p-6 sm:p-8" data-testid="category-dialog">
        <DialogTitle className="display text-3xl">{initial ? "Edit category" : "Add category"}</DialogTitle>
        <div className="font-mono text-[12px] text-brass" data-testid="category-breadcrumb">{crumb}</div>
        <div className="mt-2 space-y-5">
          <div><Label htmlFor="cat-name">Name</Label><input id="cat-name" className={inputCls} value={f.name} onChange={(e) => setF({ ...f, name: e.target.value })} data-testid="category-name-input" /></div>
          {sim.length > 0 && (
            <div className="rounded-2xl border border-brass/30 bg-brass-tint p-4 text-sm" data-testid="similar-suggestion">
              <div className="font-semibold text-brass">A similar branch already exists</div>
              {sim.map((s) => <a key={s.id} href={`/design-studio/category/${s.id}`} className="mt-1 block font-serif text-lg text-forest underline-offset-4 hover:underline" data-testid={`similar-${s.id}`}>Open “{s.name}”</a>)}
            </div>
          )}
          <div><Label>Parent (optional)</Label>
            <select className={inputCls} value={f.parent_id || ""} onChange={(e) => setF({ ...f, parent_id: e.target.value || null })} data-testid="category-parent-select">
              <option value="">Top level</option>
              {parents.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
            </select>
          </div>
          <div><Label>Themes · one canonical category, one placement per theme</Label>
            <div className="flex flex-wrap gap-2">{meta.themes.map((t) => <Toggle key={t} on={f.placements.some((p) => p.theme === t)} onClick={() => toggleTheme(t)} testid={`placement-theme-${t}`}>{cap(t)}</Toggle>)}</div>
          </div>
          {f.placements.map((p) => (
            <div key={p.theme} className="space-y-3 rounded-2xl border border-sand bg-white/50 p-4" data-testid={`placement-${p.theme}`}>
              <div className="font-semibold text-forest">{cap(p.theme)} placement</div>
              <div className="grid gap-3 sm:grid-cols-[1fr_110px]">
                <input className={inputCls} placeholder={`${cap(p.theme)} label (defaults to name)`} value={p.label || ""} onChange={(e) => setP(p.theme, { label: e.target.value })} data-testid={`placement-label-${p.theme}`} aria-label={`${p.theme} label`} />
                <input type="number" className={inputCls} value={p.sequence} onChange={(e) => setP(p.theme, { sequence: e.target.value })} aria-label="Sequence" data-testid={`placement-seq-${p.theme}`} />
              </div>
              <div className="text-[11px] text-ink/55">Tap a room: include → exclude → neither</div>
              <div className="flex flex-wrap gap-1.5">{meta.rooms.map((r) => (
                <Toggle key={r} on={p.rooms_include.includes(r) || p.rooms_exclude.includes(r)} tone={p.rooms_exclude.includes(r) ? "border-red-300 bg-red-50 text-red-800 line-through" : undefined}
                  onClick={() => cycleRoom(p, r)} testid={`room-${p.theme}-${r.toLowerCase()}`}>{r}</Toggle>))}</div>
            </div>
          ))}
          <div className="grid gap-4 sm:grid-cols-2">
            <div><Label>Choice type</Label><select className={inputCls} value={f.choice_type} onChange={(e) => setF({ ...f, choice_type: e.target.value })} data-testid="category-choice-select">{meta.choice_types.map((c) => <option key={c}>{c}</option>)}</select></div>
            <div><Label>Icon (optional)</Label><input className={inputCls} value={f.icon || ""} onChange={(e) => setF({ ...f, icon: e.target.value })} data-testid="category-icon-input" /></div>
          </div>
          <div><Label>Home / Office</Label><Segmented options={meta.segments} value={f.segment} onChange={(v) => setF({ ...f, segment: v })} testid="category-segment" /></div>
          <div><Label>Supply</Label><Segmented options={["Configurable", "Fixed supply"]} value={f.supply} onChange={(v) => setF({ ...f, supply: v })} testid="category-supply" /></div>
          <div><Label>Quantity units</Label><div className="flex flex-wrap gap-2">{meta.units.map((u) => <Toggle key={u} on={f.units.includes(u)} onClick={() => setF({ ...f, units: f.units.includes(u) ? f.units.filter((x) => x !== u) : [...f.units, u] })} testid={`unit-${u.toLowerCase().replace(/\s+/g, "-")}`}>{u}</Toggle>)}</div></div>
          <div><Label>Aliases (comma separated)</Label><input className={inputCls} value={f.aliases.join(", ")} onChange={(e) => setF({ ...f, aliases: e.target.value.split(",").map((x) => x.trim()).filter(Boolean) })} data-testid="category-aliases-input" /></div>
          <div className="grid gap-4 sm:grid-cols-2">
            {[["depends_on", "Depends on"], ["excludes", "Excludes"]].map(([k, l]) => (
              <div key={k}><Label>{l}</Label>
                <select multiple className="glass min-h-[96px] w-full rounded-2xl p-2 text-sm" value={f[k]} onChange={(e) => setF({ ...f, [k]: Array.from(e.target.selectedOptions).map((o) => o.value) })} data-testid={`category-${k}`} aria-label={l}>
                  {parents.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
                </select>
              </div>))}
          </div>
          {error && <div role="alert" className="rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-medium text-red-800" data-testid="category-error">{error}</div>}
          <div className="flex flex-wrap gap-3">
            <PrimaryButton onClick={() => save(false)} loading={busy} disabled={!f.name.trim() || (sim.length > 0 && !initial)} data-testid="category-save-btn">{initial ? "Save category" : "Create category"}</PrimaryButton>
            {sim.length > 0 && !initial && <QuietButton onClick={() => save(true)} data-testid="category-create-anyway-btn">Create a new one anyway</QuietButton>}
          </div>
          {!initial && <div className="flex gap-2 text-xs text-ink/50"><Chip tone="soft">Saved as Draft until it has a design</Chip></div>}
        </div>
      </DialogContent>
    </Dialog>
  );
}
