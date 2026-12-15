import { useCallback, useEffect, useState } from "react";
import { toast } from "sonner";
import { api, errMsg } from "../../lib/api";
import { useAuth } from "../../lib/auth";
import { LgBubbles, StatusPill, Toggle } from "../../components/kit";
import { PageHead, QuietButton, Stat } from "../../components/glass";

// FM2b REQ-942: this month's ₹, pictures made / passed, ₹ per passing picture, per flat type; Owner switch, model and cap
export default function Spend() {
  const { user } = useAuth();
  const own = user?.role === "Owner";
  const [d, setD] = useState(null);
  const [cap, setCap] = useState("");
  const load = useCallback(() => api.get("/fm2b/spend").then((r) => { setD(r.data); setCap(String(r.data.cap_inr)); }).catch((e) => toast.error(errMsg(e))), []);
  useEffect(() => { load(); }, [load]);
  const save = async (b) => { try { await api.put("/fm2b/settings", b); toast.success("Saved"); load(); } catch (e) { toast.error(errMsg(e)); } };
  if (!d) return <div className="p-8"><LgBubbles label="Loading spend" /></div>;
  return <div className="space-y-6" data-testid="fm2b-spend-page">
    <PageHead eyebrow={`Picture spend · ${d.env}`} title={`₹${Math.round(d.spent_inr)} of ₹${Math.round(d.cap_inr)} · ${d.month}`} testid="fm2b-spend-head" />
    {d.message && <StatusPill tone="amber" data-testid="fm2b-spend-reached">{d.message} — remaining options stay sketches</StatusPill>}
    <div className="grid gap-3 md:grid-cols-4">
      <Stat label="Pictures made" value={d.made} testid="fm2b-stat-made" />
      <Stat label="Passed the judge" value={`${d.passed}${d.pass_rate != null ? ` · ${d.pass_rate}%` : ""}`} testid="fm2b-stat-passed" />
      <Stat label="₹ per passing picture" value={d.per_pass_inr != null ? `₹${d.per_pass_inr}` : "—"} testid="fm2b-stat-per-pass" />
      <Stat label="Model" value={d.models[d.model]} testid="fm2b-stat-model" />
    </div>
    {own && <div className="glass flex flex-wrap items-center gap-4 rounded-[22px] p-5" data-testid="fm2b-owner-settings">
      <span className="flex items-center gap-2 text-sm font-semibold text-ink/75"><Toggle checked={d.auto_fill} onChange={(v) => save({ auto_fill: v })} label="Auto-fill pictures" testid="fm2b-autofill-toggle" />Auto-fill pictures</span>
      <label className="flex items-center gap-2 text-sm text-ink/70">Monthly cap ₹<input value={cap} onChange={(e) => setCap(e.target.value)} className="glass w-28 rounded-full px-3 py-1.5" data-testid="fm2b-cap-input" /></label>
      <QuietButton onClick={() => save({ cap_inr: Number(cap) })} data-testid="fm2b-cap-save">Save cap</QuietButton>
      <select value={d.model} onChange={(e) => save({ model: e.target.value })} className="glass rounded-full px-3 py-2 text-sm" data-testid="fm2b-model-select">
        {Object.entries(d.models).map(([k, v]) => <option key={k} value={k} disabled={k.startsWith("own:") && !d.own_key}>{v}{k.startsWith("own:") && !d.own_key ? " (save OPENAI_API_KEY first)" : ""}</option>)}
      </select>
    </div>}
    <div className="glass overflow-x-auto rounded-[22px] p-5"><table className="w-full text-sm" data-testid="fm2b-spend-table">
      <thead><tr className="text-left text-xs uppercase tracking-[0.12em] text-ink/50"><th className="py-2">Flat type</th><th>₹</th><th>Made</th><th>Passed</th><th>₹ / pass</th></tr></thead>
      <tbody>{d.flat_types.map((x) => <tr key={x.flat_type} className="border-t border-ink/10" data-testid={`fm2b-spend-row-${x.flat_type}`}>
        <td className="py-2 font-semibold text-ink">{x.flat_type}</td><td>₹{x.inr}</td><td>{x.made}</td><td>{x.passed}</td><td>{x.per_pass != null ? `₹${x.per_pass}` : "—"}</td></tr>)}</tbody>
    </table></div>
  </div>;
}
