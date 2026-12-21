import { BASE as API_BASE } from "../../lib/api";
import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { toast } from "sonner";
import { ArrowLeft, ArrowRight, FileText, X } from "lucide-react";
import { api, errMsg } from "../../lib/api";

const KEY = "vv.tour";
const read = () => { try { return JSON.parse(localStorage.getItem(KEY)); } catch { return null; } };
const write = (t) => { if (t) localStorage.setItem(KEY, JSON.stringify(t)); else localStorage.removeItem(KEY); window.dispatchEvent(new Event("vv-tour")); };

async function goTo(step, t, nav) {
  if (step.chapter) {
    let sid = t.present;
    if (!sid) { sid = (await api.post(`/families/${t.family_id}/present`)).data.id; write({ ...read(), present: sid }); }
    await api.patch(`/present/${sid}`, { chapter: step.chapter });
    nav(`/present/${sid}`);
    window.dispatchEvent(new Event("vv-present-refresh"));
  } else nav(step.to);
}

export async function startTour(nav) {
  try {
    const d = (await api.get("/demo/tour")).data;
    if (!d.available) { toast.error(d.message); return; }
    const t = { steps: d.steps, family_id: d.family_id, i: 0 };
    write(t);
    await goTo(t.steps[0], t, nav);
  } catch (e) { toast.error(errMsg(e)); }
}

export function TourPanel() {
  const nav = useNavigate();
  const [t, setT] = useState(read);
  const [busy, setBusy] = useState(false);
  useEffect(() => { const f = () => setT(read()); window.addEventListener("vv-tour", f); return () => window.removeEventListener("vv-tour", f); }, []);
  if (!t?.steps?.length) return null;
  const s = t.steps[t.i];
  const move = async (d) => {
    const i = t.i + d;
    if (i < 0 || i >= t.steps.length) return;
    setBusy(true);
    const n = { ...read(), i };
    write(n);
    try { await goTo(n.steps[i], n, nav); } catch (e) { toast.error(errMsg(e)); } finally { setBusy(false); }
  };
  const pct = Math.round(((t.i + 1) / t.steps.length) * 100);
  return (
    <div className="fixed bottom-4 left-4 right-4 z-[60] mx-auto max-w-md rounded-[24px] border border-sand bg-white/95 p-4 shadow-[0_24px_60px_rgba(31,42,55,0.18)] backdrop-blur-xl sm:left-auto sm:right-6 sm:mx-0 sm:bottom-24" data-testid="tour-panel">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0"><div className="text-[10px] font-semibold uppercase tracking-[0.2em] text-[#17628D]" data-testid="tour-progress-label">Demo tour · step {t.i + 1} of {t.steps.length}</div>
          <div className="mt-1 font-serif text-2xl leading-tight text-ink" data-testid="tour-step-title">{s.title}</div>
          <p className="mt-1 text-sm text-ink/70" data-testid="tour-step-text">{s.text}</p></div>
        <button type="button" onClick={() => write(null)} aria-label="End tour" className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full hover:bg-paper" data-testid="tour-close"><X className="h-4 w-4" /></button>
      </div>
      <div className="mt-3 h-1.5 overflow-hidden rounded-full bg-paper-2" role="progressbar" aria-valuenow={pct} aria-valuemin={0} aria-valuemax={100} data-testid="tour-progress">
        <div className="h-full rounded-full bg-[#1C6E9E] transition-[width] duration-300" style={{ width: `${pct}%` }} /></div>
      {s.pdf && <a href={`${API_BASE}${s.pdf}`} target="_blank" rel="noopener noreferrer" className="mt-3 inline-flex items-center gap-1.5 text-sm font-semibold text-[#17628D] underline" data-testid="tour-open-pdf"><FileText className="h-4 w-4" />Open the Selection PDF</a>}
      <div className="mt-3 flex items-center justify-between gap-2">
        <button type="button" disabled={busy || t.i === 0} onClick={() => move(-1)} className="flex min-h-[44px] items-center gap-1.5 rounded-full border border-sand px-4 text-sm font-semibold text-ink disabled:opacity-40" data-testid="tour-back"><ArrowLeft className="h-4 w-4" />Back</button>
        {t.i < t.steps.length - 1
          ? <button type="button" disabled={busy} onClick={() => move(1)} className="flex min-h-[44px] items-center gap-1.5 rounded-full bg-[#1C6E9E] px-5 text-sm font-semibold text-white disabled:opacity-60" data-testid="tour-next">Next<ArrowRight className="h-4 w-4" /></button>
          : <button type="button" onClick={() => write(null)} className="min-h-[44px] rounded-full bg-[#1C6E9E] px-5 text-sm font-semibold text-white" data-testid="tour-finish">Finish tour</button>}
      </div>
    </div>
  );
}
