import { Link } from "react-router-dom";
import { useCallback, useEffect, useState } from "react";
import { toast } from "sonner";
import { api, errMsg, media } from "../../lib/api";
import { Chip, GlassSearch, QuietButton, Segmented } from "../../components/glass";
import { HeartBtn } from "../p6/common";
import { BoardViewer } from "./BoardViewer";
import { CardActions } from "./CardActions";
import { Select as UiSelect, SelectContent, SelectItem, SelectTrigger, SelectValue } from "../../components/ui/select";
import { SafeImg } from "../../components/SafeImg";

const SORTS = [{ value: "room_style", label: "Room · Style" }, { value: "newest", label: "Newest" }, { value: "loved", label: "Most loved" }];
const PER = 48;

export async function heartBoard(fam, b, on) {
  const f = await api.get(`/families/${fam.id}/favourites`, { params: { unit_id: fam.unit_id } });
  await api.patch(`/families/${fam.id}/selection`, { unit_id: f.data.unit_id, version: f.data.version, op: "insp_heart", note: on ? undefined : "off",
    value: JSON.stringify({ kind: "poster", id: b.render_id, title: `${b.title} · ${b.room}`, asset_id: b.asset_id }) });
  toast.success(on ? `Saved to ${fam.name}` : `Removed from ${fam.name}`);
}

const ALL = "__all";
const Select = ({ label, value, onChange, opts, testid }) => (  // INSP5: the app's glass dropdown, not the browser's
  <UiSelect value={value || ALL} onValueChange={(v) => onChange(v === ALL ? "" : v)}>
    <SelectTrigger aria-label={label} data-testid={testid} className="glass min-h-[44px] w-auto min-w-[160px] gap-2 rounded-2xl border-0 px-3 text-sm text-ink"><SelectValue /></SelectTrigger>
    <SelectContent className="max-h-[60vh] rounded-2xl border-ink/10 bg-white/95 backdrop-blur-xl">
      <SelectItem value={ALL} className="min-h-[40px]" data-testid={`${testid}-all`}>{label}: all</SelectItem>
      {opts.map(([v, n, l]) => <SelectItem key={v} value={v} className="min-h-[40px]" data-testid={`${testid}-opt-${String(v).toLowerCase().replace(/[^a-z0-9]+/g, "-")}`}>{l || v} ({n})</SelectItem>)}
    </SelectContent>
  </UiSelect>
);

function Card({ b, i, onOpen, fam, onHeart, heartSlot, used }) {
  return <div className="glass animate-rise group overflow-hidden rounded-[22px]" style={{ animationDelay: `${(i % 12) * 25}ms` }} data-testid={`insp-card-${b.code}`}>
    <button type="button" onClick={onOpen} className="block w-full" data-testid={`insp-open-${b.code}`}>
      <SafeImg src={media(b.asset_id, "card")} alt={`${b.title} · ${b.room}`} title={b.title} loading="lazy" decoding="async" className="aspect-[4/5] w-full bg-paper-2 object-cover transition-transform duration-500 group-hover:scale-[1.02]" />
    </button>
    <div className="flex items-start justify-between gap-2 p-3"><div className="min-w-0"><div className="truncate text-sm font-semibold text-ink" data-testid={`insp-title-${b.code}`}>{b.title}</div>
      <div className="truncate text-xs text-ink/55">{b.room} · {b.level_label} · {b.code}</div>
      {used != null && <Link to={`/studio/vibe-search?q=${encodeURIComponent(b.code)}`} className="mt-1 inline-flex rounded-full bg-paper-2 px-2 py-0.5 text-[11px] font-semibold text-ink/75 hover:bg-paper-3" data-testid={`insp-usage-${b.code}`}>
        {used} {used === 1 ? "family" : "families"}</Link>}</div>
      {heartSlot ? heartSlot(b) : fam && <HeartBtn on={b.hearted} testid={`insp-heart-${b.code}`} label="Save board" onClick={() => onHeart(b)} />}</div></div>;
}

// CAT1: the Owner's order and names; values stay the existing strings
const liveOpts = (live, counts) => (live || Object.keys(counts).map((v) => ({ value: v, name: v }))).filter((r) => counts[r.value] != null).map((r) => [r.value, counts[r.value], r.name]);

export function BoardGallery({ preset = {}, fam, tv, onViewing, canMove, canReport, heartSlot, showUsage }) {
  const [usage, setUsage] = useState(null);  // VB1: per-board usage on the Studio card (same counting as Vibe search)
  useEffect(() => { if (showUsage) api.get("/vb1/usage").then((r) => setUsage(r.data.usage)).catch(() => setUsage(null)); }, [showUsage]);
  const [f, setF] = useState({ room: "", style: "", category: "", level: "", colour: "", q: "", sort: "room_style", rooms: [], ...preset });
  const [d, setD] = useState(null);
  const [rows, setRows] = useState([]);
  const [open, setOpen] = useState(null);
  const params = useCallback((page) => ({ ...Object.fromEntries(Object.entries(f).filter(([, v]) => v && v.length !== 0).map(([k, v]) => [k, Array.isArray(v) ? v.join(",") : v])),
    page, per: PER, family_id: fam?.id }), [f, fam?.id]);
  const load = useCallback(() => api.get("/inspiration/boards", { params: params(0) }).then((r) => { setD(r.data); setRows(r.data.boards); }).catch((e) => toast.error(errMsg(e))), [params]);
  useEffect(() => { const t = setTimeout(load, f.q ? 250 : 0); return () => clearTimeout(t); }, [load, f.q]);
  const more = () => api.get("/inspiration/boards", { params: params(d.page + 1) }).then((r) => { setD(r.data); setRows((x) => [...x, ...r.data.boards]); });
  const set = (k) => (v) => setF((x) => ({ ...x, [k]: v }));
  const onHeart = async (b) => { try { await heartBoard(fam, b, !b.hearted); setRows((x) => x.map((y) => (y.code === b.code ? { ...y, hearted: !b.hearted } : y))); } catch (e) { toast.error(errMsg(e)); } };
  const show = (code) => { setOpen(code); onViewing?.(code); };
  const filtered = ["room", "style", "category", "level", "colour", "q"].some((k) => f[k]) || f.rooms.length > 0;
  const c = d?.counts;
  return <div className="space-y-4" data-testid="insp-gallery">
    {!tv && <div className="flex flex-wrap items-center gap-2" data-testid="insp-filters">
      <GlassSearch value={f.q} onChange={set("q")} placeholder="Search style, title or mood" testid="insp-search" className="min-w-[220px] flex-1" />
      {c && <><Select label="Room" value={f.room} onChange={set("room")} opts={liveOpts(d.live?.room, c.room)} testid="insp-room" />
        <Select label="Style" value={f.style} onChange={set("style")} opts={liveOpts(d.live?.style, c.style)} testid="insp-style" />
        {d.live?.category && <Select label="Category" value={f.category} onChange={set("category")} opts={[...d.live.category].sort((a, b) => !(c.category?.[a.value]) - !(c.category?.[b.value])).map((r) => [r.value, c.category?.[r.value] || 0, r.name])} testid="insp-category" />}
        <Select label="Colour" value={f.colour} onChange={set("colour")} opts={Object.entries(c.colour).map(([v, n]) => [v, n])} testid="insp-colour" /></>}
      <Segmented value={f.sort} onChange={set("sort")} options={SORTS} testid="insp-sort" /></div>}
    {!tv && c && <div className="flex flex-wrap items-center gap-2" data-testid="insp-levels">
      {[["", "All levels"], ...Object.entries(d.levels)].map(([v, l]) => <Chip key={v || "all"} tone={f.level === v ? "sky" : "soft"} onClick={() => set("level")(v)} data-testid={`insp-level-${v || "all"}`}>
        {l}{v && ` (${c.level[v] || 0})`}</Chip>)}
      <span className="ml-auto text-sm font-semibold text-ink/70" data-testid="insp-count">{d.total} {d.total === 1 ? "board" : "boards"}{filtered ? ` of ${d.all}` : ""}</span>
      {f.rooms.length > 0 && <Chip tone="sky" onClick={() => set("rooms")([])} data-testid="insp-family-rooms">Family rooms: {f.rooms.join(", ")} ×</Chip>}
      {filtered && <QuietButton onClick={() => setF((x) => ({ ...x, room: "", style: "", category: "", level: "", colour: "", q: "", rooms: [] }))} data-testid="insp-show-all">Show all</QuietButton>}</div>}
    {!d ? <div className="grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-4 xl:grid-cols-6">{Array.from({ length: 12 }, (_, i) => <div key={i} className="lg-skeleton aspect-[4/5] rounded-[22px]" />)}</div>
      : <div className="grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-4 xl:grid-cols-6" data-testid="insp-grid">{rows.map((b, i) => <Card key={b.code} b={b} i={i} fam={fam} onOpen={() => show(b.code)} onHeart={onHeart} heartSlot={heartSlot} used={usage ? usage[b.code] || 0 : null} />)}</div>}
    {d && !rows.length && <p className="text-sm text-ink/55" data-testid="insp-empty">No boards match — try Show all.</p>}
    {d && rows.length < d.total && <QuietButton onClick={more} data-testid="insp-more">Show more ({d.total - rows.length} left)</QuietButton>}
    {open && <BoardViewer code={open} order={d.order} fam={fam} tv={tv} onGo={show} onHeart={onHeart} heartSlot={heartSlot} onClose={() => { setOpen(null); onViewing?.(null); }}
      extra={(canMove || canReport) ? (b, setB) => <CardActions kind="board" id={b.code} room={b.room} onMoved={() => { load(); api.get(`/inspiration/boards/${b.code}`).then((r) => setB({ ...b, ...r.data })); }} /> : null} />}
  </div>;
}
