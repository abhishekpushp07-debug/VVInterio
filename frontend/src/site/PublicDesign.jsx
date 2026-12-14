import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { CalendarDays, Search, Sparkles } from "lucide-react";
import { imgUrl, pget, ppost } from "./SiteShell";
import { PicImg } from "../pages/id1/common";
import { ViewTrigger } from "../components/viewer/Viewer";
import { Credit } from "../pages/id1/common";

const src = (u) => (u && u.startsWith("/api/") ? imgUrl(u) : u);
const pubSrc = (p, size) => src(size === "large" ? p.src : p.thumb);  // thumb = card-size public copy; blur-up from the picture's tone

export default function PublicDesign() {
  const { code } = useParams();
  const [d, setD] = useState(null);
  const [err, setErr] = useState(null);
  useEffect(() => { setD(null); setErr(null); pget(`/public/designs/${code}`).then((x) => { setD(x); ppost(`/public/designs/${code}/view`, {}).catch(() => {}); }).catch((e) => setErr(e.message)); window.scrollTo(0, 0); }, [code]);
  if (err) return <div className="mx-auto max-w-3xl px-5 py-24 text-center" data-testid="public-design-missing"><h1 className="font-serif text-4xl text-forest" data-testid="public-design-missing-title">Design not found</h1><p className="mt-3 text-ink/70">This design is not on show — it may still be in preparation, or the link is mistyped.</p><Link to="/designs/minimal-01" className="mt-6 inline-flex rounded-full bg-forest px-5 py-3 text-sm font-semibold text-white" data-testid="public-design-missing-back">Back to designs</Link> <Link to="/inspiration" className="ml-3 mt-6 inline-block text-sm underline" data-testid="public-design-missing-inspiration">See inspiration</Link></div>;
  if (!d) return <div className="mx-auto h-[70vh] max-w-6xl animate-pulse px-5 py-10"><div className="h-full rounded-3xl bg-paper-2" /></div>;
  const items = d.rooms.map((r) => ({ track: () => ppost(`/public/designs/${code}/view`, { picture_id: r.picture.id }).catch(() => {}), src: src(r.picture.src), thumb: src(r.picture.thumb), alt: r.picture.alt || `${d.label} ${d.name} — ${r.label}`, caption: `${d.label} · ${d.name} · ${r.label}`, credit: <Credit p={r.picture} /> }));
  const [hero, ...rest] = d.rooms;
  return (
    <article className="mx-auto max-w-6xl space-y-10 px-5 pb-24 pt-8" data-testid="public-design-page">
      <header className="grid gap-6 lg:grid-cols-[minmax(0,1.5fr)_minmax(0,1fr)] lg:items-end">
        {hero && <div className="min-w-0 lg:col-start-1 lg:row-start-1"><ViewTrigger items={items} index={0} className="block overflow-hidden rounded-[28px]" testid="public-design-hero" label={`Open ${d.name} pictures`}>
          <PicImg p={hero.picture} size="large" eager srcOf={pubSrc} className="aspect-[16/10] w-full" /></ViewTrigger>
          <p className="mt-2 text-xs text-ink/60" data-testid="public-design-hero-credit"><Credit p={hero.picture} /></p></div>}
        <div className="space-y-4 lg:col-start-2 lg:row-start-1">
          <div className="text-xs font-semibold uppercase tracking-[0.18em] text-brass" data-testid="public-design-number">{d.label}</div>
          <h1 className="font-serif text-4xl text-forest sm:text-5xl lg:text-6xl" data-testid="public-design-name">{d.name}</h1>
          <p className="text-base text-ink/75">{d.story}</p>
          <div className="flex flex-wrap gap-2" data-testid="public-design-palette">{d.palette.map((c) => <span key={c.hex} className="inline-flex items-center gap-1.5 rounded-full bg-white/80 py-1 pl-1 pr-3 text-xs"><span className="h-5 w-5 rounded-full ring-1 ring-black/10" style={{ background: c.hex }} />{c.name}</span>)}</div>
          <p className="text-sm text-ink/65">{d.materials.join(" · ")}</p>
          <div className="flex flex-wrap gap-2" data-testid="public-design-get-look">
            <Link to={`/book-visit?look=${d.code}`} className="inline-flex items-center gap-2 rounded-full bg-forest px-5 py-3 text-sm font-semibold text-white transition-transform hover:-translate-y-0.5" data-testid="public-design-get-look-btn"><Sparkles className="h-4 w-4" />Get this look</Link>
            <Link to={`/homes?look=${d.code}`} className="inline-flex items-center gap-2 rounded-full border border-forest/30 bg-white/80 px-5 py-3 text-sm font-semibold text-forest transition-transform hover:-translate-y-0.5" data-testid="public-design-find-flat"><Search className="h-4 w-4" />Find my flat</Link>
            <Link to="/book-visit" className="inline-flex items-center gap-2 rounded-full border border-forest/30 bg-white/80 px-5 py-3 text-sm font-semibold text-forest transition-transform hover:-translate-y-0.5" data-testid="public-design-book"><CalendarDays className="h-4 w-4" />Book a visit</Link>
          </div>
        </div>
      </header>
      <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3" data-testid="public-design-rooms">
        {rest.map((r, i) => <figure key={r.slot} className="min-w-0" data-testid={`public-design-room-${r.slot}`}>
          <ViewTrigger items={items} index={i + 1} className="block overflow-hidden rounded-2xl" label={`Open ${r.label}`}><PicImg p={r.picture} srcOf={pubSrc} className="aspect-[4/3] w-full" imgClass="transition-transform duration-500 hover:scale-[1.03]" /></ViewTrigger>
          <figcaption className="mt-1.5 text-xs text-ink/65"><b className="font-semibold text-ink">{r.label}</b> · <Credit p={r.picture} /></figcaption></figure>)}
      </section>
      {d.more?.length > 0 && <section data-testid="public-design-more"><h2 className="font-serif text-2xl text-forest">More {d.level} designs</h2>
        <div className="mt-3 grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">{d.more.map((m) => <Link key={m.code} to={`/designs/${m.code}`} className="group block" data-testid={`public-design-more-${m.code}`}>
          {m.hero && <img src={src(m.hero.thumb)} alt={m.name} loading="lazy" className="aspect-square w-full rounded-xl object-cover transition-transform group-hover:scale-[1.03]" />}
          <div className="mt-1 text-xs text-ink/60">{m.label}</div><div className="text-sm font-semibold text-ink">{m.name}</div></Link>)}</div></section>}
    </article>
  );
}
