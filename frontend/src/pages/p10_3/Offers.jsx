import { useCallback, useEffect, useState } from "react";
import { toast } from "sonner";
import { Tag, Trash2 } from "lucide-react";
import { api, errMsg } from "../../lib/api";
import { Chip, PageHead, PrimaryButton, QuietButton } from "../../components/glass";

const field = "glass h-11 w-full min-w-0 rounded-xl px-3 text-sm";
const LEVELS = ["minimal", "modern", "royal"];
const TONE = { Live: "ok", Scheduled: "line", Expired: "soft", Off: "soft" };
const toLocal = (iso) => (iso ? new Date(new Date(iso).getTime() + 330 * 60000).toISOString().slice(0, 16) : "");
const fromLocal = (v) => (v ? `${v}:00+05:30` : "");

export function useCountdown(end) {
  const [now, setNow] = useState(Date.now());
  useEffect(() => { const i = setInterval(() => setNow(Date.now()), 1000); return () => clearInterval(i); }, []);
  const s = Math.max(0, Math.floor((new Date(end) - now) / 1000));
  return { over: s === 0, text: `${Math.floor(s / 86400)}d ${String(Math.floor((s % 86400) / 3600)).padStart(2, "0")}h ${String(Math.floor((s % 3600) / 60)).padStart(2, "0")}m ${String(s % 60).padStart(2, "0")}s` };
}

export function OfferCountdown({ offer, testid = "offer-countdown" }) {
  const c = useCountdown(offer?.end);
  if (!offer || c.over) return null;
  return (
    <div className="flex flex-wrap items-center gap-2 rounded-2xl border border-[#C9A24A]/50 bg-[#FBF4E4] px-4 py-3 text-sm" data-testid={testid}>
      <Tag className="h-4 w-4 text-[#6B1F2A]" /><b className="text-[#6B1F2A]" data-testid={`${testid}-title`}>{offer.title}</b>
      <span className="font-mono font-semibold" data-testid={`${testid}-time`}>ends in {c.text}</span><span className="text-ink/60">· till {offer.end_label}</span>
      {offer.terms && <span className="w-full text-xs text-ink/60">{offer.terms}</span>}
    </div>
  );
}

export function FamilyOffer({ fid }) {
  const [o, setO] = useState(null);
  useEffect(() => { api.get(`/families/${fid}/offer`).then((r) => setO(r.data.offer)).catch(() => {}); }, [fid]);
  return <OfferCountdown offer={o} />;
}

const BLANK = { title: "", terms: "", start: "", end: "", societies: [], levels: [], active: true };

export default function OffersAdmin() {
  const [d, setD] = useState(null);
  const [sites, setSites] = useState([]);
  const [b, setB] = useState(BLANK);
  const [edit, setEdit] = useState(null);
  const load = useCallback(() => api.get("/offers").then((r) => setD(r.data.offers)), []);
  useEffect(() => { load(); api.get("/sites").then((r) => setSites(r.data.sites.filter((s) => !/tscheck|^TEST/i.test(s.name)).slice(0, 30))).catch(() => {}); }, [load]);
  const save = async () => {
    const body = { ...b, start: fromLocal(b.start), end: fromLocal(b.end) };
    try { setD((edit ? await api.put(`/offers/${edit}`, body) : await api.post("/offers", body)).data.offers); setB(BLANK); setEdit(null); toast.success("Offer saved"); } catch (e) { toast.error(errMsg(e)); }
  };
  const tog = (k, v) => setB({ ...b, [k]: b[k].includes(v) ? b[k].filter((x) => x !== v) : [...b[k], v] });
  if (!d) return <div className="h-96 animate-pulse rounded-3xl bg-paper-2" />;
  return (
    <div className="space-y-8" data-testid="offers-admin">
      <PageHead eyebrow="Studio" title="Offers" testid="offers-title" />
      <section className="glass space-y-3 rounded-3xl p-5" data-testid="offer-form">
        <div className="grid gap-2 sm:grid-cols-2"><input value={b.title} onChange={(e) => setB({ ...b, title: e.target.value })} placeholder="Offer title" aria-label="Offer title" className={field} data-testid="offer-title" />
          <input value={b.terms} onChange={(e) => setB({ ...b, terms: e.target.value })} placeholder="Terms" aria-label="Terms" className={field} data-testid="offer-terms" />
          <label className="text-xs font-semibold text-ink/60">Starts (IST)<input type="datetime-local" value={b.start} onChange={(e) => setB({ ...b, start: e.target.value })} className={`${field} mt-1`} data-testid="offer-start" /></label>
          <label className="text-xs font-semibold text-ink/60">Ends (IST)<input type="datetime-local" value={b.end} onChange={(e) => setB({ ...b, end: e.target.value })} className={`${field} mt-1`} data-testid="offer-end" /></label></div>
        <div className="flex flex-wrap gap-2 text-xs">Levels (none = all): {LEVELS.map((l) => <button key={l} type="button" onClick={() => tog("levels", l)} aria-pressed={b.levels.includes(l)} className={`min-h-[36px] rounded-full border px-3 capitalize ${b.levels.includes(l) ? "border-blush-edge bg-blush" : "border-sand"}`} data-testid={`offer-level-${l}`}>{l}</button>)}</div>
        {!!sites.length && <div className="flex flex-wrap gap-2 text-xs">Societies (none = all): {sites.map((s) => <button key={s.id} type="button" onClick={() => tog("societies", s.id)} aria-pressed={b.societies.includes(s.id)} className={`min-h-[36px] rounded-full border px-3 ${b.societies.includes(s.id) ? "border-blush-edge bg-blush" : "border-sand"}`} data-testid={`offer-society-${s.id}`}>{s.name}</button>)}</div>}
        <PrimaryButton onClick={save} data-testid="offer-save">{edit ? "Save offer" : "Add offer"}</PrimaryButton>
      </section>
      <div className="space-y-3" data-testid="offer-list">{!d.length && <p className="text-sm text-ink/60" data-testid="offers-empty">No offers yet — add one above.</p>}{d.map((o) => (
        <div key={o.id} className="glass flex flex-wrap items-center gap-3 rounded-2xl p-4 text-sm" data-testid={`offer-row-${o.id}`}>
          <Chip tone={TONE[o.state]} data-testid={`offer-state-${o.id}`}>{o.state}</Chip><b>{o.title}</b><span className="text-ink/60">{o.start_label} → {o.end_label}</span>
          <QuietButton onClick={() => { setEdit(o.id); setB({ ...o, start: toLocal(o.start), end: toLocal(o.end) }); }} data-testid={`offer-edit-${o.id}`}>Edit</QuietButton>
          <button type="button" onClick={async () => { if (window.confirm(`Delete offer "${o.title}"?`)) setD((await api.delete(`/offers/${o.id}`)).data.offers); }} aria-label="Delete offer" className="h-11 w-11 rounded-xl text-red-800 hover:bg-white/60" data-testid={`offer-delete-${o.id}`}><Trash2 className="mx-auto h-4 w-4" /></button>
        </div>))}</div>
    </div>
  );
}
