import { BASE } from "../lib/api";
import { SafeImg } from "../components/SafeImg";

// HJ3 — TV: the Home Jewels room (hero + line), the aisle in view, and the "<Room> is complete" moment.
const m = (id, t) => `${BASE}/api/public/tv/media/${id}/large?token=${t}`;

const Tile = ({ c, token }) => <figure className="overflow-hidden rounded-[26px] bg-white/60" data-testid={`tv-jewel-${c.key}`}>
  <SafeImg src={m(c.asset_id, token)} alt={c.title} title={c.title} className="aspect-[4/5] w-full object-cover" box="aspect-[4/5] w-full" />
  <figcaption className="truncate px-3 py-2.5 font-serif text-lg text-ink">{c.title}</figcaption></figure>;

export function TvJewels({ j, token }) {
  return <section className="mx-auto max-w-[1700px] space-y-8" data-testid="tv-jewels">
    {j.hero && !j.all && !j.rows?.length && <div className="relative overflow-hidden rounded-[36px]"><SafeImg src={m(j.hero, token)} alt={j.room} title={j.room} className={`${j.all ? "h-[24vh]" : "h-[28vh]"} w-full object-cover`} box={`${j.all ? "h-[24vh]" : "h-[28vh]"} w-full`} />
      <h1 className="absolute bottom-8 left-10 font-serif text-6xl text-white drop-shadow-lg" data-testid="tv-jewels-line">{j.line}</h1></div>}
    {(!j.hero || j.all || j.rows?.length > 0) && <h1 className="font-serif text-4xl text-ink" data-testid="tv-jewels-line">{j.line}</h1>}
    {j.all ? <>  {/* LIVE3: the tablet's Show all → the same grid, read-only */}
      <div className="font-serif text-3xl text-ink/70" data-testid="tv-jewels-crumbs">Home Jewels › {j.aisle} <span className="text-2xl text-ink/45">{j.n}</span></div>
      <div className="grid grid-cols-6 gap-6" data-testid="tv-jewels-grid">{j.cards.map((c) => <Tile key={c.key} c={c} token={token} />)}</div></>
      : (j.rows || []).map((r) => <section key={r.key} className="space-y-4" data-testid={`tv-jewels-row-${r.key}`}>  {/* LIVE3: rows like the tablet */}
        <div className="flex items-baseline justify-between"><h2 className="font-serif text-4xl text-ink/85">{r.name}</h2><span className="text-xl text-ink/50" data-testid={`tv-jewels-row-n-${r.key}`}>Show all ({r.n})</span></div>
        <div className="flex gap-6 overflow-hidden">{r.cards.map((c) => <div key={c.key} className="w-[170px] shrink-0"><Tile c={c} token={token} /></div>)}</div></section>)}
  </section>;
}

export function TvMoment({ mo, token }) {
  if (!mo) return null;
  return <div key={mo.at} className="fixed inset-0 z-[60] flex items-center justify-center bg-[#FBF8F3] hj3-moment" data-testid="tv-moment">
    {mo.asset_id && <SafeImg src={m(mo.asset_id, token)} alt={mo.room} title={mo.room} className="absolute inset-0 h-full w-full object-cover opacity-70" box="absolute inset-0" />}
    <h1 className="relative font-serif text-7xl text-ink drop-shadow-[0_2px_18px_rgba(255,255,255,0.9)]" data-testid="tv-moment-text">{mo.text}</h1>
  </div>;
}
