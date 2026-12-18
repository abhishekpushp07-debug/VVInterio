// INSP2: group a flat's resolved Specific pictures by the family's rooms (flat order), then by category (CAT1 order)
const norm = (s) => (s || "").toLowerCase().replace(/[^a-z0-9]+/g, " ").trim();

export function matchRoom(flatRooms, tagName) {
  const t = norm(tagName);
  const names = flatRooms.map((r) => norm(r.name));
  let i = names.findIndex((n) => n === t);
  if (i < 0) i = names.findIndex((n) => n.startsWith(t) || t.startsWith(n));
  if (i < 0) i = names.findIndex((n) => n.split(" ").includes(t.split(" ")[0]) && (n.startsWith("master") === t.startsWith("master")));  // "Bedroom" never lands in "Master bedroom"
  return i;
}

export const provenance = (x) => x.origin_label || ({ "From this flat": "Made for this flat", "From this home": "Made for this home" }[x.from])
  || (x.from?.startsWith("From tower") ? "Made for this tower" : x.from?.startsWith("From project") ? "Made for this project" : x.from || "");

export const captionOf = (x) => x.caption || `${x.category} · ${x.room}`;

export function groupSpecific(resolved, flatRooms) {
  const items = [];
  resolved.groups.forEach((g, gi) => g.rooms.forEach((r, ri) => r.items.forEach((x) => items.push({ ...x, catOrder: gi, roomOrder: r.order ?? ri }))));
  const rooms = new Map();
  for (const x of items) {
    const i = matchRoom(flatRooms, x.room);
    const key = i >= 0 ? `flat-${i}` : `tag-${x.room_id}`;
    if (!rooms.has(key)) rooms.set(key, { key, label: i >= 0 ? flatRooms[i].name : x.room, order: i >= 0 ? i : 1000 + x.roomOrder, items: [] });
    rooms.get(key).items.push(x);
  }
  const out = [...rooms.values()].sort((a, b) => a.order - b.order);
  out.forEach((r) => {
    r.items.sort((a, b) => a.catOrder - b.catOrder);
    r.cats = [];
    r.items.forEach((x) => { const c = r.cats.find((k) => k.id === x.category_id); if (c) c.items.push(x); else r.cats.push({ id: x.category_id, name: x.category, items: [x] }); });
  });
  return out;
}
