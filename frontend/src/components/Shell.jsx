import { useEffect, useState } from "react";
import { BrandMark } from "./BrandLogo";
import { LiveSetupAutoShow } from "../pages/studio/LiveSetup";
import { Link, Outlet, useLocation, useNavigate } from "react-router-dom";
import { ChevronDown, KeyRound, LogOut, Menu, Lock, Search } from "lucide-react";
import { useArea } from "../lib/lg";
import { areaFor } from "./nav/area";
import { useAuth } from "../lib/auth";
import { Sheet, SheetContent, SheetTitle } from "./ui/sheet";
import { cn } from "../lib/utils";
import Helper from "./Helper";
import { GROUPS, visibleGroups } from "./nav/config";
import { QuickFinder } from "./nav/QuickFinder";
import { NewMenu } from "./nav/NewMenu";
import { Breadcrumbs } from "./nav/Breadcrumbs";
import { TourPanel } from "./nav/Tour";

const TWINS = GROUPS.flatMap((g) => g.items).filter((l) => l.to.includes("?"));
const OPEN_KEY = "vv.nav.open";

function isOn(l, loc) {
  const [path, query] = l.to.split("?");
  if (loc.pathname !== path && !(!l.end && !query && loc.pathname.startsWith(`${path}/`))) return false;
  if (query) return loc.search.includes(query);
  return !TWINS.some((t) => t.to.startsWith(`${path}?`) && loc.pathname === path && loc.search.includes(t.to.split("?")[1]));
}

const Item = ({ l, onClick, locked, on }) => (
  <Link to={l.to} onClick={onClick} data-testid={`nav-${l.id}`} aria-current={on ? "page" : undefined}
    className={cn("group flex min-h-[44px] items-center gap-3 rounded-full px-4 text-[14px] font-medium transition-[background-color,color] duration-200", l.sub && "ml-5 min-h-[40px] text-[13px]",
      on ? "droplet-pill text-ink" : "text-ink/70 hover:bg-white/60 hover:text-ink")}>
    <l.icon className="h-[18px] w-[18px] shrink-0 opacity-80" strokeWidth={1.6} />
    <span className="flex-1">{l.label}</span>
    {locked && <Lock className="h-3.5 w-3.5 opacity-50" />}
  </Link>
);

function useOpenGroups() {
  const [open, setOpen] = useState(() => { try { return JSON.parse(localStorage.getItem(OPEN_KEY)) || {}; } catch { return {}; } });
  const toggle = (id, cur) => setOpen((o) => { const n = { ...o, [id]: !cur }; localStorage.setItem(OPEN_KEY, JSON.stringify(n)); return n; });
  return [open, toggle];
}

function Group({ g, onNavigate, owner, loc, open, toggle }) {
  const hasActive = g.items.some((l) => isOn(l, loc));
  const isOpen = open[g.id] ?? true;
  return (
    <div data-testid={`nav-group-${g.id}`}>
      <button type="button" onClick={() => toggle(g.id, isOpen)} aria-expanded={isOpen} data-testid={`nav-group-toggle-${g.id}`}
        className="flex min-h-[40px] w-full items-center justify-between rounded-xl px-3.5 pt-3 text-[10px] font-semibold uppercase tracking-[0.22em] text-ink/50 hover:text-ink">
        <span>{g.label}{!isOpen && hasActive && <span className="ml-2 inline-block h-1.5 w-1.5 rounded-full bg-[#1C6E9E] align-middle" />}</span>
        <ChevronDown className={cn("h-3.5 w-3.5 transition-transform duration-200", !isOpen && "-rotate-90")} />
      </button>
      {isOpen && <div className="space-y-1 pt-1">{g.items.map((l) => <Item key={l.id} l={l} onClick={onNavigate} locked={l.everyone && !owner} on={isOn(l, loc)} />)}</div>}
    </div>
  );
}

function NavBody({ onNavigate }) {
  const { user, studio, logout } = useAuth();
  const nav = useNavigate();
  const loc = useLocation();
  const [open, toggle] = useOpenGroups();
  const owner = user?.role === "Owner";
  const end = async () => { await logout(); nav("/signin", { replace: true }); };
  return (
    <div className="flex h-full flex-col">
      <div className="px-7 pb-4 pt-8">
        <div className="flex items-center gap-3"><BrandMark className="h-11 w-11" testid="sidebar-brand-mark" /><div className="font-serif text-[28px] font-medium leading-none tracking-tight text-ink">VV Interio</div></div>
        <div className="mt-2 text-[11px] font-semibold uppercase tracking-[0.2em] text-brass" data-testid="sidebar-studio-name">{studio?.name}</div>
      </div>
      <nav className="flex-1 space-y-1 overflow-y-auto px-4 pb-6" data-testid="sidebar-nav">
        {visibleGroups(user?.role, user).map((g) => <Group key={g.id} g={g} onNavigate={onNavigate} owner={owner} loc={loc} open={open} toggle={toggle} />)}
      </nav>
      <div className="glass-dark mx-4 mb-5 rounded-2xl p-3">
        <div className="flex items-center gap-3 px-1">
          <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full droplet-sky font-serif text-lg text-white">{user?.first_name?.[0]}</div>
          <div className="min-w-0 flex-1">
            <div className="truncate text-sm font-semibold text-ink" data-testid="sidebar-user-name">{user?.name}</div>
            <div className="truncate text-xs text-ink/60" data-testid="sidebar-user-role">{user?.role} · {user?.branch}</div>
          </div>
        </div>
        <button type="button" onClick={end} data-testid="end-session-btn"
          className="mt-3 flex min-h-[44px] w-full items-center justify-center gap-2 rounded-xl border border-ink/10 bg-white/60 text-[13px] font-semibold text-ink transition-colors hover:bg-white">
          <LogOut className="h-4 w-4" /> End session
        </button>
        <button type="button" onClick={() => { nav("/account/password"); onNavigate?.(); }} data-testid="change-password-link"
          className="mt-2 flex min-h-[40px] w-full items-center justify-center gap-2 rounded-xl text-[13px] font-semibold text-ink/70 transition-colors hover:bg-white/60 hover:text-ink">
          <KeyRound className="h-4 w-4" /> Change password
        </button>
      </div>
    </div>
  );
}

function usePearlDrift() {
  useEffect(() => {
    if (!window.matchMedia("(pointer: fine)").matches || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return undefined;
    let raf = 0;
    const move = (e) => { cancelAnimationFrame(raf); raf = requestAnimationFrame(() => { const r = document.documentElement.style; r.setProperty("--mx", `${Math.round((e.clientX / window.innerWidth) * 100)}%`); r.setProperty("--my", `${Math.round((e.clientY / window.innerHeight) * 100)}%`); }); };
    window.addEventListener("pointermove", move, { passive: true });
    return () => window.removeEventListener("pointermove", move);
  }, []);
}

const SearchBtn = ({ onClick, compact }) => (
  <button type="button" onClick={onClick} data-testid={compact ? "finder-open-mobile" : "finder-open"} aria-label="Search (Ctrl K)"
    className={cn("flex h-11 items-center gap-2 rounded-full border border-sand bg-white/70 text-sm text-ink/60 transition-colors hover:bg-white", compact ? "w-11 justify-center" : "w-64 px-4")}>
    <Search className="h-4 w-4" />{!compact && <><span className="flex-1 text-left">Search</span><kbd className="rounded-md border border-sand px-1.5 text-[11px]">Ctrl K</kbd></>}
  </button>
);

export default function Shell() {
  usePearlDrift();
  useArea(areaFor(useLocation().pathname));
  const [open, setOpen] = useState(false);
  const [find, setFind] = useState(false);
  useEffect(() => {
    const k = (e) => { if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") { e.preventDefault(); setFind(true); } };
    window.addEventListener("keydown", k);
    return () => window.removeEventListener("keydown", k);
  }, []);
  return (
    <div className="min-h-screen bg-paper">
      <aside className="glass-chrome fixed inset-y-0 left-0 z-30 hidden w-72 border-r border-white/70 lg:block">
        <NavBody />
      </aside>
      <header className="sticky top-0 z-40 flex items-center justify-between gap-2 border-b border-sand/70 bg-paper/75 px-4 py-2 backdrop-blur-2xl lg:hidden">
        <div className="flex items-center gap-2"><BrandMark className="h-9 w-9" testid="topbar-brand-mark" /><div className="font-serif text-2xl font-medium text-forest">VV Interio</div></div>
        <div className="flex items-center gap-1.5">
          <SearchBtn compact onClick={() => setFind(true)} />
          <NewMenu compact />
          <button type="button" onClick={() => setOpen(true)} aria-label="Open menu" data-testid="mobile-menu-btn"
            className="flex h-11 w-11 items-center justify-center rounded-xl text-forest hover:bg-white/70">
            <Menu className="h-5 w-5" />
          </button>
        </div>
      </header>
      <Sheet open={open} onOpenChange={(o) => { setOpen(o); if (!o) requestAnimationFrame(() => { window.scrollTo({ left: 0, top: window.scrollY }); document.body.style.overflowX = ""; }); }}>
        <SheetContent side="left" className="glass-chrome w-[300px] border-0 p-0 text-ink">
          <SheetTitle className="sr-only">Navigation</SheetTitle>
          <NavBody onNavigate={() => setOpen(false)} />
        </SheetContent>
      </Sheet>
      <main className="lg:pl-72">
        <div className="sticky top-0 z-20 hidden items-center justify-between gap-4 border-b border-sand/60 bg-paper/80 px-10 py-3 backdrop-blur-2xl lg:flex" data-testid="top-bar">
          <div className="min-w-0 flex-1" />
          <div className="flex shrink-0 items-center gap-2"><SearchBtn onClick={() => setFind(true)} /><NewMenu /></div>
        </div>
        <div className="mx-auto w-full max-w-[1480px] px-4 pb-24 pt-6 sm:px-6 md:px-10 lg:pt-8">
          <div className="mb-4 empty:hidden"><Breadcrumbs /></div>
          <LiveSetupAutoShow />
          <Outlet />
        </div>
      </main>
      <QuickFinder open={find} onOpenChange={setFind} />
      <TourPanel />
      <Helper />
    </div>
  );
}
