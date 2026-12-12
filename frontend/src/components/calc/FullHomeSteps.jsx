import { LEVELS } from "../../lib/calc";
import { Segmented } from "../glass";
import { FieldError, NumberField, Section, Tiles, Toggle } from "./Controls";
import { LevelPick } from "./RoomSteps";

const CARPET = { 1: 550, 2: 900, 3: 1300, 4: 1800, 5: 2500 };
export const roomList = (bhk) => ["living", "dining", "kitchen", ...Array.from({ length: Number(bhk) }, (_, i) => `bedroom_${i + 1}`), "puja", "foyer", "bathrooms", "balcony"];
export const roomName = (r) => ({ living: "Living", dining: "Dining", kitchen: "Kitchen", puja: "Puja", foyer: "Foyer", bathrooms: "Bathrooms (vanity)", balcony: "Balcony" }[r] || `Bedroom ${r.split("_")[1]}`);
export const allOff = (inp) => roomList(inp.bhk).every((r) => inp.rooms?.[r] === false);

function FHome({ inp, set, error, field }) {
  return (
    <div className="space-y-8">
      <Section title="How big is your home?"><Tiles options={[1, 2, 3, 4, 5].map((n) => ({ value: String(n), label: n === 5 ? "5+ BHK" : `${n} BHK`, sub: `${CARPET[n].toLocaleString("en-IN")} sq ft typical` }))}
        value={inp.bhk} onChange={(v) => set({ bhk: v, carpet: CARPET[v], rooms: {}, room_levels: {} })} testid="bhk-pick" cols="sm:grid-cols-5" /></Section>
      <div className="max-w-sm"><NumberField id="carpet" label="Carpet area" unit="sq ft" value={inp.carpet} onChange={(v) => set({ carpet: v })} error={field === "carpet" ? error : null} testid="carpet-input" /></div>
    </div>
  );
}

function FRooms({ inp, set }) {
  const rooms = inp.rooms || {};
  return (
    <Section title="Which rooms should we include?" sub="Each room uses its own calculator's typical design, scaled to your carpet area.">
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">{roomList(inp.bhk).map((r) => <Toggle key={r} label={roomName(r)} checked={rooms[r] !== false} onChange={(v) => set({ rooms: { ...rooms, [r]: v } })} testid={`room-toggle-${r}`} />)}</div>
      {allOff(inp) && <FieldError testid="rooms-error">Pick at least one room</FieldError>}
    </Section>
  );
}

function FLevels({ inp, set }) {
  const rl = inp.room_levels || {};
  const on = roomList(inp.bhk).filter((r) => inp.rooms?.[r] !== false);
  return (
    <div className="space-y-8">
      <Segmented options={[{ value: "one", label: "One level for the whole home" }, { value: "per_room", label: "A level per room" }]} value={inp.level_mode} onChange={(v) => set({ level_mode: v })} testid="level-mode" />
      <LevelPick inp={inp} set={set} sub={inp.level_mode === "per_room" ? "Rooms without their own choice use this level." : undefined} />
      {inp.level_mode === "per_room" && <div className="space-y-2" data-testid="room-levels">{on.map((r) => (
        <div key={r} className="glass flex flex-wrap items-center justify-between gap-3 rounded-2xl px-4 py-2">
          <span className="font-serif text-lg text-forest">{roomName(r)}</span>
          <Segmented options={LEVELS.map((l) => ({ value: l.key, label: l.theme }))} value={rl[r] || inp.level} onChange={(v) => set({ room_levels: { ...rl, [r]: v } })} testid={`room-level-${r}`} />
        </div>))}</div>}
    </div>
  );
}

export const fullHomeSteps = [{ title: "Home", C: FHome }, { title: "Rooms", C: FRooms }, { title: "Levels", C: FLevels }];
