import { useEffect } from "react";
import { BASE } from "../lib/api";
import { SafeImg } from "../components/SafeImg";

// HRT1 TV: Heart, read-only for every family — rooms with their hearts (Default / Earlier pick chips), the room in view follows the tablet. No prices.
export function TvHub({ h, token }) {
  useEffect(() => {
    if (!h.room) return;
    document.querySelector(`[data-tv-room="${h.room}"]`)?.scrollIntoView({ behavior: "smooth", block: "start" });
  }, [h.room]);
  return <section className="mx-auto max-w-[1700px] space-y-10" data-testid="tv-hub">
    <header className="flex items-end justify-between gap-6"><div><h1 className="font-serif text-6xl text-ink" data-testid="tv-hub-heading">{h.heart ? "Heart" : "Your selections"}</h1>
      {h.heart && <p className="mt-2 text-2xl text-ink/60" data-testid="tv-hub-top">{h.n} heart{h.n === 1 ? "" : "s"}{h.to_choose ? ` · ${h.to_choose} to choose` : ""}</p>}</div>
      {h.badge && <span className="rounded-full bg-white/80 px-5 py-2 text-xl font-semibold text-ink" data-testid="tv-hub-badge">{h.badge}</span>}</header>
    {!h.n && h.heart && <p className="text-3xl text-ink/55" data-testid="tv-hub-empty">No hearts yet — tap ♥ on anything you love</p>}
    {h.spaces.map((sp, i) => <div key={sp.id || sp.name} data-tv-room={sp.id} className={`scroll-mt-10 space-y-3 rounded-[32px] p-4 transition-colors ${h.room && h.room === sp.id ? "bg-white/45" : ""}`} data-testid={`tv-hub-space-${i}`}>
      <h2 className="font-serif text-4xl text-ink">{sp.name}{h.heart && <span className="ml-4 text-2xl text-[#A2384B]">{sp.n} ♥</span>}
        {sp.missing.length > 0 && <span className="ml-4 text-xl text-ink/45">Still to choose: {sp.missing.join(", ")}</span>}</h2>
      {sp.items.length ? <div className="grid grid-cols-4 gap-5 xl:grid-cols-6">{sp.items.map((it, j) => <figure key={j} className="min-w-0" data-testid={`tv-hub-item-${i}-${j}`}>
        <div className="relative aspect-[4/3] overflow-hidden rounded-3xl bg-[#EFE9E0]">
          {(it.asset_id || it.img) && <SafeImg src={it.asset_id ? `${BASE}/api/public/tv/media/${it.asset_id}/card?token=${token}&w=480` : it.img} alt="" title={it.title} className="h-full w-full object-contain p-2" />}
          {it.chip && <span className="absolute left-3 top-3 rounded-full bg-white/90 px-3 py-1 text-sm font-semibold text-ink" data-testid={`tv-hub-chip-${i}-${j}`}>{it.chip}</span>}</div>
        <figcaption className="mt-2 truncate px-1 text-base text-ink/80" data-testid={`tv-hub-title-${i}-${j}`}>{it.title}</figcaption>
      </figure>)}</div> : <p className="text-xl text-ink/40">Nothing hearted here yet</p>}
      {sp.plan?.length > 0 && <ul className="grid grid-cols-1 gap-x-10 gap-y-3 rounded-3xl bg-white/50 px-6 py-5 xl:grid-cols-2" data-testid={`tv-hub-plan-${i}`}>{sp.plan.map((p, j) => <li key={j} className="flex min-w-0 items-center gap-4">
        <span className="h-16 w-16 shrink-0 overflow-hidden rounded-2xl bg-[#EFE9E0]">{p.asset_id && <SafeImg src={`${BASE}/api/public/tv/media/${p.asset_id}/card?token=${token}&w=200`} alt="" className="h-full w-full object-cover" />}</span>
        <span className="min-w-0 flex-1"><span className="block text-sm uppercase tracking-[0.12em] text-ink/45">{p.category}</span>
          <span className={`block truncate text-2xl ${["off", "skipped"].includes(p.source) ? "text-ink/40 line-through" : "text-ink"}`}>{p.title}</span></span>
        <span className="shrink-0 text-lg font-semibold text-[#A2384B]">{p.label}</span></li>)}</ul>}</div>)}
  </section>;
}
