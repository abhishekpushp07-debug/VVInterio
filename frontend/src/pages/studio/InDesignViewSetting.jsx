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
      <div role="radiogroup" className="flex gap-1 rounded-full bg-ink/5 p-1">{OPTS.map(([k, label]) => <button key={k} type="button" role="radio" aria-checked={d.view === k} disabled={!d.can_edit} onClick={() => set(k)}
        className={`min-h-[44px] rounded-full px-4 text-sm font-semibold transition-colors ${d.view === k ? "bg-ink text-white" : "text-ink/70 hover:bg-white/70"}`} data-testid={`indesign-view-${k}`}>{label}</button>)}</div>
    </div>
  </section>;
}
