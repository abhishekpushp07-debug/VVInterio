import { useState } from "react";
import { StickyNote } from "lucide-react";
import { errWithRef } from "../../lib/api";
import { Popover, PopoverContent, PopoverTrigger } from "../../components/ui/popover";
import { saveItem, undoToast, useNoteScope, useNotes2 } from "./notes2";

// NOTE2 — "Add note" on a hearted / selected item + the note mark; one small popover editor (≤500 characters). Renders nothing outside the presenter.
const LOOK = {
  card: "h-8 min-w-8 rounded-full bg-white/90 px-2 text-[11px] text-ink shadow-sm backdrop-blur hover:bg-white sm:h-9",
  inline: "min-h-[36px] rounded-full px-2 text-xs text-[#17628D] hover:underline",
  dark: "h-11 rounded-full bg-white/15 px-4 text-sm text-white backdrop-blur hover:bg-white/25",
};

export function useItemNote(key) {
  const s = useNoteScope();
  const d = useNotes2(s?.sid);
  if (!s || !d || d.error || d.no_flat) return null;
  return { s, d, n: d.items?.[key] || null, can: !!d.can_edit };
}

export function ItemNote({ c, room, variant = "card", testid }) {
  const x = useItemNote(c.key);
  const [open, setOpen] = useState(false);
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState(null);
  if (!x || (!c.hearted && !x.n) || (!x.can && !x.n)) return null;
  const tid = testid || `note2-item-${c.key.replace(/[^a-z0-9]+/gi, "-")}`;
  const max = x.d.limits?.len || 500;
  const go = async (t) => {
    setBusy(true); setErr(null);
    try { const r = await saveItem(x.s.sid, c.key, t, { title: c.title, step: x.s.step, room: room || (typeof x.s.room === "function" ? x.s.room() : x.s.room) }); setOpen(false); undoToast(x.s.sid, r, t ? "Note saved" : "Note deleted"); }
    catch (e) { setErr(errWithRef(e, "Not saved")); }
    finally { setBusy(false); }
  };
  return <Popover open={open} onOpenChange={(o) => { setOpen(o); if (o) { setText(x.n?.text || ""); setErr(null); } }}>
    <PopoverTrigger asChild>
      <button type="button" onClick={(e) => e.stopPropagation()} className={`inline-flex items-center justify-center gap-1 font-semibold transition-colors ${LOOK[variant]} ${x.n && variant === "card" ? "!bg-[#F4E3C7] !text-[#7A4B0B]" : ""}`}
        aria-label={x.n ? `Note: ${x.n.text}` : "Add note"} data-testid={tid} data-has-note={x.n ? "true" : "false"}>
        <StickyNote className="h-3.5 w-3.5" fill={x.n ? "currentColor" : "none"} />{variant === "card" ? (x.n ? null : <span className="max-sm:sr-only">Add note</span>) : x.n ? "Note" : "Add note"}</button>
    </PopoverTrigger>
    <PopoverContent align="start" collisionPadding={12} onClick={(e) => e.stopPropagation()} className="z-[300] w-[min(92vw,340px)] rounded-2xl border border-ink/10 bg-white p-3 text-ink shadow-xl" data-testid={`${tid}-editor`}>
      <p className="mb-2 line-clamp-1 text-[11px] font-semibold uppercase tracking-[0.14em] text-ink/50">Note · {c.title || "this item"}</p>
      {x.can ? <>
        <textarea value={text} onChange={(e) => setText(e.target.value.slice(0, max))} maxLength={max} rows={4} autoFocus placeholder="What the family said about it"
          className="w-full resize-none rounded-xl border border-ink/15 p-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-[#5AB4E5]/45" data-testid={`${tid}-text`} />
        <div className="mt-1 flex items-center justify-between text-[11px] text-ink/50"><span>{text.length}/{max}</span>
          {err && <span className="font-semibold text-[#A2384B]" role="alert" data-testid={`${tid}-error`}>Not saved · {err.replace(/^Not saved — ?/, "")}</span>}</div>
        <div className="mt-2 flex flex-wrap gap-2">
          <button type="button" disabled={busy || !text.trim() || text.trim() === (x.n?.text || "")} onClick={() => go(text.trim())} className="min-h-[40px] rounded-full bg-ink px-4 text-sm font-semibold text-white disabled:opacity-40" data-testid={`${tid}-save`}>{busy ? "Saving…" : err ? "Retry" : "Save note"}</button>
          {x.n && <button type="button" disabled={busy} onClick={() => go("")} className="min-h-[40px] rounded-full border border-ink/15 px-4 text-sm font-semibold" data-testid={`${tid}-delete`}>Delete</button>}
        </div></>
        : <p className="whitespace-pre-wrap text-sm" data-testid={`${tid}-readonly`}>{x.n?.text}</p>}
    </PopoverContent>
  </Popover>;
}

export function NoteText({ k, className = "text-xs text-ink/70", testid }) {
  const x = useItemNote(k);
  if (!x?.n) return null;
  return <p className={`whitespace-pre-wrap ${className}`} data-testid={testid || `note2-text-${k.replace(/[^a-z0-9]+/gi, "-")}`}><span className="font-semibold">Note: </span>{x.n.text}</p>;
}
