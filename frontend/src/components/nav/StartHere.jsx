import { Link, useNavigate } from "react-router-dom";
import { Compass, Play } from "lucide-react";
import { startTour } from "./Tour";

const STEPS = [
  ["Find the society & flat", "Societies → tower → flat", "/masters"],
  ["Open or add the family", "Brief, members, flats", "/families"],
  ["Book or check in the visit", "Front desk · Today", "/visits/today"],
  ["Present to the family", "Start Present from the family", "/families?present=1"],
  ["Compare InDesign looks", "Minimal · Modern · Luxe per flat type", "/indesign"],
  ["Customise & favourites", "World of Aesthetics, swaps", "/woa"],
  ["Mood boards & words", "Flat and room boards", "/boards"],
  ["Review, confirm & PDF", "Frozen Selection PDF from the family", "/projects"],
];

export function StartHere() {
  const nav = useNavigate();
  return (
    <section className="glass mt-12 rounded-[28px] p-6 sm:p-8" data-testid="start-here">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div><div className="eyebrow mb-2 flex items-center gap-2"><Compass className="h-4 w-4" />Start here</div>
          <h2 className="font-serif text-3xl leading-tight text-ink">The family visit in 8 steps</h2></div>
        <button type="button" onClick={() => startTour(nav)} data-testid="start-tour-btn"
          className="flex min-h-[44px] items-center gap-2 rounded-full bg-[#1C6E9E] px-5 text-sm font-semibold text-white transition-colors hover:bg-[#155a82]"><Play className="h-4 w-4" />Take the demo tour</button>
      </div>
      <ol className="mt-6 grid gap-3 sm:grid-cols-2 xl:grid-cols-4">{STEPS.map(([t, s, to], i) => (
        <li key={t}><Link to={to} data-testid={`start-step-${i + 1}`} className="group flex h-full gap-3 rounded-2xl border border-sand bg-white/70 p-4 transition-[transform,border-color] duration-200 hover:-translate-y-0.5 hover:border-[#9CCBE6]">
          <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-[#EAF5FB] font-serif text-lg text-[#1C6E9E]">{i + 1}</span>
          <span className="min-w-0"><span className="block text-sm font-semibold text-ink">{t}</span><span className="block text-xs text-ink/60">{s}</span></span></Link></li>))}</ol>
    </section>
  );
}
