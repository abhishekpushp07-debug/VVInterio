import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { SlidersHorizontal, Loader2 } from "lucide-react";
import { api, errMsg } from "../lib/api";
import { Chip, Empty, GlassSearch, Photo, QuietButton, Segmented, useInView } from "../components/glass";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "../components/ui/select";
import { Sheet, SheetContent, SheetTitle } from "../components/ui/sheet";
import { cn } from "../lib/utils";

const THEMES = [
  { value: "all", label: "All" }, { value: "minimal", label: "Minimal" }, { value: "modern", label: "Modern" },
  { value: "royal", label: "Luxe" }, { value: "unassigned", label: "Unassigned" },
];
const PAGE = 48;

function FamilyList({ families, total, active, onPick }) {
  const Row = ({ k, name, count }) => (
    <button type="button" onClick={() => onPick(k)} data-testid={`family-nav-${k || "all"}`}
      className={cn("flex min-h-[44px] w-full items-center justify-between gap-3 rounded-xl px-3 text-left text-[14px] transition-[background-color,color] duration-200",
        active === k ? "glass-pill-active font-semibold text-forest" : "text-ink/70 hover:bg-white/60 hover:text-forest")}>
      <span className="truncate">{name}</span>
      <span className="font-mono text-[11px] text-forest/50" data-testid={`family-count-${k || "all"}`}>{count}</span>
    </button>
  );
  return (
    <div className="space-y-0.5" data-testid="family-navigator">
      <Row k="" name="All families" count={total} />
      {families.map((f) => <Row key={f.key} k={f.key} name={f.name} count={f.count} />)}
    </div>
  );
}

const Card = ({ it, i }) => (
  <Link to={`/library/item/${encodeURIComponent(it.key)}`} data-testid={`item-card-${it.key}`}
    className="group block animate-rise" style={{ animationDelay: `${Math.min(i % PAGE, 12) * 35}ms` }}>
    <div className="relative overflow-hidden rounded-[22px] border border-sand/80 bg-white shadow-[0_1px_0_rgba(31,42,55,0.04)] transition-[box-shadow,transform] duration-300 group-hover:-translate-y-0.5 group-hover:shadow-[0_18px_40px_rgba(31,42,55,0.12)]">
      <Photo id={it.hero_asset} alt={it.title} ratio="aspect-[4/5]" eager={i < 12} focal={it.images?.[0]?.focal}
        imgClass="transition-transform duration-700 group-hover:scale-[1.03]" />
      <div className="pointer-events-none absolute left-3 top-3 flex gap-1.5">
        <Chip tone="line" className="backdrop-blur-md">{it.status === "unreviewed" ? "Unreviewed" : it.status}</Chip>
        {it.image_count > 1 && <Chip tone="line" className="backdrop-blur-md">{it.image_count} views</Chip>}
      </div>
    </div>
    <div className="px-1 pt-4">
      <div className="font-serif text-[22px] font-medium leading-snug text-forest" data-testid="item-card-title">{it.title}</div>
      <div className="mt-1.5 text-[12px] font-medium uppercase tracking-[0.1em] text-ink/50">{it.form} · {it.source_room}</div>
    </div>
  </Link>
);

export default function Library() {
  const [sp, setSp] = useSearchParams();
  const family = sp.get("family") || "";
  const theme = sp.get("theme") || "all";
  const room = sp.get("room") || "";
  const qParam = sp.get("q") || "";
  const [q, setQ] = useState(qParam);
  const [fams, setFams] = useState({ families: [], total: 0 });
  const [rooms, setRooms] = useState([]);
  const [data, setData] = useState({ items: [], total: null, page: 0, pages: 1 });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [sheet, setSheet] = useState(false);
  const reqId = useRef(0);

  const set = useCallback((patch) => {
    const n = new URLSearchParams(sp);
    Object.entries(patch).forEach(([k, v]) => (v && v !== "all" ? n.set(k, v) : n.delete(k)));
    setSp(n, { replace: true });
  }, [sp, setSp]);

  useEffect(() => { api.get("/library/families").then((r) => setFams(r.data)).catch(() => {}); }, []);
  useEffect(() => { api.get("/library/rooms", { params: family ? { family } : {} }).then((r) => setRooms(r.data.rooms)).catch(() => {}); }, [family]);
  useEffect(() => { const t = setTimeout(() => q !== qParam && set({ q }), 280); return () => clearTimeout(t); }, [q]); // eslint-disable-line

  const load = useCallback(async (page) => {
    const id = ++reqId.current;
    setLoading(true);
    try {
      const { data: d } = await api.get("/library/items", { params: { family: family || undefined, theme, room: room || undefined, q: qParam || undefined, page, page_size: PAGE } });
      if (id !== reqId.current) return;
      setData((prev) => ({ ...d, items: page === 1 ? d.items : [...prev.items, ...d.items] }));
      setError("");
    } catch (e) {
      if (id === reqId.current) setError(errMsg(e));
    } finally {
      if (id === reqId.current) setLoading(false);
    }
  }, [family, theme, room, qParam]);

  useEffect(() => { setData({ items: [], total: null, page: 0, pages: 1 }); load(1); }, [load]);
  const more = data.page < data.pages && !loading;
  const sentinel = useInView(() => { if (more) load(data.page + 1); }, [more, data.page, load]);

  const famName = useMemo(() => fams.families.find((f) => f.key === family)?.name || "All families", [fams, family]);
  const clear = () => { setQ(""); setSp(family ? { family } : {}, { replace: true }); };
  const pick = (k) => { setSheet(false); setQ(""); setSp(k ? { family: k } : {}, { replace: true }); };

  return (
    <div className="grid gap-10 lg:grid-cols-[250px_minmax(0,1fr)]">
      <aside className="hidden lg:block">
        <div className="sticky top-10 max-h-[calc(100vh-5rem)] overflow-y-auto pr-2 scrollbar-none">
          <div className="eyebrow mb-4 px-3">Families</div>
          <FamilyList families={fams.families} total={fams.total} active={family} onPick={pick} />
        </div>
      </aside>
      <div className="min-w-0">
        <header className="mb-8 animate-rise">
          <div className="eyebrow mb-3">Interior library{family && fams.families.find((f) => f.key === family)?.parent ? ` · ${fams.families.find((f) => f.key === family).parent}` : ""}</div>
          <div className="flex flex-wrap items-end justify-between gap-4">
            <h1 className="display text-4xl leading-[1.05] sm:text-5xl" data-testid="library-title">{famName}</h1>
            <div className="text-sm text-ink/60" data-testid="library-result-count">
              {data.total === null ? "Loading…" : `${data.total.toLocaleString("en-IN")} ${data.total === 1 ? "design" : "designs"}`}
            </div>
          </div>
        </header>
        <div className="sticky top-[60px] z-20 -mx-2 mb-8 space-y-3 rounded-3xl px-2 py-2 lg:top-3">
          <div className="flex flex-col gap-3 xl:flex-row xl:items-center">
            <GlassSearch value={q} onChange={setQ} placeholder="Search title, finish, form, room or family" className="xl:flex-1" />
            <QuietButton className="lg:hidden" onClick={() => setSheet(true)} data-testid="library-families-btn">
              <SlidersHorizontal className="h-4 w-4" /> Families
            </QuietButton>
          </div>
          <div className="flex flex-col gap-3 md:flex-row md:items-center">
            <Segmented options={THEMES} value={theme} onChange={(v) => set({ theme: v })} testid="theme-filter" />
            <Select value={room || "__all"} onValueChange={(v) => set({ room: v === "__all" ? "" : v })}>
              <SelectTrigger className="glass h-12 min-h-[44px] w-full rounded-2xl border-white/80 px-4 text-[14px] md:w-[260px]" data-testid="room-filter">
                <SelectValue placeholder="All rooms" />
              </SelectTrigger>
              <SelectContent className="max-h-80">
                <SelectItem value="__all" data-testid="room-option-all">All rooms</SelectItem>
                {rooms.map((r) => (
                  <SelectItem key={r.room} value={r.room} data-testid={`room-option-${r.room.toLowerCase().replace(/[^a-z0-9]+/g, "-")}`}>{r.room} · {r.count}</SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
        </div>
        {error && <div className="mb-6 rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800" data-testid="library-error">{error}</div>}
        {data.total === 0 && !loading ? (
          <Empty title="No designs match these filters" testid="library-empty">
            <p className="text-sm text-ink/60">Nothing is approved into a theme yet — imported designs stay Unassigned until a publisher reviews them.</p>
            <QuietButton onClick={clear} data-testid="clear-filters-btn">Clear filters</QuietButton>
          </Empty>
        ) : (
          <div className="grid grid-cols-1 gap-x-6 gap-y-10 sm:grid-cols-2 xl:grid-cols-3 2xl:grid-cols-4" data-testid="library-grid">
            {data.items.map((it, i) => <Card key={it.key} it={it} i={i} />)}
          </div>
        )}
        <div ref={sentinel} className="flex h-24 items-center justify-center">
          {loading && <Loader2 className="h-5 w-5 animate-spin text-forest/50" />}
        </div>
      </div>
      <Sheet open={sheet} onOpenChange={setSheet}>
        <SheetContent side="left" className="w-[320px] overflow-y-auto bg-paper p-4">
          <SheetTitle className="display mb-4 px-3 pt-2 text-2xl">Families</SheetTitle>
          <FamilyList families={fams.families} total={fams.total} active={family} onPick={pick} />
        </SheetContent>
      </Sheet>
    </div>
  );
}
