import { useCallback, useEffect, useState } from "react";
import { CheckCircle2, Download, FileText, Loader2, RotateCcw, SlidersHorizontal } from "lucide-react";
import { toast } from "sonner";
import { NotesGroups } from "./NotesGroups";
import { src } from "../../present2/cards/Card";
import { api, errMsg } from "../../lib/api";
import { BookOptions } from "../../present2/BookDraft";

// MEET3 — the family's confirmed selections (meeting versions + Selection reviews). The PDF is made here, in the background, from the frozen version.
const when = (s) => new Date(s).toLocaleString("en-IN", { day: "numeric", month: "short", hour: "numeric", minute: "2-digit" });
const btn = "inline-flex min-h-[44px] items-center gap-2 rounded-full px-4 text-sm font-semibold transition-colors disabled:opacity-50";

async function save(url, name) {  // in-app download, never a new tab
  const r = await api.get(url, { responseType: "blob", timeout: 60000 });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(r.data); a.download = name; a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 4000);
}

function HomeList({ r }) {  // HOME H3 REQ-3085/3086: the version's own frozen Home designs + what changed since the one before
  const ch = r.home_changes;
  const line = (k, label) => ch?.[k]?.length > 0 && <li data-testid={`confirmed-home-${k}-${r.id}`}><b>{label}:</b> {ch[k].map((x) => `${x.title}${x.room ? ` (${x.room})` : ""}`).join(", ")}</li>;
  return <details className="w-full pl-6" data-testid={`confirmed-home-${r.id}`}><summary className="cursor-pointer text-sm font-semibold text-ink/75">Home designs in {r.label} ({r.home.length})</summary>
    <ul className="mt-2 grid gap-2 sm:grid-cols-2">{r.home.map((h) => <li key={h.key} className="flex items-center gap-3 rounded-xl bg-white/60 p-2" data-testid={`confirmed-home-item-${h.key}`}>
      {h.picture_asset ? <img src={src(`/api/media/${h.picture_asset}/thumb`)} alt={h.title} className="h-12 w-16 shrink-0 rounded-lg object-cover" /> : <span className="flex h-12 w-16 shrink-0 items-center justify-center rounded-lg bg-ink/5 text-[10px] text-ink/50">Picture to follow</span>}
      <span className="min-w-0"><span className="block truncate text-sm font-semibold text-ink">{h.title}</span><span className="block text-xs text-ink/55">{h.room}</span>
        <span className="mt-1 flex gap-1">{(h.colours || []).slice(0, 6).map((c, i) => <span key={i} className="h-3.5 w-3.5 rounded-full ring-1 ring-black/10" style={{ background: c.hex }} />)}</span></span></li>)}</ul>
    {ch && (ch.added.length || ch.removed.length || ch.noted.length) > 0 && <ul className="mt-2 space-y-0.5 text-xs text-ink/70" data-testid={`confirmed-home-changes-${r.id}`}>{line("added", "Added")}{line("removed", "Removed")}{line("noted", "Note changed")}</ul>}
  </details>;
}

function Row({ fid, r, can, reload }) {
  const [busy, setBusy] = useState(false);
  const last = r.revisions[r.revisions.length - 1];
  const make = async () => {
    setBusy(true);
    try { await api.post(`/meet3/families/${fid}/versions/${r.id}/pdf`); toast.success(`Making the PDF of ${r.label}`); reload(); } catch (e) { toast.error(errMsg(e)); } finally { setBusy(false); }
  };
  const url = (rev) => (r.kind === "selection" ? `/families/${fid}/selections/${r.id}/pdf` : `/meet3/families/${fid}/versions/${r.id}/pdf/${rev.rev}`);
  const dl = (rev) => save(url(rev), `${r.label}${r.kind === "meeting" ? ` r${rev.rev}` : ""}.pdf`).catch(() => toast.error("Couldn't download — try again"));
  return <li className="flex flex-wrap items-center gap-2 rounded-2xl bg-white/55 px-4 py-3" data-testid={`confirmed-row-${r.id}`}>
    <div className="min-w-0 flex-1 basis-full sm:basis-auto"><p className="flex items-center gap-2 font-semibold text-ink"><CheckCircle2 className="h-4 w-4 text-[#1E5B2E]" />{r.label}</p>
      <p className="text-xs text-ink/60">{when(r.at)}{r.by ? ` · ${r.by}` : ""}{r.counts ? ` · ${r.counts.picked} chosen` : ""}</p></div>
    {r.pdf === "to_make" && <span className="rounded-full bg-[#F4E3C7] px-3 py-1 text-xs font-semibold text-[#7A4B0B]" data-testid={`confirmed-ready-${r.id}`}>Ready for PDF</span>}
    {r.pdf === "making" && <span className="inline-flex items-center gap-1.5 text-sm text-ink/70" data-testid={`confirmed-making-${r.id}`}><Loader2 className="h-4 w-4 animate-spin" />Making the PDF…</span>}
    {r.pdf === "failed" && <span className="text-sm font-semibold text-[#A2384B]" data-testid={`confirmed-failed-${r.id}`}>Couldn't make the PDF · Ref {r.job?.ref}</span>}
    {last && r.pdf !== "making" && <button type="button" onClick={() => dl(last)} className={`${btn} bg-ink text-white`} data-testid={`confirmed-download-${r.id}`}><Download className="h-4 w-4" />Download{r.revisions.length > 1 ? ` r${last.rev}` : ""}</button>}
    {can && r.kind === "meeting" && r.pdf !== "making" && <button type="button" disabled={busy} onClick={make} className={`${btn} ${last ? "border border-ink/20 text-ink" : "bg-ink text-white"}`} data-testid={`confirmed-make-${r.id}`}>
      {r.pdf === "failed" ? <><RotateCcw className="h-4 w-4" />Retry</> : last ? "Make again" : <><FileText className="h-4 w-4" />Create PDF</>}</button>}
    {r.revisions.length > 1 && <div className="flex w-full flex-wrap gap-1 pl-6 text-xs text-ink/55" data-testid={`confirmed-revs-${r.id}`}>Earlier:{r.revisions.slice(0, -1).map((x) =>
      <button key={x.rev} type="button" onClick={() => dl(x)} className="underline underline-offset-2 hover:text-ink">r{x.rev}</button>)}</div>}
    {last?.missing?.length > 0 && r.pdf !== "making" && <details className="w-full pl-6" data-testid={`confirmed-missing-${r.id}`}><summary className="cursor-pointer text-sm font-semibold text-[#7A4B0B]">Missing pictures ({last.missing.length})</summary>
      <ul className="mt-1 list-disc pl-5 text-xs text-ink/65">{last.missing.map((m) => <li key={m}>{m}</li>)}</ul></details>}
    {r.home?.length > 0 && <HomeList r={r} />}
    {r.notes2?.length > 0 && <details className="w-full pl-6" data-testid={`confirmed-notes-${r.id}`}><summary className="cursor-pointer text-sm font-semibold text-ink/75">Notes in {r.label}</summary>
      <div className="mt-2"><NotesGroups groups={r.notes2} testid={`confirmed-notes-${r.id}-list`} /></div></details>}
  </li>;
}

export function ConfirmedSelections({ fid, className = "glass rounded-[26px] p-5" }) {
  const [d, setD] = useState(null);
  const [opts, setOpts] = useState(null);
  const load = useCallback(() => api.get(`/meet3/families/${fid}/confirmed`).then((r) => setD(r.data)).catch((e) => setD({ error: errMsg(e) })), [fid]);
  useEffect(() => { load(); }, [load]);
  const making = d?.rows?.some((r) => r.pdf === "making");
  useEffect(() => { if (!making) return undefined; const t = setInterval(load, 2500); return () => clearInterval(t); }, [making, load]);
  return <section className={className} data-testid="confirmed-selections">
    <div className="flex flex-wrap items-center gap-2"><div className="eyebrow">Confirmed selections</div>
      {d?.to_make > 0 && <span className="rounded-full bg-[#F4E3C7] px-2.5 py-0.5 text-xs font-semibold text-[#7A4B0B]" data-testid="confirmed-to-make">{d.to_make} ready for PDF</span>}
      {d?.can_make && [...new Set(d.rows.filter((r) => r.kind === "meeting").map((r) => r.unit_id))].map((u, i, all) => <button key={u} type="button" onClick={() => setOpts(u)}
        className={`${btn} ml-auto text-ink/70 hover:bg-white/60`} data-testid={`confirmed-book-options-${u}`}><SlidersHorizontal className="h-4 w-4" />Book options{all.length > 1 ? ` · flat ${i + 1}` : ""}</button>)}</div>
    {d?.can_make && <p className="mt-1 text-xs text-ink/55">Book options are used by the next Create PDF / Make again.</p>}
    {opts && <BookOptions fid={fid} unitId={opts} onClose={() => setOpts(null)} onSaved={load} />}
    {!d ? <div className="mt-3 h-16 animate-pulse rounded-2xl bg-white/40" /> : d.error ? <p className="mt-2 text-sm text-ink/60">{d.error}</p>
      : <ul className="mt-3 space-y-2">{d.rows.map((r) => <Row key={r.id} fid={fid} r={r} can={d.can_make} reload={load} />)}
        {!d.rows.length && <li className="text-sm text-ink/55" data-testid="confirmed-empty">Nothing confirmed yet — Confirm in the meeting freezes their choices here.</li>}</ul>}
  </section>;
}
