import { Link } from "react-router-dom";
import { ArrowRight, Calculator, Search } from "lucide-react";
import { Img, useSite } from "./SiteShell";
import { FindFlat } from "./FindFlat";

export const H1 = ({ children, testid }) => <h1 className="font-serif text-4xl leading-[1.05] text-[#6B1F2A] sm:text-5xl lg:text-6xl" data-testid={testid}>{children}</h1>;
export const H2 = ({ children, testid }) => <h2 className="font-serif text-3xl text-[#6B1F2A] sm:text-4xl" data-testid={testid}>{children}</h2>;
export const Eyebrow = ({ children }) => <p className="text-xs font-semibold uppercase tracking-[0.2em] text-[#86693C]">{children}</p>;

function Hero({ site, t }) {
  const h = site?.hero || [];
  const ins = site?.inspiration || [];
  return <section className="mx-auto grid max-w-7xl items-center gap-10 px-4 pb-10 pt-8 sm:px-6 md:grid-cols-[1.05fr_1fr] md:pt-16" data-testid="site-hero">
    <div className="order-2 space-y-6 md:order-1">
      <Eyebrow>{site?.brand?.name || "VV Interio"} · {site?.brand?.tagline}</Eyebrow>
      <H1 testid="site-headline">{site?.content?.headline || "\u00a0"}</H1>
      <p className="max-w-xl text-base text-ink/75 md:text-lg" data-testid="site-subheadline">{site?.content?.subheadline}</p>
      <div className="flex flex-wrap gap-3">
        <a href="#find" className="droplet-pill inline-flex min-h-[48px] items-center gap-2 rounded-full px-6 text-sm font-semibold" data-testid="hero-find-flat-btn"><Search className="h-4 w-4" />{t("find_flat")}</a>
        <Link to="/price-calculator" className="inline-flex min-h-[48px] items-center gap-2 rounded-full border border-[#B08D57]/50 bg-white/80 px-6 text-sm font-semibold text-[#6B1F2A] transition-colors hover:bg-white" data-testid="hero-estimate-btn"><Calculator className="h-4 w-4" />{t("get_estimate")}</Link>
      </div>
    </div>
    <div className="relative order-1 md:order-2">
      <Link to={ins[0] ? `/inspiration/${ins[0].slug}` : "/inspiration"} className="block overflow-hidden rounded-[28px] shadow-[0_30px_80px_rgba(31,42,55,0.14)]" aria-label={ins[0] ? `See the ${ins[0].name} look` : "See inspiration"} data-testid="hero-image-link"><Img im={h[0]} alt="Editorial interior by VV Interio" eager sizes="(max-width: 768px) 100vw, 48vw" className="aspect-[5/4] w-full" /></Link>
      {h[1] && <Link to={ins[1] ? `/inspiration/${ins[1].slug}` : "/inspiration"} aria-label={ins[1] ? `See the ${ins[1].name} look` : "See inspiration"} className="absolute -bottom-6 -left-4 hidden w-40 overflow-hidden rounded-2xl border-4 border-[#FCFBF8] shadow-lg sm:block" data-testid="hero-image-link-2"><Img im={h[1]} alt="" sizes="160px" className="aspect-square w-full" /></Link>}
    </div>
  </section>;
}

export default function SiteHome() {
  const { site, t } = useSite();
  const c = site?.content || {};
  return <div data-testid="site-home">
    <Hero site={site} t={t} />
    <section id="find" className="mx-auto max-w-7xl scroll-mt-24 px-4 py-10 sm:px-6"><div className="glass rounded-[28px] p-5 sm:p-8"><H2 testid="home-find-title">{t("find_flat")}</H2><div className="mt-5"><FindFlat /></div></div></section>
    <section className="mx-auto max-w-7xl px-4 py-12 sm:px-6" data-testid="home-process"><H2>{t("process")}</H2>
      <ol className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">{(c.process || []).map((s, i) => <li key={i} className="glass rounded-2xl p-5"><span className="font-serif text-3xl text-[#86693C]">{i + 1}</span><h3 className="mt-2 text-base font-semibold">{s.title}</h3><p className="mt-1 text-sm text-ink/70">{s.body}</p></li>)}</ol></section>
    <section className="mx-auto max-w-7xl px-4 py-12 sm:px-6" data-testid="home-inspiration"><div className="flex items-end justify-between gap-4"><H2>{t("inspiration")}</H2><Link to="/inspiration" className="inline-flex min-h-[44px] items-center gap-1 text-sm font-semibold text-[#17628D]" data-testid="home-inspiration-more">{t("inspiration")}<ArrowRight className="h-4 w-4" /></Link></div>
      <div className="mt-6 grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">{(site?.inspiration || []).slice(0, 6).map((b) => <Link key={b.code} to={`/inspiration/${b.slug}`} className="block overflow-hidden rounded-2xl bg-white/60 transition-transform duration-300 hover:-translate-y-0.5" data-testid={`home-board-${b.code}`}><figure><Img im={b.image} alt={b.name} sizes="(max-width: 640px) 50vw, 16vw" className="aspect-[4/5] w-full" /><figcaption className="p-2 text-xs"><span className="font-semibold">{b.name}</span> · {b.level}</figcaption></figure></Link>)}</div></section>
    {(c.testimonials || []).length > 0 && <section className="mx-auto max-w-7xl px-4 py-12 sm:px-6" data-testid="home-testimonials"><H2>{t("testimonials")}</H2>
      <div className="mt-6 grid gap-4 md:grid-cols-3">{c.testimonials.map((x, i) => <blockquote key={i} className="glass rounded-2xl p-6" data-testid={`testimonial-${i}`}>{x.quote && <p className="font-serif text-xl italic text-ink/85">“{x.quote}”</p>}{x.youtube_url && <a href={x.youtube_url} target="_blank" rel="noopener noreferrer" className="mt-2 inline-flex min-h-[44px] items-center font-semibold text-[#17628D] underline" data-testid={`testimonial-video-${i}`}>{t("watch_video")}</a>}<footer className="mt-3 text-sm text-ink/60">{x.name}{x.place ? ` · ${x.place}` : ""}</footer></blockquote>)}</div></section>}
  </div>;
}
