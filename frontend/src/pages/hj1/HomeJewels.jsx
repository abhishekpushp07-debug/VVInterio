import { useCallback, useEffect, useState } from "react";
import { toast } from "sonner";
import { Check, Pause, X } from "lucide-react";
import { api, BASE, errMsg } from "../../lib/api";
import { useAuth } from "../../lib/auth";
import { PageHead } from "../../components/glass";
import { Categories, Details, Report, STATUSES, dark, pill } from "./parts";

// HJ1 — Studio → Home Jewels: categories, review queue (Owner approves; Designer holds / rejects) with bulk + Undo, run report.
const ACTIONS = [["approve", "Approve", Check], ["hold", "Hold", Pause], ["reject", "Reject", X]];

function Queue({ cat, owner, onChange }) {
  const [status, setStatus] = useState("ready");
  const [data, setData] = useState(null);
  const [sel, setSel] = useState([]);
  const [open, setOpen] = useState(null);
  const load = useCallback(() => api.get("/hj/items", { params: { category: cat, status } }).then((r) => { setData(r.data); setSel([]); }), [cat, status]);
  useEffect(() => { load(); }, [load]);
  const act = async (ids, action) => {
    try {
      const { data: d } = await api.post("/hj/items/review", { ids, action });
      load(); onChange();
      toast.success(d.message.replace(" · Undo", ""), { action: { label: "Undo", onClick: () => api.post(`/hj/undo/${d.undo}`).then(() => { load(); onChange(); toast.success("Undone"); }) } });
    } catch (e) { toast.error(errMsg(e)); }
  };
  const acts = ACTIONS.filter(([a]) => owner || a !== "approve");
  const all = data?.items.map((i) => i.id) || [];
  return <section data-testid="hj-queue">
    <div className="mb-4 flex flex-wrap items-center gap-2">
      {STATUSES.map((s) => <button key={s} onClick={() => setStatus(s)} className={s === status ? dark : pill} data-testid={`hj-status-${s}`}>{s}</button>)}
      <span className="ml-auto text-sm text-ink/50" data-testid="hj-queue-total">{data?.total ?? "…"} pictures</span>
    </div>
    <div className="mb-4 flex flex-wrap items-center gap-2" data-testid="hj-bulk-bar">
      <button className={pill} onClick={() => setSel(sel.length === all.length ? [] : all)} data-testid="hj-select-all">{sel.length === all.length && all.length ? "Clear" : "Select all"}</button>
      {acts.map(([a, label, Icon]) => <button key={a} disabled={!sel.length} onClick={() => act(sel, a)} className={a === "approve" ? dark : pill} data-testid={`hj-bulk-${a}`}><Icon className="h-3.5 w-3.5" />{label} {sel.length || ""}</button>)}
    </div>
    <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-5">
      {data?.items.map((i) => <figure key={i.id} className={`group relative overflow-hidden rounded-xl bg-ink/5 ring-2 transition-shadow ${sel.includes(i.id) ? "ring-ink" : "ring-transparent"}`} data-testid={`hj-item-${i.id}`}>
        <button onClick={() => setOpen(i)} className="block w-full" data-testid={`hj-open-${i.id}`}>
          {i.thumb ? <img src={`${BASE}${i.card}`} alt={i.title} loading="lazy" className="aspect-[4/3] w-full object-cover transition-transform duration-500 group-hover:scale-[1.03]" /> : <div className="aspect-[4/3] p-3 text-xs text-ink/50">{i.reason_label}</div>}
        </button>
        <input type="checkbox" checked={sel.includes(i.id)} onChange={() => setSel((s) => (s.includes(i.id) ? s.filter((x) => x !== i.id) : [...s, i.id]))} className="absolute left-2 top-2 h-5 w-5 accent-black" data-testid={`hj-check-${i.id}`} aria-label="Select" />
        <figcaption className="flex items-center gap-1 p-2 text-[11px]">
          <span className="truncate text-ink/60">{i.source} · fit {i.fit_score != null ? i.fit_score.toFixed(1) : "—"}</span>
          <span className="ml-auto flex gap-1">{acts.map(([a, label, Icon]) => <button key={a} title={label} onClick={() => act([i.id], a)} className="rounded-full p-1.5 hover:bg-ink/10" data-testid={`hj-${a}-${i.id}`}><Icon className="h-3.5 w-3.5" /></button>)}</span>
        </figcaption>
      </figure>)}
    </div>
    {data && !data.items.length && <p className="glass rounded-2xl p-8 text-sm text-ink/60" data-testid="hj-queue-empty">Nothing here yet. Home Jewels arrive only when the Owner runs a collection (AI switch “hj”).</p>}
    {open && <Details item={open} onClose={() => setOpen(null)} />}
  </section>;
}

export default function HomeJewels() {
  const { user } = useAuth();
  const owner = user?.role === "Owner";
  const [tab, setTab] = useState("categories");
  const [cats, setCats] = useState([]);
  const [cat, setCat] = useState(null);
  const [rep, setRep] = useState(null);
  const [error, setError] = useState(null);
  const loadCats = useCallback(() => api.get("/hj/categories").then((r) => setCats(r.data.categories)).catch((e) => setError(errMsg(e))), []);
  useEffect(() => { loadCats(); api.get("/hj/run").then((r) => setRep(r.data)).catch(() => {}); }, [loadCats]);
  const live = cats.filter((c) => !c.excluded);
  const total = live.reduce((n, c) => n + c.ready + c.approved, 0);
  if (error) return <p className="text-sm text-red-700" data-testid="hj-error">{error}</p>;
  return <div data-testid="hj-page">
    <PageHead eyebrow="Studio · not shown to clients yet" title="Home Jewels" testid="hj-title">
      <span className="text-sm text-ink/60" data-testid="hj-total">{total} ready or approved · {live.length} categories</span>
    </PageHead>
    <div className="mb-6 flex flex-wrap gap-2">
      {[["categories", "Categories"], ["queue", "Review queue"], ["report", "Run report"]].map(([k, l]) => <button key={k} onClick={() => setTab(k)} className={tab === k ? dark : pill} data-testid={`hj-tab-${k}`}>{l}</button>)}
      {tab === "queue" && <select value={cat || ""} onChange={(e) => setCat(e.target.value || null)} className="glass min-h-[40px] rounded-full px-4 text-xs font-semibold" data-testid="hj-queue-category">
        <option value="">All categories</option>{live.map((c) => <option key={c.key} value={c.key}>{c.name} ({c.ready})</option>)}</select>}
    </div>
    {tab === "categories" && <Categories cats={cats} pick={(k) => { setCat(k); setTab("queue"); }} />}
    {tab === "queue" && <Queue cat={cat} owner={owner} onChange={loadCats} />}
    {tab === "report" && <Report rep={rep} />}
  </div>;
}
