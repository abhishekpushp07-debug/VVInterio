import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Heart, Eye } from "lucide-react";
import { api, errMsg } from "../../lib/api";
import { PicImg } from "../id1/common";

// ID3.22 Owner report: views and hearts per design and per picture (Present + public website)
export function DesignAnalytics() {
  const [d, setD] = useState(null);
  const [err, setErr] = useState("");
  const [demo, setDemo] = useState(false);
  useEffect(() => { api.get("/designs/analytics", { params: { days: 30, include_demo: demo } }).then((r) => setD(r.data)).catch((e) => setErr(errMsg(e))); }, [demo]);
  if (err) return <p className="glass rounded-3xl p-6 text-sm text-ink/70" data-testid="analytics-error">{err}</p>;
  if (!d) return <div className="h-48 animate-pulse rounded-3xl bg-paper-2" />;
  const T = d.totals;
  return <section className="space-y-5" data-testid="design-analytics">
    <div className="flex flex-wrap gap-3 text-sm" data-testid="analytics-totals">
      {[["Design views", T.views], ["Picture views", T.picture_views], ["Public page views", T.public_views], ["Design loves", T.loves], ["Picture hearts", T.picture_hearts]].map(([l, v]) => (
        <div key={l} className="glass rounded-2xl px-4 py-3"><div className="font-serif text-3xl text-forest">{v}</div><div className="text-xs text-ink/60">{l}</div></div>))}
      <span className="self-end text-xs text-ink/50">since {d.since}</span>
      <label className="ml-auto flex items-center gap-1.5 self-end text-xs font-semibold text-ink/65"><input type="checkbox" checked={demo} onChange={(e) => setDemo(e.target.checked)} data-testid="analytics-include-demo" />Include DEMO data</label></div>
    {d.pictures.length > 0 && <div><h3 className="mb-2 font-serif text-xl text-forest">Most-loved pictures</h3>
      <div className="grid grid-cols-3 gap-2 sm:grid-cols-6 xl:grid-cols-8" data-testid="analytics-pictures">{d.pictures.map((x) => <Link key={x.picture_id} to={`/studio/designs/${x.code}`} className="block" data-testid={`analytics-pic-${x.picture_id}`}>
        <PicImg p={x.picture} size="thumb" className="aspect-square w-full rounded-xl" /><div className="mt-1 flex justify-between text-[11px] text-ink/65"><span>{x.code}</span><span className="inline-flex items-center gap-0.5"><Heart className="h-3 w-3" />{x.hearts} <Eye className="ml-1 h-3 w-3" />{x.views}</span></div></Link>)}</div></div>}
    <div className="overflow-x-auto rounded-3xl border border-sand bg-white/80"><table className="w-full min-w-[560px] text-sm" data-testid="analytics-table">
      <thead><tr className="text-left text-xs uppercase tracking-[0.12em] text-ink/50">{["Design", "Views", "Picture views", "Public", "Loves", "Picture hearts"].map((h) => <th key={h} className="px-3 py-2">{h}</th>)}</tr></thead>
      <tbody>{d.designs.length === 0 ? <tr><td colSpan={6} className="px-3 py-6 text-center text-ink/55" data-testid="analytics-empty">No views or hearts yet</td></tr> : d.designs.map((r) => <tr key={r.design_id} className="border-t border-sand/60" data-testid={`analytics-row-${r.code}`}>
        <td className="px-3 py-2"><Link to={`/studio/designs/${r.code}`} className="font-semibold text-forest hover:underline">{r.label}</Link> <span className="text-ink/55">{r.name}</span></td>
        <td className="px-3 py-2">{r.views}</td><td className="px-3 py-2">{r.picture_views}</td><td className="px-3 py-2">{r.public_views}</td><td className="px-3 py-2">{r.loves}</td><td className="px-3 py-2">{r.picture_hearts}</td></tr>)}</tbody></table></div>
  </section>;
}
