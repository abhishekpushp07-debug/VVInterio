import { useEffect, useState } from "react";
import { api } from "../lib/api";
import { PageHead, Segmented } from "../components/glass";

const ink = (hex) => {
  const n = parseInt(hex.slice(1), 16);
  const l = (0.299 * (n >> 16) + 0.587 * ((n >> 8) & 255) + 0.114 * (n & 255)) / 255;
  return l > 0.6 ? "#1F2A37" : "#FCFBF8";
};

const Board = ({ b, i }) => (
  <article className="animate-rise overflow-hidden rounded-[24px] border border-sand bg-white/60" style={{ animationDelay: `${(i % 12) * 30}ms` }} data-testid={`board-${b.code}`}>
    <div className="flex h-28">
      {b.roles.map((r, k) => <div key={r.role} style={{ background: r.hex, flex: k === 0 ? 2.2 : 1 }} />)}
    </div>
    <div className="p-5">
      <div className="flex items-baseline justify-between gap-3">
        <h3 className="font-serif text-2xl text-forest" data-testid={`board-name-${b.code}`}>{b.name}</h3>
        <span className="font-mono text-[11px] text-brass">{b.code}</span>
      </div>
      <div className="mt-1 text-[12px] font-medium uppercase tracking-[0.1em] text-ink/50">{b.collection}</div>
      <p className="mt-3 text-sm text-ink/70">{b.material_direction}</p>
      <div className="mt-4 flex flex-wrap gap-1.5">
        {b.roles.map((r) => (
          <span key={r.role} data-testid={`board-chip-${b.code}-${r.role.toLowerCase()}`}
            className="inline-flex min-h-[30px] items-center gap-1.5 rounded-full border border-black/5 px-2.5 text-[11px] font-semibold"
            style={{ background: r.hex, color: ink(r.hex) }}>
            {r.role} <span className="font-mono font-normal opacity-80">{r.hex}</span>
          </span>
        ))}
      </div>
    </div>
  </article>
);

export default function Boards() {
  const [col, setCol] = useState("All");
  const [d, setD] = useState({ boards: [], collections: [] });
  const [cols, setCols] = useState([]);
  useEffect(() => {
    api.get("/library/boards", { params: col === "All" ? {} : { collection: col } }).then((r) => {
      setD(r.data);
      if (!cols.length) setCols(r.data.collections);
    }).catch(() => {});
  }, [col]); // eslint-disable-line
  return (
    <div>
      <PageHead eyebrow="Colour direction" title="Mood boards" testid="boards-title">
        <span className="text-sm text-ink/60" data-testid="boards-count">{d.boards.length} boards</span>
      </PageHead>
      <Segmented options={["All", ...cols]} value={col} onChange={setCol} testid="board-collection" className="mb-10" />
      <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 xl:grid-cols-3 2xl:grid-cols-4" data-testid="board-grid">
        {d.boards.map((b, i) => <Board key={b.code} b={b} i={i} />)}
      </div>
    </div>
  );
}
