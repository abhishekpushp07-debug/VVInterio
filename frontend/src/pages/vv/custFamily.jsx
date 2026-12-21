import { useCallback, useEffect, useState } from "react";
import { ChevronDown } from "lucide-react";
import { useAuth } from "../../lib/auth";
import { api } from "../../lib/api";
import { AgreementSection, PaymentsSection, useMoney } from "../../components/cus/Money";
import { QuotationSection } from "../../components/cus/Quotation";
import { Documents, Measurements, TimelineNote } from "../../components/cus/ProfileSections";

// VVC3: the Families profile's own sections, on the SAME family record, inside the VV profile — same components, same role gates.
const phone = () => typeof window !== "undefined" && window.matchMedia("(max-width: 767px)").matches;

export function Fold({ id, n, title, long = false, children }) {  // REQ: long sections collapse on phones (tap the heading to open)
  const [open, setOpen] = useState(() => !(long && phone()));
  return <section id={`vv-sec-${id}`} className="min-w-0 scroll-mt-24 space-y-4" data-testid={`vv-sec-${id}`}>
    <button type="button" onClick={() => setOpen(!open)} aria-expanded={open} className="flex w-full min-h-[44px] items-baseline gap-3 text-left" data-testid={`vv-sec-${id}-toggle`}>
      <span className="text-xs font-semibold tabular-nums text-ink/40">{String(n).padStart(2, "0")}</span>
      <h2 className="display min-w-0 flex-1 text-2xl text-ink md:text-3xl">{title}</h2>
      <ChevronDown className={`h-5 w-5 shrink-0 text-ink/45 transition-transform md:hidden ${open ? "rotate-180" : ""}`} /></button>
    {open && <div className="min-w-0 space-y-4">{children}</div>}
  </section>;
}

export function useFamilyRecord(fid) {
  const { user } = useAuth();
  const [f, setF] = useState(null);
  const [homes, setHomes] = useState([]);
  const load = useCallback(() => api.get(`/families/${fid}`).then((r) => setF(r.data)).catch(() => {}), [fid]);
  const loadHomes = useCallback(() => api.get(`/cus/families/${fid}/homes`).then((r) => setHomes(r.data.homes)).catch(() => {}), [fid]);
  const reload = useCallback(() => { load(); loadHomes(); }, [load, loadHomes]);
  useEffect(() => { reload(); }, [reload]);
  return { user, f, homes, load, reload, money: ["Owner", "Consultant"].includes(user?.role), quote: ["Owner", "Consultant", "Estimator"].includes(user?.role) };
}

export function MeasureFold({ n, fam }) {
  return <Fold id="measure" n={n} title="Measurement" long><Measurements fid={fam.f?.id} homes={fam.homes} reloadHomes={fam.reload} canFlat={["Owner", "Designer"].includes(fam.user?.role)} me={fam.user?.name} /></Fold>;
}

export function QuoteFold({ n, fam, onChange }) {
  return fam.quote ? <Fold id="quotation" n={n} title="Quotation" long><QuotationSection fid={fam.f.id} role={fam.user?.role} onChange={onChange} /></Fold> : null;
}

export function MoneyFolds({ n, fam, onDocs }) {  // CUS2: Owner + Consultants only (as on the Families profile)
  const money = useMoney(fam.f.id, fam.load);
  return <><Fold id="payments" n={n} title="Deal & payments" long><PaymentsSection money={money} fid={fam.f.id} homes={fam.homes} me={fam.user?.name} /></Fold>
    <Fold id="agreement" n={n + 1} title="Agreement" long><AgreementSection money={money} fid={fam.f.id} onDocs={onDocs} /></Fold></>;
}

export function DocsFold({ n, fam, docsKey, children }) {
  return <Fold id="docs" n={n} title="Documents & VV files" long><Documents key={docsKey} fid={fam.f.id} />{children}</Fold>;
}

export function TimelineFold({ n, fam }) {
  return <Fold id="timeline" n={n} title="Timeline" long><TimelineNote fid={fam.f.id} onDone={fam.load} />
    <div className="space-y-2" data-testid="vv-family-timeline">{[...(fam.f.timeline || [])].reverse().map((t, i) => <div key={i} className="flex min-w-0 gap-3 text-sm"><span className="w-28 shrink-0 text-xs text-ink/50 sm:w-44">{t.ist}</span><span className="min-w-0 break-words text-ink/80"><b>{t.actor}</b> · {t.text}</span></div>)}</div></Fold>;
}
