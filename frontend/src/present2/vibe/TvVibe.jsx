import { BASE } from "../../lib/api";
import { SafeImg } from "../../components/SafeImg";
import { Swatch } from "./VibeCard";
import { catIcon } from "./icons";
import { tint } from "./ProductTile";

// VB1 TV: the Vibe Board mirrored read-only — rows, a Show All page, or the open board with its pieces; the chosen-room toast on top. No prices.
const tvImg = (aid, t, v = "card", w) => `${BASE}/api/public/tv/media/${aid}/${v}?token=${t}${w ? `&w=${w}` : ""}`;

function Tile({ v, t }) {
  return <figure className="min-w-0" data-testid={`tv-vb-card-${v.code}`}>
    <div className="aspect-[4/5] overflow-hidden rounded-[28px] bg-[#EFE9E0]">
      {v.colours_only ? <div className="flex h-full flex-col">{v.palette.map((p, i) => <span key={i} className="flex-1" style={{ background: p.hex }} />)}</div>
        : <SafeImg src={tvImg(v.asset_id, t, "card", 480)} alt="" title={v.title} className="h-full w-full object-cover" />}</div>
    <figcaption className="mt-3 truncate font-serif text-3xl text-ink">{v.title}</figcaption>
  </figure>;
}

function Piece({ p, t, palette, i }) {
  const Icon = catIcon(p.category);
  return <figure className="min-w-0"><div className="relative aspect-square overflow-hidden rounded-3xl bg-[#EFE9E0]">
    {p.asset_id ? <SafeImg src={tvImg(p.asset_id, t, "card", 480)} alt="" title={p.name} className="h-full w-full object-cover" />
      : <span className="flex h-full items-center justify-center" style={{ background: `${tint(palette, i)}29` }}><Icon className="h-14 w-14 text-ink/50" strokeWidth={1.1} /></span>}</div>
    <figcaption className="mt-2 line-clamp-2 text-xl text-ink/80">{p.name}</figcaption></figure>;
}

export function TvVibe({ v, t }) {
  return <section className="mx-auto max-w-[1760px] space-y-10" data-testid={`tv-vb-${v.mode}`}>
    {v.toast && <p className="fixed left-1/2 top-8 z-10 -translate-x-1/2 rounded-full bg-ink px-8 py-4 text-2xl font-semibold text-white shadow-2xl" data-testid="tv-vb-toast">{v.toast}</p>}
    {v.mode === "rows" && <><h1 className="font-serif text-7xl text-ink">Find your home's vibe</h1>
      {v.sections.map((s) => <div key={s.key} className="space-y-4" data-testid={`tv-vb-row-${s.key}`}><h2 className="font-serif text-4xl text-ink">{s.name} <span className="text-2xl text-ink/40">{s.count}</span></h2>
        <div className="grid grid-cols-6 gap-6">{s.boards.map((b) => <Tile key={b.code} v={b} t={t} />)}</div></div>)}</>}
    {v.mode === "showall" && <><h1 className="font-serif text-6xl text-ink">{v.row} <span className="text-3xl text-ink/40">{v.page + 1} / {v.pages}</span></h1>
      <div className="grid grid-cols-5 gap-6" data-testid="tv-vb-showall-grid">{v.boards.map((b) => <Tile key={b.code} v={b} t={t} />)}</div></>}
    {v.mode === "board" && <div className="grid gap-12 xl:grid-cols-[1.1fr_1fr]">
      <div className="overflow-hidden rounded-[36px] bg-[#EEE9E1]">{v.vibe.colours_only ? <div className="flex aspect-[4/5] flex-col">{v.vibe.palette.map((p, i) => <span key={i} className="flex-1" style={{ background: p.hex }} />)}</div>
        : <img src={tvImg(v.board.asset_id, t, "large")} alt={v.vibe.title} className="max-h-[84vh] w-full object-contain" data-testid="tv-vb-board-img" />}</div>
      <div className="space-y-6"><p className="text-2xl uppercase tracking-[0.2em] text-ink/45">{v.vibe.style}{v.board.room ? ` · ${v.board.room}` : ""}</p>
        <h1 className="font-serif text-7xl text-ink" data-testid="tv-vb-title">{v.vibe.title}</h1><Swatch palette={v.vibe.palette} className="h-5" />
        <div className="grid grid-cols-3 gap-6 pt-4">{v.tiles.map((p, i) => <Piece key={i} p={p} t={t} palette={v.vibe.palette} i={i} />)}</div></div>
    </div>}
  </section>;
}
