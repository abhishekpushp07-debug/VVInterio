import { useCallback, useEffect, useState } from "react";
import { toast } from "sonner";
import { CalendarClock, Wallet } from "lucide-react";
import { api, errMsg } from "../lib/api";
import { Chip } from "./glass";
import { ReferralCard } from "../pages/p10_3/TestimonialsAdmin";
import { FamilyOffer } from "../pages/p10_3/Offers";

const inr = (p) => `₹${Math.round((p || 0) / 100).toLocaleString("en-IN")}`;
const dd = (iso) => new Date(`${iso}T00:00:00`).toLocaleDateString("en-IN", { day: "2-digit", month: "short", year: "numeric" });

function MoveInPlan({ fid, moveIn }) {
  const [p, setP] = useState(null);
  useEffect(() => { api.get(`/families/${fid}/move-in-plan`).then((r) => setP(r.data)).catch((e) => toast.error(errMsg(e))); }, [fid, moveIn]);
  if (!p) return null;
  const total = p.phases.reduce((a, x) => a + x.weeks, 0) || 1;
  return (
    <div className="space-y-3" data-testid="move-in-plan">
      <div className="flex flex-wrap items-center gap-2"><CalendarClock className="h-4 w-4 text-forest" /><span className="eyebrow">Move-in plan</span>
        {p.move_in ? <Chip tone={p.tight ? "danger" : "ok"} data-testid="move-in-status">{p.tight ? p.message : `On track for ${p.move_in}`}</Chip> : <Chip tone="soft" data-testid="move-in-status">Set the move-in month in the brief</Chip>}</div>
      <div className="flex h-10 overflow-hidden rounded-xl border border-sand" data-testid="move-in-bars">{p.phases.map((x, i) => (
        <div key={x.key} style={{ width: `${(x.weeks / total) * 100}%` }} title={`${x.label}: ${dd(x.start)} → ${dd(x.end)}`}
          className={`flex min-w-0 items-center justify-center truncate px-1 text-[11px] font-semibold ${["bg-blush", "bg-sky-tint", "bg-brass-tint", "bg-paper-2", "bg-white"][i]}`} data-testid={`move-in-phase-${x.key}`}>{x.label} · {x.weeks}w</div>))}</div>
      <p className="text-sm text-ink/70" data-testid="move-in-handover">Handover around <b>{dd(p.handover)}</b> if we start today ({p.total_weeks} weeks).{p.over_by_days ? ` That is ${p.over_by_days} days after the move-in month.` : ""}</p>
    </div>
  );
}

function PaymentComfort({ fid }) {
  const [c, setC] = useState(null);
  const load = useCallback(() => api.get(`/families/${fid}/payment-comfort`).then((r) => setC(r.data)).catch((e) => e.response?.status !== 403 && toast.error(errMsg(e))), [fid]);
  useEffect(() => { load(); }, [load]);
  if (!c) return null;
  const toggle = async () => { try { setC((await api.put(`/families/${fid}/payment-comfort`, { enabled: !c.enabled })).data); } catch (e) { toast.error(errMsg(e)); } };
  return (
    <div className="space-y-3" data-testid="payment-comfort">
      <div className="flex flex-wrap items-center gap-3"><Wallet className="h-4 w-4 text-forest" /><span className="eyebrow">Payment comfort</span>
        <button type="button" role="switch" aria-checked={c.enabled} onClick={toggle} data-testid="payment-comfort-toggle"
          className={`min-h-[44px] rounded-full border px-4 text-xs font-semibold ${c.enabled ? "border-blush-edge bg-blush" : "border-sand"}`}>{c.enabled ? "Shown — tap to hide" : "Show payment comfort"}</button>
        <span className="text-xs text-ink/50">Staff screen only — never on the TV, public pages or the family page</span></div>
      {c.enabled && (c.amount_paise ? <div className="grid gap-4 md:grid-cols-2">
        <div><div className="mb-1 text-xs text-ink/55">{c.basis}: <b data-testid="payment-amount">{inr(c.amount_paise)}</b> · {c.source}</div>
          <table className="w-full text-sm" data-testid="milestone-table"><tbody>{c.milestones.map((m) => <tr key={m.label} className="border-t border-sand"><td className="py-1.5">{m.label}</td><td>{m.pct}%</td><td className="text-right font-semibold">{inr(m.amount_paise)}</td></tr>)}</tbody></table></div>
        <div><div className="mb-1 text-xs text-ink/55">EMI at {c.rate_pct}% p.a.</div>
          <table className="w-full text-sm" data-testid="emi-table"><tbody>{c.emi.map((e) => <tr key={e.months} className="border-t border-sand" data-testid={`emi-${e.months}`}><td className="py-1.5">{e.months} months</td><td className="text-right font-semibold">{inr(e.monthly_paise)} / month</td></tr>)}</tbody></table>
          <p className="mt-2 text-xs font-semibold text-brass" data-testid="emi-label">{c.label}</p></div>
      </div> : <p className="text-sm text-ink/60" data-testid="payment-no-amount">Choose an InDesign style first — the split uses the engine price.</p>)}
    </div>
  );
}

function FamilyPageCard({ fid }) {
  const [m, setM] = useState(undefined);
  useEffect(() => { api.get(`/families/${fid}/microsite`).then((r) => setM(r.data.microsite)).catch(() => setM(null)); }, [fid]);
  if (m === undefined) return null;
  const make = async () => { try { setM((await api.post(`/families/${fid}/microsite`)).data.microsite); toast.success("Private page link written to the test outbox"); } catch (e) { toast.error(errMsg(e)); } };
  const revoke = async () => { await api.post(`/families/${fid}/microsite/revoke`); setM(null); toast.success("Link revoked"); };
  return (
    <div className="space-y-2" data-testid="family-page-card"><div className="flex flex-wrap items-center gap-2"><span className="eyebrow">Family page</span>
      {m ? <><a href={m.url.replace(/^https?:\/\/[^/]+/, "")} target="_blank" rel="noopener noreferrer" className="text-sm font-semibold text-forest underline" data-testid="family-page-link">Open private page</a>
        <Chip tone={m.seen_count ? "ok" : "soft"} data-testid="family-page-seen">{m.seen_count ? `Seen ${m.seen_count}× · ${m.last_seen_label}` : "Not seen yet"}</Chip>
        <span className="text-xs text-ink/55">till {m.expires_label}{m.booked ? " · booked" : ""}</span>
        <button type="button" onClick={revoke} className="text-xs font-semibold text-red-800 underline" data-testid="family-page-revoke">Revoke</button></>
        : <button type="button" onClick={make} className="min-h-[44px] rounded-full border border-sand px-4 text-xs font-semibold" data-testid="family-page-make">Create 14-day private link</button>}</div></div>
  );
}

export const PitchTools = ({ fid, moveIn }) => (
  <section className="glass space-y-6 rounded-[26px] p-5" data-testid="pitch-tools"><FamilyOffer fid={fid} /><a href={`/families/${fid}/quiz`} className="inline-flex min-h-[44px] items-center rounded-full bg-[#6B1F2A] px-5 text-sm font-semibold text-white" data-testid="style-quiz-btn">Style quiz</a><MoveInPlan fid={fid} moveIn={moveIn} /><PaymentComfort fid={fid} /><ReferralCard fid={fid} /><FamilyPageCard fid={fid} /></section>
);

export default function PitchSettingsPage() {
  const [s, setS] = useState(null);
  useEffect(() => { api.get("/pitch-settings").then((r) => setS((cur) => cur || r.data)); }, []);
  if (!s) return <div className="h-96 animate-pulse rounded-3xl bg-paper-2" />;
  const save = async () => { try { setS((await api.put("/pitch-settings", { weeks: s.weeks, milestones: s.milestones, emi_rate_pct: Number(s.emi_rate_pct) })).data); toast.success("Pitch settings saved"); } catch (e) { toast.error(errMsg(e)); } };
  const num = "glass mt-1 block h-11 w-24 rounded-xl px-3 text-sm";
  return (
    <div className="space-y-6" data-testid="pitch-settings-page">
      <div><div className="eyebrow">Studio</div><h1 className="display text-4xl sm:text-5xl">Move-in & payment defaults</h1></div>
      <section className="glass space-y-3 rounded-3xl p-5"><h2 className="display text-2xl">Move-in plan (weeks)</h2>
        <div className="flex flex-wrap gap-3">{Object.keys(s.weeks).map((k) => <label key={k} className="text-xs font-semibold capitalize text-ink/60">{k}<input type="number" min="0" max="26" value={s.weeks[k]} onChange={(e) => setS({ ...s, weeks: { ...s.weeks, [k]: Number(e.target.value) } })} className={num} data-testid={`weeks-${k}`} /></label>)}</div></section>
      <section className="glass space-y-3 rounded-3xl p-5"><h2 className="display text-2xl">Payment milestones (%)</h2>
        <div className="flex flex-wrap gap-3">{s.milestones.map((m, i) => <label key={i} className="text-xs font-semibold text-ink/60">{m.label}<input type="number" min="1" max="100" value={m.pct} onChange={(e) => setS({ ...s, milestones: s.milestones.map((x, j) => (j === i ? { ...x, pct: Number(e.target.value) } : x)) })} className={num} data-testid={`milestone-${i}`} /></label>)}</div>
        <p className="text-xs text-ink/50">Must add up to 100 %. Used until a quote has its own payment plan.</p></section>
      <section className="glass space-y-3 rounded-3xl p-5"><h2 className="display text-2xl">Indicative EMI rate</h2>
        <label className="text-xs font-semibold text-ink/60">% per year<input type="number" step="0.1" min="0" max="36" value={s.emi_rate_pct} onChange={(e) => setS({ ...s, emi_rate_pct: e.target.value })} className={num} data-testid="emi-rate" /></label>
        <p className="text-xs text-ink/50">Always shown as "Indicative — subject to lender approval".</p></section>
      <button type="button" onClick={save} className="droplet-pill min-h-[48px] rounded-full px-8 font-semibold" data-testid="pitch-settings-save">Save</button>
    </div>
  );
}
