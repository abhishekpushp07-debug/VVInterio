import { useEffect, useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Check, Copy, Download, Mail, PhoneCall, Save } from "lucide-react";
import { toast } from "sonner";
import { BASE, api, errMsg } from "../../lib/api";
import { LEVELS, inr, publicImg, qty, range } from "../../lib/calc";
import { cn } from "../../lib/utils";
import { Chip, PrimaryButton, QuietButton, Segmented } from "../glass";
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "../ui/dialog";
import { FieldError, FieldLabel, Toggle } from "./Controls";

export const DISCLAIMER = "Indicative estimate — not a quotation. Final price after site measurement.";
const inputCls = "glass h-[52px] w-full rounded-2xl px-4 text-[15px] text-forest outline-none";

function LevelCard({ col, picked, onPick, readOnly }) {
  const on = col.key === picked;
  return (
    <article className={cn("relative flex snap-center flex-col overflow-hidden rounded-[30px] border bg-white/70 transition-[box-shadow,transform,border-color] duration-300",
      on ? "border-blush-edge shadow-[0_24px_60px_rgba(232,169,188,0.28)] lg:-translate-y-2" : "border-sand")} data-testid={`level-card-${col.key}`} aria-current={on || undefined}>
      <div className="grid grid-cols-3 gap-1 p-1.5">
        {(col.photos || []).slice(0, 3).map((p, i) => (
          <figure key={i} className={cn("relative overflow-hidden rounded-[22px] bg-paper-2", i === 0 ? "col-span-3 aspect-[16/10]" : "col-span-1 aspect-square", i === 2 && "col-span-2 aspect-[2/1]")} data-testid={`level-photo-${col.key}-${i}`}>
            <img src={publicImg(p.url)} alt={p.alt} loading="lazy" className="absolute inset-0 h-full w-full object-cover" />
            <figcaption className="absolute left-2 right-2 top-2"><span className="inline-block max-w-full truncate rounded-full bg-white/85 px-2 py-0.5 text-[10px] font-semibold text-forest backdrop-blur" data-testid={`photo-label-${col.key}-${i}`}>{p.label}</span></figcaption>
          </figure>))}
      </div>
      <div className="flex flex-1 flex-col gap-3 p-6">
        <div className="flex items-center justify-between gap-2">
          <span className="eyebrow">{col.theme} · {col.word}</span>
          {on && <Chip tone="brass" data-testid={`picked-chip-${col.key}`}><Check className="h-3 w-3" /> Your pick</Chip>}
        </div>
        <div className="font-serif text-[34px] leading-[1.05] text-forest sm:text-[40px]" data-testid={`level-total-${col.key}`}>{inr(col.total.low)}<span className="text-forest/40"> – </span><br className="hidden sm:block xl:hidden" />{inr(col.total.high)}</div>
        <div className="text-xs text-ink/50">Before factors {range(col.subtotal)}</div>
        {!readOnly && !on && <QuietButton onClick={() => onPick(col.key)} className="mt-auto" data-testid={`pick-level-${col.key}`}>Choose {col.theme}</QuietButton>}
      </div>
    </article>
  );
}

function Breakdown({ result }) {
  const [lvl, setLvl] = useState(result.picked === "mix" ? "minimal" : result.picked);
  const cols = [...result.levels, ...(result.mix ? [result.mix] : [])];
  const col = cols.find((c) => c.key === lvl) || cols[0];
  const f = [`× city ${result.city.name} ${(result.city.factor_pct / 100).toFixed(2)}`, `× (1 + ${result.contingency_pct}% contingency)`, result.gst ? `× 1.${result.gst_pct} GST` : null, "→ rounded to ₹1,000"].filter(Boolean).join(" ");
  return (
    <div className="space-y-4" data-testid="breakdown">
      <Segmented options={cols.map((c) => ({ value: c.key, label: c.label }))} value={col.key} onChange={setLvl} testid="breakdown-level" />
      <div className="overflow-x-auto rounded-3xl border border-sand bg-white/70">
        <table className="w-full min-w-[640px] text-sm">
          <thead className="bg-paper-2 text-left text-[11px] uppercase tracking-[0.14em] text-ink/55"><tr><th className="p-3">Item</th><th className="p-3">Quantity</th><th className="p-3">Rate</th><th className="p-3 text-right">Amount</th></tr></thead>
          <tbody>{col.lines.map((x, i) => (
            <tr key={i} className="border-t border-sand" data-testid={`breakdown-line-${x.key}${x.room ? `-${x.room.replace(/\s+/g, "-").toLowerCase()}` : ""}`}>
              <td className="p-3"><div className="font-semibold text-forest">{x.name}</div><div className="text-xs text-ink/50">{[x.room, x.group, x.level && result.mix ? LEVELS.find((l) => l.key === x.level)?.theme : null, x.scale ? `scaled × ${x.scale}` : null].filter(Boolean).join(" · ")}</div></td>
              <td className="p-3 font-mono text-[13px]" data-testid="line-qty">{qty(x.qty)} {x.unit}</td>
              <td className="p-3 font-mono text-[13px]">{inr(x.rate.low)}–{inr(x.rate.high)} / {x.unit}</td>
              <td className="p-3 text-right font-mono text-[13px]" data-testid="line-amount">{range(x.amount)}</td>
            </tr>))}
            <tr className="border-t-2 border-forest/20 font-semibold"><td className="p-3" colSpan={3}>Subtotal</td><td className="p-3 text-right font-mono" data-testid="breakdown-subtotal">{range(col.subtotal)}</td></tr>
            <tr><td className="p-3 text-xs text-ink/55" colSpan={3}>{f}</td><td className="p-3 text-right font-serif text-xl text-forest" data-testid="breakdown-total">{range(col.total)}</td></tr>
          </tbody>
        </table>
      </div>
    </div>
  );
}

function Lists({ result }) {
  return (
    <div className="grid gap-4 md:grid-cols-2">
      <div className="rounded-3xl border border-sky/50/70 bg-sky-tint/50 p-5" data-testid="included-list"><div className="eyebrow mb-3 text-ink">Included</div><ul className="space-y-1.5 text-sm">{result.included.map((x) => <li key={x} data-testid={`included-${x.toLowerCase().replace(/[^a-z]+/g, "-")}`}>• {x}</li>)}</ul></div>
      <div className="rounded-3xl border border-sand bg-paper-2/60 p-5" data-testid="not-included-list"><div className="eyebrow mb-3">Not included</div><ul className="space-y-1.5 text-sm text-ink/70">{result.not_included.map((x) => <li key={x} data-testid={`not-included-${x.toLowerCase().replace(/[^a-z]+/g, "-")}`}>• {x}</li>)}</ul></div>
    </div>
  );
}

export const Disclaimer = () => <p className="rounded-2xl border border-brass/25 bg-brass-tint px-4 py-3 text-sm font-semibold text-brass" data-testid="disclaimer">{DISCLAIMER}</p>;

export function ResultView({ result, onPick, readOnly }) {
  const [showBd, setShowBd] = useState(false);
  const rail = useRef(null);
  const [vis, setVis] = useState(result.picked);
  const go = (k) => { setVis(k); rail.current?.querySelector(`[data-testid="level-card-${k}"]`)?.scrollIntoView({ behavior: "smooth", inline: "center", block: "nearest" }); };
  return (
    <div className="space-y-8" data-testid="result-view">
      <div className="lg:hidden"><Segmented options={result.levels.map((c) => ({ value: c.key, label: c.theme }))} value={vis} onChange={go} testid="level-swipe" /></div>
      <div ref={rail} className="-mx-5 grid snap-x snap-mandatory auto-cols-[86%] grid-flow-col gap-4 overflow-x-auto px-5 pb-4 scrollbar-none lg:mx-0 lg:grid-flow-row lg:grid-cols-3 lg:overflow-visible lg:px-0" data-testid="level-columns">
        {result.levels.map((c) => <LevelCard key={c.key} col={c} picked={result.mix ? null : result.picked} onPick={onPick} readOnly={readOnly} />)}
      </div>
      {result.mix && <div className="glass flex flex-wrap items-center justify-between gap-4 rounded-[28px] p-6" data-testid="mix-card">
        <div><div className="eyebrow">Your mix · level per room</div><div className="mt-1 text-sm text-ink/60">{[...new Set(result.mix.lines.map((x) => `${x.room}: ${LEVELS.find((l) => l.key === x.level)?.theme}`))].join(" · ")}</div></div>
        <div className="font-serif text-4xl text-forest" data-testid="mix-total">{range(result.mix.total)}</div></div>}
      <Disclaimer />
      <Lists result={result} />
      <div><QuietButton onClick={() => setShowBd(!showBd)} data-testid="see-breakdown-btn">{showBd ? "Hide breakdown" : "See breakdown"}</QuietButton></div>
      {showBd && <Breakdown result={result} />}
    </div>
  );
}

export function Adjust({ inp, set, cities }) {
  return (
    <div className="glass grid gap-4 rounded-[28px] p-5 md:grid-cols-[1fr_1fr_1.3fr]" data-testid="adjust-bar">
      <div><FieldLabel htmlFor="city">City</FieldLabel><select id="city" className={inputCls} value={inp.city} onChange={(e) => set({ city: e.target.value })} data-testid="city-select">{cities.map((c) => <option key={c.key} value={c.key}>{c.name}</option>)}</select></div>
      <div className="self-end"><Toggle label="Include GST (18%)" checked={inp.gst} onChange={(v) => set({ gst: v })} testid="gst-toggle" /></div>
      <div><FieldLabel htmlFor="cont" hint={`${inp.contingency || 0} %`}>Contingency</FieldLabel>
        <input id="cont" type="range" min="0" max="20" step="1" value={inp.contingency || 0} onChange={(e) => set({ contingency: Number(e.target.value) })} className="h-[52px] w-full accent-[#1C6E9E]" data-testid="contingency-slider" aria-valuetext={`${inp.contingency || 0} percent`} /></div>
    </div>
  );
}

function Form({ fields, values, setValues, error }) {
  return <div className="space-y-4">{fields.map(([k, l, t]) => <div key={k}><FieldLabel htmlFor={`f-${k}`}>{l}</FieldLabel><input id={`f-${k}`} type={t || "text"} className={inputCls} value={values[k] || ""} onChange={(e) => setValues({ ...values, [k]: e.target.value })} data-testid={`form-${k}-input`} /></div>)}<FieldError testid="form-error">{error}</FieldError></div>;
}

export function Actions({ flow, inputs, result, staff, cities, revise }) {
  const nav = useNavigate();
  const [saved, setSaved] = useState(null);
  const [dlg, setDlg] = useState(null);
  const [v, setV] = useState({});
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [thanks, setThanks] = useState("");
  const [enqs, setEnqs] = useState([]);
  const sig = JSON.stringify(inputs);
  useEffect(() => { setSaved((s) => (s && s.sig !== sig ? null : s)); }, [sig]);
  const ensure = async () => {
    if (saved) return saved;
    const { data } = await api.post("/public/estimates", { flow, inputs }, { withCredentials: false });
    const s = { ...data, sig }; setSaved(s); return s;
  };
  const run = async (fn) => { setBusy(true); setError(""); try { await fn(); } catch (e) { setError(errMsg(e)); toast.error(errMsg(e)); } finally { setBusy(false); } };
  const link = saved && `${window.location.origin}/estimate/${saved.token}`;
  const open = (k) => { setV(k === "book" ? { city: cities.find((c) => c.key === inputs.city)?.name || "" } : {}); setError(""); setThanks(""); setDlg(k); if (k === "enquiry") api.get("/enquiries").then((r) => setEnqs(r.data.enquiries)).catch(() => setEnqs([])); };
  return (
    <div className="space-y-4" data-testid="result-actions">
      <div className="flex flex-wrap gap-3">
        {revise ? <PrimaryButton loading={busy} onClick={() => run(async () => { await api.put(`/estimates/${revise}`, { inputs }); toast.success("New revision saved"); nav(`/estimates/${revise}`); })} data-testid="save-revision-btn"><Save className="h-4 w-4" /> Save as new revision</PrimaryButton>
          : staff ? <PrimaryButton onClick={() => open("enquiry")} data-testid="save-to-enquiry-btn"><Save className="h-4 w-4" /> Save to enquiry</PrimaryButton>
          : <PrimaryButton onClick={() => run(ensure)} loading={busy && !dlg} data-testid="save-estimate-btn"><Save className="h-4 w-4" /> {saved ? "Saved" : "Save estimate"}</PrimaryButton>}
        <QuietButton onClick={() => run(async () => { const s = await ensure(); window.open(`${BASE}/api/public/estimates/${s.token}/pdf`, "_blank"); })} data-testid="download-pdf-btn"><Download className="h-4 w-4" /> Download PDF</QuietButton>
        {!staff && <QuietButton onClick={() => open("book")} data-testid="book-consultation-btn"><PhoneCall className="h-4 w-4" /> Book a free consultation</QuietButton>}
        <QuietButton onClick={() => open("send")} data-testid="send-estimate-btn"><Mail className="h-4 w-4" /> Send me this estimate</QuietButton>
      </div>
      {saved && <div className="glass flex flex-wrap items-center gap-3 rounded-2xl px-4 py-3" data-testid="saved-panel">
        <Chip tone="forest" data-testid="estimate-ref">{saved.ref}</Chip>
        <Link to={`/estimate/${saved.token}`} className="min-w-0 flex-1 truncate font-mono text-xs text-forest underline" data-testid="share-link">{link}</Link>
        <button type="button" onClick={() => { navigator.clipboard?.writeText(link); toast.success("Link copied"); }} className="flex h-11 w-11 items-center justify-center rounded-xl hover:bg-white" aria-label="Copy share link" data-testid="copy-link-btn"><Copy className="h-4 w-4" /></button>
      </div>}
      <Dialog open={!!dlg} onOpenChange={(o) => !o && setDlg(null)}>
        <DialogContent className="max-h-[92vh] max-w-lg overflow-y-auto border-0 bg-paper p-6 sm:p-8" data-testid={`dialog-${dlg}`}>
          {dlg === "book" && (thanks ? <><DialogTitle className="display text-3xl">Booked</DialogTitle><p className="text-lg text-forest" data-testid="thank-you-message">{thanks}</p></> : <>
            <DialogTitle className="display text-3xl">Book a free consultation</DialogTitle>
            <DialogDescription>A VV designer will walk you through this estimate. No obligation.</DialogDescription>
            <Form fields={[["name", "Your name"], ["phone", "Mobile number", "tel"], ["city", "City"]]} values={v} setValues={setV} error={error} />
            <PrimaryButton loading={busy} onClick={() => run(async () => { const s = await ensure(); const { data } = await api.post("/public/enquiries", { ...v, estimate_token: s.token }, { withCredentials: false }); setThanks(data.message); })} data-testid="book-submit-btn">Request a call</PrimaryButton></>)}
          {dlg === "send" && (thanks ? <><DialogTitle className="display text-3xl">On its way</DialogTitle><p className="text-forest" data-testid="send-confirmation">{thanks}</p></> : <>
            <DialogTitle className="display text-3xl">Send me this estimate</DialogTitle>
            <DialogDescription>We'll email a link to this saved estimate.</DialogDescription>
            <Form fields={[["email", "Email address", "email"]]} values={v} setValues={setV} error={error} />
            <PrimaryButton loading={busy} onClick={() => run(async () => { const s = await ensure(); const { data } = await api.post(`/public/estimates/${s.token}/send`, { email: v.email }, { withCredentials: false }); setThanks(data.message); })} data-testid="send-submit-btn">Send</PrimaryButton></>)}
          {dlg === "enquiry" && (thanks ? <><DialogTitle className="display text-3xl">Saved</DialogTitle><p className="text-forest" data-testid="staff-saved-message">{thanks}</p><Link to="/estimates" className="font-semibold text-brass underline">Open estimates</Link></> : <>
            <DialogTitle className="display text-3xl">Save to enquiry</DialogTitle>
            <DialogDescription>Link this estimate to an existing enquiry or create a new one.</DialogDescription>
            {enqs.length > 0 && <div><FieldLabel htmlFor="enq">Existing enquiry</FieldLabel><select id="enq" className={inputCls} value={v.enquiry_id || ""} onChange={(e) => setV({ ...v, enquiry_id: e.target.value })} data-testid="existing-enquiry-select"><option value="">New enquiry</option>{enqs.map((x) => <option key={x.id} value={x.id}>{x.name} · {x.phone} · {x.city}</option>)}</select></div>}
            {!v.enquiry_id && <Form fields={[["name", "Customer name"], ["phone", "Mobile number", "tel"], ["city", "City"]]} values={v} setValues={setV} error={error} />}
            {v.enquiry_id && <FieldError testid="form-error">{error}</FieldError>}
            <PrimaryButton loading={busy} onClick={() => run(async () => {
              const body = { flow, inputs, ...(v.enquiry_id ? { enquiry_id: v.enquiry_id } : { enquiry: { name: v.name || "", phone: v.phone || "", city: v.city || "" } }) };
              const { data } = await api.post("/estimates", body); setSaved({ ...data, sig }); setThanks(`${data.ref} saved and linked to the enquiry`);
            })} data-testid="staff-save-submit-btn">Save estimate</PrimaryButton></>)}
        </DialogContent>
      </Dialog>
    </div>
  );
}
