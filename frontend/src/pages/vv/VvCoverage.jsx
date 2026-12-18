import { useEffect, useState } from "react";
import { api, errMsg } from "../../lib/api";
import { VvShell } from "./kit";

// PRE4 REQ-1915/1916 — Owner: "Nothing wasted" — per tower and model: total assets, used by flats, shown in Inspirational. Read-only.
export default function VvCoverage() {
  const [d, setD] = useState(null);
  const [err, setErr] = useState(null);
  const [tests, setTests] = useState(false);
  useEffect(() => { api.get("/vv/coverage", { params: { include_tests: tests || undefined } }).then((r) => setD(r.data)).catch((e) => setErr(errMsg(e))); }, [tests]);
  if (err) return <p className="glass rounded-[22px] p-6 text-ink/70" data-testid="vv-coverage-denied">{err}</p>;
  return <VvShell title="Coverage" sub="Nothing wasted — every tower and model's pictures, and where they show" back="/vv" testid="vv-coverage">
    <label className="mb-4 flex min-h-[44px] w-fit cursor-pointer items-center gap-2 text-sm text-ink/65" data-testid="vv-coverage-tests">
      <input type="checkbox" checked={tests} onChange={(e) => setTests(e.target.checked)} className="h-4 w-4 accent-ink" />Include test projects</label>
    {!d ? <div className="h-40 animate-pulse rounded-3xl bg-white/40" /> : <div className="glass overflow-x-auto rounded-[22px] p-4">
      <table className="w-full min-w-[560px] text-sm" data-testid="vv-coverage-table">
        <thead><tr className="text-left text-[11px] uppercase tracking-[0.12em] text-ink/45"><th className="py-2 pr-3">Project</th><th className="pr-3">Tower</th><th className="pr-3">Model</th>
          <th className="pr-3 text-right">Total</th><th className="pr-3 text-right">Used by flats</th><th className="text-right">Shown in Inspirational</th></tr></thead>
        <tbody>{d.rows.map((r, i) => <tr key={i} className="border-t border-ink/10" data-testid={`vv-coverage-row-${i}`}><td className="py-2.5 pr-3">{r.project || "—"}</td><td className="pr-3">{r.tower || "—"}</td>
          <td className="pr-3">{r.model}</td><td className="pr-3 text-right tabular-nums">{r.total}</td><td className="pr-3 text-right tabular-nums">{r.used_by_flats}</td><td className="text-right tabular-nums">{r.shown_in_inspirational}</td></tr>)}
          {!d.rows.length && <tr><td colSpan={6} className="py-6 text-ink/55" data-testid="vv-coverage-empty">No pictures yet.</td></tr>}</tbody>
        <tfoot><tr className="border-t-2 border-ink/20 font-semibold" data-testid="vv-coverage-totals"><td className="py-2.5" colSpan={3}>All</td><td className="pr-3 text-right">{d.totals.total}</td>
          <td className="pr-3 text-right">{d.totals.used_by_flats}</td><td className="text-right">{d.totals.shown_in_inspirational}</td></tr></tfoot>
      </table></div>}
  </VvShell>;
}
