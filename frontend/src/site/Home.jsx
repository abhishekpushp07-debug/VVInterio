import { useLayoutEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { ArrowRight, Calculator, CalendarDays, Clock, Hammer, Mail, MapPin, MessageCircle, Phone, Ruler, ShieldCheck, Sparkles, Users } from "lucide-react";
import { BrandLogo } from "../components/BrandLogo";
import { imgUrl, useSite } from "./SiteShell";

export const H1 = ({ children, testid }) => <h1 className="font-serif text-4xl leading-[1.05] text-[#6B1F2A] sm:text-5xl lg:text-6xl" data-testid={testid}>{children}</h1>;
export const H2 = ({ children, testid }) => <h2 className="font-serif text-3xl text-[#6B1F2A] sm:text-4xl" data-testid={testid}>{children}</h2>;
export const Eyebrow = ({ children }) => <p className="text-xs font-semibold uppercase tracking-[0.2em] text-[#86693C]">{children}</p>;

// WEB2 — the public home page: site-only imagery, every calculator one tap away, contact straight from the brand kit (empty lines hidden)
const HERO = "/api/public/site-image/hero";
const pill = "inline-flex min-h-[48px] items-center gap-2 rounded-full px-6 text-sm font-semibold transition-[transform,background-color] duration-200 hover:-translate-y-0.5";

function SiteImg({ im, alt, className = "", sizes = "(max-width: 768px) 100vw, 33vw" }) {
  if (!im) return <div className={`bg-[#F1E4D3] ${className}`} aria-hidden="true" />;
  return <img src={imgUrl(im.src)} srcSet={`${imgUrl(im.thumb)} 480w, ${imgUrl(im.src)} 960w, ${imgUrl(im.large)} 1264w`} sizes={sizes} alt={alt ?? im.alt} loading="lazy" decoding="async"
    width={im.w || 1264} height={im.h || 848} className={`bg-[#F1E4D3] object-cover ${className}`} />;
}

export function ContactCtas({ b, t, light }) {
  const ghost = light ? "bg-white/90 text-[#6B1F2A] hover:bg-white" : "border border-[#6B1F2A]/20 bg-white text-[#6B1F2A] hover:bg-[#FFF8EE]";
  return <>
    {b?.tel && <a href={b.tel} className={`${pill} bg-[#C4552D] text-white hover:bg-[#AE4723]`} data-testid="hero-call-btn"><Phone className="h-4 w-4" />{t("w2_call")}</a>}
    {b?.whatsapp && <a href={b.whatsapp} target="_blank" rel="noopener noreferrer" className={`${pill} bg-[#1F7A55] text-white hover:bg-[#19684A]`} data-testid="hero-whatsapp-btn"><MessageCircle className="h-4 w-4" />{t("w2_wa")}</a>}
    <a href="#calculators" className={`${pill} ${ghost}`} data-testid="hero-calc-btn"><Calculator className="h-4 w-4" />{t("w2_try")}</a>
    <Link to="/book-visit" className={`${pill} ${ghost}`} data-testid="hero-visit-btn"><CalendarDays className="h-4 w-4" />{t("w2_book")}</Link>
  </>;
}

function useStaticHero(ref) {  // WEB2: index.html paints the hero picture before the app; keep it exactly under this section
  const [el] = useState(() => document.getElementById("w2-hero"));
  useLayoutEffect(() => {
    if (!el || !ref.current) return undefined;
    const sync = () => { const r = ref.current.getBoundingClientRect(); el.style.top = `${r.top + window.scrollY}px`; el.style.height = `${r.height}px`; };
    el.style.display = "block"; sync();
    const ro = new ResizeObserver(sync); ro.observe(ref.current); ro.observe(document.body);  // body: the header settling moves the hero
    document.fonts?.ready.then(sync);
    return () => { ro.disconnect(); el.style.display = "none"; };
  }, [el, ref]);
  return !!el;
}

function Hero({ site, t }) {
  const b = site?.brand || {};
  const ref = useRef(null);
  const pre = useStaticHero(ref);
  return <section ref={ref} className={`relative isolate overflow-hidden ${pre ? "z-[2]" : ""}`} data-testid="site-hero">
    {!pre && <img src={`${imgUrl(HERO)}/card`} srcSet={`${imgUrl(HERO)}/thumb 480w, ${imgUrl(HERO)}/card 960w, ${imgUrl(HERO)}/large 1264w`} sizes="100vw" alt="A warm living room with terracotta cushions and evening light"
      fetchPriority="high" decoding="async" width="1264" height="848" className="absolute inset-0 -z-20 h-full w-full object-cover" data-testid="hero-image" />}
    <div className="absolute inset-0 -z-10 bg-[linear-gradient(100deg,rgba(43,20,14,0.86)_0%,rgba(60,28,18,0.62)_42%,rgba(60,28,18,0.08)_78%)]" />
    <div className="mx-auto flex min-h-[78vh] max-w-7xl flex-col justify-center gap-6 px-4 py-16 sm:px-6 md:min-h-[86vh]">
      <div className="w2-rise inline-flex w-fit items-center rounded-2xl bg-white/95 px-4 py-2.5 shadow-lg"><BrandLogo className="h-10 w-auto sm:h-12" testid="hero-logo" /></div>
      <p className="w2-rise text-xs font-semibold uppercase tracking-[0.24em] text-[#F6C98B] [animation-delay:80ms]" data-testid="hero-tagline">{b.tagline || "Interior design studio"}</p>
      <h1 className="max-w-3xl font-serif text-4xl leading-[1.04] text-white [animation-delay:140ms] sm:text-5xl lg:text-6xl" data-testid="site-headline">{t("w2_hero")}</h1>
      <p className="w2-rise max-w-xl text-base text-white/85 [animation-delay:200ms] md:text-lg" data-testid="site-subheadline">{t("w2_hero_sub")}</p>
      <div className="w2-rise flex flex-wrap gap-3 [animation-delay:260ms]"><ContactCtas b={b} t={t} light /></div>
    </div>
  </section>;
}

function Calculators({ site, t }) {
  return <section id="calculators" className="mx-auto max-w-7xl scroll-mt-24 px-4 py-20 sm:px-6" data-testid="home-calculators">
    <Eyebrow>{t("w2_calcs")}</Eyebrow><div className="mt-2"><H2 testid="home-calc-title">{t("w2_calc_title")}</H2></div>
    <p className="mt-3 max-w-2xl text-sm text-ink/70 md:text-base">{t("w2_calc_sub")}</p>
    <div className="mt-10 grid gap-5 sm:grid-cols-2 lg:grid-cols-5">{(site?.calculators || []).map((c, i) => <Link key={c.flow} to={c.href}
      className={`group relative overflow-hidden rounded-[26px] bg-white shadow-[0_18px_50px_rgba(107,31,42,0.10)] transition-transform duration-300 hover:-translate-y-1 ${i === 4 ? "sm:col-span-2 lg:col-span-1" : ""}`} data-testid={`home-calc-${c.flow}`}>
      <SiteImg im={c.image} alt="" className="aspect-[4/3] w-full transition-transform duration-700 group-hover:scale-105" />
      <div className="flex items-center justify-between gap-2 p-4"><span className="font-serif text-2xl text-[#6B1F2A]">{c.name}</span>
        <span className="inline-flex h-10 w-10 items-center justify-center rounded-full bg-[#FBE7D2] text-[#C4552D] transition-colors group-hover:bg-[#C4552D] group-hover:text-white" aria-hidden="true"><ArrowRight className="h-4 w-4" /></span></div>
      <span className="sr-only">{t("w2_start")}</span></Link>)}</div>
  </section>;
}

function How({ site, t }) {
  const own = site?.content?.process || [];
  const steps = own.length ? own.map((s) => [s.title, s.body]) : [1, 2, 3, 4].map((n) => [t(`w2_step${n}`), t(`w2_step${n}d`)]);
  return <section className="bg-[#1F4E4C] py-20 text-white" data-testid="home-process">
    <div className="mx-auto max-w-7xl px-4 sm:px-6"><p className="text-xs font-semibold uppercase tracking-[0.2em] text-[#F6C98B]">{t("w2_how")}</p>
      <h2 className="mt-2 font-serif text-3xl sm:text-4xl">{t("w2_how_sub")}</h2>
      <ol className="mt-10 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">{steps.map(([h, d], i) => <li key={i} className="rounded-[22px] bg-white/[0.07] p-6 ring-1 ring-white/10" data-testid={`home-step-${i + 1}`}>
        <span className="font-serif text-4xl text-[#F6C98B]">{i + 1}</span><h3 className="mt-3 text-base font-semibold">{h}</h3><p className="mt-1.5 text-sm text-white/75">{d}</p></li>)}</ol>
      <Link to="/process" className="mt-8 inline-flex min-h-[44px] items-center gap-2 text-sm font-semibold text-[#F6C98B] underline-offset-4 hover:underline" data-testid="home-process-more">{t("w2_how")}<ArrowRight className="h-4 w-4" /></Link></div>
  </section>;
}

const WHY = [[Ruler, 1], [ShieldCheck, 2], [Hammer, 3], [Users, 4]];
function Why({ site, t }) {
  return <section className="mx-auto grid max-w-7xl items-center gap-12 px-4 py-20 sm:px-6 lg:grid-cols-[1fr_1.1fr]" data-testid="home-why">
    <div className="relative"><SiteImg im={site?.images?.full_home} className="aspect-[4/3] w-full rounded-[30px]" sizes="(max-width: 1024px) 100vw, 45vw" />
      <div className="absolute -bottom-6 right-4 hidden w-44 overflow-hidden rounded-2xl border-[5px] border-[#FBF4E8] shadow-xl sm:block"><SiteImg im={site?.images?.kitchen} className="aspect-square w-full" sizes="180px" /></div></div>
    <div><Eyebrow>{t("w2_why")}</Eyebrow><div className="mt-2"><H2>{t("w2_why_sub")}</H2></div>
      <ul className="mt-8 grid gap-6 sm:grid-cols-2">{WHY.map(([I, n]) => <li key={n} className="flex gap-4" data-testid={`home-why-${n}`}><span className="inline-flex h-11 w-11 shrink-0 items-center justify-center rounded-2xl bg-[#FBE7D2] text-[#C4552D]"><I className="h-5 w-5" /></span>
        <div><h3 className="text-base font-semibold text-ink">{t(`w2_why${n}`)}</h3><p className="mt-1 text-sm text-ink/70">{t(`w2_why${n}d`)}</p></div></li>)}</ul>
      <Link to="/why-vv" className="mt-8 inline-flex min-h-[44px] items-center gap-2 text-sm font-semibold text-[#6B1F2A] underline-offset-4 hover:underline" data-testid="home-why-more">{t("w2_more_why")}<ArrowRight className="h-4 w-4" /></Link></div>
  </section>;
}

function Line({ icon: I, label, children, testid }) {
  return <li className="flex gap-4" data-testid={testid}><span className="inline-flex h-11 w-11 shrink-0 items-center justify-center rounded-2xl bg-white text-[#C4552D] shadow-sm"><I className="h-5 w-5" /></span>
    <div className="min-w-0"><p className="text-xs font-semibold uppercase tracking-[0.16em] text-ink/50">{label}</p><div className="break-words text-base text-ink">{children}</div></div></li>;
}

export function ContactLines({ b, t }) {
  const a = "font-semibold text-[#6B1F2A] underline-offset-4 hover:underline";
  return <ul className="grid gap-5" data-testid="contact-lines">
    {b.tel && <Line icon={Phone} label={t("w2_call")} testid="contact-phone"><a href={b.tel} className={a}>{b.phone}</a></Line>}
    {b.whatsapp && <Line icon={MessageCircle} label={t("w2_wa")} testid="contact-whatsapp"><a href={b.whatsapp} target="_blank" rel="noopener noreferrer" className={a}>{b.whatsapp_label}</a></Line>}
    {b.email && <Line icon={Mail} label={t("w2_email")} testid="contact-email"><a href={`mailto:${b.email}`} className={a}>{b.email}</a></Line>}
    {b.address && <Line icon={MapPin} label={t("w2_address")} testid="contact-address"><span className="whitespace-pre-line">{b.address}</span>
      {b.map_url && <a href={b.map_url} target="_blank" rel="noopener noreferrer" className={`mt-1 block text-sm ${a}`} data-testid="contact-map">{t("w2_open_map")}</a>}</Line>}
    {!b.address && b.map_url && <Line icon={MapPin} label={t("w2_address")} testid="contact-address"><a href={b.map_url} target="_blank" rel="noopener noreferrer" className={a} data-testid="contact-map">{t("w2_open_map")}</a></Line>}
    {b.hours && <Line icon={Clock} label={t("w2_hours")} testid="contact-hours">{b.hours}</Line>}
  </ul>;
}

function Contact({ site, t }) {
  const b = site?.brand || {};
  return <section id="contact" className="scroll-mt-24 bg-[#FBE7D2]/60 py-20" data-testid="home-contact">
    <div className="mx-auto grid max-w-7xl gap-12 px-4 sm:px-6 lg:grid-cols-[1.1fr_1fr]">
      <div><Eyebrow>{t("w2_contact")}</Eyebrow><div className="mt-2"><H2 testid="home-contact-title">{t("w2_contact_title")}</H2></div><p className="mt-3 text-sm text-ink/70 md:text-base">{t("w2_contact_sub")}</p>
        <div className="mt-8"><ContactLines b={b} t={t} /></div>
        <div className="mt-8 flex flex-wrap gap-3"><ContactCtas b={b} t={t} /></div></div>
      <div className="overflow-hidden rounded-[30px] bg-white shadow-[0_18px_50px_rgba(107,31,42,0.10)]"><SiteImg im={site?.images?.visit} className="aspect-[16/10] w-full" sizes="(max-width: 1024px) 100vw, 45vw" />
        <div className="space-y-3 p-6"><h3 className="font-serif text-2xl text-[#6B1F2A]">{t("w2_visit_title")}</h3><p className="text-sm text-ink/70">{t("w2_visit_sub")}</p>
          <Link to="/book-visit" className={`${pill} bg-[#6B1F2A] text-white hover:bg-[#561821]`} data-testid="home-book-visit"><Sparkles className="h-4 w-4" />{t("w2_book")}</Link></div></div>
    </div>
  </section>;
}

export default function SiteHome() {
  const { site, t } = useSite();
  return <div data-testid="site-home"><Hero site={site} t={t} /><Calculators site={site} t={t} /><How site={site} t={t} /><Why site={site} t={t} /><Contact site={site} t={t} /></div>;
}
