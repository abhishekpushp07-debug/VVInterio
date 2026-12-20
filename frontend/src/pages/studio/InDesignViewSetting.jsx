import { useEffect, useState } from "react";
import { toast } from "sonner";
import { api, errMsg } from "../../lib/api";

// IND2 — Studio → Settings → InDesign view (Owner): classic mood boards (default) or the card grid. Nothing is deleted either way.
const OPTS = [["classic", "Classic mood boards"], ["cards", "Card grid"]];

export function InDesignViewSetting() {
  const [d, setD] = useState(null);
  useEffect(() => { api.get("/studio/settings/indesign-view").then((r) => setD(r.data)).catch(() => setD(null)); }, []);
  if (!d) return null;
  const set = (view) => api.put("/studio/settings/indesign-view", { view }).then(() => { setD({ ...d, view }); toast.success(`InDesign view: ${OPTS.find((o) => o[0] === view)[1]}`); }).catch((e) => toast.error(errMsg(e)));
  return <section className="glass mb-8 rounded-2xl px-5 py-4" data-testid="indesign-view-setting">
    <div className="flex flex-wrap items-center gap-3">
      <div className="min-w-0 flex-1"><p className="text-sm font-semibold">InDesign view</p><p className="text-xs text-ink/55">What Present shows in InDesign for every family.</p></div>
      <div role="radiogroup" className="flex gap-1 rounded-full bg-ink/5 p-1" data-testid="indesign-view-radios">{OPTS.map(([k, label]) => <button key={k} type="button" role="radio" aria-checked={d.view === k} disabled={!d.can_edit} onClick={() => set(k)}
        className={`min-h-[44px] rounded-full px-4 text-sm font-semibold transition-colors ${d.view === k ? "bg-ink text-white" : "text-ink/70 hover:bg-white/70"}`} data-testid={`indesign-view-${k}`}>{label}</button>)}</div>
    </div>
    <OldTabs />
  </section>;
}

// VB1 — InDesign shows only "Vibe Board"; the Owner can bring back Designs / Inspiration / Home Vibe / Room by Room / Colours (hidden, never deleted).
function OldTabs() {
  const [d, setD] = useState(null);
  useEffect(() => { api.get("/vb1/settings").then((r) => setD(r.data)).catch(() => setD(null)); }, []);
  if (!d) return null;
  const set = (on) => api.patch("/vb1/settings", { legacy_tabs: on }).then(() => { setD({ ...d, legacy_tabs: on }); toast.success(on ? "Old InDesign sub-tabs are back" : "InDesign shows only Vibe Board"); }).catch((e) => toast.error(errMsg(e)));
  return <div className="mt-4 flex flex-wrap items-center gap-3 border-t border-ink/10 pt-4" data-testid="vb1-legacy-setting">
    <div className="min-w-0 flex-1"><p className="text-sm font-semibold">Old InDesign sub-tabs</p><p className="text-xs text-ink/55">Designs, Home Vibe and Room by Room are hidden behind Vibe Board. Earlier hearts on them still count.</p></div>
    <div role="radiogroup" className="flex gap-1 rounded-full bg-ink/5 p-1">{[[false, "Hidden"], [true, "Shown"]].map(([k, label]) => <button key={label} type="button" role="radio" aria-checked={d.legacy_tabs === k} disabled={!d.can_edit} onClick={() => set(k)}
      className={`min-h-[44px] rounded-full px-4 text-sm font-semibold transition-colors ${d.legacy_tabs === k ? "bg-ink text-white" : "text-ink/70 hover:bg-white/70"}`} data-testid={`vb1-legacy-${label.toLowerCase()}`}>{label}</button>)}</div>
  </div>;
}
