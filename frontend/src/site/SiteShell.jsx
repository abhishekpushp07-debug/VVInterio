import { BASE as API_BASE } from "../lib/api";
import { createContext, useContext, useEffect, useState } from "react";
import { Link, NavLink, Outlet, useLocation } from "react-router-dom";
import { MessageCircle, Menu, X } from "lucide-react";
import { useArea } from "../lib/lg";
import { BrandLogo } from "../components/BrandLogo";
import { useAuth } from "../lib/auth";
import { T } from "./i18n";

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

const NAV = [["/homes", "nav_homes"], ["/portfolio", "nav_portfolio"], ["/process", "nav_process"], ["/inspiration", "nav_inspiration"], ["/films", "nav_films"], ["/why-vv", "nav_why"], ["/visit", "nav_visit"]];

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
      <nav className="ml-4 hidden flex-1 items-center gap-1 whitespace-nowrap xl:flex" aria-label="Main">{nav.map(([to, k]) => <NavLink key={to} to={to} className={link} data-testid={`site-nav-${to.slice(1)}`}>{t(k)}</NavLink>)}
        <Link to="/price-calculator" className="rounded-full px-3 py-2 text-sm font-medium text-ink/75 hover:bg-white/70" data-testid="site-nav-price-calculator">{t("nav_price")}</Link></nav>
      <div className="ml-auto flex items-center gap-2">
        <button type="button" onClick={() => setLang(lang === "en" ? "hi" : "en")} className="min-h-[44px] rounded-full border border-[#B08D57]/40 bg-white/70 px-3 text-sm font-semibold text-[#6B1F2A]" aria-label="Change language" data-testid="site-lang-toggle">{lang === "en" ? "हिन्दी" : "English"}</button>
        {user && <Link to="/studio/home" className="droplet-pill hidden min-h-[44px] items-center rounded-full px-4 text-sm font-semibold sm:inline-flex" data-testid="site-go-to-studio">{t("go_studio")}</Link>}
        <button type="button" onClick={() => setOpen(!open)} className="inline-flex h-11 w-11 items-center justify-center rounded-full bg-white/70 xl:hidden" aria-label="Menu" aria-expanded={open} data-testid="site-menu-btn">{open ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}</button>
      </div>
    </div>
    {open && <nav className="grid gap-1 border-t border-white/60 px-4 pb-4 pt-2 xl:hidden" aria-label="Mobile" data-testid="site-mobile-nav">{nav.map(([to, k]) => <NavLink key={to} to={to} className={link}>{t(k)}</NavLink>)}
      <Link to="/price-calculator" className="rounded-full px-3 py-2 text-sm font-medium text-ink/75">{t("nav_price")}</Link>{user && <Link to="/studio/home" className="rounded-full px-3 py-2 text-sm font-semibold text-[#17628D]">{t("go_studio")}</Link>}</nav>}
  </header>;
}

function Footer({ t, site }) {
  const br = site?.content?.branches || [];
  return <footer className="mt-24 border-t border-white/70 bg-white/50" data-testid="site-footer">
    <div className="mx-auto grid max-w-7xl gap-8 px-4 py-12 sm:px-6 md:grid-cols-3">
      <div><BrandLogo className="h-16 w-auto" testid="site-footer-logo" /><p className="mt-3 max-w-xs text-sm text-ink/70">{site?.brand?.tagline}</p></div>
      <div className="space-y-3" data-testid="site-branches">{br.map((b) => <div key={b.name} className="text-sm"><div className="font-semibold text-ink">{b.name}</div><div className="text-ink/70">{b.address}</div><div className="text-ink/70">{b.hours}</div>
        {b.map_url && <a href={b.map_url} target="_blank" rel="noopener noreferrer" className="font-semibold text-[#17628D] underline-offset-4 hover:underline">{t("map")}</a>}</div>)}</div>
      <div className="flex flex-col gap-2 text-sm"><Link to="/privacy" className="text-ink/75 hover:text-ink" data-testid="site-privacy-link">{t("privacy")}</Link><Link to="/terms" className="text-ink/75 hover:text-ink" data-testid="site-terms-link">{t("terms")}</Link>
        <Link to="/signin" className="text-ink/50 hover:text-ink" data-testid="site-staff-signin">{t("staff_signin")}</Link></div>
    </div>
  </footer>;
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
      {site?.brand?.whatsapp && <a href={site.brand.whatsapp} target="_blank" rel="noopener noreferrer" className="fixed bottom-5 right-5 z-40 inline-flex h-14 items-center gap-2 rounded-full bg-white px-5 text-sm font-semibold text-[#17628D] shadow-[0_10px_30px_rgba(28,110,158,0.25)]" data-testid="site-whatsapp-btn"><MessageCircle className="h-5 w-5" />{t("whatsapp")}</a>}
    </div>
  </Ctx.Provider>;
}

export default function SiteShell() {
  return <SiteFrame><Outlet /></SiteFrame>;
}
