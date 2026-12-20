import { BASE } from "../lib/api";
import { SafeImg } from "../components/SafeImg";

// PRE5 TV: Choose items, read-only — spaces with their chosen images, Default chips and the version badge. No staff controls.
export function TvHub({ h, token }) {
  return <section className="mx-auto max-w-[1700px] space-y-10" data-testid="tv-hub">
    <header className="flex items-end justify-between"><h1 className="font-serif text-6xl text-ink">Your selections</h1>
      {h.badge && <span className="rounded-full bg-white/80 px-5 py-2 text-xl font-semibold text-ink" data-testid="tv-hub-badge">{h.badge}</span>}</header>
    {h.spaces.map((sp, i) => <div key={sp.name} className="space-y-3" data-testid={`tv-hub-space-${i}`}>
      <h2 className="font-serif text-4xl text-ink">{sp.name}{sp.missing.length > 0 && <span className="ml-4 text-xl text-ink/45">Still to choose: {sp.missing.join(", ")}</span>}</h2>
      <div className="grid grid-cols-4 gap-5 xl:grid-cols-6">{sp.items.map((it, j) => <figure key={j} className="min-w-0" data-testid={`tv-hub-item-${i}-${j}`}>
        <div className="relative aspect-[4/3] overflow-hidden rounded-3xl bg-[#EFE9E0]">
          {it.asset_id && <SafeImg src={`${BASE}/api/public/tv/media/${it.asset_id}/card?token=${token}`} alt="" title={it.title} className="h-full w-full object-contain p-2" />}
          {it.chip && <span className="absolute left-3 top-3 rounded-full bg-white/90 px-3 py-1 text-sm font-semibold text-ink" data-testid={`tv-hub-chip-${i}-${j}`}>{it.chip}</span>}</div>
        <figcaption className="mt-2 truncate px-1 text-base text-ink/80" data-testid={`tv-hub-title-${i}-${j}`}>{it.title}</figcaption>
      </figure>)}</div></div>)}
  </section>;
}
