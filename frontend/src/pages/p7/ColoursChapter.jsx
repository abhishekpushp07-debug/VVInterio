import { useEffect, useState } from "react";
import { Minus, Plus } from "lucide-react";
import { media } from "../../lib/api";
import { StaleBanner, useSelection } from "../p6/common";
import { RoomHeart, matchSpace, useRoomHearts } from "../../present2/RoomHeart";

// PRES2 REQ-823..830: Mood boards = colours per room. One tap on a board picks its named palette; fine-tune by removing or adding a board colour
const Swatch = ({ c, big, onClick, icon, testid }) => <button type="button" onClick={onClick} disabled={!onClick} title={`${c.name} ${c.hex}`} data-testid={testid}
  className={`group relative flex-1 overflow-hidden text-left ${big ? "min-w-[96px] rounded-[20px]" : "min-w-[18px]"}`}>
  <span style={{ background: c.hex }} className={`block ${big ? "h-24 sm:h-28" : "h-5"}`} />
  {big && <span className="block bg-white/85 px-2.5 py-1.5 text-xs leading-tight"><b className="text-ink">{c.name}</b><br /><span className="text-ink/50">{c.hex}</span></span>}
  {icon && <span className="absolute right-1.5 top-1.5 flex h-6 w-6 items-center justify-center rounded-full bg-white/90 text-ink opacity-80 transition-opacity duration-200 group-hover:opacity-100">{icon}</span>}
</button>;

function Row({ r, op, focus, active, hearts }) {
  const pal = r.palette;
  const board = pal && r.boards.find((b) => b.code === pal.board);
  const spare = board ? board.colours.filter((c) => !pal.colours.some((x) => x.hex === c.hex)) : [];
  return <section className="space-y-3" data-testid={`colours-room-${r.room_id}`}>
    <div className="flex flex-wrap items-baseline justify-between gap-3"><h3 className="font-serif text-3xl text-ink">{r.room}</h3>
      {pal && <span className="text-sm text-ink/60" data-testid={`colours-picked-${r.room_id}`}>From {pal.board_name}</span>}</div>
    {pal && <div className="pearl space-y-2 rounded-[26px] p-3" data-testid={`colours-palette-${r.room_id}`}>
      <div className="flex flex-wrap gap-2">{pal.colours.map((c) => <Swatch key={c.hex} c={c} big icon={pal.colours.length > 1 ? <Minus className="h-3.5 w-3.5" /> : null}
        onClick={pal.colours.length > 1 ? () => op({ op: "palette_edit", room_id: r.room_id, value: c.hex, note: "remove" }) : undefined} testid={`colours-swatch-${r.room_id}-${c.hex.slice(1)}`} />)}</div>
      {spare.length > 0 && pal.colours.length < 6 && <div className="flex flex-wrap items-center gap-2 text-xs text-ink/60"><span>Add from the board:</span>{spare.map((c) => <button key={c.hex} type="button"
        onClick={() => op({ op: "palette_edit", room_id: r.room_id, value: c.hex, note: "add" })} className="flex items-center gap-1.5 rounded-full bg-white/80 py-1 pl-1 pr-2.5 font-semibold text-ink" data-testid={`colours-add-${r.room_id}-${c.hex.slice(1)}`}>
        <span style={{ background: c.hex }} className="h-5 w-5 rounded-full ring-1 ring-ink/20" /><Plus className="h-3 w-3" />{c.name}</button>)}</div>}
    </div>}
    <div className="flex snap-x gap-3 overflow-x-auto pb-2" data-testid={`colours-boards-${r.room_id}`}>{r.boards.map((b) => <div key={b.code} className="relative shrink-0"><button type="button"
      onClick={() => { focus({ room_id: r.room_id, board: b.code }); op({ op: "palette_pick", room_id: r.room_id, value: b.code }); }}
      className={`glass w-[200px] shrink-0 snap-start overflow-hidden rounded-[22px] text-left transition-transform duration-200 hover:-translate-y-0.5 ${pal?.board === b.code ? "ring-2 ring-blush-edge" : ""} ${active === `${r.room_id}:${b.code}` ? "opacity-90" : ""}`}
      data-testid={`colours-board-${r.room_id}-${b.code}`}>
      <img src={media(b.asset_id, "card")} alt={b.title} loading="lazy" className="aspect-[3/4] w-full object-cover" />
      <span className="flex">{b.colours.map((c) => <span key={c.hex} title={`${c.name} ${c.hex}`} style={{ background: c.hex }} className="h-5 flex-1" />)}</span>
      <span className="block px-3 py-2 text-sm font-semibold text-ink">{b.name}</span></button>
      {hearts && <div className="absolute right-2 top-2"><RoomHeart c={{ key: `palette:${b.code}`, kind: "palette", title: b.title || b.name, asset_id: b.asset_id, source: "InDesign · Colours" }} preset={hearts.room(r)} testid={`palette-heart-${r.room_id}-${b.code}`} /></div>}</div>)}</div>
  </section>;
}

export default function ColoursChapter({ fid, unitId, theme, onFocus, hearts }) {
  const { data: d, op, stale, load, error } = useSelection(fid, unitId, `colours${theme ? `?theme=${theme}` : ""}`);
  const [act, setAct] = useState(null);
  const rh = useRoomHearts();
  const roomFor = (x) => matchSpace(rh?.spaces, x.room) || undefined;  // Colours: the palette's own room preselected
  useEffect(() => { onFocus({ theme }); }, [theme]); // eslint-disable-line react-hooks/exhaustive-deps
  if (!d && error) return <p className="pearl max-w-xl rounded-2xl p-5 text-sm text-ink/75" data-testid="colours-no-flat">{error}</p>;
  if (!d) return <div className="h-96 animate-pulse rounded-3xl bg-paper-2" data-testid="colours-loading" />;
  const focus = (x) => { setAct(`${x.room_id}:${x.board}`); onFocus({ ...x, theme }); };
  return <div className="space-y-8" data-testid="chapter-colours">
    <StaleBanner stale={stale} reload={load} />
    <div className="space-y-2"><h2 className="font-serif text-4xl text-ink sm:text-5xl">Mood boards</h2>
      <p className="pearl inline-block rounded-full px-4 py-1.5 text-sm font-semibold text-ink" data-testid="colours-label">{d.label}</p>
      {d.hint && <p className="text-xs font-semibold text-ink/55" data-testid="colours-staff-hint">Staff only: {d.hint}</p>}</div>
    {d.rooms.length ? d.rooms.map((r) => <Row key={r.room_id} r={r} op={op} focus={focus} active={act} hearts={hearts && { room: (x) => roomFor(x) }} />)
      : <p className="text-ink/65" data-testid="colours-no-rooms">No rooms are in scope yet. Mark rooms "Now" in Your flat.</p>}
  </div>;
}
