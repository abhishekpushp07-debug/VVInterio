import { useMemo, useState } from "react";
import { Heart } from "lucide-react";
import { media } from "../../lib/api";
import { captionOf, groupSpecific, provenance } from "./specGroups";
import { SpecViewer } from "./SpecViewer";

const Chip = ({ on, onClick, children, testid }) => <button type="button" onClick={onClick} aria-pressed={on} data-testid={testid}
  className={`shrink-0 rounded-full border px-4 py-1.5 text-sm transition-colors duration-200 ${on ? "border-ink bg-ink text-paper" : "border-ink/15 bg-white/60 text-ink/75 hover:border-ink/40"}`}>{children}</button>;

function Card({ x, hero, hearted, onOpen, eager, testid }) {
  return <figure className={`group relative overflow-hidden rounded-[22px] bg-white/70 shadow-[0_18px_40px_-28px_rgba(31,26,20,0.35)] ${hero ? "" : "mb-4 break-inside-avoid"}`} data-testid={testid}>
    <button type="button" onClick={onOpen} className="block w-full cursor-zoom-in text-left" aria-label={`Open ${captionOf(x)}`} data-testid={`${testid}-open`}>
      <img src={media(x.asset_id, hero ? "large" : "card")} alt={captionOf(x)} loading={eager ? "eager" : "lazy"} decoding="async"
        className={`w-full transition-transform duration-700 group-hover:scale-[1.02] ${hero ? "aspect-[16/9] max-h-[64vh] object-cover" : "h-auto"}`} />
    </button>
    <figcaption className="flex items-start justify-between gap-3 px-4 py-3">
      <div className="min-w-0"><div className={`font-serif text-ink ${hero ? "text-2xl" : "text-base"}`} data-testid={`${testid}-caption`}>{captionOf(x)}</div>
        <div className="mt-0.5 text-xs text-ink/55" data-testid={`${testid}-provenance`}>{provenance(x)}{x.level !== "any" ? ` · ${x.level_label}` : ""}</div></div>
      {hearted && <Heart className="mt-1 h-4 w-4 shrink-0 text-rose-500" fill="currentColor" data-testid={`${testid}-hearted`} />}
    </figcaption>
  </figure>;
}

// INSP2 REQ-1403..1406: this flat's Specific pictures, by the family's rooms then category; chips with counts; each room's first picture large
export function SpecificTab({ resolved, flatRooms, hearts, onHeart, onEmpty, viewerProps }) {
  const [room, setRoom] = useState("");
  const [cat, setCat] = useState("");
  const [open, setOpen] = useState(null);
  const all = useMemo(() => groupSpecific(resolved, flatRooms), [resolved, flatRooms]);
  if (!resolved.count) return <div className="mx-auto max-w-xl space-y-5 py-16 text-center" data-testid="insp2-specific-empty">
    <p className="font-serif text-3xl text-ink">Pictures made for this home will appear here</p>
    <p className="text-sm text-ink/60">Meanwhile, look through the inspiration boards together.</p>
    <button type="button" onClick={onEmpty} className="rounded-full bg-ink px-6 py-3 text-sm font-semibold text-paper transition-transform duration-200 hover:-translate-y-0.5" data-testid="insp2-specific-empty-btn">See Inspirational</button></div>;
  const cats = [];
  all.forEach((r) => r.cats.forEach((c) => { const k = cats.find((y) => y.id === c.id); if (k) k.n += c.items.length; else cats.push({ id: c.id, name: c.name, n: c.items.length }); }));
  const shown = all.filter((r) => !room || r.key === room).map((r) => ({ ...r, cats: r.cats.filter((c) => !cat || c.id === cat) })).filter((r) => r.cats.length);
  const order = shown.flatMap((r) => r.cats.flatMap((c) => c.items));
  let seen = 0;
  return <div className="space-y-8" data-testid="insp2-specific">
    <div className="space-y-2">
      <div className="flex gap-2 overflow-x-auto pb-1" data-testid="insp2-room-chips"><Chip on={!room} onClick={() => setRoom("")} testid="insp2-room-all">All rooms {resolved.count}</Chip>
        {all.map((r) => <Chip key={r.key} on={room === r.key} onClick={() => setRoom(room === r.key ? "" : r.key)} testid={`insp2-room-${r.key}`}>{r.label} {r.items.length}</Chip>)}</div>
      <div className="flex gap-2 overflow-x-auto pb-1" data-testid="insp2-cat-chips"><Chip on={!cat} onClick={() => setCat("")} testid="insp2-cat-all">All categories</Chip>
        {cats.map((c) => <Chip key={c.id} on={cat === c.id} onClick={() => setCat(cat === c.id ? "" : c.id)} testid={`insp2-cat-${c.id}`}>{c.name} {c.n}</Chip>)}</div>
    </div>
    {shown.map((r) => {
      const first = r.cats[0].items[0];
      return <section key={r.key} className="space-y-5" data-testid={`insp2-room-group-${r.key}`}>
        <div className="flex items-baseline gap-3"><h3 className="font-serif text-3xl text-ink sm:text-4xl">{r.label}</h3><span className="text-sm text-ink/50">{((n) => `${n} picture${n === 1 ? "" : "s"}`)(r.cats.reduce((a, c) => a + c.items.length, 0))}</span></div>
        <Card x={first} hero eager={seen++ < 2} hearted={hearts.has(`specific:${first.id}`)} onOpen={() => setOpen(order.indexOf(first))} testid={`insp2-hero-${r.key}`} />
        {r.cats.map((c) => { const rest = c.items.filter((x) => x !== first); return rest.length > 0 && <div key={c.id} className="space-y-3" data-testid={`insp2-cat-group-${r.key}-${c.id}`}>
          <div className="text-[11px] font-semibold uppercase tracking-[0.2em] text-ink/50">{c.name}</div>
          <div className="columns-1 gap-4 sm:columns-2 xl:columns-3">{rest.map((x) => <Card key={x.id} x={x} eager={seen++ < 6} hearted={hearts.has(`specific:${x.id}`)} onOpen={() => setOpen(order.indexOf(x))} testid={`insp2-card-${x.id}`} />)}</div></div>; })}
      </section>;
    })}
    {open !== null && <SpecViewer items={order} index={open} hearts={hearts} onHeart={onHeart} onClose={() => setOpen(null)} {...viewerProps} />}
  </div>;
}
