import { useCallback, useEffect, useState } from "react";
import { toast } from "sonner";
import { Lock, RotateCcw } from "lucide-react";
import { api, errMsg } from "../../lib/api";
import { PageHead } from "../../components/glass";

// FRESH1 — Studio → Settings → Fresh start (Owner only): remove test/demo entries, keep every structure and library, restore within 30 days.
const RUNNING = ["collecting", "saving restore point", "deleting"];
const n = (v, one, many) => `${v} ${v === 1 ? one : many || `${one}s`}`;

function Check({ id, on, disabled, onChange, title, note, count, badge }) {
  return <label className={`flex items-start gap-3 border-b border-ink/5 px-5 py-3 text-sm ${disabled ? "opacity-70" : "cursor-pointer"}`} data-testid={`fresh-row-${id}`}>
    <input type="checkbox" className="mt-1 h-4 w-4 accent-ink" checked={on} disabled={disabled} onChange={(e) => onChange(e.target.checked)} data-testid={`fresh-check-${id}`} />
    <span className="min-w-0 flex-1"><span className="font-semibold">{title}</span>{badge && <span className="ml-2 rounded-full bg-ink/5 px-2 py-0.5 text-xs text-ink/60">{badge}</span>}
      {note && <span className="block text-xs text-ink/55">{note}</span>}</span>
    <span className="tabular-nums text-ink/70" data-testid={`fresh-count-${id}`}>{count}</span>
  </label>;
}

function Societies({ list, picked, setPicked }) {
  return <section className="glass mb-6 overflow-hidden rounded-2xl" data-testid="fresh-societies">
    <p className="border-b border-ink/5 px-5 py-3 text-sm font-semibold">Test & demo societies <span className="font-normal text-ink/55">— each goes with its towers, flats, flat links, customers, meetings and hearts; flat types and designs always stay</span></p>
    {list.map((s) => s.locked
      ? <div key={s.id} className="flex items-center gap-3 border-b border-ink/5 px-5 py-3 text-sm" data-testid={`fresh-society-kept-${s.id}`}><Lock size={14} /><span className="flex-1 font-semibold">{s.name}</span><span className="text-xs text-ink/55">Kept · {s.reason} · {s.flats} flats</span></div>
      : <Check key={s.id} id={`society-${s.id}`} on={picked.includes(s.id)} onChange={(v) => setPicked(v ? [...picked, s.id] : picked.filter((x) => x !== s.id))} title={s.name}
          note={`${n(s.flats, "flat")} · ${n(s.towers, "tower")} · ${n(s.families, "family", "families")}${s.keeps_library ? " · its flat types / designs stay in the library" : ""}${s.reason ? ` · ${s.reason}` : ""}`} count={s.flats} badge={s.vv ? "VV" : s.test ? "test" : null} />)}
    {!list.length && <p className="px-5 py-3 text-sm text-ink/55">No societies.</p>}
  </section>;
}

function Kept({ kept }) {
  return <section className="glass mb-6 rounded-2xl px-5 py-4" data-testid="fresh-kept">
    <p className="mb-2 flex items-center gap-2 text-sm font-semibold"><Lock size={14} /> Kept — never touched</p>
    <div className="grid gap-x-6 gap-y-1 text-xs text-ink/70 sm:grid-cols-2">{kept.map((k, i) => <span key={i} className="flex justify-between" data-testid={`fresh-kept-${i}`}><span>{k.label}</span><span className="tabular-nums">{k.count}</span></span>)}
      <span className="sm:col-span-2 text-ink/55">Settings and switches, the studio record and every stored file (photos, PDFs, plans) also stay.</span></div>
  </section>;
}

function RunCard({ run, phrase, reload }) {
  const [typed, setTyped] = useState("");
  if (!run) return null;
  const p = run.progress || {};
  const restoring = (run.restore || {}).phase === "running";
  const restore = () => api.post(`/fresh-start/runs/${run.id}/restore`, { phrase: typed }).then(() => { toast.success("Restoring…"); setTyped(""); reload(); }).catch((e) => toast.error(errMsg(e)));
  const cont = () => api.post(`/fresh-start/runs/${run.id}/continue`).then(reload).catch((e) => toast.error(errMsg(e)));
  const counts = (run.restore || {}).counts || {};
  return <section className="glass mb-6 rounded-2xl px-5 py-4 text-sm" data-testid="fresh-last-run">
    <p className="font-semibold">Last Fresh start · {(run.at || "").slice(0, 16).replace("T", " ")} by {run.by}</p>
    <p className="text-ink/65" data-testid="fresh-run-phase">{run.phase}{RUNNING.includes(run.phase) ? ` — ${p.done || 0} / ${p.total || 0} removed (${p.saved || 0} saved to the restore point)` : ` — ${run.total || 0} records`}{run.error ? ` · ${run.error}` : ""}</p>
    {run.can_continue && <button type="button" onClick={cont} className="mt-2 min-h-[40px] rounded-full bg-ink px-4 text-xs font-semibold text-white" data-testid="fresh-continue">Continue</button>}
    {run.can_restore && !restoring && <div className="mt-3 flex flex-wrap items-center gap-2"><RotateCcw size={14} /><span className="text-xs text-ink/60">Restore until {(run.restorable_until || "").slice(0, 10)} — puts the old entries back without overwriting anything new.</span>
      <input value={typed} onChange={(e) => setTyped(e.target.value)} placeholder={`Type ${phrase}`} className="min-h-[40px] rounded-full border border-ink/15 bg-white/70 px-4 text-xs" data-testid="fresh-restore-input" />
      <button type="button" disabled={typed !== phrase} onClick={restore} className="min-h-[40px] rounded-full bg-ink px-4 text-xs font-semibold text-white disabled:opacity-40" data-testid="fresh-restore-btn">Restore</button></div>}
    {restoring && <p className="mt-2 text-ink/60" data-testid="fresh-restoring">Restoring…</p>}
    {Object.keys(counts).length > 0 && <div className="mt-2 grid gap-1 text-xs text-ink/65 sm:grid-cols-3" data-testid="fresh-restore-counts">{Object.entries(counts).map(([c, r]) => <span key={c}>{c}: {r.restored} back{r.kept_newer ? `, ${r.kept_newer} kept newer` : ""}</span>)}</div>}
  </section>;
}

export default function FreshStart() {
  const [d, setD] = useState(null);
  const [err, setErr] = useState(null);
  const [groups, setGroups] = useState([]);
  const [socs, setSocs] = useState([]);
  const [typed, setTyped] = useState("");
  const load = useCallback((first) => api.get("/fresh-start").then((r) => {
    setD(r.data);
    if (first) { setGroups(r.data.groups.filter((g) => g.default).map((g) => g.key)); setSocs(r.data.societies.filter((s) => s.default).map((s) => s.id)); }
  }).catch((e) => setErr(errMsg(e))), []);
  useEffect(() => { load(true); }, [load]);
  const busy = d && d.last_run && (RUNNING.includes(d.last_run.phase) || (d.last_run.restore || {}).phase === "running");
  useEffect(() => { if (!busy) return undefined; const t = setInterval(() => load(false), 1500); return () => clearInterval(t); }, [busy, load]);
  if (err) return <p className="glass rounded-2xl p-6 text-sm" data-testid="fresh-error">{err}</p>;
  if (!d) return null;
  const tied = (k) => d.customer_parts.includes(k) && groups.includes("customers");
  const toggle = (k, v) => setGroups(v ? [...groups, k] : groups.filter((x) => x !== k));
  const go = () => api.post("/fresh-start/run", { groups, societies: socs, phrase: typed }).then(() => { toast.success("Fresh start running — a restore point is saved first"); setTyped(""); load(false); }).catch((e) => toast.error(errMsg(e)));
  return <div data-testid="fresh-start">
    <PageHead eyebrow="Studio · Settings" title="Fresh start" testid="fresh-title"><span className="text-sm text-ink/60">Clears test and demo entries so you start from zero. Structures and libraries stay.</span></PageHead>
    <RunCard run={d.last_run} phrase={d.restore_phrase} reload={() => load(false)} />
    <section className="glass mb-6 overflow-hidden rounded-2xl" data-testid="fresh-groups">
      {d.groups.map((g) => <Check key={g.key} id={g.key} on={groups.includes(g.key) || tied(g.key)} disabled={tied(g.key)} onChange={(v) => toggle(g.key, v)} title={g.label}
        note={tied(g.key) ? `${g.note} (comes with Customers & families)` : g.note} count={g.count} />)}
    </section>
    <Societies list={d.societies} picked={socs} setPicked={setSocs} />
    <Kept kept={d.kept} />
    <section className="glass rounded-2xl px-5 py-4" data-testid="fresh-confirm">
      <p className="mb-2 text-sm">A restore point is saved before anything is removed. You can restore the last Fresh start for {d.keep_days} days.</p>
      <div className="flex flex-wrap items-center gap-2">
        <input value={typed} onChange={(e) => setTyped(e.target.value)} placeholder={`Type ${d.phrase}`} className="min-h-[44px] rounded-full border border-ink/15 bg-white/70 px-4 text-sm" data-testid="fresh-phrase-input" />
        <button type="button" disabled={typed !== d.phrase || busy || (!groups.length && !socs.length)} onClick={go} className="min-h-[44px] rounded-full bg-red-800 px-5 text-sm font-semibold text-white disabled:opacity-40" data-testid="fresh-start-btn">Start fresh</button>
      </div>
    </section>
  </div>;
}
