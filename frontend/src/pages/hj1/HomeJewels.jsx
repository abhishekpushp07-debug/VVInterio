import { useCallback, useEffect, useState } from "react";
import { toast } from "sonner";
import { Check, Download, Lock, Pause, RotateCcw, X } from "lucide-react";
import { api, BASE, errMsg } from "../../lib/api";
import { useAuth } from "../../lib/auth";
import { PageHead } from "../../components/glass";
import { Categories, Report, STATUSES, dark, pill } from "./parts";
import { Banner, BulkTags, Coverage, Dupes, Facets, Hj3Settings, exportCsv, undoToast } from "./curate";
import { Jewel } from "./Jewel";
import { BundlePanel } from "./BundlePanel";
import { Hj4Switch, Upload, useHj4On } from "../hj4/Upload";
import { FromPinterest } from "../hj5/FromPinterest";

// HJ1/HJ2 — Studio → Home Jewels: categories, review queue with facets (Owner approves / un-approves; Designer holds, rejects, edits tags) with bulk + Undo,
// Check tags, coverage + gaps, near-duplicates, run report, CSV export (Owner).
const ACTIONS = [["approve", "Approve", Check], ["unapprove", "Un-approve", RotateCcw], ["hold", "Hold", Pause], ["reject", "Reject", X]];
const OWNER_ONLY = ["approve", "unapprove"];

export async function reviewAct(ids, action, after) {
  try {
    const { data: d } = await api.post("/hj2/review", { ids, action });
    after(); undoToast(d, after);
  } catch (e) { toast.error(errMsg(e)); }
}

function Tile({ i, picked, toggle, open, acts, act }) {
  return <figure className={`group relative overflow-hidden rounded-xl bg-ink/5 ring-2 transition-shadow ${picked ? "ring-ink" : "ring-transparent"}`} data-testid={`hj-item-${i.id}`}>
    <button onClick={() => open(i.id)} className="block w-full" data-testid={`hj-open-${i.id}`}>
      {i.thumb ? <img src={`${BASE}${i.card}`} alt={i.jewel_title || i.category} loading="lazy" className="aspect-[4/3] w-full object-cover transition-transform duration-500 group-hover:scale-[1.03]" /> : <div className="aspect-[4/3] p-3 text-xs text-ink/50">{i.reason_label}</div>}
    </button>
    <input type="checkbox" checked={picked} onChange={toggle} className="absolute left-2 top-2 h-5 w-5 accent-black" data-testid={`hj-check-${i.id}`} aria-label="Select" />
    {i.check_tags && <span className="absolute right-2 top-2 rounded-full bg-amber-100 px-2 py-0.5 text-[10px] font-semibold text-amber-900" data-testid={`hj-checkflag-${i.id}`}>Check tags</span>}
    <figcaption className="flex items-center gap-1 p-2 text-[11px]">
      <span className="truncate text-ink/70" title={i.jewel_title}>{i.jewel_title || `${i.source} · fit ${i.fit_score ?? "—"}`}</span>
      <span className="ml-auto flex gap-1">{acts.filter(([a]) => (a === "unapprove") === (i.status === "approved") || !OWNER_ONLY.includes(a)).map(([a, label, Icon]) => <button key={a} title={label} onClick={() => act([i.id], a)} className="rounded-full p-1.5 hover:bg-ink/10" data-testid={`hj-${a}-${i.id}`}><Icon className="h-3.5 w-3.5" /></button>)}</span>
    </figcaption>
  </figure>;
}

function Queue({ cat, owner, check, vocab, onChange }) {
  const [status, setStatus] = useState(check ? "live" : "ready");
  const [f, setF] = useState({});
  const [data, setData] = useState(null);
  const [picked, setPicked] = useState([]);
  const [open, setOpen] = useState(null);
  const load = useCallback(() => api.get("/hj2/items", { params: { category: cat || undefined, status, check: check || undefined, ...f } }).then((r) => { setData(r.data); setPicked([]); }), [cat, status, check, f]);
  useEffect(() => { load(); }, [load]);
  const after = () => { load(); onChange(); };
  const act = (ids, action) => reviewAct(ids, action, after);
  const acts = ACTIONS.filter(([a]) => owner || !OWNER_ONLY.includes(a));
  const all = data?.items.map((i) => i.id) || [];
  return <section data-testid={check ? "hj-check-queue" : "hj-queue"}>
    <div className="mb-4 flex flex-wrap items-center gap-2">
      {(check ? ["live"] : STATUSES).map((s) => <button key={s} onClick={() => setStatus(s)} className={s === status ? dark : pill} data-testid={`hj-status-${s}`}>{s === "live" ? "ready + approved" : s}</button>)}
      <span className="ml-auto text-sm text-ink/50" data-testid="hj-queue-total">{data?.total ?? "…"} pictures</span>
    </div>
    <Facets facets={data?.facets} f={f} setF={setF} />
    <div className="mb-4 flex flex-wrap items-center gap-2" data-testid="hj-bulk-bar">
      <button className={pill} onClick={() => setPicked(picked.length === all.length ? [] : all)} data-testid="hj-select-all">{picked.length === all.length && all.length ? "Clear" : "Select all"}</button>
      {acts.map(([a, label, Icon]) => <button key={a} disabled={!picked.length} onClick={() => act(picked, a)} className={a === "approve" ? dark : pill} data-testid={`hj-bulk-${a}`}><Icon className="h-3.5 w-3.5" />{label} {picked.length || ""}</button>)}
      <BulkTags ids={picked} vocab={vocab} after={after} />
    </div>
    <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-5">
      {data?.items.map((i) => <Tile key={i.id} i={i} picked={picked.includes(i.id)} toggle={() => setPicked((s) => (s.includes(i.id) ? s.filter((x) => x !== i.id) : [...s, i.id]))} open={setOpen} acts={acts} act={act} />)}
    </div>
    {data && !data.items.length && <p className="glass rounded-2xl p-8 text-sm text-ink/60" data-testid="hj-queue-empty">{check ? "No pictures need a tag check." : "Nothing here yet."}</p>}
    {open && <Jewel id={open} vocab={vocab} onClose={() => setOpen(null)} onChange={after} />}
  </section>;
}

export default function HomeJewels() {
  const { user } = useAuth();
  const owner = user?.role === "Owner";
  const [tab, setTab] = useState("categories");
  const [cats, setCats] = useState([]);
  const [cat, setCat] = useState(null);
  const [rep, setRep] = useState(null);
  const [sum, setSum] = useState(null);
  const [error, setError] = useState(null);
  const loadCats = useCallback(() => {
    api.get("/hj2/summary").then((r) => setSum(r.data)).catch(() => {});
    return api.get("/hj/categories").then((r) => setCats(r.data.categories)).catch((e) => setError(e?.response?.status === 403 ? "403" : errMsg(e)));
  }, []);
  const [hj4On, setHj4On] = useHj4On();  // HJ4: the Upload tab only while the Owner switch is on
  useEffect(() => { loadCats(); api.get("/hj/run").then((r) => setRep(r.data)).catch(() => {}); }, [loadCats]);
  const live = cats.filter((c) => !c.excluded);
  const total = live.reduce((n, c) => n + c.ready + c.approved, 0);
  if (error === "403") return <div className="glass mx-auto mt-16 max-w-md rounded-2xl p-8 text-center" data-testid="hj-no-access"><Lock className="mx-auto mb-3 h-6 w-6 text-ink/40" /><h2 className="text-lg font-semibold">No access</h2><p className="mt-1 text-sm text-ink/60">Home Jewels is for the Owner and Designers.</p></div>;
  if (error) return <p className="text-sm text-red-700" data-testid="hj-error">{error}</p>;
  const tabs = [["categories", "Categories"], ["queue", "Review queue"], ["check", `Check tags${sum?.check_tags ? ` (${sum.check_tags})` : ""}`], ["coverage", "Coverage"], ["dupes", "Near-duplicates"], ["report", "Run report"], ...(hj4On ? [["upload", "Upload"]] : [])];
  return <div data-testid="hj-page">
    <PageHead eyebrow="Studio · not shown to clients yet" title="Home Jewels" testid="hj-title">
      <span className="text-sm text-ink/60" data-testid="hj-total">{total} ready or approved · {sum?.by_status?.approved || 0} approved · {live.length} categories</span>
      {owner && <button className={pill} onClick={exportCsv} data-testid="hj-export-csv"><Download className="h-3.5 w-3.5" />Export CSV</button>}
    </PageHead>
    <Banner sum={sum} />
    {owner && <Hj3Settings />}
    {owner && <BundlePanel />}
    {owner && hj4On !== null && <Hj4Switch on={hj4On} setOn={setHj4On} />}
    {owner && <FromPinterest />}
    <div className="mb-6 flex flex-wrap gap-2">
      {tabs.map(([k, l]) => <button key={k} onClick={() => setTab(k)} className={tab === k ? dark : pill} data-testid={`hj-tab-${k}`}>{l}</button>)}
      {["queue", "check"].includes(tab) && <select value={cat || ""} onChange={(e) => setCat(e.target.value || null)} className="glass min-h-[40px] rounded-full px-4 text-xs font-semibold" data-testid="hj-queue-category">
        <option value="">All categories</option>{live.map((c) => <option key={c.key} value={c.key}>{c.name} ({c.ready + c.approved})</option>)}</select>}
    </div>
    {tab === "categories" && <Categories cats={cats} pick={(k) => { setCat(k); setTab("queue"); }} />}
    {tab === "queue" && <Queue key="q" cat={cat} owner={owner} vocab={sum?.vocab} onChange={loadCats} />}
    {tab === "check" && <Queue key="c" check cat={cat} owner={owner} vocab={sum?.vocab} onChange={loadCats} />}
    {tab === "coverage" && <Coverage />}
    {tab === "dupes" && <Dupes act={reviewAct} />}
    {tab === "report" && <Report rep={rep} />}
    {tab === "upload" && hj4On && <Upload cats={cats} vocab={sum?.vocab} />}
  </div>;
}
