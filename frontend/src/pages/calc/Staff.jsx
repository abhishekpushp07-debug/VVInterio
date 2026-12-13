import { useCallback, useEffect, useMemo, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { toast } from "sonner";
import { api, errMsg } from "../../lib/api";
import { useAuth } from "../../lib/auth";
import { FLOWS, calcKey, range } from "../../lib/calc";
import { Chip, PageHead, PrimaryButton, QuietButton } from "../../components/glass";
import { ResultView } from "../../components/calc/Results";

const td = "p-3 align-top";

export function Estimates() {
  const [rows, setRows] = useState(null);
  const [error, setError] = useState("");
  useEffect(() => { api.get("/estimates").then((r) => setRows(r.data.estimates)).catch((e) => setError(errMsg(e))); }, []);
  if (error) return <div className="rounded-2xl border border-red-200 bg-red-50 p-5 text-red-800" data-testid="estimates-error">{error}</div>;
  return (
    <div className="space-y-8">
      <PageHead eyebrow="Sales" title="Estimates" testid="estimates-title"><Link to="/calculator"><PrimaryButton data-testid="new-estimate-btn">New estimate</PrimaryButton></Link></PageHead>
      <div className="overflow-x-auto rounded-3xl border border-sand bg-white/70">
        <table className="w-full min-w-[820px] text-sm" data-testid="estimates-table">
          <thead className="bg-paper-2 text-left text-[11px] uppercase tracking-[0.14em] text-ink/55"><tr><th className={td}>Reference</th><th className={td}>Calculator</th><th className={td}>Pick</th><th className={td}>Total</th><th className={td}>Revisions</th><th className={td}>Rate book</th><th className={td}>Created (IST)</th></tr></thead>
          <tbody>{(rows || []).map((e) => (
            <tr key={e.id} className="border-t border-sand" data-testid={`estimate-row-${e.ref}`}>
              <td className={td}><Link to={`/estimates/${e.id}`} className="font-mono font-semibold text-forest underline">{e.ref}</Link>{e.revoked && <Chip tone="danger" className="ml-2">Link revoked</Chip>}</td>
              <td className={td}>{e.flow_name}</td><td className={td}>{e.picked}</td><td className={`${td} font-mono`}>{range(e.total)}</td>
              <td className={td} data-testid={`estimate-revs-${e.ref}`}>{e.revisions}</td><td className={td}>v{e.rate_version}</td><td className={td}>{e.created_label}</td>
            </tr>))}</tbody>
        </table>
        {rows && !rows.length && <div className="p-8 text-center text-ink/55">No estimates yet.</div>}
      </div>
    </div>
  );
}

export function EstimateDetail() {
  const { id } = useParams();
  const nav = useNavigate();
  const [e, setE] = useState(null);
  const [rev, setRev] = useState(null);
  const [error, setError] = useState("");
  const load = useCallback(() => api.get(`/estimates/${id}`).then((r) => { setE(r.data); setRev(r.data.revisions.length); }).catch((x) => setError(errMsg(x))), [id]);
  useEffect(() => { load(); }, [load]);
  if (error) return <div className="rounded-2xl border border-red-200 bg-red-50 p-5 text-red-800">{error}</div>;
  if (!e) return <div className="h-96 animate-pulse rounded-3xl bg-paper-2" />;
  const r = e.revisions.find((x) => x.rev === rev);
  const edit = () => { localStorage.setItem(calcKey(e.flow, true, e.id), JSON.stringify(r.inputs)); nav(`/calculator/${FLOWS[e.flow].path}?revise=${e.id}`); };
  const revoke = async () => { try { await api.post(`/estimates/${e.id}/revoke`); toast.success("Share link revoked"); load(); } catch (x) { toast.error(errMsg(x)); } };
  return (
    <div className="space-y-8" data-testid="estimate-detail">
      <PageHead eyebrow={e.flow_name} title={e.ref} testid="estimate-detail-ref">
        <QuietButton onClick={edit} data-testid="edit-estimate-btn">Edit as new revision</QuietButton>
        {!e.revoked && <QuietButton onClick={revoke} className="text-red-800" data-testid="revoke-link-btn">Revoke share link</QuietButton>}
      </PageHead>
      <div className="flex flex-wrap items-center gap-2">
        {e.revisions.map((x) => <button key={x.rev} type="button" onClick={() => setRev(x.rev)} data-testid={`revision-${x.rev}`}
          className={`min-h-[44px] rounded-full border px-4 text-xs font-semibold ${x.rev === rev ? "border-blush-edge bg-blush text-ink" : "border-sand text-forest"}`}>Revision {x.rev} · v{x.rate_version} · {x.created_label}</button>)}
        {e.enquiry && <Chip tone="line" data-testid="estimate-enquiry">Enquiry: {e.enquiry.name} · {e.enquiry.phone}</Chip>}
        {!e.revoked && <Link to={`/estimate/${e.token}`} target="_blank" className="text-sm font-semibold text-brass underline" data-testid="estimate-share-link">Open share link</Link>}
      </div>
      <ResultView result={r.result} readOnly />
    </div>
  );
}

export function Enquiries() {
  const [d, setD] = useState(null);
  const [error, setError] = useState("");
  const load = () => api.get("/enquiries").then((r) => setD(r.data)).catch((e) => setError(errMsg(e)));
  useEffect(() => { load(); }, []);
  const setStatus = async (id, status) => { try { await api.patch(`/enquiries/${id}`, { status }); load(); } catch (e) { toast.error(errMsg(e)); } };
  if (error) return <div className="rounded-2xl border border-red-200 bg-red-50 p-5 text-red-800" data-testid="enquiries-error">{error}</div>;
  return (
    <div className="space-y-8">
      <PageHead eyebrow="Sales" title="Enquiries" testid="enquiries-title" />
      <div className="overflow-x-auto rounded-3xl border border-sand bg-white/70">
        <table className="w-full min-w-[820px] text-sm" data-testid="enquiries-table">
          <thead className="bg-paper-2 text-left text-[11px] uppercase tracking-[0.14em] text-ink/55"><tr><th className={td}>Name</th><th className={td}>Phone</th><th className={td}>City</th><th className={td}>Estimate</th><th className={td}>Created (IST)</th><th className={td}>Status</th></tr></thead>
          <tbody>{(d?.enquiries || []).map((x) => (
            <tr key={x.id} className="border-t border-sand" data-testid={`enquiry-row-${x.id}`}>
              <td className={`${td} font-semibold text-forest`}>{x.name}<div className="text-xs font-normal text-ink/50">{x.source}</div></td>
              <td className={`${td} font-mono`} data-testid={`enquiry-phone-${x.id}`}>{x.phone}</td><td className={td}>{x.city}
                {(x.society || x.flat || x.visit_type) && <div className="text-xs text-ink/65" data-testid={`enquiry-flat-${x.id}`}>{[x.society, x.flat].filter(Boolean).join(" · ")}{x.visit_type ? ` · ${x.visit_type} visit` : ""}</div>}</td>
              <td className={td}>{x.estimate_id ? <Link to={`/estimates/${x.estimate_id}`} className="font-mono text-forest underline" data-testid={`enquiry-estimate-${x.id}`}>{x.estimate_ref}</Link> : "—"}</td>
              <td className={td} data-testid={`enquiry-time-${x.id}`}>{x.created_label}</td>
              <td className={td}><select value={x.status} onChange={(e) => setStatus(x.id, e.target.value)} className="glass h-11 rounded-xl px-3 font-semibold text-forest" data-testid={`enquiry-status-${x.id}`} aria-label="Status">{d.statuses.map((s) => <option key={s}>{s}</option>)}</select></td>
            </tr>))}</tbody>
        </table>
        {d && !d.enquiries.length && <div className="p-8 text-center text-ink/55">No enquiries yet.</div>}
      </div>
    </div>
  );
}

const isRate = (v) => v && typeof v === "object" && "low" in v && "high" in v;
function leaves(v, path, out) {
  if (isRate(v)) out.push({ path, kind: "rate", v });
  else if (typeof v === "number") out.push({ path, kind: "num", v });
  else if (Array.isArray(v)) v.forEach((x, i) => leaves(x, `${path}[${x?.key ?? i}]`, out));
  else if (v && typeof v === "object") Object.entries(v).forEach(([k, x]) => leaves(x, path ? `${path}.${k}` : k, out));
  return out;
}
function setPath(obj, path, val) {
  const parts = path.match(/[^.[\]]+/g);
  let o = obj;
  parts.slice(0, -1).forEach((p) => { o = Array.isArray(o) ? o.find((x, i) => String(x?.key ?? i) === p) : o[p]; });
  const last = parts[parts.length - 1];
  if (Array.isArray(o)) o.find((x, i) => String(x?.key ?? i) === last)[val[0]] = val[1]; else o[last] = val;
}
const label = (p) => p.replace(/\[([^\]]+)\]/g, " · $1").replace(/\./g, " · ").replace(/_/g, " ");

export function RateBook() {
  const { user } = useAuth();
  const [rb, setRb] = useState(null);
  const [draft, setDraft] = useState(null);
  const [open, setOpen] = useState("kitchen");
  const [note, setNote] = useState("");
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  const canEdit = ["Owner", "Estimator"].includes(user?.role);
  const load = () => api.get("/rates").then((r) => { setRb(r.data); setDraft(JSON.parse(JSON.stringify(r.data.data))); });
  useEffect(() => { load(); }, []);
  const sections = useMemo(() => (draft ? Object.keys(draft).filter((k) => leaves(draft[k], k, []).length) : []), [draft]);
  if (!rb || !draft) return <div className="h-96 animate-pulse rounded-3xl bg-paper-2" />;
  const edit = (path, kind, field, raw) => {
    const d = JSON.parse(JSON.stringify(draft));
    const n = raw === "" ? 0 : Number(raw);
    if (kind === "rate") { const cur = leaves(d, "", []).find((x) => x.path === path).v; cur[field] = Math.round(n * 100); }
    else setPath(d, path, n);
    setDraft(d);
  };
  const publish = async () => {
    setBusy(true); setError(null);
    try { const { data } = await api.put("/rates", { data: draft, note, expected_version: rb.version }); setRb(data); setDraft(JSON.parse(JSON.stringify(data.data))); setNote(""); toast.success(`Rate book v${data.version} published`); }
    catch (e) { setError(e?.response?.data?.error || { message: errMsg(e) }); } finally { setBusy(false); }
  };
  const review = async () => { try { setRb((await api.post("/rates/review")).data); } catch (e) { toast.error(errMsg(e)); } };
  const bad = new Set(error?.fields || []);
  return (
    <div className="space-y-8" data-testid="rate-book">
      <PageHead eyebrow="Sales" title="Rate book" testid="rate-book-title">
        <Chip tone="forest" data-testid="rate-version">Version {rb.version}</Chip>
        {user?.role === "Owner" && !rb.reviewed && <QuietButton onClick={review} data-testid="mark-reviewed-btn">Mark starter rates reviewed</QuietButton>}
      </PageHead>
      {rb.banner && <div className="rounded-2xl border border-brass/30 bg-brass-tint px-5 py-4 font-semibold text-brass" data-testid="starter-banner">{rb.banner}</div>}
      <p className="text-sm text-ink/60">All amounts in ₹ per unit, before GST. Saved estimates keep the version they were created with; publishing creates a new version.</p>
      <div className="flex flex-wrap gap-2">{sections.map((s) => <button key={s} type="button" onClick={() => setOpen(s)} className={`min-h-[44px] rounded-full border px-4 text-xs font-semibold capitalize ${open === s ? "border-blush-edge bg-blush text-ink" : "border-sand text-forest"}`} data-testid={`rate-section-${s}`}>{s.replace("_", " ")}</button>)}</div>
      <div className="overflow-x-auto rounded-3xl border border-sand bg-white/70">
        <table className="w-full min-w-[640px] text-sm" data-testid={`rate-table-${open}`}>
          <thead className="bg-paper-2 text-left text-[11px] uppercase tracking-[0.14em] text-ink/55"><tr><th className={td}>Item</th><th className={td}>Low</th><th className={td}>High</th></tr></thead>
          <tbody>{leaves(draft[open], open, []).map((x) => (
            <tr key={x.path} className={`border-t border-sand ${bad.has(x.path) ? "bg-red-50" : ""}`} data-testid={`rate-row-${x.path}`}>
              <td className={`${td} capitalize`}>{label(x.path.slice(open.length + 1) || open)}{x.kind === "rate" && open === "ceiling" && x.path.includes("designs") && <span className="ml-2 text-xs text-ink/45">₹ / sq ft</span>}</td>
              {x.kind === "rate" ? ["low", "high"].map((f) => (
                <td key={f} className={td}><input type="number" min="0" disabled={!canEdit} value={x.v[f] / 100} onChange={(e) => edit(x.path, "rate", f, e.target.value)}
                  className="glass h-11 w-32 rounded-xl px-3 font-mono" aria-label={`${label(x.path)} ${f}`} data-testid={`rate-${f}-${x.path}`} /></td>))
                : <td className={td} colSpan={2}><input type="number" step="any" disabled={!canEdit} value={x.v} onChange={(e) => edit(x.path, "num", null, e.target.value)} className="glass h-11 w-32 rounded-xl px-3 font-mono" aria-label={label(x.path)} data-testid={`num-${x.path}`} /></td>}
            </tr>))}</tbody>
        </table>
      </div>
      {error && <div role="alert" className="rounded-2xl border border-red-200 bg-red-50 px-4 py-3 font-semibold text-red-800" data-testid="rate-error">{error.message}{error.fields?.length ? ` — ${error.fields.slice(0, 4).map(label).join(", ")}` : ""}</div>}
      {canEdit && <div className="flex flex-wrap items-center gap-3"><input className="glass h-12 min-w-[260px] flex-1 rounded-2xl px-4" placeholder="What changed? (optional)" value={note} onChange={(e) => setNote(e.target.value)} data-testid="rate-note-input" aria-label="Change note" />
        <PrimaryButton onClick={publish} loading={busy} data-testid="publish-rates-btn">Publish new version</PrimaryButton></div>}
      <section><h2 className="display mb-3 text-3xl">Versions</h2><div className="space-y-2" data-testid="rate-versions">{rb.versions.map((v) => <div key={v.version} className="flex flex-wrap gap-3 rounded-2xl border border-sand bg-white/60 px-4 py-3 text-sm"><b>v{v.version}</b><span>{v.published_label}</span><span>{v.published_by}</span><span className="text-ink/55">{v.note}</span></div>)}</div></section>
    </div>
  );
}
