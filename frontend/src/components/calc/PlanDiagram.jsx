const WALLS = { straight: ["a"], l: ["a", "b"], u: ["a", "b", "c"], parallel: ["a", "b"] };

export default function PlanDiagram({ shape, walls, island, islandLength = 6, unit = "ft", testid = "plan-diagram" }) {
  const v = (k) => Math.max(3, Math.min(30, Number(walls?.[k]) || 3));
  const a = v("a"), b = v("b"), c = v("c");
  const D = 2.2;
  let segs = [];
  let w, h;
  if (shape === "straight") { w = a; h = D * 2.4; segs = [{ k: "a", x: 0, y: 0, w: a, h: D }]; }
  else if (shape === "l") { w = a; h = b; segs = [{ k: "a", x: 0, y: 0, w: a, h: D }, { k: "b", x: 0, y: 0, w: D, h: b }]; }
  else if (shape === "u") { w = a; h = Math.max(b, c); segs = [{ k: "a", x: 0, y: 0, w: a, h: D }, { k: "b", x: 0, y: 0, w: D, h: b }, { k: "c", x: a - D, y: 0, w: D, h: c }]; }
  else { const gap = 4.5; w = Math.max(a, b); h = D * 2 + gap; segs = [{ k: "a", x: 0, y: 0, w: a, h: D }, { k: "b", x: 0, y: D + gap, w: b, h: D }]; }
  const isl = island ? { w: Math.max(2, Math.min(20, Number(islandLength) || 6)), h: 3 } : null;
  if (isl) h = Math.max(h, D + 3.5 + isl.h + 0.5);
  const pad = 3.2;
  const vb = `${-pad} ${-pad} ${Math.max(w, isl ? isl.w + 3 : 0) + pad * 2} ${h + pad * 2}`;
  const fmt = (ft) => (unit === "m" ? `${(ft * 0.3048).toFixed(2)} m` : `${Number(ft).toLocaleString("en-IN", { maximumFractionDigits: 1 })} ft`);
  const label = (s) => {
    const horiz = s.w >= s.h;
    const cx = s.x + s.w / 2, cy = s.y + s.h / 2;
    const len = WALLS[shape].includes(s.k) ? { a, b, c }[s.k] : 0;
    return (
      <g key={`l-${s.k}`}>
        <circle cx={horiz ? cx : s.x + (s.k === "c" ? s.w + 1.4 : -1.4)} cy={horiz ? (s.y === 0 ? -1.5 : s.y + s.h + 1.5) : cy} r="1.05" fill="#1C6E9E" />
        <text x={horiz ? cx : s.x + (s.k === "c" ? s.w + 1.4 : -1.4)} y={horiz ? (s.y === 0 ? -1.5 : s.y + s.h + 1.5) : cy} dy="0.36" textAnchor="middle" fontSize="1.15" fontWeight="700" fill="#FCFBF8" data-testid={`${testid}-label-${s.k}`}>{s.k.toUpperCase()}</text>
        <text x={horiz ? cx : s.x + s.w + 0.6} y={horiz ? s.y + s.h / 2 : cy} dy="0.35" textAnchor={horiz ? "middle" : "start"} fontSize="0.95" fill="#FCFBF8" fontWeight="600"
          transform={horiz ? undefined : `rotate(90 ${s.x + s.w / 2} ${cy})`}>{fmt(len)}</text>
      </g>
    );
  };
  return (
    <figure className="glass relative overflow-hidden rounded-[28px] p-4" data-testid={testid}>
      <svg viewBox={vb} className="h-[260px] w-full sm:h-[320px]" role="img" aria-label={`Kitchen plan: ${shape} shape`} data-shape={shape} data-a={a} data-b={b} data-c={c}>
        <defs><pattern id="grid" width="1" height="1" patternUnits="userSpaceOnUse"><path d="M1 0H0V1" fill="none" stroke="#1F2A37" strokeOpacity="0.06" strokeWidth="0.04" /></pattern></defs>
        <rect x={-pad} y={-pad} width="100%" height="100%" fill="url(#grid)" />
        {segs.map((s) => <rect key={s.k} x={s.x} y={s.y} width={s.w} height={s.h} rx="0.3" fill="#1F74B3" style={{ transition: "fill 220ms ease" }} data-testid={`${testid}-wall-${s.k}`} />)}
        {segs.map(label)}
        {isl && <g data-testid={`${testid}-island`}><rect x={(w - isl.w) / 2} y={D + 3.5} width={isl.w} height={isl.h} rx="0.4" fill="none" stroke="#1C6E9E" strokeWidth="0.25" strokeDasharray="0.6 0.4" />
          <text x={w / 2} y={D + 3.5 + isl.h / 2} dy="0.35" textAnchor="middle" fontSize="0.95" fill="#1C6E9E" fontWeight="700">Island · {fmt(isl.w)}</text></g>}
      </svg>
      <figcaption className="pointer-events-none absolute bottom-3 left-5 text-[11px] font-semibold uppercase tracking-[0.18em] text-forest/45">Plan view · not to scale for cabinets</figcaption>
    </figure>
  );
}
