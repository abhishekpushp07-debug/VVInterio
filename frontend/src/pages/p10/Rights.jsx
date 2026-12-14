import { useCallback, useEffect, useState } from "react";
import { toast } from "sonner";
import { Lock, Unlock } from "lucide-react";
import { api, errMsg, media } from "../../lib/api";
import { useAuth } from "../../lib/auth";
import { PageHead } from "../../components/glass";
import { StatusPill } from "../../components/kit";
import { ViewTrigger } from "../../components/viewer/Viewer";
import { AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent, AlertDialogDescription, AlertDialogFooter, AlertDialogTitle } from "../../components/ui/alert-dialog";

const sel = "h-11 min-w-0 rounded-full border border-sand bg-white/80 px-3 text-sm";
const THEMES = [["", "All themes"], ["minimal", "Minimal"], ["modern", "Modern"], ["royal", "Luxe"]];

function Filters({ f, setF, fams, rooms }) {
  const on = (k) => (e) => setF({ ...f, [k]: e.target.value, page: 1 });
  return <div className="flex flex-wrap gap-2" data-testid="rights-filters">
    <select className={sel} value={f.family} onChange={on("family")} aria-label="Family" data-testid="rights-filter-family"><option value="">All families</option>{fams.map((x) => <option key={x.key} value={x.key}>{x.name}</option>)}</select>
    <select className={sel} value={f.room} onChange={on("room")} aria-label="Room" data-testid="rights-filter-room"><option value="">All rooms</option>{rooms.map((r) => { const v = r.room ?? r; return <option key={v} value={v}>{v}{r.count ? ` (${r.count})` : ""}</option>; })}</select>
    <select className={sel} value={f.theme} onChange={on("theme")} aria-label="Theme" data-testid="rights-filter-theme">{THEMES.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select>
    <select className={sel} value={f.audience} onChange={on("audience")} aria-label="Audience" data-testid="rights-filter-audience"><option value="">Public + private</option><option value="Public">Public</option><option value="Private">Private</option></select>
  </div>;
}

const Tile = ({ r, on, toggle }) => <label className={`glass relative block cursor-pointer overflow-hidden rounded-2xl ${on ? "ring-2 ring-[#6B1F2A]" : ""}`} data-testid={`rights-row-${r.asset_id}`}>
  <input type="checkbox" checked={on} onChange={toggle} className="absolute left-3 top-3 z-10 h-5 w-5 accent-[#6B1F2A]" aria-label={`Select ${r.title}`} data-testid={`rights-select-${r.asset_id}`} />
  <ViewTrigger items={[{ asset_id: r.asset_id, src: media(r.asset_id, "large"), thumb: media(r.asset_id, "thumb"), caption: r.title, credit: r.licence || r.audience }]} testid={`rights-open-${r.asset_id}`}><img src={media(r.asset_id, "thumb")} alt={r.title} loading="lazy" className="aspect-[4/3] w-full bg-white object-cover" /></ViewTrigger>
  <div className="space-y-1 p-3"><div className="line-clamp-1 text-sm font-semibold text-ink">{r.title}</div><div className="line-clamp-1 text-xs text-ink/60">{r.family} · {r.rooms.join(", ") || "—"}</div>
    <StatusPill tone={r.audience === "Public" ? "sky" : "pink"} data-testid={`rights-audience-${r.asset_id}`}>{r.audience}</StatusPill></div></label>;

export default function Rights() {
  const { user } = useAuth() || {};
  if (user && user.role !== "Owner") return <div className="glass rounded-2xl p-6 text-sm text-ink/75" data-testid="rights-owner-only">Only the owner can manage image rights.</div>;
  return <RightsPage />;
}

function RightsPage() {
  const [f, setF] = useState({ family: "", room: "", theme: "", audience: "", page: 1 });
  const [d, setD] = useState(null);
  const [sum, setSum] = useState(null);
  const [fams, setFams] = useState([]);
  const [rooms, setRooms] = useState([]);
  const [picked, setPicked] = useState(new Set());
  const [ask, setAsk] = useState(null);
  const [audit, setAudit] = useState([]);
  const params = Object.fromEntries(Object.entries(f).filter(([, v]) => v));
  const load = useCallback(() => {
    api.get("/rights/images", { params }).then((r) => setD(r.data)).catch((e) => toast.error(errMsg(e)));
    api.get("/rights/summary").then((r) => setSum(r.data)).catch(() => {});
    api.get("/rights/audit", { params: { limit: 8 } }).then((r) => setAudit(r.data.rows)).catch(() => {});
  }, [JSON.stringify(params)]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => { load(); }, [load]);
  useEffect(() => { api.get("/library/families").then((r) => setFams(r.data.families || [])).catch(() => {}); api.get("/library/rooms").then((r) => setRooms(r.data.rooms || [])).catch(() => {}); }, []);
  const toggle = (id) => setPicked((p) => { const n = new Set(p); n.has(id) ? n.delete(id) : n.add(id); return n; });
  const prepare = async (audience, all) => {
    try {
      const body = all ? { audience, filter: { family: f.family || null, room: f.room || null, theme: f.theme || null }, preview: true } : { audience, asset_ids: [...picked], preview: true };
      const n = (await api.post("/rights/bulk", body)).data.would_change;
      if (!n) { toast.message(`Nothing to change — already ${audience === "Public" ? "Public" : "private"}`); return; }
      setAsk({ ...body, preview: false, confirm_count: n });
    } catch (e) { toast.error(errMsg(e)); }
  };
  const confirm = async () => {
    try { const r = (await api.post("/rights/bulk", ask)).data; toast.success(`${r.changed} images ${r.audience === "Public" ? "marked Public" : "made private"} · audit ${r.batch}`); setPicked(new Set()); setAsk(null); load(); }
    catch (e) { toast.error(errMsg(e)); setAsk(null); }
  };
  return <div className="space-y-6" data-testid="rights-page">
    <PageHead eyebrow="Owner · image rights" title="Rights" testid="rights-head">Supplied catalogue images stay private until you mark them Public. AI images generated for VV Interio are Public-eligible by rule.</PageHead>
    {sum && <div className="glass flex flex-wrap gap-x-6 gap-y-2 rounded-2xl p-4 text-sm" data-testid="rights-summary">
      <span>Supplied: <b data-testid="rights-supplied-public">{sum.supplied_public}</b> Public · <b>{sum.supplied_private}</b> private</span>
      <span>AI eligible by rule: <b>{sum.ai_editorial_eligible}</b> editorial · <b>{sum.ai_concepts_eligible}</b> concepts</span></div>}
    <Filters f={f} setF={setF} fams={fams} rooms={rooms} />
    <div className="flex flex-wrap items-center gap-2" data-testid="rights-actions">
      <span className="text-sm text-ink/70" data-testid="rights-count">{d ? `${d.total.toLocaleString("en-IN")} images · ${picked.size} selected` : "Loading…"}</span>
      <button type="button" disabled={!picked.size} onClick={() => prepare("Public")} className="droplet-pill inline-flex min-h-[44px] items-center gap-1.5 rounded-full px-4 text-sm font-semibold disabled:opacity-50" data-testid="rights-mark-public-btn"><Unlock className="h-4 w-4" />Mark Public</button>
      <button type="button" disabled={!picked.size} onClick={() => prepare("Private")} className="glass inline-flex min-h-[44px] items-center gap-1.5 rounded-full px-4 text-sm font-semibold disabled:opacity-50" data-testid="rights-make-private-btn"><Lock className="h-4 w-4" />Make private</button>
      {(f.family || f.room || f.theme) && <button type="button" onClick={() => prepare("Public", true)} className="glass inline-flex min-h-[44px] items-center rounded-full px-4 text-sm font-semibold" data-testid="rights-filter-public-btn">Mark all matching Public</button>}
      {picked.size > 0 && <button type="button" onClick={() => setPicked(new Set())} className="text-sm font-semibold text-ink/70 underline-offset-4 hover:underline" data-testid="rights-clear-btn">Clear</button>}
    </div>
    <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4 xl:grid-cols-6" data-testid="rights-grid">{d?.items.map((r) => <Tile key={r.asset_id + r.item_key} r={r} on={picked.has(r.asset_id)} toggle={() => toggle(r.asset_id)} />)}</div>
    {d && d.pages > 1 && <div className="flex items-center gap-3 text-sm" data-testid="rights-pager">
      <button type="button" disabled={f.page <= 1} onClick={() => setF({ ...f, page: f.page - 1 })} className="glass min-h-[44px] rounded-full px-4 disabled:opacity-50" data-testid="rights-prev">Previous</button>
      <span>Page {f.page} of {d.pages}</span>
      <button type="button" disabled={f.page >= d.pages} onClick={() => setF({ ...f, page: f.page + 1 })} className="glass min-h-[44px] rounded-full px-4 disabled:opacity-50" data-testid="rights-next">Next</button></div>}
    {audit.length > 0 && <section className="glass rounded-2xl p-4" data-testid="rights-audit"><div className="eyebrow mb-2">Recent changes</div>
      <ul className="space-y-1 text-sm text-ink/75">{audit.map((a) => <li key={a.id} className="break-words">{new Date(a.at).toLocaleString("en-IN")} · {a.item_key} · {a.from} → <b>{a.to}</b> · {a.by}</li>)}</ul></section>}
    <AlertDialog open={!!ask} onOpenChange={(o) => !o && setAsk(null)}>
      <AlertDialogContent data-testid="rights-confirm-dialog">
        <AlertDialogTitle>{ask?.audience === "Public" ? "Mark Public" : "Make private"} · {ask?.confirm_count} images</AlertDialogTitle>
        <AlertDialogDescription data-testid="rights-confirm-text">{ask?.audience === "Public" ? `${ask?.confirm_count} supplied catalogue images will become Public and may appear on the public website.` : `${ask?.confirm_count} images will become private and disappear from public pages.`} Each change is recorded in the audit.</AlertDialogDescription>
        <AlertDialogFooter><AlertDialogCancel data-testid="rights-confirm-cancel">Cancel</AlertDialogCancel><AlertDialogAction onClick={confirm} data-testid="rights-confirm-ok">Confirm {ask?.confirm_count}</AlertDialogAction></AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  </div>;
}
