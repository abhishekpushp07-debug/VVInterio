import { BASE } from "../lib/api";
import { SafeImg } from "../components/SafeImg";

// HJ3 — TV: the Home Jewels room (hero + line), the aisle in view, and the "<Room> is complete" moment.
const m = (id, t) => `${BASE}/api/public/tv/media/${id}/large?token=${t}`;

export function TvJewels({ j, token }) {
  return <section className="mx-auto max-w-[1700px] space-y-8" data-testid="tv-jewels">
    {j.hero && <div className="relative overflow-hidden rounded-[36px]"><SafeImg src={m(j.hero, token)} alt={j.room} title={j.room} className="h-[42vh] w-full object-cover" box="h-[42vh] w-full" />
      <h1 className="absolute bottom-8 left-10 font-serif text-6xl text-white drop-shadow-lg" data-testid="tv-jewels-line">{j.line}</h1></div>}
    {!j.hero && <h1 className="font-serif text-6xl text-ink" data-testid="tv-jewels-line">{j.line}</h1>}
    {j.aisle && <h2 className="font-serif text-4xl text-ink/80" data-testid="tv-jewels-aisle">{j.aisle}</h2>}
    <div className="grid grid-cols-4 gap-6">{j.cards.map((c) => <figure key={c.key} className="overflow-hidden rounded-[26px] bg-white/60" data-testid={`tv-jewel-${c.key}`}>
      <SafeImg src={m(c.asset_id, token)} alt={c.title} title={c.title} className="aspect-[4/5] w-full object-cover" box="aspect-[4/5] w-full" />
      <figcaption className="p-4 font-serif text-2xl text-ink">{c.title}</figcaption></figure>)}</div>
  </section>;
}

export function TvMoment({ mo, token }) {
  if (!mo) return null;
  return <div key={mo.at} className="fixed inset-0 z-[60] flex items-center justify-center bg-[#FBF8F3] hj3-moment" data-testid="tv-moment">
    {mo.asset_id && <SafeImg src={m(mo.asset_id, token)} alt={mo.room} title={mo.room} className="absolute inset-0 h-full w-full object-cover opacity-70" box="absolute inset-0" />}
    <h1 className="relative font-serif text-7xl text-ink drop-shadow-[0_2px_18px_rgba(255,255,255,0.9)]" data-testid="tv-moment-text">{mo.text}</h1>
  </div>;
}
