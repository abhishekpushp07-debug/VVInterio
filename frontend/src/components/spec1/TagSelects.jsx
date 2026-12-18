import { useEffect, useState } from "react";
import { api } from "../../lib/api";

export const LEVELS = [["any", "Any level"], ["minimal", "Minimal"], ["modern", "Modern"], ["luxe", "Luxe"]];
export const firstRoom = (tags, cid) => (tags?.cats.find((c) => c.id === cid)?.rooms || [])[0] || "";

// SPEC1: live CAT1 categories and rooms (Owner's order)
export function useSpecTags(on) {
  const [t, setT] = useState(null);
  useEffect(() => {
    if (!on) return;
    Promise.all([api.get("/tags?group=categories"), api.get("/tags?group=rooms")])
      .then(([c, r]) => setT({ cats: c.data.groups[0].tags, rooms: r.data.groups[0].tags }))
      .catch(() => setT({ cats: [], rooms: [] }));
  }, [on]);
  return t;
}

const cls = "glass h-10 rounded-xl px-2 text-sm text-ink";

// Category (required) → room defaults to the category's first room; level optional
export function TagSelects({ tags, value, onChange, testid, blank = "Category…", small }) {
  if (!tags) return null;
  const cat = tags.cats.find((c) => c.id === value.category_id);
  const order = cat ? [...cat.rooms, ...tags.rooms.map((r) => r.id).filter((id) => !cat.rooms.includes(id))] : tags.rooms.map((r) => r.id);
  const rname = (id) => tags.rooms.find((r) => r.id === id)?.name || id;
  const set = (k, v) => onChange(k === "category_id" ? { category_id: v, room_id: firstRoom(tags, v) } : { [k]: v });
  return <div className={`flex flex-wrap items-center gap-2 ${small ? "text-xs" : ""}`}>
    <select value={value.category_id || ""} onChange={(e) => set("category_id", e.target.value)} className={cls} data-testid={`${testid}-category`}>
      <option value="" disabled>{blank}</option>{tags.cats.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}</select>
    <select value={value.room_id || ""} onChange={(e) => set("room_id", e.target.value)} className={cls} data-testid={`${testid}-room`} disabled={!value.category_id}>
      <option value="" disabled>Room…</option>{order.map((id) => <option key={id} value={id}>{rname(id)}</option>)}</select>
    <select value={value.level || ""} onChange={(e) => set("level", e.target.value)} className={cls} data-testid={`${testid}-level`}>
      {!value.level && <option value="" disabled>Level…</option>}{LEVELS.map(([k, l]) => <option key={k} value={k}>{l}</option>)}</select>
  </div>;
}
