import { Segmented } from "../glass";
import PlanDiagram from "./PlanDiagram";
import { Counter, FieldError, NumberField, Section, Tiles, Toggle } from "./Controls";
import { FT_PER_M } from "../../lib/calc";

const SHAPES = [
  { value: "straight", label: "Straight", sub: "One wall · A" },
  { value: "l", label: "L-shaped", sub: "Two walls · A, B" },
  { value: "u", label: "U-shaped", sub: "Three walls · A, B, C" },
  { value: "parallel", label: "Parallel", sub: "Two facing walls · A, B" },
];
const WALLS = { straight: ["a"], l: ["a", "b"], u: ["a", "b", "c"], parallel: ["a", "b"] };
const ACC = [["cutlery", "Cutlery organiser"], ["tandem", "Tandem drawer"], ["carousel", "Corner carousel"], ["bottle", "Bottle pull-out"], ["pantry", "Tall pantry pull-out"], ["wicker", "Wicker basket"]];
const APP = [["chimney", "Chimney"], ["hob", "Built-in hob"], ["oven", "Built-in oven"], ["dishwasher", "Dishwasher"]];

const Plan = ({ inp }) => <PlanDiagram shape={inp.shape} walls={inp.walls} island={inp.island} islandLength={inp.island_length} unit={inp.unit || "ft"} />;

export function KShape({ inp, set }) {
  return (
    <div className="space-y-8">
      <Section title="Which shape is your kitchen?" sub="We draw the plan as you go — walls are labelled A, B, C."><Tiles options={SHAPES} value={inp.shape} onChange={(v) => set({ shape: v })} testid="kitchen-shape" /></Section>
      <Plan inp={inp} />
    </div>
  );
}

export function KMeasure({ inp, set, error, field }) {
  const m = inp.unit === "m";
  const show = (ft) => (ft === "" || ft == null ? "" : m ? Math.round(ft / FT_PER_M * 100) / 100 : Math.round(ft * 100) / 100);
  const toFt = (v) => (v === "" ? "" : m ? v * FT_PER_M : v);
  return (
    <div className="space-y-8">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <Section title="Wall lengths" sub="Measure along the wall where cabinets will sit."><span /></Section>
        <Segmented options={[{ value: "ft", label: "Feet" }, { value: "m", label: "Metres" }]} value={inp.unit || "ft"} onChange={(v) => set({ unit: v })} testid="units" />
      </div>
      <div className="grid gap-4 sm:grid-cols-3">
        {WALLS[inp.shape].map((w) => (
          <NumberField key={w} id={`wall-${w}`} label={`Wall ${w.toUpperCase()}`} unit={m ? "m" : "ft"} value={show(inp.walls?.[w])}
            onChange={(v) => set({ walls: { ...inp.walls, [w]: toFt(v) } })} error={field === `wall_${w}` ? error : null} testid={`wall-${w}-input`} />
        ))}
      </div>
      <Toggle label="Add an island" sub="Default 6 ft — adds to base run and countertop" checked={inp.island} onChange={(v) => set({ island: v })} testid="island-toggle" />
      {inp.island && <div className="max-w-xs"><NumberField id="island-len" label="Island length" unit={m ? "m" : "ft"} value={show(inp.island_length)} onChange={(v) => set({ island_length: toFt(v) })} error={field === "island_length" ? error : null} testid="island-length-input" /></div>}
      <Plan inp={inp} />
    </div>
  );
}

export function KCabinets({ inp, set }) {
  const acc = inp.accessories || {};
  return (
    <div className="space-y-8">
      <Section title="Cabinets">
        <div className="grid gap-3 sm:grid-cols-2">
          <Toggle label="Loft above wall units" sub="Priced at 70 % of the cabinet rate" checked={inp.loft} onChange={(v) => set({ loft: v })} testid="loft-toggle" />
          <Toggle label="Countertop" sub="Granite · Quartz · Premium quartz / marble by level" checked={inp.countertop !== false} onChange={(v) => set({ countertop: v })} testid="countertop-toggle" />
          <Counter label="Tall units" sub="Pantry / appliance towers · 14 sq ft each" value={inp.tall_units} max={3} onChange={(v) => set({ tall_units: v })} testid="tall-units" />
        </div>
      </Section>
      <Section title="Accessories" sub="Per piece — each level uses its own hardware grade.">
        <div className="grid gap-3 sm:grid-cols-2">{ACC.map(([k, l]) => <Counter key={k} label={l} value={acc[k]} onChange={(v) => set({ accessories: { ...acc, [k]: v } })} testid={`acc-${k}`} />)}</div>
      </Section>
    </div>
  );
}

export function KAppliances({ inp, set }) {
  const ap = inp.appliances || {}, sv = inp.services || {};
  return (
    <div className="space-y-8">
      <Section title="Appliances" sub="Off by default — add only what you want us to supply.">
        <div className="grid gap-3 sm:grid-cols-2">{APP.map(([k, l]) => <Toggle key={k} label={l} checked={!!ap[k]} onChange={(v) => set({ appliances: { ...ap, [k]: v ? 1 : 0 } })} testid={`app-${k}`} />)}</div>
      </Section>
      <Section title="Services">
        <div className="grid gap-3 sm:grid-cols-2">
          <Counter label="Plumbing points" value={sv.plumbing} onChange={(v) => set({ services: { ...sv, plumbing: v } })} testid="svc-plumbing" />
          <Counter label="Electrical points" value={sv.electrical} max={20} onChange={(v) => set({ services: { ...sv, electrical: v } })} testid="svc-electrical" />
          <Toggle label="Backsplash tiling" sub="2 ft high along the walls" checked={!!sv.backsplash} onChange={(v) => set({ services: { ...sv, backsplash: v } })} testid="svc-backsplash" />
        </div>
      </Section>
    </div>
  );
}

export const kitchenSteps = [
  { title: "Shape", C: KShape },
  { title: "Measurements", C: KMeasure },
  { title: "Cabinets", C: KCabinets },
  { title: "Appliances", C: KAppliances },
];
export { FieldError };
