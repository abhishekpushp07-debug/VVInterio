import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router-dom";
import { toast } from "sonner";
import { AlertTriangle, Download, Flame, Phone, Plus, Timer } from "lucide-react";
import { api, errMsg } from "../../lib/api";
import { useAuth } from "../../lib/auth";
import { DemoChip } from "../../components/nav/DemoChip";
import { Chip, GlassSearch, PageHead, PrimaryButton, QuietButton, Stat } from "../../components/glass";
import { DateField } from "../../components/DateField";

const td = "p-3 align-top";
const field = "glass h-11 min-w-0 rounded-xl px-3 text-sm";
const BAND = { Hot: "pink", Warm: "brass", Cold: "soft" };

export const TimerChip = ({ t, testid }) => !t ? null : (
  <Chip tone={t.breached ? "danger" : "line"} data-testid={testid} title={`Call by ${t.due_label}`}>
    <Timer className="h-3 w-3" />{t.breached ? "Call overdue" : `Call by ${t.due_label.replace(/^\d+ \w+ \d+, /, "").replace(" IST", "")} · ${dayOf(t.due_at)}`}
  </Chip>
);
const dayOf = (iso) => new Date(iso).toLocaleDateString("en-IN", { timeZone: "Asia/Kolkata", weekday: "short", day: "numeric", month: "short" });
const fuLabel = (d) => (d ? new Date(`${d}T00:00:00+05:30`).toLocaleDateString("en-IN", { timeZone: "Asia/Kolkata", day: "2-digit", month: "2-digit", year: "numeric" }) : "—");

function Tiles({ t }) {
  return (
    <div className="grid grid-cols-2 gap-3 md:grid-cols-5" data-testid="lead-tiles">
      <Stat label="New" value={t.new} testid="tile-new" />
      <Stat label="Overdue" value={t.overdue} testid="tile-overdue" tone={t.overdue ? "text-red-800" : undefined} />
      <Stat label="Today's follow-ups" value={t.due_today} testid="tile-today" />
      <Stat label="Visits this week" value={t.visits_this_week} testid="tile-visits-week" />
      <Stat label="Won this month" value={t.won_this_month} testid="tile-won-month" />
    </div>
  );
}

function Filters({ d, f, set }) {
  const sel = (k, label, opts, testid) => (
    <select value={f[k] || ""} onChange={(e) => set({ ...f, [k]: e.target.value })} className={field} aria-label={label} data-testid={testid}>
      <option value="">{label}</option>{opts.map((o) => <option key={o.value ?? o} value={o.value ?? o}>{o.label ?? o}</option>)}
    </select>
  );
  const toggle = (k, label) => (
    <button type="button" onClick={() => set({ ...f, [k]: !f[k] })} aria-pressed={!!f[k]} data-testid={`filter-${k}`}
      className={`min-h-[44px] rounded-full border px-4 text-xs font-semibold ${f[k] ? "border-blush-edge bg-blush text-ink" : "border-sand text-forest"}`}>{label}</button>
  );
  return (
    <div className="space-y-3" data-testid="lead-filters">
      <GlassSearch value={f.q || ""} onChange={(q) => set({ ...f, q })} placeholder="Search name, mobile, society or flat" testid="lead-search" />
      <div className="flex flex-wrap gap-2">
        {sel("stage", "All stages", d.stages, "filter-stage")}
        {sel("source", "All sources", d.sources, "filter-source")}
        {sel("society", "All societies", d.societies, "filter-society")}
        {sel("consultant", "Any consultant", [{ value: "unassigned", label: "Unassigned" }, ...d.consultants.map((c) => ({ value: c.id, label: c.name }))], "filter-consultant")}
        {toggle("overdue", "Overdue")}{toggle("today", "Today's follow-ups")}
      </div>
    </div>
  );
}

function AddLead({ onDone }) {
  const [b, setB] = useState({ name: "", phone: "", source: "walk-in", society: "", flat: "", visit_type: "" });
  const [err, setErr] = useState(null);
  const [busy, setBusy] = useState(false);
  const save = async () => {
    setBusy(true); setErr(null);
    try { const { data } = await api.post("/leads", { ...b, visit_type: b.visit_type || null }); toast.success(data.possible_duplicate ? "Saved — possible duplicate" : "Lead saved"); onDone(data); }
    catch (e) { setErr(e?.response?.data?.error || { message: errMsg(e) }); } finally { setBusy(false); }
  };
  const inp = (k, ph, extra = {}) => <input value={b[k]} onChange={(e) => setB({ ...b, [k]: e.target.value })} placeholder={ph} aria-label={ph} className={`${field} w-full`} data-testid={`add-lead-${k}`} {...extra} />;
  return (
    <div className="glass space-y-3 rounded-3xl p-5" data-testid="add-lead-form">
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
        {inp("name", "Name")}{inp("phone", "10-digit mobile", { inputMode: "numeric" })}
        <select value={b.source} onChange={(e) => setB({ ...b, source: e.target.value })} className={field} aria-label="Source" data-testid="add-lead-source"><option value="walk-in">Walk-in</option><option value="phone">Phone</option></select>
        {inp("society", "Society (optional)")}{inp("flat", "Flat e.g. C-1102 (optional)")}
        <select value={b.visit_type} onChange={(e) => setB({ ...b, visit_type: e.target.value })} className={field} aria-label="Visit type" data-testid="add-lead-visit-type"><option value="">Visit type (optional)</option><option value="showroom">Showroom</option><option value="site">Site</option><option value="video">Video</option></select>
      </div>
      {err && <div role="alert" className="rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-semibold text-red-800" data-testid="add-lead-error">{err.message}</div>}
      <PrimaryButton onClick={save} loading={busy} data-testid="add-lead-save">Save lead</PrimaryButton>
    </div>
  );
}

function LeadRow({ x, pick, picked }) {
  return (
    <tr className={`border-t border-sand ${x.overdue || x.timer?.breached ? "bg-red-50/60" : ""}`} data-testid={`lead-row-${x.id}`}>
      {pick && <td className={td}><input type="checkbox" checked={picked} onChange={pick} aria-label={`Select ${x.name}`} className="h-5 w-5" data-testid={`lead-pick-${x.id}`} /></td>}
      <td className={td}><Link to={`/leads/${x.id}`} className="font-semibold text-forest underline" data-testid={`lead-open-${x.id}`}>{x.name}</Link>{x.demo && <DemoChip className="ml-2" testid={`lead-demo-${x.id}`} />}
        <div className="text-xs text-ink/55">{x.ref} · <span data-testid={`lead-source-${x.id}`}>{x.source_label}</span></div>
        {x.possible_duplicate && <Chip tone="brass" className="mt-1" data-testid={`lead-dup-${x.id}`}><AlertTriangle className="h-3 w-3" />Possible duplicate</Chip>}</td>
      <td className={`${td} font-mono`} data-testid={`lead-phone-${x.id}`}>{x.phone}</td>
      <td className={td} data-testid={`lead-flat-${x.id}`}>{x.society || "—"}{x.flat && <div className="text-xs text-ink/65">{x.flat}</div>}{x.visit_type && <div className="text-xs text-ink/65">{x.visit_type} visit</div>}</td>
      <td className={td}><Chip tone={x.stage === "Won" ? "ok" : x.stage === "Lost" ? "danger" : "line"} data-testid={`lead-stage-${x.id}`}>{x.stage}</Chip>
        <div className="mt-1"><TimerChip t={x.timer} testid={`lead-timer-${x.id}`} /></div></td>
      <td className={td} data-testid={`lead-owner-${x.id}`}>{x.assigned_name || <span className="text-ink/45">Unassigned</span>}</td>
      <td className={td} data-testid={`lead-followup-${x.id}`}>{x.overdue ? <Chip tone="danger">Overdue · {fuLabel(x.follow_up)}</Chip> : x.due_today ? <Chip tone="pink">Today</Chip> : fuLabel(x.follow_up)}</td>
      <td className={td}><Chip tone={BAND[x.score_band]} data-testid={`lead-score-${x.id}`}>{x.score_band === "Hot" && <Flame className="h-3 w-3" />}{x.score_band}</Chip></td>
      <td className={td} data-testid={`lead-created-${x.id}`}>{x.created_label}</td>
    </tr>
  );
}

function BulkBar({ ids, consultants, done }) {
  const [cid, setCid] = useState("");
  if (!ids.length) return null;
  const go = async () => { try { const { data } = await api.post("/leads/bulk-assign", { ids, consultant_id: cid || null }); toast.success(`${data.assigned} leads assigned`); done(); } catch (e) { toast.error(errMsg(e)); } };
  return (
    <div className="glass flex flex-wrap items-center gap-3 rounded-2xl px-4 py-3" data-testid="bulk-bar">
      <span className="text-sm font-semibold">{ids.length} selected</span>
      <select value={cid} onChange={(e) => setCid(e.target.value)} className={field} aria-label="Consultant" data-testid="bulk-consultant"><option value="">Unassign</option>{consultants.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}</select>
      <QuietButton onClick={go} data-testid="bulk-assign-btn">Assign</QuietButton>
    </div>
  );
}

export function LeadsInbox() {
  const { user } = useAuth();
  const nav = useNavigate();
  const [sp] = useSearchParams();
  const [d, setD] = useState(null);
  const [f, setF] = useState({ today: sp.get("today") === "1" });
  const [adding, setAdding] = useState(sp.get("new") === "1");
  useEffect(() => { setF((x) => ({ ...x, today: sp.get("today") === "1" })); if (sp.get("new") === "1") setAdding(true); }, [sp]);
  const [picked, setPicked] = useState([]);
  const [error, setError] = useState("");
  const owner = user?.role === "Owner";
  const load = useCallback(() => api.get("/leads", { params: Object.fromEntries(Object.entries(f).filter(([, v]) => v)) }).then((r) => setD(r.data)).catch((e) => setError(errMsg(e))), [f]);
  useEffect(() => { const t = setTimeout(load, 200); return () => clearTimeout(t); }, [load]);
  const exportCsv = async () => {
    try { const r = await api.get("/leads/export.csv", { responseType: "blob" }); const a = document.createElement("a"); a.href = URL.createObjectURL(r.data); a.download = "vv-leads.csv"; a.click(); toast.success("CSV downloaded (masked mobiles)"); }
    catch (e) { toast.error("Export failed"); }
  };
  if (error) return <div className="rounded-2xl border border-red-200 bg-red-50 p-5 text-red-800" data-testid="leads-error">{error}</div>;
  if (!d) return <div className="h-96 animate-pulse rounded-3xl bg-paper-2" />;
  return (
    <div className="space-y-6" data-testid="leads-inbox">
      <PageHead eyebrow="Sales" title="Leads" testid="leads-title">
        <PrimaryButton onClick={() => setAdding(!adding)} data-testid="add-lead-btn"><Plus className="h-4 w-4" />Walk-in / phone lead</PrimaryButton>
        {owner && <QuietButton onClick={exportCsv} data-testid="export-csv-btn"><Download className="h-4 w-4" />CSV</QuietButton>}
      </PageHead>
      {adding && <AddLead onDone={(x) => nav(`/leads/${x.id}`)} />}
      <Tiles t={d.tiles} />
      <Filters d={d} f={f} set={setF} />
      {owner && <BulkBar ids={picked} consultants={d.consultants} done={() => { setPicked([]); load(); }} />}
      <div className="overflow-x-auto rounded-3xl border border-sand bg-white/70">
        <table className="w-full min-w-[980px] text-sm" data-testid="leads-table">
          <thead className="bg-paper-2 text-left text-[11px] uppercase tracking-[0.14em] text-ink/55"><tr>{owner && <th className={td}><span className="sr-only">Select</span></th>}<th className={td}>Lead</th><th className={td}>Mobile</th><th className={td}>Society · flat · visit</th><th className={td}>Stage</th><th className={td}>Owner</th><th className={td}>Follow-up</th><th className={td}>Score</th><th className={td}>Created (IST)</th></tr></thead>
          <tbody>{d.leads.map((x) => <LeadRow key={x.id} x={x} picked={picked.includes(x.id)} pick={owner ? () => setPicked(picked.includes(x.id) ? picked.filter((i) => i !== x.id) : [...picked, x.id]) : null} />)}</tbody>
        </table>
        {!d.leads.length && <div className="p-8 text-center text-ink/55" data-testid="leads-empty">No leads match these filters.</div>}
      </div>
      <p className="text-xs text-ink/50" data-testid="score-rule">Lead score — {d.score_rule}</p>
    </div>
  );
}

function Pipeline({ x, patch }) {
  const [lost, setLost] = useState(false);
  const [reason, setReason] = useState("");
  return (
    <div className="space-y-3" data-testid="lead-pipeline">
      <div className="flex flex-wrap gap-2">{x.stages.map((s) => (
        <button key={s} type="button" onClick={() => (s === "Lost" ? setLost(true) : patch({ stage: s }))} aria-pressed={x.stage === s} data-testid={`stage-${s.toLowerCase().replace(/ /g, "-")}`}
          className={`min-h-[44px] rounded-full border px-4 text-xs font-semibold ${x.stage === s ? "border-blush-edge bg-blush text-ink" : "border-sand text-forest hover:bg-white/70"}`}>{s}</button>))}</div>
      {x.stage === "Lost" && <div className="text-sm text-red-800" data-testid="lead-lost-reason">Lost — {x.lost_reason}</div>}
      {lost && <div className="flex flex-wrap items-center gap-2" data-testid="lost-form">
        <select value={reason} onChange={(e) => setReason(e.target.value)} className={field} aria-label="Lost reason" data-testid="lost-reason-select"><option value="">Choose a lost reason</option>{x.lost_reasons.map((r) => <option key={r}>{r}</option>)}</select>
        <QuietButton onClick={() => patch({ stage: "Lost", lost_reason: reason }).then((ok) => ok && setLost(false))} disabled={!reason} title={reason ? "" : "Choose a lost reason first"} data-testid="lost-save-btn">Mark lost</QuietButton>
      </div>}
    </div>
  );
}

function Owner({ x, consultants, patch, me }) {
  return (
    <div className="grid gap-3 sm:grid-cols-2">
      <label className="text-xs font-semibold text-ink/60">Consultant
        {x.can_assign ? <select value={x.assigned_to || ""} onChange={(e) => patch({ assigned_to: e.target.value || "none" })} className={`${field} mt-1 w-full`} data-testid="assign-select">
          <option value="">Unassigned</option>{(me.role === "Consultant" ? consultants.filter((c) => c.id === me.id) : consultants).map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}</select>
          : <div className="mt-1 text-sm font-semibold text-ink" data-testid="assign-name">{x.assigned_name || "Unassigned"}</div>}
      </label>
      <label className="text-xs font-semibold text-ink/60">Next follow-up
        <DateField value={x.follow_up || ""} onChange={(v) => patch({ follow_up: v })} label="Next follow-up" testid="followup-input" className="mt-1" future />
        {x.overdue && <Chip tone="danger" className="mt-1" data-testid="lead-overdue">Overdue</Chip>}
      </label>
    </div>
  );
}

function CallLog({ x, post }) {
  const [c, setC] = useState({ outcome: "", duration_min: "", next_step: "", follow_up: "" });
  const save = () => post("calls", { ...c, duration_min: Number(c.duration_min) || 0, follow_up: c.follow_up || null }).then((ok) => ok && setC({ outcome: "", duration_min: "", next_step: "", follow_up: "" }));
  return (
    <section className="space-y-3" data-testid="call-log">
      <h2 className="display text-2xl">Call log</h2>
      <div className="grid gap-2 sm:grid-cols-2">
        <select value={c.outcome} onChange={(e) => setC({ ...c, outcome: e.target.value })} className={field} aria-label="Outcome" data-testid="call-outcome"><option value="">Outcome</option>{x.outcomes.map((o) => <option key={o}>{o}</option>)}</select>
        <input value={c.duration_min} onChange={(e) => setC({ ...c, duration_min: e.target.value })} inputMode="numeric" placeholder="Minutes" aria-label="Duration in minutes" className={field} data-testid="call-duration" />
        <input value={c.next_step} onChange={(e) => setC({ ...c, next_step: e.target.value })} placeholder="Next step" aria-label="Next step" className={field} data-testid="call-next-step" />
        <DateField value={c.follow_up} onChange={(v) => setC({ ...c, follow_up: v })} label="Follow-up date" testid="call-followup" future />
      </div>
      <QuietButton onClick={save} data-testid="call-save-btn"><Phone className="h-4 w-4" />Log call</QuietButton>
      <ul className="space-y-1 text-sm" data-testid="call-list">{x.calls.slice().reverse().map((k) => <li key={k.at} className="rounded-xl bg-white/60 px-3 py-2">{k.at_label} · <b>{k.outcome}</b>{k.duration_min ? ` · ${k.duration_min} min` : ""}{k.next_step ? ` · ${k.next_step}` : ""} · {k.actor}</li>)}</ul>
    </section>
  );
}

function Notes({ x, post }) {
  const [t, setT] = useState("");
  return (
    <section className="space-y-3" data-testid="lead-notes">
      <h2 className="display text-2xl">Notes</h2>
      <div className="flex flex-wrap gap-2"><input value={t} onChange={(e) => setT(e.target.value)} placeholder="Add a note" aria-label="Note" className={`${field} flex-1`} data-testid="note-input" />
        <QuietButton onClick={() => t.trim() && post("notes", { text: t }).then((ok) => ok && setT(""))} data-testid="note-save-btn">Add</QuietButton></div>
      <ul className="space-y-1 text-sm">{x.notes.slice().reverse().map((n) => <li key={n.at} className="rounded-xl bg-white/60 px-3 py-2">{n.text} <span className="text-ink/50">· {n.actor}</span></li>)}</ul>
    </section>
  );
}

function Duplicates({ x, post }) {
  if (!x.duplicates.length && !x.existing_family) return null;
  return (
    <section className="rounded-3xl border border-brass/30 bg-brass-tint p-5" data-testid="duplicates-panel">
      <div className="mb-2 flex items-center gap-2 font-semibold text-brass"><AlertTriangle className="h-4 w-4" />Possible duplicate</div>
      {x.duplicates.map((d) => (
        <div key={d.id} className="flex flex-wrap items-center gap-3 py-1 text-sm" data-testid={`dup-${d.id}`}>
          <Link to={`/leads/${d.id}`} className="font-semibold text-forest underline">{d.name} · {d.ref}</Link><span>{d.source_label} · {d.stage} · {d.created_label}</span>
          <QuietButton onClick={() => post("merge", { other_id: d.id })} data-testid={`merge-${d.id}`}>Merge into this lead</QuietButton>
        </div>))}
      {x.existing_family && <div className="text-sm" data-testid="dup-family">Family already registered: <Link to={`/families/${x.existing_family.id}`} className="font-semibold text-forest underline">{x.existing_family.name} ({x.existing_family.ref})</Link> — Convert links it.</div>}
    </section>
  );
}

function Actions({ x, post }) {
  const nav = useNavigate();
  const convert = async () => { try { const { data } = await api.post(`/leads/${x.id}/convert`); toast.success(data.created ? `Family ${data.ref} created` : `Linked to family ${data.ref}`); nav(`/families/${data.family_id}`); } catch (e) { toast.error(errMsg(e)); } };
  return (
    <div className="flex flex-wrap gap-2" data-testid="lead-actions">
      {x.family_id ? <Link to={`/families/${x.family_id}`}><QuietButton data-testid="open-family-btn">Open family</QuietButton></Link> : <PrimaryButton onClick={convert} data-testid="convert-family-btn">Convert to family</PrimaryButton>}
      <Link to={`/visits/book?lead=${x.id}`}><QuietButton data-testid="book-visit-btn">Book a visit</QuietButton></Link>
      {x.templates.map((t) => <QuietButton key={t.key} onClick={() => post("message", { template: t.key }, "Written to the test outbox — nothing sent")} data-testid={`template-${t.key}`}>{t.label}</QuietButton>)}
    </div>
  );
}

function PhoneLine({ x }) {
  const [full, setFull] = useState(null);
  const reveal = async () => { try { setFull((await api.post(`/leads/${x.id}/reveal`)).data.phone); } catch (e) { toast.error(errMsg(e)); } };
  return (
    <div className="flex flex-wrap items-center gap-2">
      <span className="font-mono text-lg" data-testid="lead-phone">{full || x.phone}</span>
      {x.can_reveal && !full && <QuietButton onClick={reveal} data-testid="reveal-phone-btn">Show number</QuietButton>}
    </div>
  );
}

export function LeadDetail() {
  const { id } = useParams();
  const { user } = useAuth();
  const [x, setX] = useState(null);
  const [error, setError] = useState("");
  const load = useCallback(() => api.get(`/leads/${id}`).then((r) => setX(r.data)).catch((e) => setError(errMsg(e))), [id]);
  useEffect(() => { load(); }, [load]);
  const patch = async (b) => { try { setX((await api.patch(`/leads/${id}`, b)).data); toast.success("Saved"); return true; } catch (e) { toast.error(errMsg(e)); return false; } };
  const post = async (path, b, ok = "Saved") => { try { await api.post(`/leads/${id}/${path}`, b); setX((await api.get(`/leads/${id}`)).data); toast.success(ok); return true; } catch (e) { toast.error(errMsg(e)); return false; } };
  if (error) return <div className="rounded-2xl border border-red-200 bg-red-50 p-5 text-red-800" data-testid="lead-error">{error}</div>;
  if (!x) return <div className="h-96 animate-pulse rounded-3xl bg-paper-2" />;
  return (
    <div className="space-y-8" data-testid="lead-detail">
      <PageHead eyebrow={<span className="flex items-center gap-2">{`Lead ${x.ref} · ${x.source_label}`}{x.demo && <DemoChip testid="lead-demo-chip" />}</span>} title={x.name} testid="lead-name">
        <Chip tone={BAND[x.score_band]} data-testid="lead-score">{x.score_band} · {x.score} pts</Chip><TimerChip t={x.timer} testid="lead-timer" />
      </PageHead>
      <div className="grid gap-6 lg:grid-cols-[1.3fr_1fr]">
        <div className="space-y-6">
          <div className="glass space-y-4 rounded-3xl p-5">
            <PhoneLine x={x} />
            <div className="text-sm text-ink/70" data-testid="lead-flat">{[x.society, x.flat].filter(Boolean).join(" · ") || "No society yet"}{x.visit_type ? ` · ${x.visit_type} visit` : ""} · {x.created_label}</div>
            {x.estimate_id && <Link to={`/estimates/${x.estimate_id}`} className="text-sm font-semibold text-brass underline" data-testid="lead-estimate">Estimate {x.estimate_ref}</Link>}
            <Pipeline x={x} patch={patch} />
            <Owner x={x} consultants={x.consultants} patch={patch} me={user} />
            <Actions x={x} post={post} />
          </div>
          <Duplicates x={x} post={post} />
          <CallLog x={x} post={post} />
          <Notes x={x} post={post} />
        </div>
        <aside className="space-y-4">
          {!!x.visits.length && <section data-testid="lead-visits"><h2 className="display mb-2 text-2xl">Visits</h2>{x.visits.map((v) => <div key={v.id} className="rounded-xl bg-white/60 px-3 py-2 text-sm">{v.start_label} · {v.type} · {v.status}{v.consultant_name ? ` · ${v.consultant_name}` : ""}</div>)}</section>}
          <section data-testid="lead-timeline"><h2 className="display mb-2 text-2xl">Timeline</h2>
            <ol className="space-y-2 border-l border-sand pl-4">{x.history_ist.map((h, i) => <li key={`${h.at}-${i}`} className="text-sm" data-testid={`timeline-${i}`}><div className="text-xs text-ink/50">{h.at_label} · {h.actor}</div>{h.text}</li>)}</ol></section>
        </aside>
      </div>
    </div>
  );
}
