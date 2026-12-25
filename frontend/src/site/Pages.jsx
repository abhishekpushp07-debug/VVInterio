import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { Img, pget, useSite } from "./SiteShell";
import { ContactLines, Eyebrow, H1, H2 } from "./Home";
import { FindFlat } from "./FindFlat";
import { Levels, PublicFilm } from "./Flat";
import { Enquiry } from "./Enquiry";

const Wrap = ({ children, testid }) => <div className="mx-auto max-w-7xl px-4 py-10 sm:px-6 md:py-14" data-testid={testid}>{children}</div>;

export function Homes() {
  const { t } = useSite();
  const [s, setS] = useState(null);
  useEffect(() => { pget("/public/societies").then((r) => setS(r.societies)).catch(() => setS([])); }, []);
  return <Wrap testid="page-homes"><H1>{t("find_flat")}</H1><div className="glass mt-6 rounded-[28px] p-5 sm:p-8"><FindFlat /></div>
    <H2>{" "}</H2><div className="mt-10"><H2>{t("societies")}</H2><div className="mt-5 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">{(s || []).map((x) => <Link key={x.slug} to={`/homes/${x.slug}`} className="glass rounded-2xl p-5 transition-transform hover:-translate-y-0.5" data-testid={`homes-society-${x.slug}`}>
      <h3 className="font-serif text-2xl text-[#6B1F2A]">{x.name}</h3><p className="text-sm text-ink/70">{[x.address, x.city].filter(Boolean).join(", ")}</p><p className="mt-2 text-sm text-ink/60">{x.towers.length} {t("tower")} · {x.possession}</p></Link>)}</div></div></Wrap>;
}

export function Society() {
  const { society } = useParams();
  const { t } = useSite();
  const [d, setD] = useState(null);
  const [film, setFilm] = useState(null);
  useEffect(() => { pget(`/public/societies/${society}`).then(setD).catch(() => setD(false)); }, [society]);
  if (d === false) return <NotFound />;
  if (!d) return <Wrap><div className="h-12 w-1/2 animate-pulse rounded-full bg-white" /></Wrap>;
  return <Wrap testid="page-society"><Eyebrow>{[d.address, d.city].filter(Boolean).join(", ")} · {d.possession}</Eyebrow><H1 testid="society-name">{d.name}</H1>
    <div className="glass mt-6 rounded-[28px] p-5 sm:p-8"><FindFlat society={society} /></div>
    <SocietyProof p={d.proof} t={t} />
    <div className="mt-12 space-y-14">{d.flat_types.map((ft) => <section key={ft.code} data-testid={`flat-type-${ft.code}`}><H2>{ft.name}</H2><p className="mt-1 text-sm text-ink/65">{ft.bhk} · {ft.carpet_sqft} sq ft {t("carpet")}</p><div className="mt-6"><Levels levels={ft.levels} onFilm={setFilm} /></div></section>)}</div>
    <Quotes list={d.testimonials} t={t} testid="society-testimonials" />
    {film && <PublicFilm pid={film} onClose={() => setFilm(null)} />}</Wrap>;
}

function SocietyProof({ p, t }) {
  if (!p?.families) return null;
  return <div className="mt-6 flex flex-wrap items-center gap-3 rounded-[28px] border border-[#E6DED2] bg-white/80 p-5" data-testid="society-proof">
    <span className="font-serif text-3xl text-[#6B1F2A]" data-testid="society-proof-count">{p.count}</span><span className="text-ink/75">{t("proof_families")} {p.society}</span>
    {p.towers.map((x) => <span key={x.code} className="rounded-full bg-[#EAF5FB] px-3 py-1 text-sm font-semibold text-[#17628D]" data-testid={`society-proof-tower-${x.code}`}>{x.name}: {x.count}</span>)}</div>;
}

export function Quotes({ list, t, testid }) {
  if (!list?.length) return null;
  return <section className="mt-12" data-testid={testid}><H2>{t("testimonials")}</H2>
    <div className="mt-5 grid gap-4 md:grid-cols-3">{list.map((x, i) => <blockquote key={i} className="glass rounded-2xl p-6" data-testid={`${testid}-${i}`}>
      {x.quote && <p className="font-serif text-xl italic text-ink/85">“{x.quote}”</p>}
      {x.youtube_url && <a href={x.youtube_url} target="_blank" rel="noopener noreferrer" className="mt-2 inline-flex min-h-[44px] items-center font-semibold text-[#17628D] underline">{t("watch_video")}</a>}
      <footer className="mt-3 text-sm text-ink/60">{x.name}{x.place ? ` · ${x.place}` : ""}</footer></blockquote>)}</div></section>;
}

function BoardGrid({ testid }) {
  const { site } = useSite();
  return <div className="mt-6 grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4" data-testid={testid}>{(site?.inspiration || []).map((b) => <Link key={b.code} to={`/inspiration/${b.slug}`} className="glass group block overflow-hidden rounded-2xl transition-transform duration-300 hover:-translate-y-0.5" data-testid={`board-card-${b.code}`}><figure><Img im={b.image} alt={b.name} sizes="(max-width: 640px) 50vw, 25vw" className="aspect-[4/5] w-full" /><figcaption className="p-3 text-sm"><span className="font-serif text-lg text-[#6B1F2A]">{b.name}</span><span className="block text-ink/60">{b.level}</span></figcaption></figure></Link>)}</div>;
}

export const Portfolio = () => { const { t } = useSite(); return <Wrap testid="page-portfolio"><H1>{t("nav_portfolio")}</H1><p className="mt-3 text-ink/70">{t("portfolio_sub")}</p><BoardGrid testid="portfolio-grid" /></Wrap>; };
export const Inspiration = () => { const { t } = useSite(); return <Wrap testid="page-inspiration"><H1>{t("inspiration")}</H1><BoardGrid testid="inspiration-grid" /></Wrap>; };

export function Process() {
  const { t } = useSite();
  return <Wrap testid="page-process"><H1>{t("w2_how")}</H1><p className="mt-3 max-w-2xl text-ink/70">{t("w2_how_sub")}</p><ol className="mt-8 grid gap-4 md:grid-cols-2">{[1, 2, 3, 4].map((n) => <li key={n} className="glass rounded-2xl p-6" data-testid={`process-step-${n}`}>
    <span className="font-serif text-4xl text-[#86693C]">{n}</span><h2 className="mt-2 text-lg font-semibold text-ink">{t(`w2_step${n}`)}</h2><p className="mt-1 text-ink/70">{t(`w2_step${n}d`)}</p></li>)}</ol>
    <Link to="/price-calculator" className="mt-8 inline-flex min-h-[48px] items-center rounded-full bg-[#C4552D] px-6 text-sm font-semibold text-white" data-testid="process-calc-btn">{t("w2_try")}</Link></Wrap>;
}

export function Visit() {
  const { site, t } = useSite();
  return <Wrap testid="page-visit"><H1>{t("nav_visit")}</H1><Link to="/book-visit" className="mt-6 inline-flex min-h-[48px] items-center rounded-full bg-[#6B1F2A] px-6 text-sm font-semibold text-white" data-testid="visit-book-btn">{t("book")}</Link>
    <div className="mt-8 grid gap-6 lg:grid-cols-[1fr_1.4fr]"><div className="glass rounded-2xl p-6" data-testid="visit-contact"><ContactLines b={site?.brand || {}} t={t} /></div><Enquiry /></div></Wrap>;  // WEB2: contact from the brand kit only
}

export function PublicFilms() {
  const { site, t } = useSite();
  const f = site?.films || [];
  return <Wrap testid="page-films"><H1>{t("films")}</H1>{f.length ? <div className="mt-8 grid gap-4 md:grid-cols-2">{f.map((x) => <div key={x.video_id} className="aspect-video overflow-hidden rounded-2xl"><iframe title={x.title} loading="lazy" className="h-full w-full" src={`https://www.youtube-nocookie.com/embed/${x.video_id}?rel=0`} allowFullScreen /></div>)}</div> : <p className="mt-6 text-ink/70" data-testid="films-empty">{t("no_films")}</p>}</Wrap>;
}

const Text = ({ k, title }) => { const { site, t } = useSite(); return <Wrap testid={`page-${k}`}><H1>{t(title)}</H1><div className="mt-6 max-w-3xl whitespace-pre-line text-base leading-relaxed text-ink/80">{site?.content?.[k]}</div></Wrap>; };
export const Privacy = () => <Text k="privacy" title="privacy_title" />;
export const Terms = () => <Text k="terms" title="terms_title" />;

export function Health() {
  const { t } = useSite();
  const [h, setH] = useState(null);
  useEffect(() => { pget("/public/health").then(setH).catch(() => setH({ ok: false })); }, []);
  return <Wrap testid="page-health"><H1>{t("health")}</H1><p className="mt-4 text-lg" data-testid="health-status">{h ? (h.ok ? `${t("all_ok")} · API ${h.api} · DB ${h.database} (${h.db_ms} ms)` : t("error")) : t("loading")}</p></Wrap>;
}

export function NotFound() {
  const { t } = useSite();
  return <Wrap testid="page-404"><Eyebrow>404</Eyebrow><H1>{t("page404")}</H1><p className="mt-4 max-w-xl text-ink/70">{t("page404_sub")}</p>
    <div className="mt-6 flex flex-wrap gap-3">{[["/", "home"], ["/price-calculator", "nav_price"], ["/visit", "nav_visit"]].map(([to, k]) => <Link key={to} to={to} className="glass inline-flex min-h-[44px] items-center rounded-full px-5 text-sm font-semibold" data-testid={`notfound-${k}`}>{t(k)}</Link>)}</div></Wrap>;
}
