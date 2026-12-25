import { BASE as API_BASE } from "../lib/api";
import { createContext, useContext, useEffect, useState } from "react";
import { Link, NavLink, Outlet, useLocation } from "react-router-dom";
import { ChevronDown, MessageCircle, Menu, Phone, X } from "lucide-react";
import { useArea } from "../lib/lg";
import { BrandLogo } from "../components/BrandLogo";
import { useAuth } from "../lib/auth";
import { T } from "./i18n";
import { ContactLines } from "./Home";

const BASE = API_BASE;
export const pget = (p) => fetch(`${BASE}/api${p}`, { credentials: "omit" }).then(async (r) => { const j = await r.json().catch(() => ({})); if (!r.ok) throw Object.assign(new Error(j?.error?.message || "Something went wrong"), { status: r.status, body: j }); return j; });
export const ppost = (p, body) => fetch(`${BASE}/api${p}`, { method: "POST", credentials: "omit", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) })
  .then(async (r) => { const j = await r.json().catch(() => ({})); if (!r.ok) throw Object.assign(new Error(j?.error?.message || "Something went wrong"), { status: r.status, body: j }); return j; });
export const imgUrl = (u) => (u ? (/^https?:/.test(u) ? u : `${BASE}${u}`) : null);  // ID3.14: Unsplash pictures are hotlinked (absolute)

const Ctx = createContext({ lang: "en", t: (k) => k, site: null });
export const useSite = () => useContext(Ctx);

export function Img({ im, alt, eager, className = "", sizes = "(max-width: 768px) 100vw, 50vw" }) {
  if (!im) return <div className={`bg-[#EFE7DA] ${className}`} aria-hidden="true" />;
  return <img src={imgUrl(im.src)} srcSet={`${imgUrl(im.src)} 640w, ${imgUrl(im.large)} 1400w`} sizes={sizes} alt={alt} loading={eager ? "eager" : "lazy"}
    fetchPriority={eager ? "high" : "auto"} decoding="async" className={`bg-[#EFE7DA] object-cover ${className}`} />;
}

function useSeo(path) {
  useEffect(() => {
    let off = false;
    pget(`/public/seo?path=${encodeURIComponent(path)}`).then((s) => {
      if (off) return;
      document.title = s.title;
      const set = (sel, attr, key, val) => { let m = document.head.querySelector(sel); if (!m) { m = document.createElement("meta"); m.setAttribute(attr, key); document.head.appendChild(m); } m.setAttribute("content", val || ""); };
      set('meta[name="description"]', "name", "description", s.description);
      set('meta[property="og:title"]', "property", "og:title", s.title);
      set('meta[property="og:description"]', "property", "og:description", s.description);
      if (s.image) set('meta[property="og:image"]', "property", "og:image", imgUrl(s.image));
    }).catch(() => {});
    fetch(`${BASE}/api/public/pageview`, { method: "POST", credentials: "omit", keepalive: true, headers: { "Content-Type": "application/json" }, body: JSON.stringify({ path }) }).catch(() => {});
    return () => { off = true; };
  }, [path]);
}

const NAV = [["/process", "w2_how"], ["/why-vv", "w2_why"], ["/visit", "nav_visit"]];  // WEB2: no homes / portfolio / inspiration / films

function CalcMenu({ t, calcs, mobile }) {  // WEB2: every calculator one tap from the top navigation
  if (mobile) return <div className="grid gap-1 border-b border-ink/10 pb-2" data-testid="site-mobile-calcs"><p className="px-3 pt-1 text-xs font-semibold uppercase tracking-[0.16em] text-ink/50">{t("w2_calcs")}</p>
    {calcs.map((c) => <Link key={c.flow} to={c.href} className="rounded-full px-3 py-2 text-sm font-medium text-ink/80" data-testid={`site-mnav-calc-${c.flow}`}>{c.name}</Link>)}</div>;
  return <div className="group relative" data-testid="site-nav-calcs">
    <Link to="/price-calculator" className="inline-flex items-center gap-1 rounded-full px-3 py-2 text-sm font-semibold text-[#C4552D] hover:bg-white/70" data-testid="site-nav-price-calculator">{t("w2_calcs")}<ChevronDown className="h-3.5 w-3.5" /></Link>
    <div className="invisible absolute left-0 top-full z-50 w-60 translate-y-1 rounded-2xl bg-white p-2 opacity-0 shadow-xl ring-1 ring-ink/10 transition-[opacity,transform] duration-150 group-focus-within:visible group-focus-within:translate-y-0 group-focus-within:opacity-100 group-hover:visible group-hover:translate-y-0 group-hover:opacity-100">
      {calcs.map((c) => <Link key={c.flow} to={c.href} className="block rounded-xl px-3 py-2.5 text-sm font-medium text-ink/80 hover:bg-[#FBE7D2]/60" data-testid={`site-nav-calc-${c.flow}`}>{c.name}</Link>)}</div></div>;
}

function Header({ t, lang, setLang, user }) {
  const [open, setOpen] = useState(false);
  const loc = useLocation();
  useEffect(() => setOpen(false), [loc.pathname]);
  const { site } = useSite() || {};
  const nav = site?.experience?.mode && site.experience.mode !== "off" ? [...NAV, ["/experience/marine", "nav_experience"]] : NAV;  // EXP1: link only when the Owner turned it on
  const link = ({ isActive }) => `rounded-full px-3 py-2 text-sm font-medium transition-colors hover:bg-white/70 ${isActive ? "text-[#6B1F2A]" : "text-ink/75"}`;
  return <header className="sticky top-0 z-40 border-b border-white/60 bg-[#FCFBF8]/80 backdrop-blur-xl" data-testid="site-header">
    <div className="mx-auto flex max-w-7xl items-center gap-3 px-4 py-3 sm:px-6">
      <Link to="/" className="shrink-0" aria-label="VV Interio home" data-testid="site-logo"><BrandLogo className="h-9 w-auto sm:h-10" testid="site-brand-logo" /></Link>
      <nav className="ml-4 hidden flex-1 items-center gap-1 whitespace-nowrap lg:flex" aria-label="Main"><CalcMenu t={t} calcs={site?.calculators || []} />{nav.map(([to, k]) => <NavLink key={to} to={to} className={link} data-testid={`site-nav-${to.slice(1).replace("/", "-")}`}>{t(k)}</NavLink>)}
        <a href="/#contact" className={link({})} data-testid="site-nav-contact">{t("w2_contact")}</a></nav>
      <div className="ml-auto flex items-center gap-2">
        <button type="button" onClick={() => setLang(lang === "en" ? "hi" : "en")} className="min-h-[44px] rounded-full border border-[#B08D57]/40 bg-white/70 px-3 text-sm font-semibold text-[#6B1F2A]" aria-label="Change language" data-testid="site-lang-toggle">{lang === "en" ? "हिन्दी" : "English"}</button>
        {user && <Link to="/studio/home" className="droplet-pill hidden min-h-[44px] items-center rounded-full px-4 text-sm font-semibold sm:inline-flex" data-testid="site-go-to-studio">{t("go_studio")}</Link>}
        <button type="button" onClick={() => setOpen(!open)} className="inline-flex h-11 w-11 items-center justify-center rounded-full bg-white/70 lg:hidden" aria-label="Menu" aria-expanded={open} data-testid="site-menu-btn">{open ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}</button>
      </div>
    </div>
    {open && <nav className="grid gap-1 border-t border-white/60 px-4 pb-4 pt-2 lg:hidden" aria-label="Mobile" data-testid="site-mobile-nav"><CalcMenu t={t} calcs={site?.calculators || []} mobile />{nav.map(([to, k]) => <NavLink key={to} to={to} className={link}>{t(k)}</NavLink>)}
      <a href="/#contact" className={link({})}>{t("w2_contact")}</a>{user && <Link to="/studio/home" className="rounded-full px-3 py-2 text-sm font-semibold text-[#17628D]">{t("go_studio")}</Link>}</nav>}
  </header>;
}

function Footer({ t, site }) {
  const b = site?.brand || {};
  const fl = "text-ink/75 hover:text-ink";
  return <footer className="border-t border-[#6B1F2A]/10 bg-[#FFF8EE] pb-24 md:pb-0" data-testid="site-footer">
    <div className="mx-auto grid max-w-7xl gap-10 px-4 py-14 sm:px-6 md:grid-cols-[1.2fr_1fr_1fr]">
      <div><BrandLogo className="h-14 w-auto" testid="site-footer-logo" /><p className="mt-3 max-w-xs text-sm text-ink/70">{b.tagline}</p></div>
      <div data-testid="site-footer-contact"><ContactLines b={b} t={t} /></div>
      <nav className="flex flex-col gap-2.5 text-sm" aria-label="Footer"><Link to="/price-calculator" className={fl}>{t("w2_calcs")}</Link><Link to="/process" className={fl}>{t("w2_how")}</Link>
        <Link to="/why-vv" className={fl}>{t("w2_why")}</Link><Link to="/book-visit" className={fl}>{t("w2_book")}</Link>
        <Link to="/privacy" className={fl} data-testid="site-privacy-link">{t("privacy")}</Link><Link to="/terms" className={fl} data-testid="site-terms-link">{t("terms")}</Link>
        <Link to="/signin" className="text-ink/50 hover:text-ink" data-testid="site-staff-signin">{t("staff_signin")}</Link></nav>
    </div>
    <p className="border-t border-[#6B1F2A]/10 py-5 text-center text-xs text-ink/50">© {new Date().getFullYear()} {b.name || "VV Interio"}</p>
  </footer>;
}

function StickyContact({ b, t }) {  // WEB2 REQ-2825: Call + WhatsApp always at hand on phones
  if (!b?.tel && !b?.whatsapp) return <div className="fixed inset-x-3 bottom-3 z-40 md:hidden" data-testid="site-sticky-contact"><Link to="/book-visit" className="flex min-h-[52px] items-center justify-center gap-2 rounded-full bg-[#6B1F2A] text-sm font-semibold text-white shadow-xl">{t("w2_book")}</Link></div>;
  return <div className="fixed inset-x-3 bottom-3 z-40 grid auto-cols-fr grid-flow-col gap-2 md:hidden" data-testid="site-sticky-contact">
    {b.tel && <a href={b.tel} className="flex min-h-[52px] items-center justify-center gap-2 rounded-full bg-[#C4552D] text-sm font-semibold text-white shadow-xl" data-testid="sticky-call"><Phone className="h-4 w-4" />{t("w2_call")}</a>}
    {b.whatsapp && <a href={b.whatsapp} target="_blank" rel="noopener noreferrer" className="flex min-h-[52px] items-center justify-center gap-2 rounded-full bg-[#1F7A55] text-sm font-semibold text-white shadow-xl" data-testid="sticky-whatsapp"><MessageCircle className="h-4 w-4" />{t("w2_wa")}</a>}</div>;
}

export function SiteFrame({ children }) {
  useArea("public");
  const { user } = useAuth() || {};
  const loc = useLocation();
  const [lang, setLangS] = useState(() => (typeof localStorage !== "undefined" && localStorage.getItem("vv_lang")) || "en");
  const [site, setSite] = useState(null);
  const setLang = (l) => { setLangS(l); localStorage.setItem("vv_lang", l); };
  useEffect(() => { const r = new URLSearchParams(window.location.search).get("ref"); if (r) sessionStorage.setItem("vv_ref", r.slice(0, 20)); }, []);
  useEffect(() => { document.documentElement.lang = lang; pget(`/public/site?lang=${lang}`).then(setSite).catch(() => setSite({})); }, [lang]);
  useSeo(loc.pathname);
  const t = (k) => T[lang][k] ?? T.en[k] ?? k;
  return <Ctx.Provider value={{ lang, t, site }}>
    <div className="min-h-screen overflow-x-hidden bg-transparent font-sans text-ink" data-testid="public-site">
      <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:left-3 focus:top-3 focus:z-50 focus:rounded-full focus:bg-white focus:px-4 focus:py-2">{t("skip")}</a>
      <Header t={t} lang={lang} setLang={setLang} user={user} />
      <main id="main">{children}</main>
      <Footer t={t} site={site} />
      {site?.brand?.whatsapp && <a href={site.brand.whatsapp} target="_blank" rel="noopener noreferrer" className="fixed bottom-5 right-5 z-40 hidden h-14 items-center gap-2 rounded-full bg-[#1F7A55] px-5 text-sm font-semibold text-white shadow-[0_10px_30px_rgba(31,122,85,0.3)] md:inline-flex" data-testid="site-whatsapp-btn"><MessageCircle className="h-5 w-5" />{t("whatsapp")}</a>}
      {site && <StickyContact b={site.brand} t={t} />}
    </div>
  </Ctx.Provider>;
}

export default function SiteShell() {
  return <SiteFrame><Outlet /></SiteFrame>;
}
