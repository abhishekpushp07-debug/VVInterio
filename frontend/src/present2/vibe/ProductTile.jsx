import { SafeImg } from "../../components/SafeImg";
import { src } from "../cards/Card";
import { sized } from "../../lib/imageCache";
import { catIcon } from "./icons";

// VB1 — a product in a board's detail: its own crop / seen product / library look-alike picture, else a premium named tile.
// Every tile has the same square picture area and radius; the caption below holds the name (two lines) and where it comes from.
const media = (aid) => (aid ? src(`/api/media/${aid}/card`) : null);

export const tint = (palette, i = 0) => {
  const list = (palette || []).map((p) => p.hex).filter(Boolean);
  return list.length ? list[(i + 1) % list.length] : "#C9BFAE";
};

function NameTile({ p, colour }) {
  const Icon = catIcon(p.category);
  return <span className="relative flex h-full w-full flex-col items-center justify-center gap-3 overflow-hidden" data-testid="vb-name-tile">
    <span className="absolute inset-0" style={{ background: colour, opacity: 0.16 }} />
    <span className="absolute inset-x-6 bottom-5 h-px" style={{ background: colour, opacity: 0.45 }} />
    <Icon className="relative h-10 w-10" strokeWidth={1.1} style={{ color: colour, filter: "saturate(0.85) brightness(0.72)" }} />
  </span>;
}

export function ProductTile({ p, palette, i, testid }) {
  const url = media(p.asset_id);
  const colour = tint(palette, i);
  const caption = p.kind === "seen" ? "Seen in this board" : p.lookalike || !url ? "From the vibe" : "In this board";
  return <figure className="group" data-testid={testid} data-how={p.how || (p.kind === "seen" ? "seen" : p.asset_id ? "board crop" : "name tile")}>
    <div className="relative aspect-square overflow-hidden rounded-[18px] bg-paper-2 ring-1 ring-ink/5">
      {!url ? <NameTile p={p} colour={colour} />
        : p.low_res ? <span className="flex h-full w-full items-center justify-center" style={{ background: `${colour}26` }}>
          <SafeImg src={url} alt={p.name} title={p.name} small className="h-24 w-24 rounded-xl object-cover shadow-sm" /></span>
          : <SafeImg src={sized(url, 480)} alt={p.name} title={p.name} loading="lazy" decoding="async"
            className="h-full w-full object-cover transition-transform duration-500 group-hover:scale-[1.04]" />}
    </div>
    <figcaption className="mt-2.5 px-0.5">
      <p className="line-clamp-2 min-h-[2.5em] text-[13px] font-semibold leading-snug text-ink">{p.name}</p>
      <p className="mt-0.5 text-[11px] text-ink/45">{caption}</p>
    </figcaption>
  </figure>;
}
