import { useEffect, useState } from "react";
import { Link, useParams, useSearchParams } from "react-router-dom";
import { ArrowLeft, ArrowRight } from "lucide-react";
import { api } from "../../lib/api";
import { FLOWS, PATH_FLOW, inr, qty, range, useQuote, useSavedInputs } from "../../lib/calc";
import { cn } from "../../lib/utils";
import { PrimaryButton, QuietButton } from "../../components/glass";
import { kitchenSteps } from "../../components/calc/KitchenSteps";
import { ceilingSteps, livingSteps, wardrobeSteps } from "../../components/calc/RoomSteps";
import { allOff, fullHomeSteps } from "../../components/calc/FullHomeSteps";
import { Actions, Adjust, ResultView } from "../../components/calc/Results";

const STEPS = { kitchen: kitchenSteps, wardrobe: wardrobeSteps, living: livingSteps, ceiling: ceilingSteps, full_home: fullHomeSteps };
const QLABEL = { base_run_rft: ["Base run", "rft"], wall_run_rft: ["Wall run", "rft"], corners: ["Corners", ""], island_rft: ["Island", "rft"], shutter: ["Shutter area", "sq ft"], walkin: ["Walk-in area", "sq ft"], loft: ["Loft area", "sq ft"], area_sqft: ["Ceiling area", "sq ft"], carpet_sqft: ["Carpet area", "sq ft"], tv: ["TV unit", "sq ft"], ceiling: ["Ceiling area", "sq ft"], paint: ["Paint area", "sq ft"], crockery: ["Crockery unit", "sq ft"], shoe: ["Shoe unit", "sq ft"], panelling: ["Panelling", "sq ft"] };

function Summary({ q, flow, staff }) {
  const r = q.result;
  const pk = r && (r.levels.find((c) => c.key === r.picked) || r.levels[1]);
  const quants = r ? Object.entries(r.quantities || {}).filter(([k]) => QLABEL[k]) : [];
  return (
    <aside className="glass sticky top-6 space-y-5 rounded-[30px] p-6" data-testid="live-summary" data-ms={q.ms ?? ""} aria-live="polite">
      <div className="eyebrow">Live estimate · {FLOWS[flow].name}</div>
      {q.error ? <div className="rounded-2xl bg-red-50 px-4 py-3 text-sm font-medium text-red-800" data-testid="summary-error">{q.error}</div> : pk ? <>
        <div><div className="text-xs font-semibold text-ink/55">{pk.label}{r.mix ? " · uniform" : ""}</div>
          <div className="font-serif text-[34px] leading-tight text-forest" data-testid="summary-total">{inr(pk.total.low)} – {inr(pk.total.high)}</div></div>
        <div className="space-y-1.5 border-t border-sand pt-4">{r.levels.map((c) => (
          <div key={c.key} className={cn("flex justify-between gap-3 text-sm", c.key === r.picked ? "font-semibold text-forest" : "text-ink/60")} data-testid={`summary-level-${c.key}`}><span>{c.theme}</span><span className="font-mono text-[13px]">{range(c.total)}</span></div>))}
          {r.mix && <div className="flex justify-between gap-3 text-sm font-semibold text-brass" data-testid="summary-mix"><span>Your mix</span><span className="font-mono text-[13px]">{range(r.mix.total)}</span></div>}</div>
        {quants.length > 0 && <dl className="grid grid-cols-2 gap-3 border-t border-sand pt-4">{quants.map(([k, val]) => (
          <div key={k} data-testid={`summary-q-${k}`}><dt className="text-[11px] uppercase tracking-[0.14em] text-ink/45">{QLABEL[k][0]}</dt><dd className="font-serif text-xl text-forest">{qty(val)} {QLABEL[k][1]}</dd></div>))}</dl>}
      </> : <div className="h-24 animate-pulse rounded-2xl bg-paper-2" />}
      <p className="text-[11px] leading-relaxed text-ink/45">Indicative estimate — not a quotation. Final price after site measurement.{staff ? "" : " No phone number needed to see it."}</p>
    </aside>
  );
}

export default function Flow({ staff = false }) {
  const { flow: path } = useParams();
  const [sp] = useSearchParams();
  const revise = staff ? sp.get("revise") : null;
  const flow = PATH_FLOW[path];
  const [inp, setInp] = useSavedInputs(flow, staff, revise);
  const steps = STEPS[flow];
  const [step, setStep] = useState(0);
  const [cities, setCities] = useState([]);
  const q = useQuote(flow, inp);
  const [banner, setBanner] = useState(null);
  useEffect(() => { api.get("/public/hub", { withCredentials: false }).then((r) => setCities(r.data.cities)); if (staff) api.get("/rates").then((r) => setBanner(r.data.banner)); }, [staff]);
  useEffect(() => { window.scrollTo({ top: 0, behavior: "smooth" }); }, [step]);
  const set = (p) => setInp((s) => ({ ...s, ...p }));
  const last = step === steps.length;
  const blocked = !!q.error || (flow === "full_home" && allOff(inp));
  const S = steps[step]?.C;
  const base = staff ? "/calculator" : "/price-calculator";
  return (
    <div className="space-y-10" data-testid={`flow-${flow}`}>
      <div className="flex flex-wrap items-end justify-between gap-6">
        <div>
          <Link to={base} className="mb-4 inline-flex min-h-[44px] items-center gap-2 text-sm font-semibold text-forest/65 hover:text-forest" data-testid="back-to-hub"><ArrowLeft className="h-4 w-4" /> All calculators</Link>
          <div className="eyebrow">Price calculator</div>
          <h1 className="font-serif text-4xl font-medium tracking-tight text-forest sm:text-5xl lg:text-6xl">{FLOWS[flow].name}</h1>
        </div>
        <ol className="flex w-full flex-wrap gap-2 sm:w-auto" aria-label="Steps" data-testid="step-progress">
          {[...steps.map((s) => s.title), "Estimate"].map((t, i) => (
            <li key={t}><button type="button" disabled={i > step && blocked} onClick={() => setStep(i)} aria-current={i === step ? "step" : undefined} data-testid={`step-${i + 1}`}
              className={cn("flex min-h-[44px] items-center gap-2 rounded-full border px-3 text-xs font-semibold transition-colors", i === step ? "border-blush-edge bg-blush text-ink" : i < step ? "border-brass/40 bg-brass-tint text-brass" : "border-sand text-ink/50")}>
              <span className="flex h-5 w-5 items-center justify-center rounded-full bg-white/25 font-mono text-[10px]">{i + 1}</span>{t}</button></li>))}
        </ol>
      </div>
      {banner && <div className="rounded-2xl border border-brass/30 bg-brass-tint px-5 py-3 text-sm font-semibold text-brass" data-testid="staff-starter-banner">{banner}</div>}
      {revise && <div className="rounded-2xl border border-forest/20 bg-white/70 px-5 py-3 text-sm font-semibold text-forest" data-testid="revise-banner">Editing a saved estimate — saving creates a new revision on the current rate book.</div>}
      <div className="h-1 overflow-hidden rounded-full bg-sand/60"><div className="h-full rounded-full bg-brass transition-[width] duration-500" style={{ width: `${(step / steps.length) * 100}%` }} data-testid="progress-bar" /></div>
      {!last ? (
        <div className="grid gap-10 lg:grid-cols-[minmax(0,1fr)_380px]">
          <div className="min-w-0 space-y-10">
            <S inp={inp} set={set} error={q.error} field={q.field} />
            <div className="sticky bottom-3 z-10 flex gap-3 rounded-3xl bg-paper/80 p-2 backdrop-blur-md lg:static lg:bg-transparent lg:p-0">
              {step > 0 && <QuietButton onClick={() => setStep(step - 1)} data-testid="step-back-btn"><ArrowLeft className="h-4 w-4" /> Back</QuietButton>}
              <PrimaryButton className="flex-1 sm:flex-none" disabled={blocked} onClick={() => setStep(step + 1)} data-testid={step === steps.length - 1 ? "see-estimate-btn" : "step-next-btn"}>
                {step === steps.length - 1 ? "See my estimate" : "Next"} <ArrowRight className="h-4 w-4" /></PrimaryButton>
            </div>
          </div>
          <Summary q={q} flow={flow} staff={staff} />
        </div>
      ) : (
        <div className="space-y-8">
          <Adjust inp={inp} set={set} cities={cities} />
          {q.error ? <div className="rounded-2xl bg-red-50 px-4 py-3 text-red-800" data-testid="result-error">{q.error}</div>
            : q.result && q.for === inp ? <><ResultView result={q.result} onPick={(k) => set({ level: k, core: "", finish: "" })} />
              <Actions flow={flow} inputs={inp} result={q.result} staff={staff} cities={cities} revise={revise} /></> : <div className="h-96 animate-pulse rounded-[30px] bg-paper-2" />}
          <QuietButton onClick={() => setStep(step - 1)} data-testid="edit-inputs-btn"><ArrowLeft className="h-4 w-4" /> Change my inputs</QuietButton>
        </div>
      )}
    </div>
  );
}
