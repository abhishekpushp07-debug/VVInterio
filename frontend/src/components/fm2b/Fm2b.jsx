import { useCallback, useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { Gauge, Sparkles, Wand2 } from "lucide-react";
import { toast } from "sonner";
import { api, errMsg } from "../../lib/api";
import { QuietButton } from "../glass";
import { StatusPill } from "../kit";

// FM2b: progress to the minimums for one room × category ("Beds 15 / 15"), with the small-room reason
export function MinProgress({ c, testid }) {
  if (c.minimum == null) return <span className="text-xs text-ink/55">{c.options.length} options · {c.options.filter((o) => o.picture).length} with pictures</span>;
  const full = c.count >= c.minimum;
  return <span className="inline-flex flex-wrap items-center gap-2" data-testid={testid}>
    <StatusPill tone={full ? "sky" : "amber"}>{c.label || c.category} {Math.min(c.count, c.minimum)} / {c.minimum}</StatusPill>
    <span className="text-xs text-ink/55">{c.pictures ?? c.options.filter((o) => o.picture).length} with pictures</span>
    {c.why && <span className="text-xs text-ink/55" data-testid={`${testid}-why`}>{c.why}</span>}
  </span>;
}

// One-tap "Regenerate image": make → judge → place; polls the job until it ends
export function RegenerateButton({ o, lid, onDone }) {
  const [job, setJob] = useState(null);
  const t = useRef(null);
  useEffect(() => () => clearTimeout(t.current), []);
  const poll = useCallback((id) => {
    t.current = setTimeout(() => api.get("/fm2b/jobs", { params: { oid: o.id } }).then((r) => {
      const j = r.data.jobs.find((x) => x.id === id);
      if (!j || ["queued", "running"].includes(j.status)) return poll(id);
      setJob(null);
      if (j.status === "passed") { toast.success("New picture placed (judge passed)"); onDone(); }
      else toast.error(j.message || "No picture passed the judge — the option keeps its picture");
    }).catch(() => setJob(null)), 5000);
  }, [o.id, onDone]);
  const go = async () => {
    try { const r = await api.post(`/fm2b/options/${o.id}/regenerate`, null, { params: { layout_id: lid } }); setJob(r.data.job); toast.message(r.data.message); poll(r.data.job); }
    catch (e) { toast.error(errMsg(e)); }
  };
  return <QuietButton className="min-h-[34px] w-full px-3 text-xs" onClick={go} disabled={!!job} data-testid={`fm2b-regenerate-${o.id}`}>
    <Wand2 className="h-3.5 w-3.5" />{job ? "Making a picture…" : "Regenerate image"}</QuietButton>;
}

// Flat-type bar: Generate missing + queue line + links to Render session and Spend
export function MissingBar({ lid, onDone }) {
  const [q, setQ] = useState(null);
  const [s, setS] = useState(null);
  const load = useCallback(() => {
    api.get("/fm2b/jobs", { params: { layout_id: lid } }).then((r) => setQ(r.data.counts)).catch(() => {});
    api.get("/fm2b/settings").then((r) => setS(r.data)).catch(() => {});
  }, [lid]);
  useEffect(() => { load(); const i = setInterval(load, 8000); return () => clearInterval(i); }, [load]);
  const busy = q && (q.queued || q.running);
  useEffect(() => { if (q && !busy) onDone && onDone(); }, [busy]); // eslint-disable-line react-hooks/exhaustive-deps
  const go = async () => { try { const r = await api.post(`/fm2b/layouts/${lid}/generate-missing`); toast.success(r.data.message); load(); } catch (e) { toast.error(errMsg(e)); } };
  return <div className="glass flex flex-wrap items-center gap-3 rounded-[22px] p-4" data-testid="fm2b-bar">
    <QuietButton onClick={go} className="min-h-[38px] px-4 text-sm" data-testid="fm2b-generate-missing"><Sparkles className="h-4 w-4" />Generate missing</QuietButton>
    <Link to={`/studio/fit/${lid}/session`} className="text-sm font-semibold text-ink/70 underline" data-testid="fm2b-session-link">Render session</Link>
    <Link to="/studio/fit-spend" className="inline-flex items-center gap-1 text-sm font-semibold text-ink/70 underline" data-testid="fm2b-spend-link"><Gauge className="h-4 w-4" />Spend</Link>
    {q && <span className="text-xs text-ink/60" data-testid="fm2b-queue">Pictures: {q.queued || 0} queued · {q.running || 0} making · {q.passed || 0} placed · {q.failed || 0} no pass{q.stopped ? ` · ${q.stopped} stopped` : ""}</span>}
    {s && <span className="text-xs text-ink/55" data-testid="fm2b-budget">₹{Math.round(s.spent_inr)} of ₹{Math.round(s.cap_inr)} this month · Auto-fill {s.auto_fill ? "on" : "off"}</span>}
    {s && s.spent_inr >= s.cap_inr - 5 && <StatusPill tone="amber" data-testid="fm2b-budget-reached">Monthly picture budget reached</StatusPill>}
  </div>;
}
