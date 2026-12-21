import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { ChevronLeft, ChevronRight } from "lucide-react";
import { api, errMsg } from "../../lib/api";
import { VibeCard } from "./VibeCard";
import { ShowAll } from "./ShowAll";
import { BoardDetail } from "./BoardDetail";
import { UsePicker } from "./UsePicker";
import { VibeFilters, matches } from "./VibeFilters";

// VB1 — Vibe Board: a calm hero, sectioned horizontal rows of large cards (Show All on each), board detail and "Use this vibe" — all in-presentation.
function Row({ r, inUse, onOpen, onAll }) {
  const ref = useRef(null);
  const nudge = (d) => ref.current?.scrollBy({ left: d * ref.current.clientWidth * 0.85, behavior: "smooth" });
  return <section className="mt-12 first:mt-0" data-testid={`vb-row-${r.key}`}>
    <div className="mb-4 flex items-end justify-between gap-4">
      <h2 className="font-serif text-[28px] font-semibold leading-none text-ink sm:text-[32px]">{r.name} <span className="ml-1 align-middle font-sans text-sm font-normal text-ink/40">{r.count}</span></h2>
      <div className="flex items-center gap-2">
        <button type="button" onClick={() => nudge(-1)} className="hidden h-10 w-10 items-center justify-center rounded-full border border-ink/10 bg-white text-ink hover:bg-paper-2 lg:flex" aria-label="Scroll left" data-testid={`vb-row-left-${r.key}`}><ChevronLeft className="h-4 w-4" /></button>
        <button type="button" onClick={() => nudge(1)} className="hidden h-10 w-10 items-center justify-center rounded-full border border-ink/10 bg-white text-ink hover:bg-paper-2 lg:flex" aria-label="Scroll right" data-testid={`vb-row-right-${r.key}`}><ChevronRight className="h-4 w-4" /></button>
        <button type="button" onClick={onAll} className="min-h-[40px] whitespace-nowrap rounded-full px-4 text-sm font-semibold text-ink underline-offset-4 hover:underline" data-testid={`vb-row-all-${r.key}`}>Show All</button>
      </div>
    </div>
    <div ref={ref} className="-mx-4 flex snap-x snap-mandatory scroll-px-4 gap-5 overflow-x-auto scroll-smooth px-4 pb-4 sm:scroll-px-8 [scrollbar-width:none] sm:-mx-8 sm:px-8" data-testid={`vb-row-scroller-${r.key}`}>
      {r.boards.map((v) => <VibeCard key={v.code} v={v} use={inUse(v)} onOpen={() => onOpen(v)} testid={`vb-card-${r.key}-${v.code}`} />)}
    </div>
  </section>;
}

export function useVibeState(sid) {
  const [st, setSt] = useState({ spaces: [], use: {} });
  const load = useCallback(() => (sid ? api.get(`/vb1/${sid}/state`).then((r) => setSt(r.data)).catch(() => {}) : Promise.resolve()), [sid]);
  useEffect(() => { load(); }, [load]);
  const inUse = useCallback((v) => {
    const codes = new Set([v.code, ...(v.boards || []).map((b) => b.code)]);
    const names = Object.entries(v.colours_only ? st.colours || {} : st.use).filter(([, u]) => codes.has(u.code) || (v.board_codes || []).includes(u.code) || (v.look_codes || []).some((c) => u.code === c || u.code.startsWith(`${c}@`))).map(([k]) => (k === "whole" ? "Whole home" : st.spaces.find((s) => s.id === k)?.name)).filter(Boolean);
    return names.length ? (names.length > 2 ? `${names[0]} +${names.length - 1}` : names.join(" · ")) : null;
  }, [st]);
  return { st, load, inUse };
}

const last = { d: null };

export default function VibeBoard({ sid, patch }) {
  const [d, setD] = useState(last.d);
  const [all, setAll] = useState(null);
  const [open, setOpen] = useState(null);
  const [use, setUse] = useState(null);
  const { st, load, inUse } = useVibeState(sid);
  useEffect(() => { api.get("/vb1/boards").then((r) => { last.d = r.data; setD(r.data); }).catch((e) => setD((x) => x || { error: errMsg(e) })); }, []);  // VB2: last list paints at once, refreshed behind
  const codesOf = useMemo(() => Object.fromEntries([...(d?.every || []), ...(d?.sections || []).flatMap((s) => s.boards)].map((v) => [v.code, v])), [d]);
  const [f, setF] = useState({ q: "", colour: null, room: null, style: null });
  const every = useMemo(() => d?.every || Object.values(codesOf), [d, codesOf]);  // VBL1: every look, each its own card (the rows stay grouped)
  const shown = useMemo(() => every.filter((v) => matches(v, f)), [every, f]);
  const rows = useMemo(() => (d?.sections || []).map((s) => { const b = s.boards.filter((v) => matches(v, f)); return { ...s, boards: b, count: b.length }; }).filter((s) => s.count), [d, f]);
  const everything = { key: "all", name: f.q || f.colour || f.room || f.style ? "Matching vibes" : "All vibes", boards: shown, count: shown.length };
  const tv = (focus) => patch?.({ focus: { vb1: focus } });
  const live = useRef({});
  live.current = { tv };
  const openBoard = useCallback((v) => { setOpen(v.code); live.current.tv({ board: v.code }); }, []);
  const rowsView = useMemo(() => rows.map((r) => <Row key={r.key} r={r} inUse={inUse} onOpen={openBoard} onAll={() => { setAll(r); live.current.tv({ row: r.key, page: 0 }); }} />), [rows, inUse, openBoard]);
  if (!d) return <div className="space-y-6" data-testid="vb-loading"><div className="h-40 animate-pulse rounded-[28px] bg-paper-2" /><div className="flex gap-5">{[0, 1, 2, 3].map((i) => <div key={i} className="aspect-[4/5] w-[300px] shrink-0 animate-pulse rounded-[24px] bg-paper-2" />)}</div></div>;
  if (d.error) return <p className="rounded-2xl border border-dashed border-ink/15 px-6 py-12 text-center text-sm text-[#A2384B]" role="alert" data-testid="vb-error">Couldn't load the Vibe Board — try again. {d.error}</p>;
  return <div className="mx-auto max-w-[1500px]" data-testid="vb-board">
    <header className="mb-12 grid gap-6 border-b border-ink/10 pb-10 lg:grid-cols-[1.4fr_1fr] lg:items-end" data-testid="vb-hero">
      <div><p className="text-xs font-semibold uppercase tracking-[0.24em] text-ink/45">Vibe Board</p>
        <h1 className="mt-3 font-serif text-4xl font-semibold leading-[0.98] text-ink sm:text-5xl lg:text-6xl">Find your home's vibe</h1></div>
      <p className="max-w-md text-[15px] leading-relaxed text-ink/60 lg:justify-self-end">Open a board to see the pieces in it, then use it for one room or the whole home. Anything you heart takes the board's place in that room only.
        <span className="mt-2 block text-xs text-ink/40" data-testid="vb-count">{d.looks_total ?? d.count} vibes</span></p>
    </header>
    <VibeFilters chips={d.chips || {}} f={f} set={setF} all={every} shown={shown.length} />
    <div className="-mt-6 mb-10 flex justify-end"><button type="button" onClick={() => { setAll(everything); tv({ row: "all", page: 0 }); }} disabled={!shown.length}
      className="min-h-[44px] rounded-full bg-ink px-5 text-sm font-semibold text-white transition-transform active:scale-[0.98] disabled:opacity-30" data-testid="vb-show-all-everything">Show All {shown.length}</button></div>
    {!rows.length && <p className="rounded-2xl border border-dashed border-ink/15 px-6 py-12 text-center text-sm text-ink/60" data-testid="vb-no-match">No vibes match — try another colour, room or word.</p>}
    {rowsView}
    {all && <ShowAll row={all} inUse={inUse} onOpen={openBoard} onUse={(v) => setUse({ v, board: { code: v.code, asset_id: v.asset_id } })} onClose={() => { setAll(null); tv({}); }} onPage={(p) => tv({ row: all.key, page: p })} />}
    {open && <BoardDetail code={open} inUse={(v) => inUse(codesOf[v.code] ? { ...v, ...codesOf[v.code] } : v)} onUse={(v, board) => setUse({ v, board })} onClose={() => { setOpen(null); tv(all ? { row: all.key } : {}); }}
      onBoard={(x) => tv({ board: x.board.code })} />}
    {use && <UsePicker sid={sid} v={use.v} board={use.board} st={st} onDone={load} onClose={() => setUse(null)} onSaved={(text) => tv({ board: use.board.code, toast: text })} />}
  </div>;
}
