import { useState } from "react";
import { Heart, X } from "lucide-react";
import { Toggle } from "../../components/kit";

// CARD1 — Heart sheet: current room ON, "Also use in…" toggles for this flat's spaces, "Whole home" for designs / boards / vibes / colours.
const WHOLE = ["design", "poster", "vibe", "colour"];

export function HeartSheet({ c, spaces, current, saved, onSave, onRemove, onClose }) {
  const start = saved?.rooms?.length ? saved.rooms : current ? [current] : [];
  const [rooms, setRooms] = useState(new Set(start.filter(Boolean)));
  const [whole, setWhole] = useState(WHOLE.includes(c.kind) && (saved ? saved.rooms.includes(null) : !current));
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState(null);
  const flip = (id, on) => setRooms((r) => { const n = new Set(r); if (on) n.add(id); else n.delete(id); return n; });
  const save = async () => {
    setBusy(true); setErr(null);
    try { await onSave({ rooms: whole ? [] : [...rooms], whole }); } catch { setErr("Couldn't save — try again"); setBusy(false); }
  };
  const ok = whole || rooms.size > 0;
  const order = [...spaces].sort((a, b) => (a.id === current ? -1 : b.id === current ? 1 : 0));
  return <div className="fixed inset-0 z-[90] flex items-end justify-center bg-ink/30 sm:items-center" onClick={onClose} data-testid="heart-sheet">
    <div className="glass flex max-h-[88vh] w-full max-w-md flex-col rounded-t-[26px] p-6 sm:rounded-[26px]" onClick={(e) => e.stopPropagation()}>
      <div className="mb-4 flex items-center justify-between"><p className="flex items-center gap-2 text-sm font-semibold text-ink"><Heart className="h-4 w-4 text-[#A2384B]" fill="currentColor" />Love it for…</p>
        <button type="button" onClick={onClose} className="flex h-11 w-11 items-center justify-center rounded-full bg-white/80" aria-label="Close" data-testid="heart-sheet-close"><X className="h-4 w-4" /></button></div>
      <div className="-mx-1 space-y-1 overflow-y-auto px-1">
        {WHOLE.includes(c.kind) && <Row label="Whole home" on={whole} set={setWhole} testid="heart-whole" />}
        {!whole && order.map((s, i) => <div key={s.id}>
          {i === 1 && order[0].id === current && <p className="px-1 pb-1 pt-3 text-[11px] font-semibold uppercase tracking-[0.14em] text-ink/40">Also use in…</p>}
          <Row label={s.name} on={rooms.has(s.id)} set={(v) => flip(s.id, v)} testid={`heart-room-${s.id}`} /></div>)}
        {!spaces.length && !WHOLE.includes(c.kind) && <p className="text-sm text-ink/60">This flat has no rooms yet.</p>}
      </div>
      {err && <p className="mt-3 text-sm font-semibold text-[#A2384B]" role="alert" data-testid="heart-sheet-error">{err}</p>}
      <div className="mt-5 flex items-center gap-2">
        <button type="button" onClick={save} disabled={!ok || busy} className="min-h-[48px] flex-1 rounded-full bg-ink px-5 text-sm font-semibold text-white transition-opacity disabled:opacity-40" data-testid="heart-sheet-save">{busy ? "Saving…" : "Save"}</button>
        {saved && <button type="button" onClick={onRemove} disabled={busy} className="min-h-[48px] rounded-full px-4 text-sm font-semibold text-ink/70" data-testid="heart-sheet-remove">Remove ♥</button>}
      </div>
    </div>
  </div>;
}

function Row({ label, on, set, testid }) {
  return <label className="flex min-h-[48px] cursor-pointer items-center justify-between gap-3 rounded-2xl px-3 hover:bg-white/50" data-testid={testid}>
    <span className="text-sm text-ink">{label}</span><Toggle checked={on} onChange={set} label={label} testid={`${testid}-toggle`} /></label>;
}
