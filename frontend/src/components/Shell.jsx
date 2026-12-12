import { useEffect, useState } from "react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { Package, FolderKanban, Calculator, FileText, PhoneCall, BookOpen, Shapes, Home, LayoutGrid, Images, Palette, Compass, Users, Building2, DownloadCloud, ListChecks, Inbox, LogOut, Menu, Lock, Sparkles, HeartHandshake, Film, Gem, Scale } from "lucide-react";
import { useAuth } from "../lib/auth";
import { Sheet, SheetContent, SheetTitle } from "./ui/sheet";
import { cn } from "../lib/utils";
import Helper from "./Helper";

const MAIN = [
  { to: "/", label: "Studio home", icon: Home, end: true, id: "home" },
  { to: "/library", label: "Interior library", icon: LayoutGrid, id: "library" },
  { to: "/design-studio", label: "Design studio", icon: Shapes, id: "design-studio" },
  { to: "/starter", label: "Free starter library", icon: Images, id: "starter" },
  { to: "/boards", label: "Mood boards", icon: Palette, id: "boards" },
  { to: "/guides", label: "Guides & checklist", icon: Compass, id: "guides" },
];
const SALES = [
  { to: "/calculator", label: "Price calculator", icon: Calculator, id: "calculator" },
  { to: "/estimates", label: "Estimates", icon: FileText, id: "estimates", roles: ["Owner", "Consultant", "Front desk", "Estimator"] },
  { to: "/enquiries", label: "Enquiries", icon: PhoneCall, id: "enquiries", roles: ["Owner", "Consultant", "Front desk"] },
  { to: "/rate-book", label: "Rate book", icon: BookOpen, id: "rate-book" },
];
const PROJ = [
  { to: "/sites", label: "Sites", icon: Building2, id: "sites" },
  { to: "/layouts", label: "Layouts", icon: LayoutGrid, id: "layouts" },
  { to: "/packages", label: "Theme packages", icon: Package, id: "packages" },
  { to: "/projects", label: "Family selections", icon: FolderKanban, id: "projects" },
  { to: "/families", label: "Families", icon: HeartHandshake, id: "families", roles: ["Owner", "Consultant", "Front desk", "Designer"] },
  { to: "/films", label: "Films", icon: Film, id: "films" },
  { to: "/woa", label: "World of Aesthetics", icon: Gem, id: "woa" },
  { to: "/studio/moodboards", label: "Mood boards", icon: Palette, id: "moodboards-admin", roles: ["Owner", "Designer"] },
  { to: "/studio/bands", label: "Price bands", icon: Scale, id: "bands", roles: ["Owner", "Estimator"] },
];
const MASTERS = [
  { to: "/masters", label: "Projects (societies)", icon: Building2, id: "masters" },
  { to: "/indesign", label: "InDesign styles", icon: Sparkles, id: "indesign" },
];
const KIT = { to: "/studio/design-kit", label: "Design kit", icon: Palette, id: "design-kit" };
const OWNER = [
  { to: "/people", label: "People", icon: Users, id: "people", everyone: true },
  { to: "/studio", label: "Studio profile", icon: Building2, id: "studio" },
  { to: "/import", label: "Import", icon: DownloadCloud, id: "import" },
  { to: "/ledger", label: "Pocket ledger", icon: ListChecks, id: "ledger" },
  { to: "/outbox", label: "Test outbox", icon: Inbox, id: "outbox" },
];

const Item = ({ l, onClick, locked }) => (
  <NavLink to={l.to} end={l.end} onClick={onClick} data-testid={`nav-${l.id}`}
    className={({ isActive }) => cn("group flex min-h-[44px] items-center gap-3 rounded-full px-4 text-[14px] font-medium transition-[background-color,color] duration-200",
      isActive ? "droplet-pill text-ink" : "text-ink/70 hover:bg-white/60 hover:text-ink")}>
    <l.icon className="h-[18px] w-[18px] shrink-0 opacity-80" strokeWidth={1.6} />
    <span className="flex-1">{l.label}</span>
    {locked && <Lock className="h-3.5 w-3.5 opacity-50" />}
  </NavLink>
);

function NavBody({ onNavigate }) {
  const { user, studio, logout } = useAuth();
  const nav = useNavigate();
  const owner = user?.role === "Owner";
  const end = async () => { await logout(); nav("/signin", { replace: true }); };
  return (
    <div className="flex h-full flex-col">
      <div className="px-7 pb-6 pt-8">
        <div className="font-serif text-[28px] font-medium leading-none tracking-tight text-ink">VV Interio</div>
        <div className="mt-2 text-[11px] font-semibold uppercase tracking-[0.2em] text-brass-300" data-testid="sidebar-studio-name">{studio?.name}</div>
      </div>
      <nav className="flex-1 space-y-1 overflow-y-auto px-4 pb-6">
        {MAIN.filter((l) => !l.roles || l.roles.includes(user?.role)).map((l) => <Item key={l.to} l={l} onClick={onNavigate} />)}
        <div className="px-3.5 pb-2 pt-7 text-[10px] font-semibold uppercase tracking-[0.22em] text-ink/45">Masters</div>
        {MASTERS.map((l) => <Item key={l.to} l={l} onClick={onNavigate} />)}
        <Item l={KIT} onClick={onNavigate} />
        <div className="px-3.5 pb-2 pt-7 text-[10px] font-semibold uppercase tracking-[0.22em] text-ink/45">Interior work</div>
        {PROJ.filter((l) => !l.roles || l.roles.includes(user?.role)).map((l) => <Item key={l.to} l={l} onClick={onNavigate} />)}
        <div className="px-3.5 pb-2 pt-7 text-[10px] font-semibold uppercase tracking-[0.22em] text-ink/45">Sales</div>
        {SALES.filter((l) => !l.roles || l.roles.includes(user?.role)).map((l) => <Item key={l.to} l={l} onClick={onNavigate} />)}
        <div className="px-3.5 pb-2 pt-7 text-[10px] font-semibold uppercase tracking-[0.22em] text-ink/45">Owner</div>
        {OWNER.filter((l) => owner || l.everyone).map((l) => <Item key={l.to} l={l} onClick={onNavigate} locked={!owner} />)}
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

export default function Shell() {
  usePearlDrift();
  const [open, setOpen] = useState(false);
  return (
    <div className="min-h-screen bg-paper">
      <aside className="glass-chrome fixed inset-y-0 left-0 z-30 hidden w-72 border-r border-white/70 lg:block">
        <NavBody />
      </aside>
      <header className="sticky top-0 z-40 flex items-center justify-between border-b border-sand/70 bg-paper/75 px-4 py-2 backdrop-blur-2xl lg:hidden">
        <div className="font-serif text-2xl font-medium text-forest">VV Interio</div>
        <button type="button" onClick={() => setOpen(true)} aria-label="Open menu" data-testid="mobile-menu-btn"
          className="flex h-11 w-11 items-center justify-center rounded-xl text-forest hover:bg-white/70">
          <Menu className="h-5 w-5" />
        </button>
      </header>
      <Sheet open={open} onOpenChange={(o) => { setOpen(o); if (!o) requestAnimationFrame(() => { window.scrollTo({ left: 0, top: window.scrollY }); document.body.style.overflowX = ""; }); }}>
        <SheetContent side="left" className="glass-chrome w-[300px] border-0 p-0 text-ink">
          <SheetTitle className="sr-only">Navigation</SheetTitle>
          <NavBody onNavigate={() => setOpen(false)} />
        </SheetContent>
      </Sheet>
      <main className="lg:pl-72">
        <div className="mx-auto w-full max-w-[1480px] px-4 pb-24 pt-8 sm:px-6 md:px-10 lg:pt-12">
          <Outlet />
        </div>
      </main>
      <Helper />
    </div>
  );
}
