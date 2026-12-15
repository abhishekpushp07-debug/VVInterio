import { useCallback, useEffect, useState } from "react";
import { toast } from "sonner";
import { api, errMsg } from "../../lib/api";
import { PageHead, PrimaryButton, QuietButton } from "../../components/glass";
import { StatusPill } from "../../components/kit";
import { Roles } from "./MoodboardsChapter";
import { TrashButton } from "../../components/TrashButton";

const LV = [["minimal", "Minimal"], ["modern", "Modern"], ["royal", "Luxe"]];
const inp = "glass h-10 rounded-xl px-3 text-sm";

export default function BoardsAdmin() {
  const [g, setG] = useState(null);
  const [all, setAll] = useState([]);
  const [v, setV] = useState({ name: "", collection: "Warm neutrals", material_direction: "", hexes: ["#F4EFE6", "#E3D6C2", "#B08B67", "#D7C6AE", "#4E5A63"], levels: ["modern"] });
  const load = useCallback(() => api.get("/moodboards").then((r) => setG(r.data)), []);
  useEffect(() => { load(); }, [load]);
  useEffect(() => { api.get("/library/boards").then((r) => setAll(r.data.boards.filter((b) => b.hidden))); }, [g]);
  const patch = async (code, body, ok) => { try { await api.patch(`/moodboards/${code}`, body); toast.success(ok); load(); } catch (e) { toast.error(errMsg(e)); } };
  const add = async () => { try { const r = await api.post("/moodboards", { name: v.name, collection: v.collection, material_direction: v.material_direction, roles: v.hexes.map((hex) => ({ hex })), approved_levels: v.levels }); toast.success(`Board ${r.data.name} added`); setV({ ...v, name: "" }); load(); } catch (e) { toast.error(errMsg(e)); } };
  if (!g) return <div className="h-96 lg-skeleton rounded-3xl" />;
  return (
    <div className="space-y-8 pb-24" data-testid="boards-admin">
      <PageHead eyebrow="Studio" title="Mood boards" testid="boards-admin-title" />
      <section className="glass space-y-3 rounded-[26px] p-5" data-testid="board-add-form"><div className="eyebrow">Add a board</div>
        <div className="grid gap-2 md:grid-cols-3"><input className={inp} value={v.name} onChange={(e) => setV({ ...v, name: e.target.value })} placeholder="Board name" data-testid="board-add-name" />
          <select className={inp} value={v.collection} onChange={(e) => setV({ ...v, collection: e.target.value })} aria-label="Colour collection" data-testid="board-add-collection">{g.collections.map((c) => <option key={c}>{c}</option>)}</select>
          <input className={inp} value={v.material_direction} onChange={(e) => setV({ ...v, material_direction: e.target.value })} placeholder="Material direction" data-testid="board-add-material" /></div>
        <div className="flex flex-wrap items-center gap-2">{v.hexes.map((h, i) => <input key={i} type="color" value={h} onChange={(e) => setV({ ...v, hexes: v.hexes.map((x, j) => (j === i ? e.target.value.toUpperCase() : x)) })} aria-label={`Colour ${i + 1}`} className="h-10 w-14 rounded-lg" data-testid={`board-add-hex-${i}`} />)}
          {LV.map(([k, l]) => <label key={k} className="flex items-center gap-1 text-sm"><input type="checkbox" checked={v.levels.includes(k)} onChange={(e) => setV({ ...v, levels: e.target.checked ? [...v.levels, k] : v.levels.filter((x) => x !== k) })} data-testid={`board-add-level-${k}`} />{l}</label>)}
          <PrimaryButton onClick={add} disabled={v.name.trim().length < 2} data-testid="board-add-btn">Add board</PrimaryButton></div></section>
      <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">{g.boards.map((b) => <div key={b.code} className="glass space-y-2 rounded-2xl p-3" data-testid={`admin-board-${b.code}`}>
        <Roles roles={b.roles} /><div className="flex items-center justify-between"><div className="font-serif text-xl">{b.name}</div><span className="text-xs text-ink/50">{b.code}</span></div>
        <div className="flex flex-wrap items-center gap-2 text-xs">{LV.map(([k, l]) => <label key={k} className="flex items-center gap-1"><input type="checkbox" checked={b.approved_levels.includes(k)} onChange={(e) => patch(b.code, { approved_levels: e.target.checked ? [...b.approved_levels, k] : b.approved_levels.filter((x) => x !== k) }, "Approval updated")} data-testid={`admin-level-${b.code}-${k}`} />{l}</label>)}
          <QuietButton onClick={() => patch(b.code, { hidden: true }, "Board hidden — still kept on selections using it")} data-testid={`admin-hide-${b.code}`}>Hide</QuietButton>
          <TrashButton kind="board" id={b.code} label={b.name} onDone={load} compact testid={`admin-delete-${b.code}`} /></div></div>)}</div>
      {all.length > 0 && <section className="space-y-2" data-testid="hidden-boards"><div className="eyebrow">Hidden</div>{all.map((b) => <div key={b.code} className="flex items-center gap-3 text-sm"><StatusPill tone="amber">{b.code}</StatusPill>{b.name}<QuietButton onClick={() => patch(b.code, { hidden: false }, "Board shown again")} data-testid={`admin-unhide-${b.code}`}>Show again</QuietButton></div>)}</section>}
    </div>
  );
}
