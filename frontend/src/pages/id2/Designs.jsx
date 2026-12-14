import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { toast } from "sonner";
import { api, errMsg } from "../../lib/api";
import { Chip, PageHead } from "../../components/glass";
import { useViewer } from "../../components/viewer/Viewer";
import { PicImg, picViewItem, useTaxonomy } from "../id1/common";
import { useAuth } from "../../lib/auth";
import { DesignAnalytics } from "./Analytics";

const Swatches = ({ pal, testid }) => (
  <span className="inline-flex gap-1" data-testid={testid}>{(pal || []).slice(0, 6).map((c) => <span key={c.hex} title={c.name} className="h-3.5 w-3.5 rounded-full ring-1 ring-black/10" style={{ background: c.hex }} />)}</span>
);

function DesignCard({ d, onView }) {
  return (
    <article className="glass flex flex-col overflow-hidden rounded-[24px]" data-testid={`design-card-${d.code}`}>
      <Link to={`/studio/designs/${d.code}`} className="relative block aspect-[4/3] bg-paper-2" data-testid={`design-open-${d.code}`}>
        <PicImg p={d.hero} className="absolute inset-0 h-full w-full" />
        <span className="absolute left-3 top-3 rounded-full bg-white/90 px-3 py-1 text-xs font-semibold tracking-wide text-forest" data-testid={`design-number-${d.code}`}>{d.label}</span>
      </Link>
      <div className="grid grid-cols-6 gap-0.5 bg-white/60 p-0.5" data-testid={`design-strip-${d.code}`}>
        {d.card_set.map((p, i) => <button key={p.id} type="button" onClick={() => onView(d, i)} className="aspect-square overflow-hidden" aria-label={`Open picture ${i + 1} of ${d.label}`}>
          <PicImg p={p} size="thumb" className="h-full w-full" imgClass="transition-transform duration-300 hover:scale-105" /></button>)}
      </div>
      <div className="flex flex-1 flex-col gap-1.5 p-4">
        <div className="flex items-center justify-between gap-2"><h3 className="truncate font-serif text-xl text-forest">{d.name}</h3>
          <Chip tone={d.status === "Live" ? "ok" : "soft"} data-testid={`design-status-${d.code}`}>{d.status}</Chip></div>
        <p className="line-clamp-1 text-xs text-ink/65">{d.story}</p>
        <div className="mt-auto flex items-center justify-between gap-2 text-xs text-ink/60"><Swatches pal={d.palette} testid={`design-palette-${d.code}`} /><span>{d.rooms} rooms</span></div>
        {d.missing?.length > 0 && <p className="text-xs text-amber-800" data-testid={`design-missing-${d.code}`}>Needs: {d.missing.join(", ")}</p>}
      </div>
    </article>
  );
}

const ROOMS = [["", "Whole design"], ["living", "Living rooms"], ["kitchen", "Kitchens"], ["master_bedroom", "Master bedrooms"], ["bedroom", "Bedrooms"], ["dining", "Dining"], ["bath", "Baths"], ["study", "Study"], ["pooja", "Pooja"], ["foyer", "Foyer"], ["balcony", "Balcony"], ["wardrobe_wall", "Wardrobes"], ["tv_wall", "TV walls"]];

function RoomCard({ d, onView }) {
  return (
    <button type="button" onClick={() => onView(d)} className="glass group block overflow-hidden rounded-[20px] text-left" data-testid={`design-roomcard-${d.code}`}>
      <div className="relative aspect-[4/3] bg-paper-2"><PicImg p={d.room_picture} className="absolute inset-0 h-full w-full" imgClass="transition-transform duration-500 group-hover:scale-[1.03]" />
        <span className="absolute left-3 top-3 rounded-full bg-white/90 px-3 py-1 text-xs font-semibold text-forest">{d.label}</span></div>
      <div className="p-3 text-sm font-semibold text-ink">{d.name}</div>
    </button>
  );
}

export default function Designs() {
  const [sp, setSp] = useSearchParams();  // ID3.05: room-first browse is deep-linkable (?level=minimal&room=living)
  const [lvl, setLvlState] = useState(sp.get("level") || "minimal");
  const [room, setRoomState] = useState(sp.get("room") || "");
  const sync = (k, v) => { const n = new URLSearchParams(sp); if (v) n.set(k, v); else n.delete(k); setSp(n, { replace: true }); };
  const setLvl = (v) => { setLvlState(v); sync("level", v); };
  const setRoom = (v) => { setRoomState(v); sync("room", v); };
  const [chip, setChip] = useState("");
  const [data, setData] = useState(null);
  const t = useTaxonomy();
  const { open } = useViewer();
  const { user } = useAuth();
  const [report, setReport] = useState(false);
  useEffect(() => { setData(null); setChip(""); api.get("/designs", { params: { level: lvl, ...(room ? { room } : {}) } }).then((r) => setData(r.data)).catch((e) => toast.error(errMsg(e))); }, [lvl, room]);
  const chips = data ? [...new Set(data.designs.flatMap((d) => [...(d.mood_words || []), ...(d.materials || []).map((m) => m.split(" ").slice(-1)[0].toLowerCase())]))].slice(0, 18) : [];
  const shown = data ? data.designs.filter((d) => !chip || [...(d.mood_words || []), ...(d.materials || []), ...(d.palette || []).map((c) => c.name || "")].join(" ").toLowerCase().includes(chip)) : [];
  const viewRoom = (d) => d.room_picture && open(shown.filter((x) => x.room_picture).map((x) => ({ ...picViewItem(x.room_picture, t), caption: `${x.label} · ${x.name}` })), shown.filter((x) => x.room_picture).findIndex((x) => x.code === d.code));
  const view = (d, i) => open(d.card_set.map((p) => ({ ...picViewItem(p, t), caption: `${d.label} · ${d.name}` })), i);
  return (
    <div className="space-y-6 pb-24" data-testid="designs-page">
      <PageHead eyebrow="Design · catalogue" title="Designs" testid="designs-title" />
      <div className="flex flex-wrap gap-2" role="tablist" data-testid="designs-levels">
        {(data?.levels || [{ code: "minimal", label: "Minimal" }, { code: "modern", label: "Modern" }, { code: "royal", label: "Luxe" }]).map((l) => (
          <button key={l.code} type="button" role="tab" aria-selected={lvl === l.code} onClick={() => setLvl(l.code)} data-testid={`designs-level-${l.code}`}
            className={`rounded-full px-4 py-2 text-sm font-semibold transition-colors ${lvl === l.code ? "bg-forest text-white" : "glass hover:bg-white"}`}>
            {l.label}{data?.counts?.[l.code] && <span className="ml-2 opacity-75">{data.counts[l.code].live} Live</span>}</button>))}
        {user?.role === "Owner" && <button type="button" onClick={() => setReport(!report)} aria-pressed={report} data-testid="designs-analytics-toggle"
          className={`ml-auto rounded-full px-4 py-2 text-sm font-semibold transition-colors ${report ? "bg-brass text-white" : "glass hover:bg-white"}`}>Views &amp; hearts</button>}
      </div>
      {report && <DesignAnalytics />}
      <div className="flex flex-wrap items-center gap-2" data-testid="designs-filters">
        <select value={room} onChange={(e) => setRoom(e.target.value)} className="glass rounded-full px-4 py-2 text-sm" data-testid="designs-room-select" aria-label="Browse by room">{ROOMS.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select>
        {chips.map((c) => <button key={c} type="button" onClick={() => setChip(chip === c ? "" : c)} data-testid={`designs-chip-${c.replace(/\s+/g, "-")}`}
          className={`rounded-full px-3 py-1 text-xs font-semibold transition-colors ${chip === c ? "bg-brass text-white" : "bg-white/70 text-ink/75 hover:bg-white"}`}>{c}</button>)}
      </div>
      {!data ? <div className="h-96 animate-pulse rounded-3xl bg-paper-2" /> : shown.length === 0 ? <p className="glass rounded-3xl p-8 text-ink/70" data-testid="designs-empty">Pictures coming</p> : room ? (
        <div className="grid grid-cols-2 gap-4 md:grid-cols-3 xl:grid-cols-4" data-testid="designs-room-grid">{shown.map((d) => <RoomCard key={d.code} d={d} onView={viewRoom} />)}</div>
      ) : (
        <div className="grid gap-5 sm:grid-cols-2 xl:grid-cols-3 2xl:grid-cols-4" data-testid="designs-grid">{shown.map((d) => <DesignCard key={d.code} d={d} onView={view} />)}</div>
      )}
    </div>
  );
}
