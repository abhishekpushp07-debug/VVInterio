import { useEffect, useState } from "react";
import { toast } from "sonner";
import { Columns3, Printer, Undo2 } from "lucide-react";
import { api, errMsg, media, BASE } from "../../lib/api";
import { EditorialCollage, heroOf, LEVEL } from "../p8/Collage";
import { Chip, PrimaryButton, QuietButton, Segmented } from "../../components/glass";
import { StatusPill } from "../../components/kit";
import { ProductImg, StaleBanner, useSelection } from "../p6/common";

export const Roles = ({ roles = [], big }) => <div className="flex w-full overflow-hidden rounded-2xl">{roles.map((r) => <div key={r.role} className="flex-1" title={`${r.role} · ${r.name} ${r.hex}`}>
  <div style={{ background: r.hex }} className={big ? "h-24" : "h-12"} />{big && <div className="bg-white/80 px-2 py-1.5 text-[11px] leading-tight"><b>{r.name}</b><br /><span className="text-ink/55">{r.role} · {r.hex}</span></div>}</div>)}</div>;

function BoardDetail({ code, rooms, op, onSee, close }) {
  const [b, setB] = useState(null);
  const [room, setRoom] = useState("");
  useEffect(() => { setB(null); api.get(`/moodboards/${code}`).then((r) => setB(r.data)).catch((e) => toast.error(errMsg(e))); }, [code]);
  if (!b) return <div className="h-80 animate-pulse rounded-3xl bg-paper-2" />;
  const acts = [{ label: "Back to board", close: true, testid: "viewer-open-board" },
    { label: room ? "Use for this room" : "Use for whole flat", primary: true, close: true, testid: "viewer-use-for-room", onClick: () => (room ? op({ op: "board_room", room_id: room, value: b.code }, { undo: () => op({ op: "board_undo" }) }) : op({ op: "board_flat", value: b.code }, { undo: () => op({ op: "board_undo" }) })) }];
  return <div className="space-y-4" data-testid="board-detail">
    <div className="flex flex-wrap items-baseline gap-3"><h2 className="font-serif text-4xl text-ink" data-testid="board-detail-name">{b.name}</h2><Chip>{b.type === "editorial" ? `Editorial · ${LEVEL[b.level]}` : b.collection}</Chip><QuietButton onClick={close} data-testid="board-detail-close">All boards</QuietButton>
      {b.type === "editorial" && <QuietButton onClick={() => window.open(`${BASE}/api/editorial/${b.code}/card.pdf`, "_blank")} data-testid="board-print-card"><Printer className="h-4 w-4" />Print board card</QuietButton>}</div>
    {b.type === "editorial" ? <EditorialCollage b={b} actions={acts} /> : <><Roles roles={b.roles} big />
    <p className="text-sm text-ink/70"><b>Material direction:</b> {b.material_direction}</p>
    <div className="flex flex-wrap gap-1.5 text-xs">Suits: {b.rooms.map((r) => <Chip key={r}>{r.replace("_", " ")}</Chip>)}</div></>}
    <div className="flex flex-wrap items-center gap-2">
      <select value={room} onChange={(e) => setRoom(e.target.value)} className="glass h-10 rounded-full px-3 text-sm" aria-label="Room" data-testid="board-room-select"><option value="">Choose a room…</option>{rooms.map((r) => <option key={r.room_id} value={r.room_id}>{r.room}</option>)}</select>
      <PrimaryButton disabled={!room} onClick={() => op({ op: "board_room", room_id: room, value: b.code }, { undo: () => op({ op: "board_undo" }) })} data-testid="board-assign-room-btn">Use for this room</PrimaryButton>
      <QuietButton onClick={() => op({ op: "board_flat", value: b.code }, { undo: () => op({ op: "board_undo" }) })} data-testid="board-assign-flat-btn">Use for whole flat</QuietButton>
      <QuietButton onClick={() => onSee(b.tones)} data-testid="board-see-products-btn">See products</QuietButton></div>
    {b.type !== "editorial" && <><div className="eyebrow">Swatches</div>
    <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">{b.swatches.map((s, n) => <div key={s.code} className="glass overflow-hidden rounded-2xl" data-testid={`swatch-${s.code}`}>
      <ProductImg id={s.asset_id} alt={s.name} className="aspect-square w-full" view={{ caption: `${s.name} · swatch`, testid: `swatch-open-${s.code}`, index: n, items: b.swatches.map((x) => ({ asset_id: x.asset_id, src: media(x.asset_id, "large"), thumb: media(x.asset_id, "thumb"), caption: `${x.name} · swatch`, credit: [x.licence, x.credit].filter(Boolean).join(" · "), actions: acts })) }} />
      <div className="space-y-1 p-2"><div className="text-xs font-semibold">{s.name}</div><div className="text-[10px] text-ink/50">{s.licence} · {s.credit}</div>
        <QuietButton onClick={() => op({ op: "sample_add", value: s.code }, { ok: `${s.name} added to samples` })} data-testid={`swatch-sample-${s.code}`}>Request samples</QuietButton></div></div>)}</div></>}
    <div className="eyebrow">Products in these tones</div>
    <div className="grid grid-cols-3 gap-2 sm:grid-cols-6">{b.products.map((p) => <div key={p.key} className="glass overflow-hidden rounded-xl" title={p.title}><ProductImg id={p.hero_asset} variant="thumb" className="aspect-square w-full" view={{ caption: p.title, actions: [{ label: "Open item", href: `/woa/item/${p.key}` }], testid: `product-open-${p.key}` }} /><div className="truncate p-1.5 text-[10px]">{p.title}</div></div>)}</div>
  </div>;
}

function Summary({ d, op }) {
  return <section className="glass space-y-2 rounded-[26px] p-4" data-testid="board-summary"><div className="flex items-center justify-between"><div className="eyebrow">Rooms & boards</div>
    <QuietButton onClick={() => op({ op: "board_undo" }, { ok: "Previous board restored" })} data-testid="board-undo-btn"><Undo2 className="h-4 w-4" />Undo</QuietButton></div>
    {d.rooms.map((r) => <div key={r.room_id} className="grid items-center gap-2 border-t border-sand pt-2 sm:grid-cols-[140px_1fr_auto]" data-testid={`board-room-${r.room_id}`}>
      <div className="text-sm font-semibold text-ink">{r.room}</div>
      <div className="min-w-0 space-y-1"><div className="flex items-center gap-2 text-sm"><span className="flex h-4 w-16 overflow-hidden rounded-full">{r.board?.roles.map((x) => <span key={x.role} className="flex-1" style={{ background: x.hex }} />)}</span>{r.board?.name}</div>
        <input defaultValue={r.mood_words} onBlur={(e) => e.target.value !== r.mood_words && op({ op: "mood_words", room_id: r.room_id, note: e.target.value }, { ok: "Mood words saved" })} placeholder="Mood words e.g. calm, warm, linen"
          className="w-full rounded-lg border border-sand bg-white/70 px-2 py-1 text-xs" aria-label={`Mood words for ${r.room}`} data-testid={`mood-words-${r.room_id}`} />
        {r.history?.length > 0 && <details className="text-[11px] text-ink/55" data-testid={`board-history-${r.room_id}`}><summary className="cursor-pointer">History ({r.history.length})</summary>
          {[...r.history].reverse().map((h) => <div key={h.id}>{h.ist} · {h.actor} · {h.from || "style anchor"} → {h.to || "style anchor"}{h.undo ? " (undo)" : ""}</div>)}</details>}</div>
      <StatusPill tone={r.state === "Custom" ? "pink" : "sky"} data-testid={`board-state-${r.room_id}`}>{r.state}</StatusPill></div>)}
    {d.samples.length > 0 && <div className="border-t border-sand pt-2 text-sm" data-testid="sample-list"><b>Samples requested:</b> {d.samples.map((s) => <Chip key={s.code}>{s.name}</Chip>)}</div>}</section>;
}

export default function MoodboardsChapter({ fid, unitId, onFocus, onSee }) {
  const { data: d, op, stale, load } = useSelection(fid, unitId, "moodboards");
  const [g, setG] = useState(null);
  const [level, setLevel] = useState("");
  const [col, setCol] = useState("");
  const [open, setOpen] = useState(null);
  const [cmp, setCmp] = useState(false);
  const [kind, setKind] = useState("");
  useEffect(() => { api.get("/moodboards", { params: { level: level || undefined, collection: kind ? undefined : col || undefined, type: kind || undefined } }).then((r) => setG(r.data)); }, [level, col, kind]);
  useEffect(() => { onFocus({ board: open }); }, [open]); // eslint-disable-line react-hooks/exhaustive-deps
  if (!d || !g) return <div className="h-96 animate-pulse rounded-3xl bg-paper-2" />;
  if (!d.chosen) return <div className="py-16" data-testid="moodboards-no-style"><h2 className="font-serif text-5xl text-ink">Choose an InDesign style first</h2></div>;
  const ticked = d.compare.map((b) => b.code);
  const tick = (code, on) => { if (on && ticked.length >= 3) { toast.error("Compare up to 3 boards"); return; } op({ op: "board_compare", value: code, note: on ? "on" : "off" }); };
  return (
    <div className="space-y-5" data-testid="chapter-moodboards">
      <StaleBanner stale={stale} reload={load} />
      <div className="grid gap-6 xl:grid-cols-[2fr_1fr]">
        <div className="min-w-0 space-y-4">
          {cmp ? <div className="space-y-3" data-testid="board-compare"><div className="flex justify-between"><div className="eyebrow">Compare boards</div><QuietButton onClick={() => setCmp(false)} data-testid="board-compare-close">Close compare</QuietButton></div>
            <div className="grid gap-3 md:grid-cols-3">{d.compare.map((b) => <div key={b.code} className="glass space-y-2 rounded-2xl p-3"><div className="font-serif text-2xl">{b.name}</div><Roles roles={b.roles} big /><p className="text-xs text-ink/65">{b.material_direction}</p></div>)}</div></div>
            : open ? <BoardDetail code={open} rooms={d.rooms} op={op} onSee={onSee} close={() => setOpen(null)} /> : <>
              <div className="flex flex-wrap items-center gap-2"><Segmented value={level} onChange={setLevel} testid="board-level" options={[{ value: "", label: "All" }, { value: "minimal", label: "Minimal" }, { value: "modern", label: "Modern" }, { value: "royal", label: "Luxe" }]} />
                <button type="button" onClick={() => setKind(kind ? "" : "editorial")} aria-pressed={!!kind} className={`h-10 rounded-full px-4 text-sm font-semibold ${kind ? "droplet-pill" : "glass text-ink/70"}`} data-testid="board-editorial-filter">Editorial</button>
                {!kind && <select value={col} onChange={(e) => setCol(e.target.value)} className="glass h-10 rounded-full px-3 text-sm" aria-label="Colour collection" data-testid="board-collection"><option value="">All colour collections</option>{g.collections.map((c) => <option key={c}>{c}</option>)}</select>}
                <span className="text-xs text-ink/55" data-testid="board-count">{g.total} boards</span>
                {ticked.length > 0 && <QuietButton onClick={() => setCmp(true)} data-testid="board-compare-open"><Columns3 className="h-4 w-4" />Compare {ticked.length}</QuietButton>}</div>
              <div className="grid grid-cols-2 gap-3 md:grid-cols-3 2xl:grid-cols-4">{g.boards.map((b) => <div key={b.code} className={`glass overflow-hidden rounded-2xl ${d.anchor === b.code ? "ring-2 ring-blush-edge" : ""}`} data-testid={`board-${b.code}`}>
                <button type="button" onClick={() => setOpen(b.code)} className="block w-full text-left" data-testid={`board-open-${b.code}`}>{b.type === "editorial" && heroOf(b) && <img src={media(heroOf(b).asset_id, "card")} alt={`${b.name} — AI concept`} className="aspect-[4/3] w-full object-cover" />}<Roles roles={b.roles} /><div className="p-3"><div className="font-serif text-xl leading-tight">{b.name}</div><div className="text-[11px] text-ink/55">{b.type === "editorial" ? `Editorial · ${LEVEL[b.level]}` : b.collection}{d.anchor === b.code ? " · style anchor" : ""}</div></div></button>
                <label className="flex items-center gap-1.5 px-3 pb-3 text-xs font-semibold text-ink/70"><input type="checkbox" checked={ticked.includes(b.code)} onChange={(e) => tick(b.code, e.target.checked)} data-testid={`board-compare-${b.code}`} />Compare</label></div>)}</div></>}
        </div>
        <Summary d={d} op={op} />
      </div>
    </div>
  );
}
