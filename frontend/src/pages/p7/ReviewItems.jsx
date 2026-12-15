import { ProductImg } from "../p6/common";
import { OffToggle, toggleOff } from "../p6/Pres3";

const GROUPS = ["Furniture", "Storage", "Finishing touches", "Custom items"];

function Item({ x, op }) {
  return <div className={`flex items-center gap-3 border-t border-sand py-2 transition-opacity duration-200 ${x.off ? "opacity-45" : ""}`} data-testid={`review-item-${x.key}`} data-off={x.off ? "true" : "false"}>
    <ProductImg id={x.asset} variant="thumb" alt={x.title} className="h-11 w-11 shrink-0 rounded-lg" />
    <div className="min-w-0 flex-1"><div className={`truncate text-sm font-semibold ${x.off ? "line-through" : ""}`}>{x.retained ? `Yours (retained): ${x.title}` : x.title}</div>
      <div className="truncate text-xs text-ink/55">{x.category}{x.remarks ? ` · ${x.remarks}` : ""}</div></div>
    {!x.retained && <OffToggle off={x.off} onToggle={() => toggleOff(op, x.key, x.off)} testid={`review-off-${x.key}`} />}</div>;
}

export function ReviewItems({ d, op }) {
  const rooms = d.rooms.filter((r) => r.groups);
  if (!rooms.length) return null;
  const all = rooms.flatMap((r) => r.groups.flatMap((g) => g.items));
  const off = all.filter((x) => x.off).length;
  return <section className="space-y-4" data-testid="review-items">
    <div className="flex flex-wrap items-baseline gap-3"><div className="eyebrow">Everything in your flat</div>
      <span className="text-sm font-semibold text-ink" data-testid="review-items-count">{all.length - off} items</span>{off > 0 && <span className="text-sm text-ink/55" data-testid="review-items-off">· {off} not taking</span>}</div>
    <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">{rooms.map((r) => <div key={r.room} className="glass min-w-0 space-y-2 rounded-[22px] p-4" data-testid={`review-items-room-${r.room_id}`}>
      <div className="flex items-baseline justify-between gap-2"><h4 className="font-serif text-2xl text-ink">{r.room}</h4><span className="text-xs text-ink/50">{r.size}</span></div>
      {r.palette && <div className="flex h-2.5 overflow-hidden rounded-full" title={r.palette.colours.map((c) => c.name).join(", ")}>{r.palette.colours.map((c) => <span key={c.hex} className="flex-1" style={{ background: c.hex }} />)}</div>}
      {GROUPS.map((g) => { const grp = r.groups.find((x) => x.group === g); return grp && <div key={g} data-testid={`review-group-${r.room_id}-${g.replace(/ /g, "-").toLowerCase()}`}>
        <div className="pt-2 text-[11px] font-semibold uppercase tracking-[0.14em] text-ink/50">{g} · {grp.items.length}</div>{grp.items.map((x) => <Item key={x.key} x={x} op={op} />)}</div>; })}
    </div>)}</div>
  </section>;
}
