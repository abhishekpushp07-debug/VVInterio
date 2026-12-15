import { useEffect, useState } from "react";
import { Plus, Trash2 } from "lucide-react";
import { toast } from "sonner";
import { api, errMsg } from "../../lib/api";
import { useAuth } from "../../lib/auth";
import { LgBubbles } from "../../components/kit";
import { PageHead, PrimaryButton, QuietButton } from "../../components/glass";

const inp = "glass mt-1 block h-12 w-full rounded-2xl px-3 text-base text-ink";

export default function MoneySettings() {
  const { user } = useAuth();
  const [s, setS] = useState(null);
  const [busy, setBusy] = useState(false);
  useEffect(() => { api.get("/cus2/settings").then((r) => setS(r.data)).catch((e) => setS({ error: errMsg(e) })); }, []);
  if (user && user.role !== "Owner") return <p className="glass rounded-[22px] p-6 text-ink/70" data-testid="money-settings-no-access">Only the owner can change payments &amp; agreement settings.</p>;
  if (!s) return <div className="p-8"><LgBubbles label="Loading settings" /></div>;
  if (s.error) return <p className="glass rounded-[22px] p-6 text-ink/70">{s.error}</p>;
  const set = (k, v) => setS({ ...s, [k]: v });
  const sum = s.milestones.reduce((t, m) => t + (Number(m.pct) || 0), 0);
  const save = async () => {
    setBusy(true);
    try { setS((await api.put("/cus2/settings", { legal_name: s.legal_name, address: s.address, gstin: s.gstin.trim().toUpperCase(), receipt_prefix: s.receipt_prefix, studio_phone: s.studio_phone || "", sign_off: s.sign_off || "", milestones: s.milestones.map((m) => ({ name: m.name, pct: Number(m.pct) || 0 })), terms: s.terms })).data); toast.success("Settings saved"); }
    catch (e) { toast.error(errMsg(e)); } finally { setBusy(false); }
  };
  return <div className="max-w-4xl space-y-6 pb-24" data-testid="money-settings">
    <PageHead eyebrow="Settings" title="Payments & agreement" testid="money-settings-head" />
    <section className="glass grid gap-4 rounded-[26px] p-5 md:grid-cols-2">
      <label className="block text-sm font-semibold text-ink/70">Company legal name<input value={s.legal_name} onChange={(e) => set("legal_name", e.target.value)} className={inp} data-testid="ms-legal-name" /></label>
      <label className="block text-sm font-semibold text-ink/70">GSTIN (optional)<input value={s.gstin} onChange={(e) => set("gstin", e.target.value.toUpperCase())} placeholder="15 characters" className={inp} data-testid="ms-gstin" /></label>
      <label className="block text-sm font-semibold text-ink/70 md:col-span-2">Address<textarea value={s.address} onChange={(e) => set("address", e.target.value)} className="glass mt-1 min-h-[72px] w-full rounded-2xl p-3 text-sm" data-testid="ms-address" /></label>
      <label className="block text-sm font-semibold text-ink/70">Studio phone for WhatsApp messages<input value={s.studio_phone || ""} onChange={(e) => set("studio_phone", e.target.value)} placeholder="10-digit number; brand phone is used if empty" className={inp} data-testid="ms-studio-phone" /></label>
      <label className="block text-sm font-semibold text-ink/70">Sign-off line<input value={s.sign_off || ""} onChange={(e) => set("sign_off", e.target.value)} placeholder="e.g. Team VV Interio" className={inp} data-testid="ms-sign-off" /></label>
      <label className="block text-sm font-semibold text-ink/70">Receipt prefix<input value={s.receipt_prefix} onChange={(e) => set("receipt_prefix", e.target.value.toUpperCase())} className={inp} data-testid="ms-prefix" />
        <span className="mt-1 block text-xs font-normal text-ink/55">Receipts look like {s.receipt_prefix || "VV-R"}-{new Date().getFullYear()}-0001</span></label></section>
    <section className="glass space-y-3 rounded-[26px] p-5"><div className="eyebrow">Default payment plan</div>
      {s.milestones.map((m, i) => <div key={i} className="flex flex-wrap items-end gap-2" data-testid={`ms-mile-${i}`}>
        <input value={m.name} onChange={(e) => set("milestones", s.milestones.map((x, j) => (j === i ? { ...x, name: e.target.value } : x)))} className="glass h-12 min-w-[200px] flex-1 rounded-2xl px-3" aria-label="Milestone name" data-testid={`ms-mile-${i}-name`} />
        <input inputMode="decimal" value={m.pct} onChange={(e) => set("milestones", s.milestones.map((x, j) => (j === i ? { ...x, pct: e.target.value.replace(/[^\d.]/g, "") } : x)))} className="glass h-12 w-24 rounded-2xl px-3" aria-label="Percent" data-testid={`ms-mile-${i}-pct`} /><span className="pb-3 text-ink/55">%</span>
        <button type="button" onClick={() => set("milestones", s.milestones.filter((_, j) => j !== i))} className="inline-flex h-12 w-12 items-center justify-center rounded-full text-ink/55 hover:bg-white" aria-label="Remove" data-testid={`ms-mile-${i}-remove`}><Trash2 className="h-4 w-4" /></button></div>)}
      <QuietButton onClick={() => set("milestones", [...s.milestones, { name: "", pct: "" }])} className="min-h-[44px]" data-testid="ms-mile-add"><Plus className="h-4 w-4" />Add milestone</QuietButton>
      {sum !== 100 && <p className="text-sm font-semibold text-amber-900" data-testid="ms-mile-sum">Adds up to {sum}% of 100%</p>}</section>
    <section className="glass space-y-2 rounded-[26px] p-5"><div className="eyebrow">Agreement terms</div>
      <textarea value={s.terms} onChange={(e) => set("terms", e.target.value)} className="glass min-h-[220px] w-full rounded-2xl p-3 text-sm" data-testid="ms-terms" /></section>
    <PrimaryButton onClick={save} loading={busy} data-testid="ms-save">Save settings</PrimaryButton>
  </div>;
}
