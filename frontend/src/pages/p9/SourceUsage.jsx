import { useEffect, useState } from "react";
import { toast } from "sonner";
import { api, errMsg } from "../../lib/api";
import { PageHead } from "../../components/glass";
import { StatusPill } from "../../components/kit";

export default function SourceUsage() {
  const [d, setD] = useState(null);
  const [t, setT] = useState(null);
  const [denied, setDenied] = useState(false);
  useEffect(() => {
    api.get("/research/usage").then((r) => setD(r.data)).catch((e) => { if (e?.response?.status === 403) setDenied(true); else toast.error(errMsg(e)); });
    api.get("/research/tree").then((r) => setT(r.data)).catch(() => {});
  }, []);
  if (denied) return <div className="glass rounded-[26px] p-8 text-ink/70" data-testid="usage-owner-only">The source data usage report is for the owner only.</div>;
  if (!d) return <div className="h-96 animate-pulse rounded-[30px] bg-paper-2" data-testid="usage-loading" />;
  return <div className="space-y-6" data-testid="source-usage-page">
    <PageHead eyebrow="Owner · Build data" title="Source data usage" testid="usage-head">Every top-level section of the owner's build data — where it is used, or why it is parked.</PageHead>
    <div className="flex flex-wrap gap-2 text-sm"><StatusPill tone="sky" data-testid="usage-used-count">{d.used} used</StatusPill><StatusPill tone="pink" data-testid="usage-parked-count">{d.parked} parked</StatusPill>
      <StatusPill tone={d.blanks.length ? "pink" : "sky"} data-testid="usage-blank-count">{d.blanks.length} blank</StatusPill>
      {t && <span className="text-ink/60" data-testid="usage-tree-summary">Tree: {t.source.length} source + {t.proposed.length} proposed families · {t.subcategories_placed} subcategories as research topics</span>}</div>
    <div className="glass overflow-x-auto rounded-[26px] p-2" data-testid="usage-table">
      <table className="w-full min-w-[640px] text-left text-sm"><thead><tr className="text-[10px] uppercase tracking-[0.16em] text-ink/50"><th className="p-2">Section</th><th className="p-2">Records</th><th className="p-2">Where used</th><th className="p-2">Used</th><th className="p-2">Status</th></tr></thead>
        <tbody>{d.sections.map((r) => <tr key={r.section} className="border-t border-ink/5" data-testid={`usage-row-${r.section}`}>
          <td className="p-2 font-semibold text-ink">{r.section}</td><td className="p-2">{r.count}</td><td className="p-2 text-ink/70">{r.where}</td><td className="p-2">{r.used}</td>
          <td className="p-2"><StatusPill tone={r.status === "Used" ? "sky" : "pink"}>{r.status}</StatusPill>{r.reason && <div className="mt-1 text-xs text-ink/55">{r.reason}</div>}</td></tr>)}</tbody></table></div>
  </div>;
}
