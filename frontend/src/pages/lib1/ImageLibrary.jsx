import { useCallback, useEffect, useState } from "react";
import { toast } from "sonner";
import { Check, Search } from "lucide-react";
import { api, errMsg, media } from "../../lib/api";
import { SafeImg } from "../../components/SafeImg";
import { PrimaryButton, QuietButton, Segmented } from "../../components/glass";
import { FromMeetings } from "./FromMeetings";

// LIB1: every image filed — coverage, search across all sources, and the "Need a look" queue (one tap or bulk, with Undo)
const inp = "rounded-xl border border-ink/15 bg-white/80 px-3 py-2 text-sm";

function Coverage({ c }) {
  if (!c) return <div className="h-16 animate-pulse rounded-3xl bg-white/50" />;
  return <section className="rounded-3xl bg-white/70 px-6 py-5 ring-1 ring-ink/5" data-testid="lib1-coverage">
    <p className="font-serif text-2xl text-ink" data-testid="lib1-coverage-line">{c.line}</p>
    <p className="mt-1 text-sm text-ink/60">{c.pct}% filed · {c.unreferenced.toLocaleString()} unused test images kept out of the count</p>
    <div className="mt-3 flex flex-wrap gap-2">{c.sources.map((s) => <span key={s.source} className="rounded-full bg-paper-2 px-3 py-1 text-xs text-ink/70" data-testid={`lib1-source-${s.source}`}>{s.source} · {s.filed.toLocaleString()}/{s.images.toLocaleString()}</span>)}</div>
  </section>;
}

function Tile({ r, picked, onPick, children }) {
  return <figure className={`overflow-hidden rounded-2xl bg-white/80 ring-1 transition-shadow ${picked ? "ring-2 ring-[#A2384B]" : "ring-ink/10"}`} data-testid={`lib1-row-${r.id.slice(0, 10)}`}>
    <button type="button" onClick={onPick} className="relative block w-full" data-testid={`lib1-pick-${r.id.slice(0, 10)}`}>
      <SafeImg src={media(r.asset_id, "card")} alt="" className="aspect-square w-full object-cover" />
      {picked && <span className="absolute right-2 top-2 grid h-6 w-6 place-items-center rounded-full bg-[#A2384B] text-white"><Check className="h-3.5 w-3.5" /></span>}
    </button>
    <figcaption className="space-y-1 px-3 py-2 text-xs">
      <p className="truncate text-ink">{r.title || "Untitled"}</p>
      <p className="truncate text-ink/55">{[r.kind?.replace("_", " "), r.category_label, r.rooms?.[0], r.style].filter(Boolean).join(" · ")}{r.conf ? ` · ${Math.round(r.conf * 100)}%` : ""}</p>
      <p className="truncate text-ink/40">{(r.sources || []).join(", ")}{r.credit ? ` · ${r.credit}` : ""}</p>
      {children}
    </figcaption>
  </figure>;
}

function SearchTab({ cats }) {
  const [f, setF] = useState({ category: "", room: "", style: "", colour: "", material: "", q: "" });
  const [res, setRes] = useState(null);
  useEffect(() => { const t = setTimeout(() => api.get("/lib1/search", { params: f }).then((r) => setRes(r.data)).catch((e) => toast.error(errMsg(e))), 300); return () => clearTimeout(t); }, [f]);
  const set = (k) => (e) => setF((x) => ({ ...x, [k]: e.target.value }));
  return <div className="space-y-4">
    <div className="flex flex-wrap items-center gap-2" data-testid="lib1-search-filters">
      <span className="relative"><Search className="absolute left-3 top-2.5 h-4 w-4 text-ink/40" /><input className={`${inp} pl-9`} placeholder="Words or tags (brass pendant)" value={f.q} onChange={set("q")} data-testid="lib1-search-q" /></span>
      <select className={inp} value={f.category} onChange={set("category")} data-testid="lib1-search-category"><option value="">Any category</option>{cats.map((g) => <optgroup key={g.group} label={g.group}>{g.categories.map((c) => <option key={c.key} value={c.key}>{c.label}</option>)}</optgroup>)}</select>
      {["room", "style", "colour", "material"].map((k) => <input key={k} className={`${inp} w-32`} placeholder={k[0].toUpperCase() + k.slice(1)} value={f[k]} onChange={set(k)} data-testid={`lib1-search-${k}`} />)}
    </div>
    <p className="text-sm text-ink/55" data-testid="lib1-search-count">{res ? `${res.n} shown` : "Searching…"}</p>
    <div className="grid grid-cols-2 gap-4 sm:grid-cols-4 lg:grid-cols-6">{res?.items.map((r) => <Tile key={r.id} r={r} />)}</div>
  </div>;
}

function NeedTab({ cats, onChanged }) {
  const [d, setD] = useState(null);
  const [sel, setSel] = useState([]);
  const load = useCallback(() => api.get("/lib1/need-a-look", { params: { limit: 48 } }).then((r) => setD(r.data)).catch((e) => toast.error(errMsg(e))), []);
  useEffect(() => { load(); }, [load]);
  const file = (ids, body, what) => api.post("/lib1/set", { ids, ...body }).then((r) => {
    setSel([]); load(); onChanged();
    toast.success(`${ids.length} filed as ${what}`, { duration: 10000, action: { label: "Undo", onClick: () => api.post("/lib1/undo", { batch: r.data.batch }).then(() => { load(); onChanged(); }).catch((e) => toast.error(errMsg(e))) } });
  }).catch((e) => toast.error(errMsg(e)));
  const chips = (ids) => <div className="flex flex-wrap gap-1 pt-1">
    {["sofa", "pendant", "rug", "wall_art", "planters", "vases"].map((k) => <button key={k} type="button" onClick={() => file(ids, { category: k }, cats.flatMap((g) => g.categories).find((c) => c.key === k)?.label)} className="rounded-full bg-paper-2 px-2 py-0.5 text-[11px] text-ink/75 hover:bg-ink hover:text-white" data-testid={`lib1-chip-${k}`}>{cats.flatMap((g) => g.categories).find((c) => c.key === k)?.label}</button>)}
    {["room_scene", "swatch", "other"].map((k) => <button key={k} type="button" onClick={() => file(ids, { kind: k }, k.replace("_", " "))} className="rounded-full bg-paper-2 px-2 py-0.5 text-[11px] text-ink/60 hover:bg-ink hover:text-white" data-testid={`lib1-chip-kind-${k}`}>{k.replace("_", " ")}</button>)}
  </div>;
  if (!d) return <div className="h-40 animate-pulse rounded-3xl bg-white/50" />;
  return <div className="space-y-4">
    <div className="flex flex-wrap items-center gap-3"><p className="text-sm text-ink/60" data-testid="lib1-need-total">{d.total.toLocaleString()} need a look</p>
      {sel.length > 0 && <><span className="text-sm font-semibold text-ink">{sel.length} picked</span>
        <select className={inp} defaultValue="" onChange={(e) => e.target.value && file(sel, { category: e.target.value }, cats.flatMap((g) => g.categories).find((c) => c.key === e.target.value)?.label)} data-testid="lib1-bulk-category">
          <option value="">Set category for all…</option>{cats.map((g) => <optgroup key={g.group} label={g.group}>{g.categories.map((c) => <option key={c.key} value={c.key}>{c.label}</option>)}</optgroup>)}</select>
        <QuietButton onClick={() => setSel([])} testid="lib1-bulk-clear">Clear</QuietButton></>}</div>
    {d.items.length === 0 ? <p className="rounded-3xl bg-white/60 px-6 py-10 text-center text-ink/60" data-testid="lib1-need-empty">Every image is filed.</p>
      : <div className="grid grid-cols-2 gap-4 sm:grid-cols-4 lg:grid-cols-6">{d.items.map((r) => <Tile key={r.id} r={r} picked={sel.includes(r.id)} onPick={() => setSel((x) => (x.includes(r.id) ? x.filter((y) => y !== r.id) : [...x, r.id]))}>{chips([r.id])}</Tile>)}</div>}
  </div>;
}

function LiveReader() {
  const [s, setS] = useState(null);
  const [q, setQ] = useState([]);
  const load = useCallback(() => { api.get("/lib1/live/status").then((r) => setS(r.data)).catch(() => setS(null)); api.get("/lib1/live/queue").then((r) => setQ(r.data.items)).catch(() => {}); }, []);
  useEffect(() => { load(); }, [load]);
  if (!s) return null;
  const now = async (id) => { try { const r = await api.post(`/lib1/live/read-now/${id}`); toast.success(`Read: ${r.data.status}`); load(); } catch (e) { toast.error(errMsg(e)); } };
  return <section className="rounded-3xl bg-white/70 px-6 py-4 ring-1 ring-ink/5" data-testid="lib1-live">
    <p className="text-sm text-ink/80"><span className="font-semibold">Live reader</span> · {s.on ? "on" : "paused"} · <span data-testid="lib1-live-line">{s.line}</span>{s.warning && <span className="ml-2 font-semibold text-amber-700" data-testid="lib1-live-warning">Past ₹{s.warn_inr} this month</span>}</p>
    {!!Object.keys(s.waiting_for_6 || {}).length && <p className="mt-1 text-xs text-ink/60" data-testid="lib1-live-waiting">Waiting for 6: {Object.entries(s.waiting_for_6).map(([k, n]) => `${k} ${n}/6`).join(" · ")}</p>}
    {!!q.length && <ul className="mt-2 space-y-1 text-xs text-ink/65" data-testid="lib1-live-queue">{q.slice(0, 5).map((x) => <li key={x.id} className="flex items-center gap-3">
      <span>{x.kind === "board" ? `Board ${x.board}` : "Image"} · {x.why || "waiting"}</span><QuietButton onClick={() => now(x.id)} testid={`lib1-live-read-now-${x.id}`}>Read now</QuietButton></li>)}</ul>}
  </section>;
}

export default function ImageLibrary() {
  const [tab, setTab] = useState("need");
  const [c, setC] = useState(null);
  const [cats, setCats] = useState([]);
  const cov = useCallback(() => api.get("/lib1/coverage").then((r) => setC(r.data)).catch((e) => toast.error(errMsg(e))), []);
  useEffect(() => { cov(); api.get("/lib1/taxonomy").then((r) => setCats(r.data.groups)).catch(() => {}); }, [cov]);
  return <div className="mx-auto max-w-[1400px] space-y-6 px-6 py-8" data-testid="lib1-page">
    <div className="flex flex-wrap items-end justify-between gap-4"><div><p className="text-xs uppercase tracking-[0.2em] text-ink/45">Studio</p><h1 className="font-serif text-4xl text-ink">Image library</h1></div>
      <PrimaryButton onClick={cov} testid="lib1-refresh">Refresh</PrimaryButton></div>
    <Coverage c={c} />
    <LiveReader />
    <Segmented testid="lib1-tabs" value={tab} onChange={setTab} options={[{ value: "need", label: "Need a look" }, { value: "search", label: "Search" }, { value: "meetings", label: "From meetings" }]} />
    {tab === "need" ? <NeedTab cats={cats} onChanged={cov} /> : tab === "search" ? <SearchTab cats={cats} /> : <FromMeetings cats={cats} />}
  </div>;
}
