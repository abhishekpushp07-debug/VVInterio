import { useState } from "react";
import { Link } from "react-router-dom";
import { ArrowLeft, Check, ExternalLink, Eye, Footprints, Images, Loader2, Pencil, Undo2 } from "lucide-react";
import { toast } from "sonner";
import { ItemActions } from "../../components/edit1/ItemActions";
import { api, errMsg } from "../../lib/api";
import "./vv.css";

export const cx = (...a) => a.filter(Boolean).join(" ");
export const errCode = (e) => e?.response?.data?.error?.code;

export const VvButton = ({ children, loading, className, ...p }) => (
  <button {...p} disabled={p.disabled || loading} className={cx("vv-btn inline-flex min-h-[44px] items-center justify-center gap-2 rounded-full px-5 text-sm font-semibold", className)}>
    {loading && <Loader2 className="h-4 w-4 animate-spin" />}{children}
  </button>
);

export const VvQuiet = ({ children, className, ...p }) => (
  <button {...p} className={cx("vv-quiet inline-flex min-h-[40px] items-center justify-center gap-2 rounded-full px-4 text-sm font-semibold disabled:opacity-50", className)}>{children}</button>
);

export function VvShell({ title, sub, back, viewOnly, right, children, testid = "vv-module" }) {
  return (
    <div className="vv pb-24" data-testid={testid}>
      <div className="vv-bar vv-rise mb-8 flex flex-wrap items-center justify-between gap-4 rounded-[26px] px-6 py-5 md:px-8">
        <div className="flex min-w-0 items-center gap-4">
          {back && <Link to={back} className="grid h-11 w-11 shrink-0 place-items-center rounded-full bg-white/15 transition-colors hover:bg-white/25" aria-label="Back" data-testid="vv-back"><ArrowLeft className="h-5 w-5" /></Link>}
          <div className="min-w-0">
            <div className="text-[11px] font-semibold uppercase tracking-[0.22em] text-white/70">Veena Vatika</div>
            <h1 className="display break-words text-2xl leading-tight !text-white sm:text-4xl" data-testid="vv-title">{title}</h1>
            {sub && <div className="mt-1 text-sm text-white/80" data-testid="vv-sub">{sub}</div>}
          </div>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          {viewOnly && <span className="inline-flex items-center gap-1.5 rounded-full bg-white/15 px-3 py-1.5 text-xs font-semibold" data-testid="vv-view-only"><Eye className="h-3.5 w-3.5" />View only</span>}
          {right}
        </div>
      </div>
      {children}
    </div>
  );
}

export function Progress({ count, target, testid }) {
  const pct = target ? Math.min(100, Math.round((count / target) * 100)) : 0;
  return <div className="vv-track h-1.5 w-full overflow-hidden rounded-full" data-testid={testid}><div className="vv-fill h-full rounded-full" style={{ width: `${pct}%` }} /></div>;
}

export function InlineName({ value, onSave, canEdit, testid, className }) {
  const [edit, setEdit] = useState(false);
  const [v, setV] = useState(value);
  if (!canEdit) return <span className={className} data-testid={testid}>{value}</span>;
  if (!edit) return <span className={cx("inline-flex items-center gap-2", className)}><span data-testid={testid}>{value}</span>
    <button onClick={() => { setV(value); setEdit(true); }} className="grid h-11 w-11 place-items-center rounded-full opacity-70 transition-opacity hover:opacity-100" aria-label="Rename" data-testid={`${testid}-edit`}><Pencil className="h-4 w-4" /></button></span>;
  return <form className="inline-flex items-center gap-2" onSubmit={async (e) => { e.preventDefault(); if (!v.trim()) { toast.error("Name can't be empty"); return; } if (await onSave(v.trim())) setEdit(false); }}>
    <input autoFocus value={v} onChange={(e) => setV(e.target.value)} maxLength={80} className="min-h-[40px] rounded-xl border border-white/40 bg-white/95 px-3 text-base text-ink" data-testid={`${testid}-input`} />
    <button type="submit" className="grid h-9 w-9 place-items-center rounded-full bg-white/25" aria-label="Save" data-testid={`${testid}-save`}><Check className="h-4 w-4" /></button>
  </form>;
}

// EDIT1: Edit (focus the link box) + Delete (remove the link; Undo / History restores it) for a walkthrough link
export function WalkActions({ canEdit, path, testid, onDone, edit, className = "" }) {
  return <ItemActions name="this walkthrough link" canEdit={canEdit} className={className} testid={`${testid}-link`} onEdit={edit}
    onDelete={async () => { const r = await api.delete(path); onDone({}); return r; }}
    onUndo={(r) => api.post(`/vv/changes/${r.data.undo_id}/undo`).then(() => onDone(undefined, true))} />;
}

export function WalkLink({ walk, canEdit, path, onSaved, testid = "vv-walk" }) {
  const [url, setUrl] = useState(walk?.url || "");
  const [busy, setBusy] = useState(false);
  const save = async (e) => {
    e.preventDefault();
    if (!url.trim()) return;
    setBusy(true);
    try {
      const r = await api.put(path, { url: url.trim() });
      r.data.ok ? toast.success("Walkthrough link saved") : toast.warning(r.data.message);
      onSaved(r.data);
    } catch (er) { toast.error(errMsg(er)); } finally { setBusy(false); }
  };
  return (
    <div className="glass rounded-[22px] p-5" data-testid={testid}>
      <div className="mb-3 flex items-center gap-2 text-sm font-semibold text-ink/80"><Footprints className="h-4 w-4 vv-text" />Walkthrough
        {walk && <WalkActions canEdit={canEdit} path={path} testid={testid} onDone={onSaved} edit={() => document.querySelector(`[data-testid="${testid}-input"]`)?.focus()} className="ml-auto" />}</div>
      {canEdit && <form onSubmit={save} className="flex flex-col gap-2 sm:flex-row">
        <input value={url} onChange={(e) => setUrl(e.target.value)} placeholder="https://… walkthrough link" className="glass min-h-[44px] min-w-0 flex-1 rounded-2xl px-4 text-sm text-ink" data-testid={`${testid}-input`} />
        <VvButton type="submit" loading={busy} className="whitespace-nowrap" data-testid={`${testid}-save`}>Save link</VvButton>
      </form>}
      {walk ? <div className="mt-3 flex flex-wrap items-center gap-2">
        {!walk.ok && <span className="vv-tint rounded-full border px-3 py-1.5 text-xs font-semibold" data-testid={`${testid}-warning`}>{walk.message}</span>}
        <a href={walk.auto_walk} target="_blank" rel="noreferrer" className="vv-quiet inline-flex min-h-[40px] items-center gap-2 rounded-full px-4 text-sm font-semibold" data-testid={`${testid}-auto`}><Footprints className="h-4 w-4" />Auto walk<ExternalLink className="h-3.5 w-3.5 opacity-60" /></a>
        <a href={walk.gallery} target="_blank" rel="noreferrer" className="vv-quiet inline-flex min-h-[40px] items-center gap-2 rounded-full px-4 text-sm font-semibold" data-testid={`${testid}-gallery`}><Images className="h-4 w-4" />Gallery<ExternalLink className="h-3.5 w-3.5 opacity-60" /></a>
      </div> : <p className="mt-2 text-sm text-ink/55" data-testid={`${testid}-none`}>No link yet.</p>}
    </div>
  );
}

const when = (iso) => new Intl.DateTimeFormat("en-IN", { timeZone: "Asia/Kolkata", day: "numeric", month: "short", hour: "numeric", minute: "2-digit" }).format(new Date(iso));

export function Changes({ rows, canEdit, onUndone, testid = "vv-changes" }) {
  const undo = async (id) => {
    try { const r = await api.post(`/vv/changes/${id}/undo`); toast.success(r.data.message ? r.data.message : r.data.patterns !== undefined ? `Undone — ${r.data.patterns} pattern${r.data.patterns === 1 ? "" : "s"} ${r.data.restored ? "restored" : "removed"}` : r.data.back !== undefined ? `Undone — ${r.data.back} flat${r.data.back === 1 ? "" : "s"} back` : `Undone — ${r.data.removed} removed${r.data.kept ? `, ${r.data.kept} kept (in use)` : ""}`); onUndone(); }
    catch (er) { toast.error(errMsg(er)); }
  };
  if (!rows?.length) return null;
  return (
    <section className="mt-12" data-testid={testid}>
      <h2 className="mb-4 text-base font-semibold text-ink/80 md:text-lg">Recent changes</h2>
      <ul className="glass divide-y divide-forest/10 rounded-[22px]">
        {rows.map((c) => <li key={c.id} className="flex flex-wrap items-center justify-between gap-3 px-5 py-3 text-sm" data-testid={`vv-change-${c.id}`}>
          <span className={cx("text-ink/80", c.undone_at && "line-through opacity-50")}>{c.text}</span>
          <span className="flex items-center gap-3 text-xs text-ink/50">{c.by} · {when(c.at)}
            {canEdit && c.can_undo && <VvQuiet onClick={() => undo(c.id)} className="min-h-[32px] px-3 text-xs" data-testid={`vv-undo-${c.id}`}><Undo2 className="h-3.5 w-3.5" />Undo</VvQuiet>}
          </span>
        </li>)}
      </ul>
    </section>
  );
}
