import { Package, FolderKanban, Calculator, FileText, PhoneCall, BookOpen, Shapes, Home, LayoutGrid, Images, Palette, Compass, Users, Building2, DownloadCloud, ListChecks, Inbox, Sparkles, HeartHandshake, Film, Footprints, Gem, Scale, ShieldCheck, Globe, CalendarDays, ConciergeBell, BarChart3, MapPin, Wallet, Award, Quote, Tag, BellRing, MonitorPlay, Search, Layers, Database, Lock, Ruler , IndianRupee } from "lucide-react";

const DESK = ["Owner", "Consultant", "Front desk"];
const FAM = ["Owner", "Consultant", "Front desk", "Designer"];
const ADV = ["Owner", "Designer"];
const VVR = ["Owner", "Designer", "Consultant", "Front desk"];

// owner: Owner-only entry; roles: allowed roles; everyone: shown locked to non-owners
export const GROUPS = [
  { id: "today", label: "Today", items: [
    { to: "/studio/home", label: "Studio home", icon: Home, end: true, id: "home" },
    { to: "/vv", label: "Veena Vatika", icon: Building2, id: "veena-vatika", roles: VVR },  // VV1: the red module (red only inside it)
    { to: "/visits/today", label: "Front desk · Today", icon: ConciergeBell, id: "front-desk", roles: DESK },
    { to: "/visits/calendar", label: "Visit calendar", icon: CalendarDays, id: "visit-calendar", roles: DESK },
    { to: "/leads?today=1", label: "Follow-ups", icon: BellRing, id: "follow-ups", roles: DESK },
    { to: "/visits/utilisation", label: "Utilisation", icon: BarChart3, id: "utilisation", roles: ["Owner", "Front desk"] },
  ] },
  { id: "sell", label: "Sell", items: [
    { to: "/leads", label: "Leads", icon: Inbox, id: "leads", roles: DESK },
    { to: "/families", label: "Families", icon: HeartHandshake, id: "families", roles: FAM },
    { to: "/projects", label: "Family selections", icon: FolderKanban, id: "projects", sub: true },
    { to: "/families?present=1", label: "Present", icon: MonitorPlay, id: "present", roles: FAM, sub: true },
    { to: "/collections", label: "Collections", icon: Wallet, id: "collections", roles: ["Owner", "Consultant"], sub: true },
    { to: "/estimates", label: "Estimates", icon: FileText, id: "estimates", roles: ["Owner", "Consultant", "Front desk", "Estimator"] },
    { to: "/studio/quotations", label: "Quotations", icon: FileText, id: "quotations", roles: ["Owner", "Consultant", "Estimator"] },
    { to: "/calculator", label: "Price calculator", icon: Calculator, id: "calculator" },
    { to: "/enquiries", label: "Enquiries (classic)", icon: PhoneCall, id: "enquiries", roles: DESK },
  ] },
  { id: "design", label: "Design", items: [
    { to: "/indesign", label: "InDesign styles", icon: Sparkles, id: "indesign" },
    { to: "/woa", label: "World of Aesthetics", icon: Gem, id: "woa" },
    { to: "/library", label: "Interior library", icon: LayoutGrid, id: "library" },
    { to: "/boards", label: "Inspiration boards", icon: Palette, id: "boards" },
    { to: "/studio/moodboards", label: "Mood board setup", icon: Palette, id: "moodboards-admin", roles: ["Owner", "Designer"], sub: true },
    { to: "/studio/tags", label: "Categories & tags", icon: Tag, id: "tags-admin", roles: ["Owner", "Designer"], sub: true },
    { to: "/studio/image-library", label: "Image library", icon: Images, id: "image-library", roles: ["Owner", "Designer"], sub: true },
    { to: "/studio/vibe-search", label: "Vibe search", icon: Images, id: "vibe-search", roles: ["Owner", "Designer", "Consultant", "Front desk"], sub: true,
      when: (u) => u?.role !== "Consultant" || !!u?.sales_manager },  // VB1: Consultants only when they are Sales Managers (same rule as the API)
    { to: "/studio/unused", label: "Unused pictures", icon: Tag, id: "unused-pictures", roles: ["Owner", "Designer"], sub: true },
    { to: "/studio/editorial", label: "Editorial boards", icon: Images, id: "editorial-admin", roles: ["Owner", "Designer"] },
    { to: "/studio/assets", label: "Assets", icon: Images, id: "assets", roles: ["Owner", "Designer"] },
    { to: "/studio/pictures", label: "Picture queue", icon: Images, id: "pictures", roles: ["Owner", "Designer"], end: true },
    { to: "/studio/pictures/coverage", label: "Picture coverage", icon: BarChart3, id: "pictures-coverage", roles: ["Owner", "Designer"], sub: true },
    { to: "/studio/pictures/vault", label: "Inspiration vault", icon: Lock, id: "pictures-vault", roles: ["Owner", "Designer"], sub: true },
    { to: "/studio/posters", label: "Poster studio", icon: Images, id: "posters", roles: ["Owner", "Designer"] },
    { to: "/studio/board-library", label: "Board library", icon: LayoutGrid, id: "board-library", roles: ["Owner", "Designer"] },
    { to: "/studio/designs", label: "Design catalogue", icon: Images, id: "designs", roles: ["Owner", "Designer", "Consultant", "Publisher"] },
    { to: "/films", label: "Films", icon: Film, id: "films" },
    { to: "/films-walkthroughs", label: "Films & walkthroughs", icon: Footprints, id: "films-walkthroughs" },
    { to: "/guides", label: "Guides & checklist", icon: Compass, id: "guides" },
    { to: "/design-studio", label: "Design studio", icon: Shapes, id: "design-studio" },
    { to: "/starter", label: "Free starter library", icon: Images, id: "starter" },
    { to: "/packages", label: "Theme packages", icon: Package, id: "packages" },
    { to: "/studio/design-kit", label: "Design kit", icon: Palette, id: "design-kit" },
  ] },
  { id: "societies", label: "Societies & flats", items: [
    { to: "/add/societies", label: "Societies", icon: Building2, id: "sim-societies", roles: ADV },
    { to: "/add/plans", label: "Flat plans", icon: LayoutGrid, id: "cus-plans", roles: ADV },
  ] },
  { id: "advanced", label: "Advanced", items: [  // SIM1: the detailed tools, Owner / Designer only
    { to: "/masters", label: "Masters", icon: Building2, id: "masters", end: true, roles: ADV },
    { to: "/sites", label: "Towers & flats (classic)", icon: Layers, id: "sites", roles: ADV },
    { to: "/layouts", label: "Room plans (classic)", icon: LayoutGrid, id: "layouts", roles: ADV },
    { to: "/masters?find=1", label: "Flat search", icon: Search, id: "flat-search", roles: ADV },
    { to: "/studio/fit", label: "Fitted options", icon: Ruler, id: "fit-options", roles: ADV },
    { to: "/studio/home-jewels", label: "Home Jewels", icon: Gem, id: "home-jewels", roles: ADV },  // HJ1
    { to: "/studio/ai", label: "AI", icon: Gem, id: "ai-settings", owner: true },  // FIX1: Settings → AI
    { to: "/studio/fresh-start", label: "Fresh start", icon: ListChecks, id: "fresh-start", owner: true },  // FRESH1
    { to: "/studio/downloads", label: "Downloads", icon: ListChecks, id: "studio-downloads", owner: true },  // PKG1
    { to: "/studio/error-log", label: "Error log", icon: ListChecks, id: "studio-error-log", owner: true },  // CONF3
    { to: "/studio/eng0", label: "Fit proof (ENG0)", icon: Ruler, id: "eng0-proof", owner: true, sub: true },
  ] },
  { id: "setup", label: "Studio setup", items: [
    { to: "/studio", label: "Studio profile", icon: Building2, id: "studio", end: true, owner: true },
    { to: "/studio/brand", label: "Brand", icon: Gem, id: "brand", owner: true },
    { to: "/studio/branches", label: "Branches & visits", icon: MapPin, id: "branches", owner: true },
    { to: "/studio/why-vv", label: "Why VV", icon: Award, id: "why-vv", owner: true },
    { to: "/studio/offers", label: "Offers", icon: Tag, id: "offers", owner: true },
    { to: "/studio/testimonials", label: "Testimonials & referrals", icon: Quote, id: "testimonials", owner: true },
    { to: "/studio/website", label: "Website", icon: Globe, id: "website", owner: true },
    { to: "/studio/asset-sync", label: "Asset sync", icon: DownloadCloud, id: "asset-sync", owner: true },  // SYNC1
    { to: "/studio/vibe-sources", label: "Vibe Board sources", icon: DownloadCloud, id: "vibe-sources", roles: ADV },  // VB2
    { to: "/studio/library-import", label: "Import library from preview", icon: DownloadCloud, id: "library-import", owner: true },  // deploy: LIB1 bundle
    { to: "/rate-book", label: "Rate book", icon: BookOpen, id: "rate-book" },
    { to: "/studio/bands", label: "Price bands", icon: Scale, id: "bands", roles: ["Owner", "Estimator"] },
    { to: "/studio/pitch", label: "Move-in & payments", icon: Wallet, id: "pitch-settings", owner: true },
    { to: "/people", label: "People", icon: Users, id: "people", everyone: true },
    { to: "/settings/payments", label: "Payments & agreement", icon: IndianRupee, id: "cus2-settings", roles: ["Owner"] },
    { to: "/settings/picture-coverage", label: "Picture coverage", icon: Wallet, id: "picture-coverage", owner: true },
    { to: "/studio/demo", label: "Demo data", icon: Database, id: "demo-data", owner: true },
    { to: "/settings/focus-project", label: "Focus project", icon: Compass, id: "focus-project", owner: true },
  ] },
  { id: "data", label: "Data & growth", items: [
    { to: "/import", label: "Import", icon: DownloadCloud, id: "import", owner: true },
    { to: "/studio/source-usage", label: "Source data usage", icon: FileText, id: "source-usage", owner: true },
    { to: "/studio/growth", label: "Growth engine", icon: Sparkles, id: "growth", roles: ["Owner", "Designer"] },
    { to: "/studio/rights", label: "Image rights", icon: ShieldCheck, id: "rights", owner: true },
    { to: "/ledger", label: "Pocket ledger", icon: ListChecks, id: "ledger", owner: true },
    { to: "/outbox", label: "Test outbox", icon: Inbox, id: "outbox", owner: true },
  ] },
];

export const allowed = (l, role, user) => (l.owner ? role === "Owner" : (!l.roles || l.roles.includes(role)) && (!l.when || l.when(user)));

export const visibleGroups = (role, user) => GROUPS.map((g) => ({ ...g, items: g.items.filter((l) => allowed(l, role, user)) })).filter((g) => g.items.length);
