import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { Calculator, CalendarDays, Search } from "lucide-react";
import { Img, imgUrl, pget } from "./SiteShell";
import { ViewTrigger } from "../components/viewer/Viewer";

export const getLookActions = (code, level) => [
  { label: "Find my flat", to: `/homes?look=${code}`, testid: "viewer-get-find-flat" },
  { label: "Book a visit", to: `/book-visit?look=${code}`, primary: true, testid: "viewer-get-book-visit" },
  { label: "Get my estimate", to: `/price-calculator?level=${level || ""}`, testid: "viewer-get-estimate" },
];

export const boardViewerItems = (b) => b.images.map((i) => ({ src: imgUrl(i.large), thumb: imgUrl(i.src), caption: `${b.name} · ${i.caption}`, label: i.label, alt: `${b.name} — ${i.caption}`, actions: getLookActions(b.code, b.level_key) }));

const SPAN = ["md:col-span-2 md:row-span-2", "", "", "md:col-span-2", "", ""];

export default function InspirationBoard() {
  const { slug } = useParams();
  const [b, setB] = useState(null);
  const [err, setErr] = useState("");
  useEffect(() => { setB(null); setErr(""); pget(`/public/inspiration/${slug}`).then(setB).catch((e) => setErr(e.message || "Not found")); }, [slug]);
  if (err) return <div className="mx-auto max-w-3xl px-4 py-20 text-center" data-testid="inspiration-board-missing"><h1 className="font-serif text-4xl">This board isn’t on the website</h1><Link to="/inspiration" className="mt-6 inline-flex min-h-[44px] items-center font-semibold text-[#1C6E9E] underline">See all inspiration</Link></div>;
  if (!b) return <div className="mx-auto h-[70vh] max-w-7xl animate-pulse rounded-3xl bg-[#EFE7DA]/60" aria-busy="true" />;
  const items = boardViewerItems(b);
  const rooms = b.rooms.filter(Boolean);
  return (
    <article className="mx-auto max-w-7xl px-4 py-10 sm:px-6" data-testid="inspiration-board">
      <Link to="/inspiration" className="text-sm font-semibold text-[#1C6E9E] underline" data-testid="inspiration-back">Inspiration</Link>
      <div className="mt-4 grid gap-8 lg:grid-cols-[1.1fr_0.9fr] lg:items-end">
        <div><div className="text-[11px] font-semibold uppercase tracking-[0.22em] text-[#B08D57]" data-testid="inspiration-level">{b.level}</div>
          <h1 className="mt-2 font-serif text-4xl leading-tight text-[#6B1F2A] sm:text-5xl lg:text-6xl" data-testid="inspiration-title">{b.name}</h1>
          {b.subtitle && <p className="mt-2 text-base text-ink/70 md:text-lg">{b.subtitle}</p>}</div>
        <p className="text-sm leading-relaxed text-ink/75 md:text-base" data-testid="inspiration-story">{b.story}</p>
      </div>
      <div className="mt-8 grid auto-rows-[160px] grid-cols-2 gap-3 sm:auto-rows-[200px] md:grid-cols-4" data-testid="inspiration-collage">
        {b.images.slice(0, 10).map((im, i) => (
          <ViewTrigger key={im.id} items={items} index={i} className={`rounded-2xl ${SPAN[i % SPAN.length]}`} testid={`inspiration-img-${i}`} label={`Open ${im.caption} full screen`}>
            <Img im={im} alt={`${b.name} — ${im.caption}`} sizes="(max-width: 768px) 50vw, 33vw" className="h-full w-full transition-transform duration-500 group-hover/vt:scale-[1.03]" />
            <span className="absolute bottom-2 left-2 rounded-full bg-white/85 px-2.5 py-0.5 text-[11px] font-semibold text-ink">{im.caption}</span>
          </ViewTrigger>))}
      </div>
      {b.images.some((i) => i.label) && <p className="mt-2 text-xs text-ink/55" data-testid="inspiration-ai-note">Images marked “AI concept — VV Interio” are design concepts, not photographs of finished homes.</p>}
      <div className="mt-10 grid gap-6 md:grid-cols-3">
        <section className="glass rounded-[24px] p-6" data-testid="inspiration-palette"><h2 className="font-serif text-2xl">Palette</h2>
          <ul className="mt-4 space-y-2">{b.palette.map((p) => <li key={`${p.role}-${p.hex}`} className="flex items-center gap-3 text-sm"><span className="h-8 w-8 rounded-full border border-sand" style={{ background: p.hex }} aria-hidden="true" /><span><b>{p.name}</b> <span className="text-ink/55">· {p.role}</span></span></li>)}</ul></section>
        <section className="glass rounded-[24px] p-6" data-testid="inspiration-materials"><h2 className="font-serif text-2xl">Materials</h2>
          <ul className="mt-4 flex flex-wrap gap-2">{b.materials.map((m) => <li key={m} className="rounded-full border border-sand bg-white/80 px-3 py-1 text-sm">{m}</li>)}</ul>
          {!!b.mood_words?.length && <p className="mt-4 font-serif text-lg italic text-ink/70">{b.mood_words.join(" · ")}</p>}</section>
        <section className="glass rounded-[24px] p-6" data-testid="inspiration-rooms"><h2 className="font-serif text-2xl">Rooms</h2>
          <ul className="mt-4 space-y-1.5 text-sm">{rooms.map((r) => <li key={r}>{r}</li>)}</ul></section>
      </div>
      <section className="mt-10 rounded-[28px] bg-[#6B1F2A] p-6 text-white sm:p-10" data-testid="inspiration-get-look">
        <h2 className="font-serif text-3xl sm:text-4xl">Get this look for my flat</h2>
        <div className="mt-6 flex flex-wrap gap-3">
          <Link to={`/homes?look=${b.code}`} className="inline-flex min-h-[48px] items-center gap-2 rounded-full bg-white px-6 text-sm font-semibold text-[#6B1F2A]" data-testid="get-look-find-flat"><Search className="h-4 w-4" />Find my flat</Link>
          <Link to={`/book-visit?look=${b.code}`} className="inline-flex min-h-[48px] items-center gap-2 rounded-full border border-white/50 px-6 text-sm font-semibold" data-testid="get-look-book-visit"><CalendarDays className="h-4 w-4" />Book a visit</Link>
          <Link to={`/price-calculator?level=${b.level_key || ""}`} className="inline-flex min-h-[48px] items-center gap-2 rounded-full border border-white/50 px-6 text-sm font-semibold" data-testid="get-look-estimate"><Calculator className="h-4 w-4" />Get my estimate</Link>
        </div>
      </section>
    </article>
  );
}
