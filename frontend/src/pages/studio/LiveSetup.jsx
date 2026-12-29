import { useCallback, useEffect, useRef, useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { AlertTriangle, Check, Circle, ExternalLink, Upload } from "lucide-react";
import { toast } from "sonner";
import { api, errWithRef, media } from "../../lib/api";
import { useAuth } from "../../lib/auth";
import { PageHead } from "../../components/glass";
import { SafeImg } from "../../components/SafeImg";
import { BookHealth } from "./BookHealth";
import { InDesignInMeeting } from "./InDesignInMeeting";

// LIVE1 P4 + P6: Studio → Missing pictures (Owner, Designer) with Re-upload / Mark as gone, the Studio home banner, and the Owner's Live setup page
const when = (s) => (s ? new Date(s).toLocaleString("en-IN", { day: "numeric", month: "short", hour: "numeric", minute: "2-digit" }) : "");
const btn = "inline-flex min-h-[44px] items-center gap-2 rounded-full px-4 text-sm font-semibold transition-colors disabled:opacity-50";

export function MissingBanner() {  // Studio home: Owner + Designer only
  const { user } = useAuth();
  const [n, setN] = useState(0);
  useEffect(() => { if (["Owner", "Designer"].includes(user?.role)) api.get("/live1/missing/count").then((r) => setN(r.data.count)).catch(() => {}); }, [user]);
  if (!n) return null;
  return <Link to="/studio/missing-pictures" className="mb-8 flex flex-wrap items-center gap-3 rounded-[22px] bg-[#F6EDE4] px-5 py-4 text-sm font-semibold text-[#7A4B0B] ring-1 ring-[#C9A227]/40" data-testid="home-missing-banner">
    <AlertTriangle className="h-5 w-5" /><span data-testid="home-missing-count">{n} {n === 1 ? "picture is" : "pictures are"} missing</span><span className="ml-auto underline underline-offset-2">Re-upload or mark as gone</span></Link>;
}

export function LiveSetupAutoShow() {  // after a new deploy the Owner lands on Live setup once (until done or dismissed)
  const { user } = useAuth();
  const nav = useNavigate();
  const { pathname } = useLocation();
  useEffect(() => {
    // LIVE2/HJ4 P0: only right after sign-in or on the staff home — never redirects a profile, meeting or any other page
    const after = sessionStorage.getItem("vv_after_signin") === pathname;
    if (user?.role !== "Owner" || !(after || pathname === "/studio/home")) return;
    sessionStorage.removeItem("vv_after_signin");
    api.get("/live1/setup").then((r) => {
      const k = `live1-shown-${r.data.version}`;
      if (window.location.pathname !== pathname) return;  // they moved on meanwhile: leave them be
      if (r.data.auto_show && !sessionStorage.getItem(k)) { sessionStorage.setItem(k, "1"); nav("/studio/live-setup"); }
    }).catch(() => {});
  }, [user, nav, pathname]);
  return null;
}

function Row({ r, reload }) {
  const pick = useRef(null);
  const [busy, setBusy] = useState(false);
  const run = async (fn, ok) => { setBusy(true); try { await fn(); toast.success(ok); reload(); } catch (e) { toast.error(errWithRef(e, "That didn't work")); } finally { setBusy(false); } };
  const up = (f) => f && run(() => { const fd = new FormData(); fd.append("file", f); return api.post(`/live1/reupload/${r.asset_id}`, fd, { timeout: 120000 }); }, "Picture replaced — every link keeps working");
  return <li className="flex min-w-0 flex-wrap items-center gap-3 rounded-2xl bg-white/60 px-4 py-3" data-testid={`missing-row-${r.asset_id}`}>
    <SafeImg src={media(r.asset_id, "card")} alt="" className="h-28 w-36 shrink-0 rounded-xl object-cover" />
    <div className="min-w-0 flex-1 basis-full sm:basis-auto"><p className="truncate font-mono text-xs text-ink/70">{r.asset_id}</p>
      <p className="text-xs text-ink/55">Seen on {(r.surfaces || []).join(", ") || "—"} · last {when(r.last_seen)} · {r.reports || 1}×</p></div>
    <button type="button" disabled={busy} onClick={() => pick.current?.click()} className={`${btn} bg-ink text-white`} data-testid={`missing-reupload-${r.asset_id}`}><Upload className="h-4 w-4" />Re-upload</button>
    <input ref={pick} type="file" accept="image/*" hidden onChange={(e) => up(e.target.files?.[0])} />
    <button type="button" disabled={busy} onClick={() => run(() => api.post(`/live1/missing/${r.asset_id}/gone`), "Marked as gone")} className={`${btn} text-ink ring-1 ring-ink/20`} data-testid={`missing-gone-${r.asset_id}`}>Mark as gone</button>
  </li>;
}

export function MissingPictures() {
  const [d, setD] = useState(null);
  const load = useCallback(() => api.get("/live1/missing").then((r) => setD(r.data)).catch((e) => setD({ error: errWithRef(e, "Couldn't load") })), []);
  useEffect(() => { load(); }, [load]);
  return <div className="space-y-6" data-testid="missing-pictures">
    <PageHead eyebrow="Studio" title="Missing pictures"><p className="max-w-2xl text-sm text-ink/60">Pictures that could not open on a staff page. Re-upload keeps the same picture id, so every link, heart, board and book keeps working.</p></PageHead>
    {!d ? <div className="h-24 animate-pulse rounded-2xl bg-white/40" /> : d.error ? <p className="text-sm text-[#A2384B]">{d.error}</p>
      : !d.rows.length ? <p className="rounded-2xl bg-white/60 p-6 text-sm text-ink/60" data-testid="missing-empty">No missing pictures. Everything opens.</p>
      : <ul className="max-w-3xl space-y-2">{d.rows.map((r) => <Row key={r.asset_id} r={r} reload={load} />)}</ul>}
  </div>;
}

export function LiveSetup() {
  const { user } = useAuth();
  const [d, setD] = useState(null);
  const load = useCallback(() => api.get("/live1/setup").then((r) => setD(r.data)).catch((e) => setD({ error: errWithRef(e, "Couldn't load") })), []);
  useEffect(() => { load(); const t = setInterval(load, 8000); return () => clearInterval(t); }, [load]);
  const looked = () => api.post("/live1/setup/looked", { done: true }).then(load);
  const dismiss = () => api.post("/live1/setup/dismiss").then(() => { toast("Live setup closed until the next deploy"); load(); });
  if (!d) return <div className="h-40 animate-pulse rounded-2xl bg-white/40" />;
  if (d.error) return <p className="text-sm text-[#A2384B]">{d.error}</p>;
  return <div className="max-w-3xl space-y-6" data-testid="live-setup">
    <PageHead eyebrow={`${d.label} · build ${String(d.version).slice(0, 8)}`} title="Live setup"><p className="max-w-2xl text-sm text-ink/60">Each step ticks by itself from what this site really has.</p></PageHead>
    {user?.role === "Owner" && <BookHealth />}
    {user?.role === "Owner" && <InDesignInMeeting testid="live-indesign-in-meeting" />}
    <ol className="space-y-2">{d.steps.map((s, i) => <li key={s.id} className="flex min-w-0 flex-wrap items-center gap-3 rounded-2xl bg-white/60 px-4 py-3" data-testid={`live-step-${s.id}`}>
      <span className="text-xs font-semibold tabular-nums text-ink/40">{String(i + 1).padStart(2, "0")}</span>
      {s.done ? <Check className="h-5 w-5 shrink-0 text-[#1E5B2E]" data-testid={`live-step-${s.id}-done`} /> : <Circle className="h-5 w-5 shrink-0 text-ink/30" data-testid={`live-step-${s.id}-todo`} />}
      <div className="min-w-0 flex-1"><p className="font-semibold text-ink">{s.label}{s.status_only ? " · status only" : ""}</p>
        {s.detail && <p className="truncate text-xs text-ink/55">{typeof s.detail === "string" ? s.detail : Object.entries(s.detail).filter(([, v]) => v !== null && v !== undefined && typeof v !== "object").map(([k, v]) => `${k.replace(/_/g, " ")}: ${v}`).join(" · ")}</p>}</div>
      {s.action && !s.done && <button type="button" onClick={() => api.post(s.action.post, {}, { timeout: 120000 }).then(() => { toast.success(s.action.done); load(); }, (e) => toast.error(errWithRef(e, "Couldn't do that")))}
        className={`${btn} bg-ink text-white`} data-testid={`live-step-${s.id}-action`}>{s.action.label}</button>}
      {s.manual && !s.done && <button type="button" onClick={looked} className={`${btn} bg-ink text-white`} data-testid="live-step-looked-tick">I've looked</button>}
      {s.go && <Link to={s.go} className={`${btn} text-ink ring-1 ring-ink/20`} data-testid={`live-step-${s.id}-go`}>Go there<ExternalLink className="h-3.5 w-3.5" /></Link>}
    </li>)}</ol>
    <div className="flex flex-wrap items-center gap-3"><span className="text-sm font-semibold text-ink" data-testid="live-setup-state">{d.all_done ? "All done" : `${d.steps.filter((s) => s.done).length} of ${d.steps.filter((s) => s.done !== null).length} done`}</span>
      {!d.dismissed && <button type="button" onClick={dismiss} className={`${btn} text-ink/70 ring-1 ring-ink/15`} data-testid="live-setup-dismiss">Close until the next deploy</button>}</div>
  </div>;
}
