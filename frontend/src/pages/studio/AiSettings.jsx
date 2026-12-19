import { useCallback, useEffect, useState } from "react";
import { toast } from "sonner";
import { api, errMsg } from "../../lib/api";
import { PageHead } from "../../components/glass";
import { InDesignViewSetting } from "./InDesignViewSetting";

// FIX1 — Studio → Settings → AI (Owner): every paid AI feature with its switch, cap, spend this month and the last 20 calls.
const money = (v, u) => (u === "$" ? `$${Number(v || 0).toFixed(2)}` : `₹${Number(v || 0).toFixed(0)}`);

export default function AiSettings() {
  const [d, setD] = useState(null);
  const [err, setErr] = useState(null);
  const load = useCallback(() => api.get("/paid-ai/overview").then((r) => setD(r.data)).catch((e) => setErr(errMsg(e))), []);
  useEffect(() => { load(); }, [load]);
  const flip = (f) => api.patch("/paid-ai", { [f.key]: !f.on }).then(() => { toast.success(`${f.label}: ${f.on ? "off" : "on"}`); load(); }).catch((e) => toast.error(errMsg(e)));
  if (err) return <p className="glass rounded-2xl p-6 text-sm" data-testid="ai-settings-error">{err}</p>;
  if (!d) return null;
  return <div data-testid="ai-settings">
    <PageHead eyebrow="Studio · Settings" title="AI" testid="ai-settings-title"><span className="text-sm text-ink/60">Paid AI runs only when its switch is on.</span></PageHead>
    <InDesignViewSetting />
    <div className="glass overflow-hidden rounded-2xl" data-testid="ai-features">
      {d.features.map((f) => <div key={f.key} className="flex flex-wrap items-center gap-3 border-b border-ink/5 px-5 py-3 text-sm" data-testid={`ai-feature-${f.key}`}>
        <span className="min-w-0 flex-1 font-medium">{f.label}</span>
        <span className="w-32 text-right tabular-nums text-ink/70" data-testid={`ai-month-${f.key}`}>{money(f.month_inr, "₹")}{f.month_usd ? ` + ${money(f.month_usd, "$")}` : ""} this month</span>
        <span className="w-24 text-right text-ink/55" data-testid={`ai-cap-${f.key}`}>{f.cap ? `cap ${money(f.cap, f.unit)}` : "—"}</span>
        <button onClick={() => flip(f)} role="switch" aria-checked={f.on} className={`min-h-[36px] w-20 rounded-full text-xs font-semibold ${f.on ? "bg-emerald-800 text-white" : "bg-ink/10 text-ink/70"}`} data-testid={`ai-switch-${f.key}`}>{f.on ? "On" : "Off"}</button>
      </div>)}
    </div>
    <h2 className="mb-3 mt-8 text-base font-semibold">Last 20 calls</h2>
    <div className="glass overflow-hidden rounded-2xl text-xs" data-testid="ai-last">
      {d.last.map((c, i) => <div key={i} className="grid grid-cols-[150px_110px_1fr_70px_80px] gap-2 border-b border-ink/5 px-4 py-2" data-testid={`ai-call-${i}`}>
        <span className="text-ink/60">{(c.at || "").slice(0, 16).replace("T", " ")}</span><span className="font-semibold">{c.feature}</span>
        <span className="truncate text-ink/60" title={c.error || ""}>{c.model || c.kind}{c.error ? ` · ${c.error}` : ""}</span>
        <span className={c.result === "failed" ? "font-semibold text-red-700" : c.result === "test" ? "text-ink/50" : "text-emerald-800"}>{c.result}</span>
        <span className="text-right tabular-nums">{money(c.cost, c.unit)}</span></div>)}
      {!d.last.length && <p className="p-4 text-ink/50">No AI calls yet.</p>}
    </div>
  </div>;
}
