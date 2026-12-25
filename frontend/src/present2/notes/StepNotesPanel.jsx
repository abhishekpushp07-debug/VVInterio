import { useEffect, useRef, useState } from "react";
import { Sheet, SheetContent, SheetDescription, SheetHeader, SheetTitle } from "../../components/ui/sheet";
import { errWithRef } from "../../lib/api";
import { NumberedList } from "./NumberedList";
import { saveStep, undoToast } from "./notes2";

const drafts = {};  // NOTE2: unsaved / failed text survives closing the panel (this tab)
const tidy = (ps) => ps.map((p) => p.trim()).filter(Boolean);
const time = (at) => (at ? new Date(at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }) : "");

export default function StepNotesPanel({ sid, step, room, roomWise, d, onClose }) {
  const rooms = d?.rooms || [];
  const [rm, setRm] = useState(roomWise && rooms.some((r) => r.id === room) ? room : "whole");
  const key = `${sid}|${step}|${rm}`;
  const saved = d?.steps?.[`${step}|${rm}`];
  const [pts, setPtsState] = useState(() => drafts[key] || saved?.points || []);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState(null);
  const lim = d?.limits || { len: 500, points: 30 };
  const touched = useRef(false);
  useEffect(() => { if (!touched.current) setPtsState(drafts[key] || saved?.points || []); }, [key, saved?.rev]);  // eslint-disable-line react-hooks/exhaustive-deps -- notes that arrive after opening show up (never over typed text)
  const setPts = (p) => { const n = p.slice(0, lim.points).map((x) => x.slice(0, lim.len)); touched.current = true; drafts[key] = n; setPtsState(n); };
  const pick = (id) => { touched.current = false; setRm(id); setErr(null); setPtsState(drafts[`${sid}|${step}|${id}`] || d?.steps?.[`${step}|${id}`]?.points || []); };
  const dirty = JSON.stringify(tidy(pts)) !== JSON.stringify(saved?.points || []);
  const save = async () => {
    setBusy(true); setErr(null);
    try { const r = await saveStep(sid, step, rm, tidy(pts)); delete drafts[key]; touched.current = false; setPtsState(r.points || []); undoToast(sid, r, `Saved · ${time(r.at) || "removed"}`); }
    catch (e) { setErr(errWithRef(e, "Not saved")); }
    finally { setBusy(false); }
  };
  const label = d?.labels?.[step] || "This step";
  const items = Object.values(d?.items || {}).filter((x) => x.step === step);
  return <Sheet open onOpenChange={(o) => !o && onClose()}>
    <SheetContent side="right" className="z-[200] flex w-full flex-col gap-4 overflow-y-auto bg-[#FBF7EF] sm:max-w-md" data-testid="note2-panel">
      <SheetHeader className="text-left"><SheetTitle className="font-serif text-3xl text-ink" data-testid="note2-panel-title">Notes · {label}</SheetTitle>
        <SheetDescription className="text-xs text-ink/60">{d?.no_flat ? "Bring the flat first — notes are kept with the flat." : d?.can_edit ? `Up to ${lim.points} points · ${lim.len} characters each` : "Read only"}</SheetDescription></SheetHeader>
      {d?.error && <p className="text-sm text-[#A2384B]" role="alert" data-testid="note2-load-error">{d.error}</p>}
      {roomWise && rooms.length > 1 && <div className="flex flex-wrap gap-1.5" data-testid="note2-rooms">{rooms.map((r) => { const n = d.steps?.[`${step}|${r.id}`]?.points?.length;
        return <button key={r.id} type="button" onClick={() => pick(r.id)} className={`min-h-[36px] rounded-full px-3 text-xs font-semibold ${r.id === rm ? "bg-ink text-white" : "bg-white text-ink ring-1 ring-ink/10"}`}
          data-testid={`note2-room-${r.id}`} aria-pressed={r.id === rm}>{r.name}{n ? ` · ${n}` : ""}</button>; })}</div>}
      {!d?.no_flat && !d?.error && d && <>
        <NumberedList points={pts} onChange={setPts} readOnly={!d.can_edit} testid="note2-list" maxLen={lim.len} maxPoints={lim.points} />
        {err && <p className="text-sm font-semibold text-[#A2384B]" role="alert" data-testid="note2-error">Not saved · {err.replace(/^Not saved — ?/, "")} · your text is kept</p>}
        {d.can_edit && <div className="flex flex-wrap items-center gap-3">
          <button type="button" disabled={busy || !dirty} onClick={save} className="min-h-[44px] rounded-full bg-ink px-6 text-sm font-semibold text-white disabled:opacity-35" data-testid="note2-save">{busy ? "Saving…" : err ? "Retry" : "Save notes"}</button>
          <span className="text-xs text-ink/55" data-testid="note2-status">{dirty ? "Unsaved changes" : saved?.at ? `Saved · ${time(saved.at)}` : ""}</span></div>}
        {items.length > 0 && <section className="border-t border-ink/10 pt-3" data-testid="note2-panel-items"><p className="mb-1 text-[11px] font-semibold uppercase tracking-[0.14em] text-ink/50">On items</p>
          <ul className="space-y-1.5">{items.map((x) => <li key={x.item_key} className="text-sm"><span className="font-semibold">{x.title || "Item"}</span> — {x.text}</li>)}</ul></section>}
      </>}
    </SheetContent>
  </Sheet>;
}
