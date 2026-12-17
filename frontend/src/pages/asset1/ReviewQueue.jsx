import { useCallback, useEffect, useState } from "react";
import { Check, RotateCcw } from "lucide-react";
import { toast } from "sonner";
import { api, BASE, errMsg } from "../../lib/api";
import { Photo, PrimaryButton, QuietButton } from "../../components/glass";
import { CardActions } from "../insp1/CardActions";

// POL1 P1.3: Owner fills or confirms blank / flagged picture-card fields. Metadata only: placements never change.
const src = (t) => (t && t.startsWith("/api/") ? `${BASE}${t}` : t);
const when = (iso) => new Date(iso).toLocaleString("en-IN", { day: "numeric", month: "short", hour: "numeric", minute: "2-digit", timeZone: "Asia/Kolkata" });
const show = (v) => (Array.isArray(v) ? v.join(", ") : v == null || v === "" ? "blank" : String(v));

function Field({ cid, f, onSaved }) {
  const [v, setV] = useState(f.type === "list" ? f.value || [] : f.value ?? "");
  const [busy, setBusy] = useState(false);
  const save = async (confirm) => {
    setBusy(true);
    try { const r = await api.post(`/asset1/review/${cid}`, confirm ? { field: f.field, confirm: true } : { field: f.field, value: f.type === "number" ? Number(v) : v }); onSaved(r.data); }
    catch (e) { toast.error(errMsg(e)); } finally { setBusy(false); }
  };
  const t = `review-${cid}-${f.field}`;
  const toggle = (o) => setV((x) => (x.includes(o) ? x.filter((y) => y !== o) : [...x, o]));
  return <div className="space-y-2 rounded-xl bg-white/60 p-3" data-testid={t}>
    <p className="text-sm font-semibold text-ink">{f.label} <span className="font-normal text-ink/60">· {f.blank ? "blank" : `suggested: ${show(f.value)}`}{f.flagged ? " · flagged" : ""}</span></p>
    {f.type === "list" ? <div className="flex flex-wrap gap-1.5">{f.options.map((o) => <button key={o} type="button" onClick={() => toggle(o)} aria-pressed={v.includes(o)}
      className={`min-h-[36px] rounded-full px-3 text-xs font-semibold ${v.includes(o) ? "bg-ink text-white" : "bg-white/80 text-ink"}`} data-testid={`${t}-opt-${o.replace(/\W+/g, "-")}`}>{o}</button>)}</div>
      : f.type === "number" ? <input value={v} onChange={(e) => setV(e.target.value.replace(/[^\d.]/g, ""))} inputMode="decimal" placeholder="0 to 1" className="h-11 w-28 rounded-xl border border-sand bg-white/70 px-3 text-sm" data-testid={`${t}-input`} />
        : <select value={v} onChange={(e) => setV(e.target.value)} className="min-h-[44px] rounded-xl border border-sand bg-white/70 px-3 text-sm" data-testid={`${t}-input`}><option value="">Pick…</option>{f.options.map((o) => <option key={o} value={o}>{o}</option>)}</select>}
    <div className="flex flex-wrap gap-2"><PrimaryButton onClick={() => save(false)} disabled={busy || (Array.isArray(v) ? !v.length : v === "")} className="min-h-[44px]" data-testid={`${t}-save`}>Save</PrimaryButton>
      {!f.blank && <QuietButton onClick={() => save(true)} disabled={busy} className="min-h-[44px]" data-testid={`${t}-confirm`}><Check className="h-4 w-4" />Confirm as is</QuietButton>}</div>
  </div>;
}

function ReviewCard({ x, onSaved }) {
  const [bad, setBad] = useState(false);
  return <article className="glass grid gap-4 rounded-2xl p-4 md:grid-cols-[260px_1fr]" data-testid={`review-card-${x.id}`}>
    <div className="self-start overflow-hidden rounded-xl bg-sand/40">{x.asset_id ? <Photo id={x.asset_id} variant="card" alt={x.title} ratio="aspect-[4/3]" />
      : x.thumb && !bad ? <img src={src(x.thumb)} alt={x.title || "Picture card"} loading="lazy" onError={() => setBad(true)} className="aspect-[4/3] w-full object-cover" />
        : <div className="grid aspect-[4/3] place-items-center text-sm text-ink/50">No picture file</div>}</div>
    <div className="space-y-3"><div><p className="font-semibold text-ink">{x.title || "Picture card"}</p><p className="text-xs text-ink/60">{[x.room, x.level, x.source, x.credit].filter(Boolean).join(" · ")}</p>
      {Object.entries(x.reviewed).length > 0 && <p className="text-xs text-emerald-800" data-testid={`review-done-${x.id}`}>{Object.entries(x.reviewed).map(([k, r]) => `${k.replace("_", " ")} ${r.action === "confirm" ? "confirmed" : "filled"} by ${r.by}, ${when(r.at)}`).join(" · ")}</p>}</div>
      {x.fields.map((f) => <Field key={f.field} cid={x.id} f={f} onSaved={onSaved} />)}
      {x.kind !== "vv" && <CardActions kind="picture" id={x.id} room={x.room} compact />}</div>
  </article>;
}

export function ReviewQueue() {
  const [d, setD] = useState(null);
  const [n, setN] = useState(24);
  const load = useCallback(() => api.get("/asset1/review").then((r) => setD(r.data)).catch((e) => setD({ error: errMsg(e) })), []);
  useEffect(() => { load(); }, [load]);
  const saved = (r) => { toast.success(r.done ? "Saved · card complete, it leaves the queue" : `Saved · ${r.left.length} field${r.left.length === 1 ? "" : "s"} left on this card`); load(); };
  const undo = async (cid, field) => { try { const r = await api.post(`/asset1/review/${cid}/undo`, null, { params: { field } }); toast.success(`Restored ${r.data.field.replace("_", " ")}`); load(); } catch (e) { toast.error(errMsg(e)); } };
  if (!d) return <div className="h-40 lg-skeleton rounded-3xl" />;
  if (d.error) return <p className="text-sm text-ink/60" data-testid="review-error">{d.error}</p>;
  return <section className="space-y-4" data-testid="review-queue">
    <p className="text-sm text-ink/70" data-testid="review-count">{d.count} picture card{d.count === 1 ? "" : "s"} need review. Filling a field edits the card only; where the picture is placed never changes.</p>
    {d.recent.length > 0 && <details className="glass rounded-2xl p-4" data-testid="review-recent"><summary className="min-h-[44px] cursor-pointer font-semibold text-ink">Recently reviewed</summary>
      <ul className="mt-2 space-y-1 text-sm">{d.recent.map((r, i) => <li key={`${r.card_id}-${r.at}-${r.field}`} className="flex flex-wrap items-center gap-2" data-testid={`review-log-${r.card_id}-${r.field}`}>
        <span className="text-ink/75">{r.field.replace("_", " ")} {r.action === "confirm" ? "confirmed" : `${show(r.old)} → ${show(r.new)}`} · {r.by}, {when(r.at)}{r.undone_at ? " · undone" : ""}</span>
        {!r.undone_at && !d.recent.slice(0, i).some((y) => !y.undone_at && y.card_id === r.card_id && y.field === r.field) && <QuietButton onClick={() => undo(r.card_id, r.field)} className="min-h-[36px]" data-testid={`review-undo-${r.card_id}-${r.field}`}><RotateCcw className="h-3.5 w-3.5" />Undo</QuietButton>}</li>)}</ul></details>}
    {d.items.slice(0, n).map((x) => <ReviewCard key={x.id} x={x} onSaved={saved} />)}
    {d.items.length > n && <QuietButton onClick={() => setN((k) => k + 24)} className="min-h-[44px]" data-testid="review-more">Show more ({d.items.length - n} left)</QuietButton>}
    {!d.items.length && <p className="text-sm text-emerald-800" data-testid="review-empty">Every picture card is complete.</p>}
  </section>;
}
