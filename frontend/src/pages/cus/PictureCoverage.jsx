import { useEffect, useState } from "react";
import { toast } from "sonner";
import { api, errMsg } from "../../lib/api";
import { PageHead, QuietButton, Stat } from "../../components/glass";

function Switch({ st, setSt }) {
  const flip = async () => {
    try { const r = await api.post("/fm2br/approved", { on: !st.approved_on }); setSt(r.data); toast.success(r.data.approved_on ? "Approved pictures now show in meetings" : "Approved pictures hidden from meetings"); } catch (e) { toast.error(errMsg(e)); }
  };
  const rv = st.review || {};
  return (
    <section className="glass mt-6 space-y-3 rounded-2xl p-5" data-testid="cov-status">
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <Stat label="Similar look approved" value={`${rv["similar:approved"] || 0} / ${(rv["similar:approved"] || 0) + (rv["similar:rejected"] || 0)}`} testid="cov-sim-approved" />
        <Stat label="VV pictures approved" value={`${rv["ai:approved"] || 0} / ${(rv["ai:approved"] || 0) + (rv["ai:rejected"] || 0)}`} testid="cov-ai-approved" />
        <Stat label="Auto-fill pictures" value={st.auto_fill ? "On" : "Off"} testid="cov-autofill" />
        <Stat label="Parked jobs (not run)" value={st.parked_jobs} testid="cov-parked" />
      </div>
      <div className="flex flex-wrap items-center gap-3">
        <QuietButton onClick={flip} className="min-h-[44px]" data-testid="cov-approved-toggle">{st.approved_on ? "Hide approved pictures from meetings" : "Show approved pictures in meetings"}</QuietButton>
        <span className="text-sm text-ink/60">Only pictures you reviewed and approved are used. Paid generation stays off.</span>
      </div>
    </section>
  );
}

const Table = ({ c }) => (
  <div className="mt-4 overflow-x-auto rounded-2xl border border-sand bg-white/55" data-testid="cov-table">
    <table className="w-full min-w-[860px] text-sm">
      <thead className="text-left text-[11px] uppercase tracking-[0.1em] text-ink/50"><tr>{["Room", "Category", ...c.tiers, "Target", "Gap"].map((h) => <th key={h} className="px-3 py-2 font-semibold">{h}</th>)}</tr></thead>
      <tbody>{c.rows.map((r, i) => (
        <tr key={i} className="border-t border-sand/70" data-testid={`cov-row-${i}`}>
          <td className="px-3 py-2"><div className="font-semibold">{r.room}</div><div className="text-xs text-ink/55">{r.size}</div></td><td className="px-3 py-2">{r.category}</td>
          {c.tiers.map((t) => <td key={t} className="px-3 py-2">{r.tiers[t]}</td>)}
          <td className="px-3 py-2">{r.target ?? "—"}</td>
          <td className={`px-3 py-2 font-semibold ${r.gap ? "text-[#8a5a00]" : "text-ink/60"}`} title={r.why || ""}>{r.gap ? `${r.gap} short` : "Met"}</td>
        </tr>))}</tbody>
    </table>
  </div>
);

export default function PictureCoverage() {
  const [st, setSt] = useState(null);
  const [lays, setLays] = useState([]);
  const [lid, setLid] = useState("");
  const [c, setC] = useState(null);
  useEffect(() => { api.get("/fm2br/status").then((r) => setSt(r.data)).catch((e) => toast.error(errMsg(e))); api.get("/fm2br/layouts").then((r) => { setLays(r.data.layouts); setLid(r.data.layouts[0]?.id || ""); }).catch(() => {}); }, []);
  useEffect(() => { if (lid) { setC(null); api.get(`/fm2br/coverage/${lid}`).then((r) => setC(r.data)).catch((e) => toast.error(errMsg(e))); } }, [lid, st?.approved_on]);
  return (
    <div className="mx-auto max-w-7xl" data-testid="coverage-page">
      <PageHead eyebrow="Pictures" title="Picture coverage" testid="coverage-head" />
      {st && <Switch st={st} setSt={setSt} />}
      <div className="mt-6 flex flex-wrap items-center gap-3">
        <label className="text-sm font-semibold text-ink/70">Flat type{" "}
          <select value={lid} onChange={(e) => setLid(e.target.value)} data-testid="cov-layout" className="glass ml-1 h-11 rounded-2xl px-3 text-sm text-ink">{lays.map((l) => <option key={l.id} value={l.id}>{l.name}</option>)}</select>
        </label>
        {c && <span className="text-sm text-ink/60" data-testid="cov-totals">{c.totals.pictures} pictures · {c.totals.gap} short of the targets (shown as to-scale sketches, never filler)</span>}
      </div>
      {c ? <Table c={c} /> : <p className="mt-4 text-ink/60">Loading coverage…</p>}
    </div>
  );
}
