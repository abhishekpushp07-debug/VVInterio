import { useCallback, useEffect, useRef, useState } from "react";
import { BedDouble, ChevronDown, Home, Sofa, UtensilsCrossed, Bath, BookOpen, ChefHat, Flame, Sun, DoorOpen, NotebookPen, WashingMachine } from "lucide-react";
import { toast } from "sonner";
import { api, errWithRef } from "../../lib/api";
import { NumberedList } from "./NumberedList";

// NOTE1 — Summary: numbered Notes per room (room-plan order) + Whole home, then numbered Remarks. Each room saves on its own (Save · Next room),
// "Saved · <time>" / "Unsaved changes", Undo for 10 s; a failed save keeps the text as a draft in this tab and retries on the next Save.
const ICON = [[/wash|bath|toilet|powder/i, Bath], [/kitchen/i, ChefHat], [/utility|laundry/i, WashingMachine], [/balcon|terrace|deck/i, Sun], [/foyer|entr|lobby/i, DoorOpen],
  [/study|office/i, BookOpen], [/puja|pooja|mandir/i, Flame], [/dining/i, UtensilsCrossed], [/bed|guest|kid|master|wardrobe/i, BedDouble], [/living|drawing|family|lounge/i, Sofa],
  [/whole/i, Home]];  // by room kind, washrooms before bedrooms ("Master washroom" → bath); anything else → a neutral notebook
const iconOf = (name) => (ICON.find(([rx]) => rx.test(name)) || [null, NotebookPen])[1];
const time = (at) => (at ? new Date(at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }) : "");
const tidy = (ps) => ps.map((p) => p.trim()).filter(Boolean);
const same = (a, b) => JSON.stringify(tidy(a)) === JSON.stringify(tidy(b));

function useSaver(sid, key, doc, onSaved) {
  const dk = `note1:${sid}:${key}`;
  const [pts, setPts] = useState(() => JSON.parse(sessionStorage.getItem(dk) || "null") || doc.points);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState(null);
  const base = useRef(doc.rev);
  const dirty = !same(pts, doc.points);
  useEffect(() => { if (dirty) sessionStorage.setItem(dk, JSON.stringify(pts)); else sessionStorage.removeItem(dk); }, [pts, dirty, dk]);
  const save = useCallback(async () => {
    setBusy(true); setErr(null);
    try {
      const r = await api.put(`/note1/${sid}/${key}`, { points: tidy(pts), base_rev: base.current });
      base.current = r.data.rev;
      sessionStorage.removeItem(dk);
      onSaved(key, r.data);
      if (r.data.notice) toast.warning(r.data.notice);
      toast(`Saved · ${time(r.data.at)}`, { duration: 10000, action: { label: "Undo", onClick: () => api.post(`/note1/${sid}/undo`, { undo_id: r.data.undo_id }).then((u) => { setPts(u.data.points); onSaved(key, u.data); }).catch((e) => toast.error(errWithRef(e, "Couldn't undo"))) } });
      return true;
    } catch (e) {
      setErr(errWithRef(e, "Couldn't save — try again"));
      return false;
    } finally { setBusy(false); }
  }, [sid, key, pts, dk, onSaved]);
  return { pts, setPts, dirty, busy, err, save };
}

function Section({ sid, room, open, onToggle, onNext, last, canEdit, onSaved, registerDirty }) {
  const s = useSaver(sid, room.id, room, onSaved);
  const Icon = iconOf(room.name);
  useEffect(() => registerDirty(room.id, s.dirty ? { name: room.name, save: s.save } : null), [s.dirty, s.save]);  // eslint-disable-line react-hooks/exhaustive-deps -- the leave guard
  const n = tidy(s.pts).length;
  return <section className="border-b border-ink/10 last:border-0" data-testid={`note1-room-${room.id}`}>
    <button type="button" onClick={onToggle} aria-expanded={open} className="flex min-h-[60px] w-full items-center gap-4 px-1 text-left" data-testid={`note1-room-toggle-${room.id}`}>
      <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-paper-2 text-ink"><Icon className="h-[18px] w-[18px]" strokeWidth={1.5} /></span>
      <span className="min-w-0 flex-1"><span className="block truncate font-serif text-xl text-ink">{room.name}</span>
        <span className="block text-xs text-ink/65" data-testid={`note1-room-count-${room.id}`}>{n ? `${n} ${n === 1 ? "note" : "notes"}` : "No notes yet"}
          {s.dirty ? <span className="font-semibold text-[#8A4F0E]" data-testid={`note1-room-dirty-${room.id}`}> · <span className="mr-1 inline-block h-1.5 w-1.5 rounded-full bg-current align-middle" />Unsaved changes</span>
            : room.at ? ` · Saved · ${time(room.at)}` : ""}</span></span>
      <ChevronDown className={`h-5 w-5 shrink-0 text-ink/40 transition-transform ${open ? "rotate-180" : ""}`} />
    </button>
    {open && <div className="pb-5 pl-0 pr-0 sm:pl-14 sm:pr-1">
      <NumberedList points={s.pts} onChange={s.setPts} readOnly={!canEdit} testid={`note1-list-${room.id}`} />
      {s.err && <p className="mt-2 text-sm text-[#A2384B]" role="alert" data-testid={`note1-error-${room.id}`}>{s.err} · your text is kept</p>}
      {canEdit && <div className="mt-4 flex flex-wrap gap-2">
        <button type="button" disabled={s.busy || !s.dirty} onClick={s.save} className="min-h-[44px] rounded-full bg-ink px-6 text-sm font-semibold text-white transition-opacity disabled:opacity-35" data-testid={`note1-save-${room.id}`}>{s.busy ? "Saving…" : "Save"}</button>
        {!last && <button type="button" onClick={onNext} className="min-h-[44px] rounded-full border border-ink/15 px-6 text-sm font-semibold text-ink hover:bg-paper-2" data-testid={`note1-next-${room.id}`}>Next room</button>}
      </div>}
    </div>}
  </section>;
}

function Remarks({ sid, doc, canEdit, onSaved, registerDirty }) {
  const s = useSaver(sid, "remarks", doc, onSaved);
  useEffect(() => registerDirty("remarks", s.dirty ? { name: "Remarks", save: s.save } : null), [s.dirty, s.save]);  // eslint-disable-line react-hooks/exhaustive-deps -- the leave guard
  return <section className="rounded-[28px] bg-[#FBF7EF] p-6 ring-1 ring-ink/10 sm:p-8" data-testid="note1-remarks">
    <div className="flex flex-wrap items-baseline justify-between gap-3"><div><p className="text-[11px] font-semibold uppercase tracking-[0.22em] text-ink/50">At the end</p>
      <h3 className="mt-1 font-serif text-3xl text-ink">Remarks</h3></div>
      <span className="text-xs text-ink/55" data-testid="note1-remarks-status">{s.dirty ? "Unsaved changes" : doc.at ? `Saved · ${time(doc.at)}` : ""}</span></div>
    {doc.legacy && !s.dirty && <p className="mt-3 text-xs text-ink/55" data-testid="note1-remarks-legacy">Point 1 is the earlier remark — it stays as it was.</p>}
    <div className="mt-5"><NumberedList points={s.pts} onChange={s.setPts} readOnly={!canEdit} testid="note1-remarks-list" placeholder="A remark for the whole project — Enter for the next one" /></div>
    {s.err && <p className="mt-2 text-sm text-[#A2384B]" role="alert" data-testid="note1-remarks-error">{s.err} · your text is kept</p>}
    {canEdit && <button type="button" disabled={s.busy || !s.dirty} onClick={s.save} className="mt-5 min-h-[44px] rounded-full bg-ink px-6 text-sm font-semibold text-white disabled:opacity-35" data-testid="note1-remarks-save">{s.busy ? "Saving…" : "Save remarks"}</button>}
  </section>;
}

export function SummaryNotes({ sid }) {
  const [d, setD] = useState(null);
  const [open, setOpen] = useState(null);
  const dirty = useRef({});
  const registerDirty = useCallback((k, v) => { if (v) dirty.current[k] = v; else delete dirty.current[k]; }, []);
  useEffect(() => { if (sid) api.get(`/note1/${sid}`).then((r) => { setD(r.data); setOpen(r.data.rooms[0]?.id); }).catch((e) => setD({ error: errWithRef(e, "Couldn't load notes") })); }, [sid]);
  useEffect(() => {  // leave guard: closing / reloading the tab with unsaved notes asks first (drafts are also kept in this tab)
    const store = dirty.current;
    const g = (e) => { if (Object.keys(store).length) { e.preventDefault(); e.returnValue = ""; } };
    window.addEventListener("beforeunload", g);
    // chapter switch: the typed text stays as a per-room draft (restored on return); this toast stays until saved or dismissed
    return () => { window.removeEventListener("beforeunload", g); const left = Object.values(store); if (left.length) toast(`Save ${left.map((x) => x.name).join(", ")} notes?`, { id: "note1-leave", duration: Infinity, closeButton: true, description: "Your text is kept as a draft.", action: { label: "Save", onClick: () => left.forEach((x) => x.save()) } }); };
  }, []);
  const onSaved = useCallback((key, doc) => setD((x) => (key === "remarks" ? { ...x, remarks: { ...doc, legacy: false } } : { ...x, rooms: x.rooms.map((r) => (r.id === key ? { ...r, ...doc } : r)) })), []);
  if (!d) return <div className="h-40 animate-pulse rounded-[28px] bg-paper-2" data-testid="note1-loading" />;
  if (d.error) return <p className="text-sm text-[#A2384B]" role="alert" data-testid="note1-load-error">{d.error}</p>;
  return <div className="space-y-6" data-testid="note1-summary">
    <section className="rounded-[28px] bg-white/80 p-6 ring-1 ring-ink/10 sm:p-8" data-testid="note1-notes">
      <p className="text-[11px] font-semibold uppercase tracking-[0.22em] text-ink/50">Notes</p>
      <h3 className="mt-1 font-serif text-3xl text-ink">Notes for each space</h3>
      {!d.can_edit && <p className="mt-2 text-xs text-ink/55" data-testid="note1-readonly">Read only</p>}
      <div className="mt-4">{d.rooms.map((r, i) => <Section key={r.id} sid={sid} room={r} open={open === r.id} onToggle={() => setOpen(open === r.id ? null : r.id)} last={i === d.rooms.length - 1}
        onNext={() => setOpen(d.rooms[i + 1]?.id)} canEdit={d.can_edit} onSaved={onSaved} registerDirty={registerDirty} />)}</div>
    </section>
    <Remarks sid={sid} doc={d.remarks} canEdit={d.can_edit} onSaved={onSaved} registerDirty={registerDirty} />
  </div>;
}
