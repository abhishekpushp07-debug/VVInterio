import { useState } from "react";
import { Check, Home, X } from "lucide-react";
import { toast } from "sonner";
import { api, errMsg, errWithRef } from "../../lib/api";

// VB1 — "Use this vibe": For which room? This flat's rooms plus Whole home. A room's earlier vibe is replaced, with Undo.
export function UsePicker({ sid, v, board, st, onDone, onClose, onSaved }) {
  const [whole, setWhole] = useState(false);
  const [rooms, setRooms] = useState(new Set());
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState(null);
  const flip = (id) => { setWhole(false); setRooms((r) => { const n = new Set(r); if (n.has(id)) n.delete(id); else n.add(id); return n; }); };
  const now = (id) => (v.colours_only ? st.colours?.[id] : st.use[id])?.title;
  const save = async () => {
    setBusy(true); setErr(null);
    try {
      const pal = v.colours_only;  // VB1: a palette is a colour choice (colours only — it never replaces a room's board products)
      const r = await api.post(`/card1/${sid}/heart`, { key: `${pal ? "colour" : "board"}:${board.code}`, kind: pal ? "colour" : "board", title: v.title, asset_id: pal ? null : board.asset_id || v.asset_id,
        rooms: whole ? [] : [...rooms], whole, look: !pal, source: "Vibe Board", planner: "vb1" });
      const where = whole ? "Your whole home" : st.spaces.filter((s) => rooms.has(s.id)).map((s) => s.name).join(", ");
      onSaved?.(`${where} now uses ${v.title}`);
      toast(`${where} now uses ${v.title}${r.data.replaced.length ? ` · replaces ${r.data.replaced.join(", ")}` : ""}`, { duration: 10000,
        action: { label: "Undo", onClick: () => api.post(`/card1/${sid}/undo`, { undo_id: r.data.undo_id }).then(() => onDone()).catch((e) => toast.error(errMsg(e))) } });
      onDone();
      onClose();
    } catch (e) {
      setErr(errWithRef(e, "Couldn't save — try again"));
    } finally { setBusy(false); }
  };
  const chip = (on) => `flex min-h-[56px] w-full items-center justify-between gap-3 rounded-2xl border px-4 text-left transition-colors ${on ? "border-ink bg-ink text-white" : "border-ink/10 bg-white text-ink hover:border-ink/30"}`;
  return <div className="fixed inset-0 z-[70] flex items-end justify-center bg-black/40 backdrop-blur-sm sm:items-center" role="dialog" aria-modal="true" aria-label="For which room?" data-testid="vb-use-picker" onClick={onClose}>
    <div className="max-h-[88vh] w-full max-w-lg overflow-y-auto rounded-t-[28px] bg-paper p-6 shadow-2xl sm:rounded-[28px]" onClick={(e) => e.stopPropagation()}>
      <div className="flex items-start justify-between gap-4">
        <div><p className="text-xs font-semibold uppercase tracking-[0.2em] text-ink/45">{v.colours_only ? "Use these colours" : "Use this vibe"}</p><h3 className="mt-1 font-serif text-3xl font-semibold text-ink">For which room?</h3>
          <p className="mt-1 text-sm text-ink/55">{v.title}</p></div>
        <button type="button" onClick={onClose} className="flex h-11 w-11 items-center justify-center rounded-full hover:bg-paper-2" aria-label="Close" data-testid="vb-use-close"><X className="h-5 w-5" /></button>
      </div>
      <button type="button" onClick={() => { setWhole(!whole); setRooms(new Set()); }} className={`${chip(whole)} mt-5`} aria-pressed={whole} data-testid="vb-use-whole">
        <span className="flex items-center gap-3"><Home className="h-5 w-5" /><span><span className="block text-sm font-semibold">Whole home</span>
          <span className={`block text-xs ${whole ? "text-white/70" : "text-ink/50"}`}>{now("whole") ? `Now: ${now("whole")}` : "Every room takes the pieces that fit it"}</span></span></span>{whole && <Check className="h-5 w-5" />}</button>
      <div className="mt-3 grid gap-2">{st.spaces.map((s) => <button key={s.id} type="button" onClick={() => flip(s.id)} className={chip(rooms.has(s.id))} aria-pressed={rooms.has(s.id)} data-testid={`vb-use-room-${s.id}`}>
        <span><span className="block text-sm font-semibold">{s.name}</span><span className={`block text-xs ${rooms.has(s.id) ? "text-white/70" : "text-ink/50"}`}>{now(s.id) ? `Now: ${now(s.id)}` : now("whole") ? `Whole home: ${now("whole")}` : "No vibe yet"}</span></span>
        {rooms.has(s.id) && <Check className="h-5 w-5" />}</button>)}</div>
      {err && <p className="mt-3 text-sm text-[#A2384B]" role="alert" data-testid="vb-use-error">{err}</p>}
      <button type="button" disabled={busy || (!whole && !rooms.size)} onClick={save} className="mt-5 min-h-[52px] w-full rounded-full bg-ink text-sm font-semibold text-white transition-opacity disabled:opacity-40" data-testid="vb-use-save">
        {busy ? "Saving…" : "Use this vibe"}</button>
    </div>
  </div>;
}
