import { useCallback, useEffect, useState } from "react";
import { toast } from "sonner";
import { Gift, Trash2 } from "lucide-react";
import { api, errMsg } from "../../lib/api";
import { Chip, PageHead, PrimaryButton, QuietButton } from "../../components/glass";

const field = "glass h-11 w-full min-w-0 rounded-xl px-3 text-sm";
const BLANK = { name: "", society: "", text: "", youtube_url: "", consent: false, published: true };
const TONE = { Pending: "line", Earned: "brass", Paid: "ok" };

function AddTestimonial({ done }) {
  const [b, setB] = useState(BLANK);
  const save = async () => { try { done((await api.post("/testimonials", b)).data); setB(BLANK); toast.success("Testimonial saved"); } catch (e) { toast.error(errMsg(e)); } };
  const inp = (k, ph) => <input value={b[k]} onChange={(e) => setB({ ...b, [k]: e.target.value })} placeholder={ph} aria-label={ph} className={field} data-testid={`t-${k}`} />;
  return (
    <section className="glass space-y-3 rounded-3xl p-5" data-testid="testimonial-form">
      <div className="grid gap-2 sm:grid-cols-3">{inp("name", "Family name")}{inp("society", "Society (optional)")}{inp("youtube_url", "YouTube link (optional)")}</div>
      <textarea value={b.text} onChange={(e) => setB({ ...b, text: e.target.value })} placeholder="What they said" aria-label="What they said" className="glass min-h-[80px] w-full rounded-xl p-3 text-sm" data-testid="t-text" />
      <label className="flex items-center gap-2 text-sm font-semibold"><input type="checkbox" checked={b.consent} onChange={(e) => setB({ ...b, consent: e.target.checked })} className="h-5 w-5" data-testid="t-consent" />The family agreed to show this publicly</label>
      <PrimaryButton onClick={save} data-testid="t-save">Add testimonial</PrimaryButton>
    </section>
  );
}

export default function TestimonialsAdmin() {
  const [ts, setTs] = useState(null);
  const [refs, setRefs] = useState([]);
  const load = useCallback(() => { api.get("/testimonials").then((r) => setTs(r.data.testimonials)); api.get("/referrals").then((r) => setRefs(r.data.referrals)); }, []);
  useEffect(() => { load(); }, [load]);
  const put = async (x, patch) => { try { setTs((await api.put(`/testimonials/${x.id}`, { ...x, ...patch })).data.testimonials); } catch (e) { toast.error(errMsg(e)); } };
  const del = async (x) => { setTs((await api.delete(`/testimonials/${x.id}`)).data.testimonials); };
  const paid = async (r) => { try { setRefs((await api.patch(`/referrals/${r.id}`, { status: "Paid" })).data.referrals); toast.success("Reward marked paid"); } catch (e) { toast.error(errMsg(e)); } };
  if (!ts) return <div className="h-96 animate-pulse rounded-3xl bg-paper-2" />;
  return (
    <div className="space-y-8" data-testid="testimonials-admin">
      <PageHead eyebrow="Studio" title="Testimonials & referrals" testid="testimonials-title" />
      <AddTestimonial done={(d) => setTs(d.testimonials)} />
      <div className="space-y-3" data-testid="testimonial-list">{ts.map((x) => (
        <div key={x.id} className="glass flex flex-wrap items-start gap-3 rounded-2xl p-4" data-testid={`testimonial-row-${x.id}`}>
          <div className="min-w-0 basis-full sm:basis-0 flex-1"><b>{x.name}</b>{x.society && ` · ${x.society}`}<p className="text-sm text-ink/75">{x.text}</p>{x.youtube_url && <a href={x.youtube_url} target="_blank" rel="noopener noreferrer" className="text-sm text-brass underline">{x.youtube_url}</a>}</div>
          <Chip tone={x.consent && x.published ? "ok" : "soft"} data-testid={`t-public-${x.id}`}>{x.consent && x.published ? "Public" : x.consent ? "Hidden" : "No consent — private"}</Chip>
          <QuietButton onClick={() => put(x, { consent: !x.consent })} data-testid={`t-consent-${x.id}`}>{x.consent ? "Withdraw consent" : "Consent given"}</QuietButton>
          <QuietButton onClick={() => put(x, { published: !x.published })} data-testid={`t-publish-${x.id}`}>{x.published ? "Hide" : "Show"}</QuietButton>
          <button type="button" onClick={() => del(x)} aria-label="Delete" className="h-11 w-11 rounded-xl text-red-800 hover:bg-white/60" data-testid={`t-delete-${x.id}`}><Trash2 className="mx-auto h-4 w-4" /></button>
        </div>))}</div>
      <section className="space-y-3" data-testid="referral-list"><h2 className="display text-2xl">Referrals</h2>
        {!refs.length && <p className="text-sm text-ink/55">No referrals yet.</p>}
        {refs.map((r) => <div key={r.id} className="flex flex-wrap items-center gap-3 rounded-2xl border border-sand bg-white/60 px-4 py-3 text-sm" data-testid={`referral-row-${r.id}`}>
          <Gift className="h-4 w-4 text-brass" /><b>{r.family_name}</b> referred <b>{r.lead_name}</b> · {r.code} · {r.at_label}<Chip tone={TONE[r.status]} data-testid={`referral-status-${r.id}`}>{r.status}</Chip>
          {r.status === "Earned" && <QuietButton onClick={() => paid(r)} data-testid={`referral-paid-${r.id}`}>Mark paid</QuietButton>}</div>)}
      </section>
    </div>
  );
}

export function ReferralCard({ fid }) {
  const [d, setD] = useState(null);
  useEffect(() => { api.get(`/families/${fid}/referral`).then((r) => setD(r.data)).catch(() => {}); }, [fid]);
  if (!d || !d.eligible) return null;
  const make = async () => { try { setD((await api.post(`/families/${fid}/referral`)).data); } catch (e) { toast.error(errMsg(e)); } };
  return (
    <div className="space-y-2" data-testid="referral-card"><div className="flex flex-wrap items-center gap-2"><Gift className="h-4 w-4 text-forest" /><span className="eyebrow">Referral</span>
      {d.code ? <Chip tone="brass" data-testid="referral-code">{d.code}</Chip> : <QuietButton onClick={make} data-testid="referral-make-btn">Create referral code</QuietButton>}
      {d.code && <span className="text-xs text-ink/55">Share link: {window.location.origin}/?ref={d.code}</span>}</div>
      {d.referrals.map((r) => <div key={r.id} className="text-sm" data-testid={`family-referral-${r.id}`}>{r.lead_name} · {r.at_label} · <b>{r.status}</b></div>)}</div>
  );
}
