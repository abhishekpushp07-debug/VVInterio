import { useEffect, useMemo, useState } from "react";
import { api } from "../../lib/api";
import { LEVELS, inr } from "../../lib/calc";
import { GlassSearch } from "../glass";
import { Counter, FieldLabel, NumberField, Section, Tiles, Toggle } from "./Controls";

const LEVEL_TILES = LEVELS.map((l) => ({ value: l.key, label: `${l.theme} · ${l.word}` }));
const CORES = [["mdf", "MDF"], ["hdhmr", "HDHMR"], ["bwp", "BWP plywood"]];
const FINISHES = [["laminate", "Laminate"], ["membrane", "Membrane"], ["acrylic", "Acrylic"], ["pu", "PU"], ["veneer", "Veneer"], ["glass", "Glass"]];
const DEF = { minimal: { core: "hdhmr", finish: "laminate" }, modern: { core: "bwp", finish: "acrylic" }, royal: { core: "bwp", finish: "pu" } };
const selCls = "glass h-[52px] w-full rounded-2xl px-4 text-[15px] font-semibold text-forest outline-none";

export const LevelPick = ({ inp, set, sub }) => (
  <Section title="Which level are you leaning towards?" sub={sub || "We still show all three side by side — this one is highlighted."}>
    <Tiles options={LEVEL_TILES} value={inp.level} onChange={(v) => set({ level: v, core: "", finish: "" })} testid="level-pick" cols="sm:grid-cols-3" />
  </Section>
);

function WRoom({ inp, set }) {
  return (
    <div className="space-y-8">
      <Section title="Whose bedroom?"><Tiles options={[["master", "Master"], ["guest", "Guest"], ["kids", "Kids"], ["parents", "Parents"]].map(([value, label]) => ({ value, label }))} value={inp.room_type} onChange={(v) => set({ room_type: v })} testid="room-type" /></Section>
      <Section title="Wardrobe type"><Tiles options={[{ value: "swing", label: "Swing", sub: "Hinged shutters" }, { value: "sliding", label: "Sliding", sub: "+12 % for sliding systems" }, { value: "walkin", label: "Walk-in", sub: "Open dressing, by linear ft" }]} value={inp.wardrobe_type} onChange={(v) => set({ wardrobe_type: v })} testid="wardrobe-type" cols="sm:grid-cols-3" /></Section>
    </div>
  );
}

function WSize({ inp, set, error, field }) {
  return (
    <div className="space-y-8">
      <div className="grid gap-4 sm:grid-cols-2">
        <NumberField id="w-width" label={inp.wardrobe_type === "walkin" ? "Linear length" : "Wardrobe width"} unit="ft" value={inp.width} onChange={(v) => set({ width: v })} error={field === "width" ? error : null} testid="wardrobe-width-input" />
        <div><FieldLabel>Height</FieldLabel><Tiles options={[{ value: "standard", label: "Standard", sub: "7 ft" }, { value: "ceiling", label: "Up to ceiling", sub: "8 ft" }]} value={inp.height} onChange={(v) => set({ height: v })} testid="wardrobe-height" cols="" /></div>
      </div>
      <Toggle label="Loft above the wardrobe" sub="2 ft high, at 70 % of the wardrobe rate" checked={inp.loft} onChange={(v) => set({ loft: v })} testid="wardrobe-loft-toggle" />
    </div>
  );
}

function WMaterial({ inp, set }) {
  const d = DEF[inp.level];
  return (
    <div className="space-y-8">
      <LevelPick inp={inp} set={set} sub="Core and finish below apply to this level; the other two keep their standard specification." />
      <div className="grid gap-4 sm:grid-cols-2">
        <div><FieldLabel htmlFor="core">Core material</FieldLabel><select id="core" className={selCls} value={inp.core || d.core} onChange={(e) => set({ core: e.target.value })} data-testid="core-select">{CORES.map(([k, l]) => <option key={k} value={k}>{l}{k === d.core ? " (standard)" : ""}</option>)}</select></div>
        <div><FieldLabel htmlFor="finish">Shutter finish</FieldLabel><select id="finish" className={selCls} value={inp.finish || d.finish} onChange={(e) => set({ finish: e.target.value })} data-testid="finish-select">{FINISHES.map(([k, l]) => <option key={k} value={k}>{l}{k === d.finish ? " (standard)" : ""}</option>)}</select></div>
      </div>
    </div>
  );
}

function WExtras({ inp, set, error, field }) {
  const acc = inp.accessories || {};
  return (
    <div className="space-y-8">
      <Section title="Wardrobe accessories"><div className="grid gap-3 sm:grid-cols-2">{[["drawer", "Internal drawers"], ["trouser", "Trouser pull-out"], ["jewellery", "Jewellery tray"], ["mirror", "Mirror shutter"], ["profile_light", "Profile lighting"]].map(([k, l]) => <Counter key={k} label={l} value={acc[k]} onChange={(v) => set({ accessories: { ...acc, [k]: v } })} testid={`wacc-${k}`} />)}</div></Section>
      <Section title="Bedroom extras" sub="Optional — add what you want in the same estimate.">
        <Tiles options={[{ value: "", label: "No bed" }, { value: "queen", label: "Queen bed", sub: "with storage" }, { value: "king", label: "King bed", sub: "with storage" }]} value={inp.bed || ""} onChange={(v) => set({ bed: v })} testid="bed-pick" cols="sm:grid-cols-3" />
        <div className="grid gap-3 sm:grid-cols-2">
          <Toggle label="Side tables (pair)" checked={inp.side_tables} onChange={(v) => set({ side_tables: v })} testid="side-tables-toggle" />
          <Toggle label="Dresser" checked={inp.dresser} onChange={(v) => set({ dresser: v })} testid="dresser-toggle" />
          <Toggle label="Study table" checked={inp.study_table} onChange={(v) => set({ study_table: v })} testid="study-toggle" />
          <Toggle label="TV unit" checked={inp.tv_unit} onChange={(v) => set({ tv_unit: v })} testid="w-tv-toggle" />
          <Toggle label="False ceiling" sub="Room area at the level's typical design" checked={inp.false_ceiling} onChange={(v) => set({ false_ceiling: v })} testid="w-ceiling-toggle" />
          <Toggle label="Paint" sub="Walls = 2 × (L + W) × 10 ft × 0.85" checked={inp.paint} onChange={(v) => set({ paint: v })} testid="w-paint-toggle" />
        </div>
        {inp.tv_unit && <div className="grid gap-4 sm:grid-cols-2"><NumberField id="wtv-w" label="TV unit width" unit="ft" value={inp.tv_width} onChange={(v) => set({ tv_width: v })} error={field === "tv_width" ? error : null} testid="w-tv-width" /><NumberField id="wtv-h" label="TV unit height" unit="ft" value={inp.tv_height} onChange={(v) => set({ tv_height: v })} error={field === "tv_height" ? error : null} testid="w-tv-height" /></div>}
        {(inp.false_ceiling || inp.paint) && <div className="grid gap-4 sm:grid-cols-2"><NumberField id="w-L" label="Room length" unit="ft" value={inp.L} onChange={(v) => set({ L: v })} error={field === "L" ? error : null} testid="w-room-l" /><NumberField id="w-W" label="Room width" unit="ft" value={inp.W} onChange={(v) => set({ W: v })} error={field === "W" ? error : null} testid="w-room-w" /></div>}
      </Section>
    </div>
  );
}

export const wardrobeSteps = [{ title: "Room & type", C: WRoom }, { title: "Size", C: WSize }, { title: "Materials", C: WMaterial }, { title: "Extras", C: WExtras }];

export function useCeilingDesigns() {
  const [d, setD] = useState([]);
  useEffect(() => { api.get("/public/rates", { withCredentials: false }).then((r) => setD(r.data.data.ceiling.designs)); }, []);
  return d;
}

export function DesignPicker({ value, onChange, testid = "ceiling-design" }) {
  const designs = useCeilingDesigns();
  const [q, setQ] = useState("");
  const list = useMemo(() => designs.filter((x) => !q || `${x.title} ${x.family} ${x.tier}`.toLowerCase().includes(q.toLowerCase())).slice(0, 40), [designs, q]);
  const sel = designs.find((x) => x.key === value);
  const lvl = (k) => LEVELS.find((l) => l.key === k);
  return (
    <div className="space-y-3" data-testid={testid}>
      {sel && <div className="glass flex flex-wrap items-center justify-between gap-3 rounded-2xl px-4 py-3" data-testid={`${testid}-selected`}>
        <span><span className="block font-serif text-xl text-forest">{sel.title}</span><span className="text-xs text-ink/55">{sel.family} · {lvl(sel.level).theme} · {lvl(sel.level).word} · {inr(sel.low)}–{inr(sel.high)} / sq ft</span></span>
        <button type="button" onClick={() => onChange("")} className="min-h-[44px] px-3 text-sm font-semibold text-brass" data-testid={`${testid}-clear`}>Use typical design</button></div>}
      <GlassSearch value={q} onChange={setQ} placeholder="Search 325 Ceiling Studio designs — cove, coffer, wood…" testid={`${testid}-search`} />
      <div className="max-h-72 space-y-1 overflow-y-auto rounded-2xl border border-sand bg-white/50 p-2">
        {list.map((x) => (
          <button key={x.key} type="button" onClick={() => onChange(x.key)} data-testid={`${testid}-option-${x.code}`}
            className={`flex min-h-[48px] w-full items-center justify-between gap-3 rounded-xl px-3 text-left text-sm hover:bg-white ${value === x.key ? "bg-white ring-1 ring-brass/40" : ""}`}>
            <span><span className="font-semibold text-forest">{x.title}</span> <span className="text-xs text-ink/50">· {x.family}</span></span>
            <span className="shrink-0 text-xs font-semibold text-brass">{lvl(x.level).theme} · {inr(x.low)}–{inr(x.high)}/sq ft</span>
          </button>))}
      </div>
    </div>
  );
}

function LRoom({ inp, set, error, field }) {
  return (
    <div className="space-y-8">
      <Section title="Living & dining size" sub="Ceiling area = L × W · paint area = 2 × (L + W) × 10 ft × 0.85">
        <div className="grid gap-4 sm:grid-cols-2">
          <NumberField id="l-L" label="Length" unit="ft" value={inp.L} onChange={(v) => set({ L: v })} error={field === "L" ? error : null} testid="living-l-input" />
          <NumberField id="l-W" label="Width" unit="ft" value={inp.W} onChange={(v) => set({ W: v })} error={field === "W" ? error : null} testid="living-w-input" />
        </div>
      </Section>
      <Section title="TV / media unit">
        <Tiles options={[{ value: "", label: "None" }, { value: "low", label: "Low unit", sub: "2 ft high" }, { value: "wall_panel", label: "Wall panel", sub: "7 ft high" }, { value: "full_wall", label: "Full wall", sub: "9 ft high" }]} value={inp.tv_style || ""} onChange={(v) => set({ tv_style: v })} testid="tv-style" />
        {inp.tv_style && <div className="max-w-xs"><NumberField id="tv-w" label="TV unit width" unit="ft" value={inp.tv_width} onChange={(v) => set({ tv_width: v })} error={field === "tv_width" ? error : null} testid="tv-width-input" /></div>}
      </Section>
    </div>
  );
}

function LUnits({ inp, set, error, field }) {
  return (
    <div className="space-y-8">
      <div className="grid gap-4 sm:grid-cols-3">
        <NumberField id="crock" label="Crockery / display width" hint="7 ft high" unit="ft" value={inp.crockery_width || ""} onChange={(v) => set({ crockery_width: v })} error={field === "crockery_width" ? error : null} testid="crockery-input" />
        <NumberField id="shoe" label="Foyer shoe unit width" hint="3.5 ft high" unit="ft" value={inp.shoe_width || ""} onChange={(v) => set({ shoe_width: v })} error={field === "shoe_width" ? error : null} testid="shoe-input" />
        <NumberField id="panel" label="Wall panelling" unit="sq ft" value={inp.panelling || ""} onChange={(v) => set({ panelling: v })} error={field === "panelling" ? error : null} testid="panelling-input" />
      </div>
      <Section title="Puja unit"><Tiles options={[{ value: "", label: "None" }, { value: "small", label: "Small" }, { value: "medium", label: "Medium" }, { value: "large", label: "Large" }]} value={inp.puja || ""} onChange={(v) => set({ puja: v })} testid="puja-pick" /></Section>
      <div className="grid gap-3 sm:grid-cols-2">
        <Counter label="Lighting points" value={inp.lighting_points} max={40} onChange={(v) => set({ lighting_points: v })} testid="lighting-points" />
        <Toggle label="Paint" checked={inp.paint} onChange={(v) => set({ paint: v })} testid="l-paint-toggle" />
        <Toggle label="False ceiling" sub="Typical design for each level, or pick a Ceiling Studio design" checked={inp.false_ceiling} onChange={(v) => set({ false_ceiling: v })} testid="l-ceiling-toggle" />
      </div>
      {inp.false_ceiling && <DesignPicker value={inp.ceiling_design} onChange={(v) => set({ ceiling_design: v })} testid="l-ceiling-design" />}
    </div>
  );
}

function LFurniture({ inp, set }) {
  const lo = inp.loose || {};
  const pick = (keys, v) => set({ loose: { ...Object.fromEntries(Object.entries(lo).filter(([k]) => !keys.includes(k))), ...(v ? { [v]: 1 } : {}) } });
  const sofa = ["sofa_3_2", "sofa_3_1_1", "sofa_l"].find((k) => lo[k]) || "";
  const din = ["dining_4", "dining_6", "dining_8"].find((k) => lo[k]) || "";
  return (
    <div className="space-y-8">
      <Section title="Sofa set" sub="Optional loose furniture, per level."><Tiles options={[{ value: "", label: "None" }, { value: "sofa_3_2", label: "3 + 2" }, { value: "sofa_3_1_1", label: "3 + 1 + 1" }, { value: "sofa_l", label: "L-shaped" }]} value={sofa} onChange={(v) => pick(["sofa_3_2", "sofa_3_1_1", "sofa_l"], v)} testid="sofa-pick" /></Section>
      <Section title="Dining table"><Tiles options={[{ value: "", label: "None" }, { value: "dining_4", label: "4-seater" }, { value: "dining_6", label: "6-seater" }, { value: "dining_8", label: "8-seater" }]} value={din} onChange={(v) => pick(["dining_4", "dining_6", "dining_8"], v)} testid="dining-pick" /></Section>
      <Toggle label="Coffee table" checked={!!lo.coffee_table} onChange={(v) => set({ loose: { ...lo, coffee_table: v ? 1 : 0 } })} testid="coffee-toggle" />
    </div>
  );
}

export const livingSteps = [{ title: "Room & TV wall", C: LRoom }, { title: "Units & ceiling", C: LUnits }, { title: "Furniture", C: LFurniture }];

function CSize({ inp, set, error, field }) {
  return (
    <div className="space-y-8">
      <Section title="Ceiling size">
        <div className="flex flex-wrap gap-2">{[["size", "Room length × width"], ["area", "I know the area"]].map(([k, l]) => <button key={k} type="button" onClick={() => set({ mode: k })} className={`min-h-[44px] rounded-full border px-4 text-sm font-semibold ${inp.mode === k ? "border-blush-edge bg-blush text-ink" : "border-sand text-forest"}`} data-testid={`ceiling-mode-${k}`}>{l}</button>)}</div>
        {inp.mode === "area" ? <div className="max-w-xs"><NumberField id="c-area" label="Ceiling area" unit="sq ft" value={inp.area} onChange={(v) => set({ area: v })} error={field === "area" ? error : null} testid="ceiling-area-input" /></div>
          : <div className="grid gap-4 sm:grid-cols-2"><NumberField id="c-L" label="Length" unit="ft" value={inp.L} onChange={(v) => set({ L: v })} error={field === "L" ? error : null} testid="ceiling-l-input" /><NumberField id="c-W" label="Width" unit="ft" value={inp.W} onChange={(v) => set({ W: v })} error={field === "W" ? error : null} testid="ceiling-w-input" /></div>}
      </Section>
      <Counter label="Cove / spot lighting points" value={inp.lighting_points} max={60} onChange={(v) => set({ lighting_points: v })} testid="ceiling-lighting" />
    </div>
  );
}

function CDesign({ inp, set }) {
  return <Section title="Pick a Ceiling Studio design" sub="Each design carries its own ₹ / sq ft range. Skip to use each level's typical design."><DesignPicker value={inp.ceiling_design} onChange={(v) => set({ ceiling_design: v })} /></Section>;
}

export const ceilingSteps = [{ title: "Size", C: CSize }, { title: "Design", C: CDesign }];
