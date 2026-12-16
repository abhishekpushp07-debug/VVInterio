import { useEffect, useState } from "react";
import { GitCompareArrows } from "lucide-react";
import { api, errMsg } from "../../lib/api";
import { inr } from "./Money";

// POL1 P1.1: line-by-line differences between two versions of one quotation
const TAG = { added: "bg-emerald-100 text-emerald-900", removed: "bg-rose-100 text-rose-900", changed: "bg-amber-100 text-amber-900" };
const LABEL = { added: "Added", removed: "Removed", changed: "Changed" };
const signed = (p) => `${p > 0 ? "+" : p < 0 ? "−" : ""}${inr(Math.abs(p))}`;

function Row({ r }) {
  const qty = r.change === "changed" && r.fields.includes("qty") ? `${r.qty_old} → ${r.qty_new}` : r.qty_new ?? r.qty_old;
  const rate = r.change === "changed" && r.fields.includes("rate") ? `${inr(r.rate_old)} → ${inr(r.rate_new)}` : inr(r.rate_new ?? r.rate_old);
  return <tr className="border-t border-ink/5 align-top" data-testid={`compare-line-${r.id}`}>
    <td className="py-2 pr-2"><span className={`mr-2 rounded-full px-2 py-0.5 text-[11px] font-semibold ${TAG[r.change]}`} data-testid={`compare-change-${r.id}`}>{LABEL[r.change]}</span>
      <span className="font-semibold">{r.item}</span><div className="text-xs text-ink/60">{r.room}{r.reason ? ` · ${r.reason}` : ""}</div></td>
    <td className="py-2 pr-2 text-right tabular-nums" data-testid={`compare-qty-${r.id}`}>{qty}</td>
    <td className="py-2 pr-2 text-right tabular-nums" data-testid={`compare-rate-${r.id}`}>{rate}</td>
    <td className="py-2 text-right font-semibold tabular-nums" data-testid={`compare-diff-${r.id}`}>{signed(r.diff)}</td></tr>;
}

export function QuoteCompare({ versions, cur }) {
  const others = versions.filter((x) => x.id !== cur.id);
  const [with_, setWith] = useState(others[0]?.id || "");
  const [d, setD] = useState(null);
  useEffect(() => { setWith((w) => (others.some((x) => x.id === w) ? w : others[0]?.id || "")); }, [cur.id]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => { if (with_) api.get(`/quotations/${cur.id}/compare/${with_}`).then((r) => setD(r.data)).catch((e) => setD({ error: errMsg(e) })); }, [cur.id, cur.total, with_]);
  if (!others.length) return null;
  return <details className="rounded-2xl bg-white/50 p-4" data-testid="quote-compare">
    <summary className="flex min-h-[44px] cursor-pointer items-center gap-2 font-semibold"><GitCompareArrows className="h-4 w-4" />Compare versions</summary>
    <div className="mt-3 space-y-3">
      <label className="flex flex-wrap items-center gap-2 text-sm">v{cur.version} with
        <select value={with_} onChange={(e) => setWith(e.target.value)} className="min-h-[44px] rounded-xl border border-white/70 bg-white/70 px-3" data-testid="quote-compare-with">
          {others.map((x) => <option key={x.id} value={x.id}>v{x.version} · {x.status === "sent" ? "Sent" : "Draft"}</option>)}</select></label>
      {d?.error && <p className="text-sm text-rose-700" data-testid="quote-compare-error">{d.error}</p>}
      {d && !d.error && <>
        <p className="text-sm text-ink/70" data-testid="quote-compare-summary">v{d.from.version} → v{d.to.version}: {d.summary.added} added · {d.summary.removed} removed · {d.summary.qty_changed} quantity · {d.summary.rate_changed} rate · {d.same} unchanged</p>
        {d.lines.length ? <div className="overflow-x-auto"><table className="w-full min-w-[560px] text-sm"><thead><tr className="text-left text-[11px] uppercase tracking-[0.14em] text-ink/60"><th className="py-2">Line</th><th className="py-2 text-right">Quantity</th><th className="py-2 text-right">Rate</th><th className="py-2 text-right">Change</th></tr></thead>
          <tbody>{d.lines.map((r) => <Row key={`${r.change}-${r.id}`} r={r} />)}</tbody></table></div> : <p className="text-sm text-ink/60" data-testid="quote-compare-none">No line differences.</p>}
        <div className="ml-auto max-w-sm space-y-1 text-sm">{["subtotal", "discount", "gst", "total"].map((k) => <div key={k} className={`flex justify-between gap-4 ${k === "total" ? "border-t border-ink/10 pt-1 font-semibold" : ""}`} data-testid={`quote-compare-${k}`}>
          <span className="capitalize text-ink/70">{k === "gst" ? "GST" : k}</span><span className="tabular-nums">{inr(d.totals[k].old)} → {inr(d.totals[k].new)} ({signed(d.totals[k].diff)})</span></div>)}</div>
      </>}
    </div></details>;
}
