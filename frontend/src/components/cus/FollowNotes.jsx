import { useState } from "react";
import { History, StickyNote } from "lucide-react";
import { toast } from "sonner";
import { api, errMsg } from "../../lib/api";

// FOL2: notes on a follow-up card (Owner / Consultant). Chips + free text (280), optional call-back date (IST).
const CHIPS = ["Called – no answer", "Spoke – thinking", "Asked for changes", "Call back on…"];
const MAX = 280;
const when = (iso) => new Date(iso).toLocaleString("en-IN", { day: "numeric", month: "short", hour: "numeric", minute: "2-digit", timeZone: "Asia/Kolkata" });
const istToday = () => new Date().toLocaleDateString("en-CA", { timeZone: "Asia/Kolkata" });
const pill = (on) => `min-h-[36px] rounded-full border px-3 text-xs font-semibold ${on ? "border-ink bg-ink text-white" : "border-sand bg-white text-ink"}`;

function AddNote({ number, t, onSaved, onClose }) {
  const [chip, setChip] = useState(null);
  const [text, setText] = useState("");
  const [cb, setCb] = useState("");
  const [busy, setBusy] = useState(false);
  const save = async () => {
    setBusy(true);
    try { await api.post(`/quotations/${number}/follow-up-notes`, { chip, text, callback_on: cb || null }); toast.success("Note saved"); onSaved(); onClose(); }
    catch (e) { toast.error(errMsg(e)); } finally { setBusy(false); }
  };
  return <div className="space-y-2 rounded-xl bg-white/70 p-3" data-testid={`${t}-form`}>
    <div className="flex flex-wrap gap-1.5">{CHIPS.map((c, i) => <button key={c} type="button" aria-pressed={chip === c} onClick={() => setChip(chip === c ? null : c)} className={pill(chip === c)} data-testid={`${t}-chip-${i}`}>{c}</button>)}</div>
    {chip === CHIPS[3] && <input type="date" min={istToday()} value={cb} onChange={(e) => setCb(e.target.value)} className="h-11 rounded-xl border border-sand bg-white/80 px-3 text-sm" data-testid={`${t}-date`} />}
    <textarea value={text} onChange={(e) => setText(e.target.value)} rows={2} placeholder="Anything else (optional)" className="w-full rounded-xl border border-sand bg-white/80 p-2 text-sm" data-testid={`${t}-text`} />
    <div className="flex flex-wrap items-center gap-2"><span className={`text-xs ${text.length > MAX ? "font-semibold text-rose-700" : "text-ink/55"}`} data-testid={`${t}-chars`}>{text.length}/{MAX}</span>
      <button type="button" disabled={busy} onClick={save} className="ml-auto min-h-[44px] rounded-full bg-ink px-4 text-sm font-semibold text-white disabled:opacity-50" data-testid={`${t}-save`}>Save note</button>
      <button type="button" onClick={onClose} className="min-h-[44px] px-2 text-sm font-semibold text-ink/70" data-testid={`${t}-cancel`}>Cancel</button></div>
  </div>;
}

export function FollowNotes({ x, g, onSaved }) {
  const t = `fu-note-${g}-${x.number}`;
  const [open, setOpen] = useState(false);
  const [hist, setHist] = useState(null);
  const toggle = () => (hist ? setHist(null) : api.get(`/quotations/${x.number}/follow-up-notes`).then((r) => setHist(r.data.notes)).catch((e) => toast.error(errMsg(e))));
  return <div className="space-y-2" data-testid={t}>
    {x.last_note && <p className="text-xs text-ink/80" data-testid={`${t}-last`}><StickyNote className="mr-1 inline h-3.5 w-3.5" />{x.last_note.note} · {x.last_note.by} · {when(x.last_note.at)}</p>}
    <div className="flex flex-wrap gap-2">
      {!open && <button type="button" onClick={() => setOpen(true)} className="min-h-[36px] rounded-full bg-white/80 px-3 text-xs font-semibold text-ink" data-testid={`${t}-add`}>Add note</button>}
      {x.notes_count > 0 && <button type="button" onClick={toggle} aria-expanded={!!hist} className="inline-flex min-h-[36px] items-center gap-1 px-2 text-xs font-semibold text-ink/70" data-testid={`${t}-history`}><History className="h-3.5 w-3.5" />History ({x.notes_count})</button>}
    </div>
    {open && <AddNote number={x.number} t={t} onSaved={() => { setHist(null); onSaved(); }} onClose={() => setOpen(false)} />}
    {hist && <ul className="space-y-1 border-l-2 border-sand pl-3 text-xs text-ink/75" data-testid={`${t}-list`}>{hist.map((n) => <li key={n.id}>{n.note} · {n.by} · {when(n.at)}</li>)}</ul>}
  </div>;
}
