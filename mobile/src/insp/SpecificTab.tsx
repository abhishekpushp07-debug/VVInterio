import { useMemo, useState } from "react";
import { Text, View } from "react-native";

import { mediaUrl } from "@/src/api";
import { makeStyles } from "@/src/theme";
import { Btn, F, Seg } from "@/src/ui";
import { ZoomViewer, type ViewItem } from "@/src/ZoomViewer";
import { captionOf, provenance } from "./hearts";
import { TileGrid } from "./TileGrid";

const norm = (s: string) => (s || "").toLowerCase().replace(/[^a-z0-9]+/g, " ").trim();
// pages/insp2/specGroups.js matchRoom + groupSpecific
function matchRoom(flatRooms: { name: string }[], tagName: string) {
  const t = norm(tagName);
  const names = flatRooms.map((r) => norm(r.name));
  let i = names.findIndex((n) => n === t);
  if (i < 0) i = names.findIndex((n) => n.startsWith(t) || t.startsWith(n));
  if (i < 0) i = names.findIndex((n) => n.split(" ").includes(t.split(" ")[0]) && n.startsWith("master") === t.startsWith("master"));
  return i;
}
function groupSpecific(resolved: any, flatRooms: { name: string }[]) {
  const items: any[] = [];
  resolved.groups.forEach((g: any, gi: number) => g.rooms.forEach((r: any, ri: number) => r.items.forEach((x: any) => items.push({ ...x, catOrder: gi, roomOrder: r.order ?? ri }))));
  const rooms = new Map<string, any>();
  for (const x of items) {
    const i = matchRoom(flatRooms, x.room);
    const key = i >= 0 ? `flat-${i}` : `tag-${x.room_id}`;
    if (!rooms.has(key)) rooms.set(key, { key, label: i >= 0 ? flatRooms[i].name : x.room, order: i >= 0 ? i : 1000 + x.roomOrder, items: [] });
    rooms.get(key).items.push(x);
  }
  const out = [...rooms.values()].sort((a, b) => a.order - b.order);
  out.forEach((r) => {
    r.items.sort((a: any, b: any) => a.catOrder - b.catOrder);
    r.cats = [];
    r.items.forEach((x: any) => { const c = r.cats.find((k: any) => k.id === x.category_id); if (c) c.items.push(x); else r.cats.push({ id: x.category_id, name: x.category, items: [x] }); });
  });
  return out;
}

const line = (x: any) => `${provenance(x)}${x.level !== "any" ? ` · ${x.level_label}` : ""}`;

// pages/insp2/SpecificTab.jsx: this flat's pictures by the family's rooms, then category, with provenance
export function SpecificTab({ resolved, flatRooms, hearts, onHeart, onEmpty }: { resolved: any; flatRooms: { name: string }[]; hearts: Set<string>; onHeart: (x: any, on: boolean) => Promise<boolean>; onEmpty: () => void }) {
  const s = useStyles();
  const [room, setRoom] = useState("");
  const [cat, setCat] = useState("");
  const [open, setOpen] = useState<number | null>(null);
  const all = useMemo(() => groupSpecific(resolved, flatRooms), [resolved, flatRooms]);
  if (!resolved.count) return (
    <View style={s.empty} testID="insp2-specific-empty">
      <Text style={s.emptyTitle}>Pictures made for this home will appear here</Text>
      <Text style={s.muted}>Meanwhile, look through the inspiration boards together.</Text>
      <Btn label="See Inspirational" onPress={onEmpty} testID="insp2-specific-empty-btn" />
    </View>
  );
  const cats: { id: string; name: string; n: number }[] = [];
  all.forEach((r) => r.cats.forEach((c: any) => { const k = cats.find((y) => y.id === c.id); if (k) k.n += c.items.length; else cats.push({ id: c.id, name: c.name, n: c.items.length }); }));
  const shown = all.filter((r) => !room || r.key === room).map((r) => ({ ...r, cats: r.cats.filter((c: any) => !cat || c.id === cat) })).filter((r) => r.cats.length);
  const order: any[] = shown.flatMap((r) => r.cats.flatMap((c: any) => c.items));
  const views: ViewItem[] = order.map((x) => ({ key: x.id, uri: mediaUrl(x.asset_id, "large"), title: captionOf(x), raw: x, hearted: hearts.has(`specific:${x.id}`),
    meta: [x.caption && x.category, x.caption && x.room, x.level !== "any" ? x.level_label : "Any level"].filter(Boolean).join(" · "), sub: provenance(x) }));
  return (
    <View style={{ gap: 18 }} testID="insp2-specific">
      <Seg value={room} onChange={setRoom} testID="insp2-room" options={[{ value: "", label: `All rooms ${resolved.count}` }, ...all.map((r) => ({ value: r.key, label: `${r.label} ${r.items.length}` }))]} />
      <Seg value={cat} onChange={setCat} testID="insp2-cat" options={[{ value: "", label: "All categories" }, ...cats.map((c) => ({ value: c.id, label: `${c.name} ${c.n}` }))]} />
      {shown.map((r) => (
        <View key={r.key} style={{ gap: 10 }} testID={`insp2-room-group-${r.key}`}>
          <Text style={s.room}>{r.label} <Text style={s.muted}>{r.cats.reduce((a: number, c: any) => a + c.items.length, 0)} pictures</Text></Text>
          {r.cats.map((c: any) => (
            <View key={c.id} style={{ gap: 6 }} testID={`insp2-cat-group-${r.key}-${c.id}`}>
              <Text style={s.eyebrow}>{c.name}</Text>
              <TileGrid testID={`insp2-card-${r.key}-${c.id}`} ratio={4 / 3} onOpen={(i) => setOpen(order.indexOf(c.items[i]))}
                tiles={c.items.map((x: any) => ({ key: x.id, uri: mediaUrl(x.asset_id, "card"), title: captionOf(x), line: line(x), hearted: hearts.has(`specific:${x.id}`) }))} />
            </View>
          ))}
        </View>
      ))}
      {open !== null && <ZoomViewer items={views} index={open} onClose={() => setOpen(null)} testID="insp2-viewer" onHeart={(v, on) => onHeart(v.raw, on)} />}
    </View>
  );
}

const useStyles = makeStyles((c) => ({
  empty: { gap: 12, paddingVertical: 32, alignItems: "center" },
  emptyTitle: { fontFamily: F.serif, fontSize: 26, color: c.onSurface, textAlign: "center" },
  muted: { fontFamily: F.sans, fontSize: 13, color: c.muted },
  room: { fontFamily: F.serif, fontSize: 28, color: c.onSurface },
  eyebrow: { fontFamily: F.bold, fontSize: 11, letterSpacing: 1.6, textTransform: "uppercase", color: c.muted },
}));
