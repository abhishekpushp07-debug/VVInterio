import { useLayoutEffect, useRef } from "react";
import { GripVertical } from "lucide-react";

// NOTE1 — a numbered list editor: Enter → the next number, Backspace on an empty point removes it, paste several lines → several points
// (bullets / numbers already in the text are trimmed), drag to reorder or Alt+↑/↓, every point wraps. Read-only for the Estimator.
export const AMOUNT = /₹|\binr\.?\s?\d|\brs\.?\s?\d|\d\s*\/-|\d\s*(?:lakhs?|lacs?|crores?|cr)\b/i;  // NOTE1: kept as typed; masked in the book
const MONEY = /(?:₹|\binr\b\.?|\brs\b\.?)\s*\d[\d,]*(?:\.\d+)?(?:\s*(?:lakhs?|lacs?|crores?|cr|k|l)\b)?(?:\s*\/-)?|\d[\d,]*(?:\.\d+)?\s*(?:lakhs?|lacs?|crores?)\b(?:\s*rupees)?|\d[\d,]*(?:\.\d+)?\s*\/-|₹/gi;  // = note1.AMOUNT
export const maskAmount = (t) => (t || "").replace(MONEY, "(amount discussed)");  // TV / viewer: like the book
const clean = (t) => t.replace(/^\s*(?:[-*•–·]|\(?\d{1,3}[.)])\s+/, "").trim();

export function NumberedList({ points, onChange, readOnly, testid, placeholder = "Type a note — Enter for the next one", maxLen, maxPoints }) {  // NOTE2: optional limits
  const refs = useRef([]);
  const drag = useRef(null);
  const list = points.length ? points : [""];
  const want = useRef(null);  // focus moves in the same frame as the new point appears, so fast typing lands in the right point
  const focus = (i, end = true) => { want.current = [i, end]; };
  useLayoutEffect(() => {
    if (!want.current) return;
    const [i, end] = want.current;
    want.current = null;
    const el = refs.current[i];
    if (el) { el.focus(); const n = end ? el.value.length : 0; el.setSelectionRange(n, n); }
  });
  const set = (next) => onChange(next);
  const grow = (el) => { if (el) { el.style.height = "auto"; el.style.height = `${el.scrollHeight}px`; } };
  const key = (e, i) => {
    const el = e.currentTarget;
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      if (maxPoints && list.length >= maxPoints) return;
      const a = el.value.slice(0, el.selectionStart), b = el.value.slice(el.selectionEnd);
      set([...list.slice(0, i), a, b, ...list.slice(i + 1)]);
      focus(i + 1, false);
    } else if (e.key === "Backspace" && !el.value && list.length > 1) {
      e.preventDefault();
      set(list.filter((_, j) => j !== i));
      focus(Math.max(0, i - 1));
    } else if (e.altKey && (e.key === "ArrowUp" || e.key === "ArrowDown")) {
      e.preventDefault();
      const j = e.key === "ArrowUp" ? i - 1 : i + 1;
      if (j < 0 || j >= list.length) return;
      const n = [...list];
      [n[i], n[j]] = [n[j], n[i]];
      set(n);
      focus(j);
    } else if (e.key === "ArrowUp" && el.selectionStart === 0 && i > 0) { e.preventDefault(); focus(i - 1); }
    else if (e.key === "ArrowDown" && el.selectionEnd === el.value.length && i < list.length - 1) { e.preventDefault(); focus(i + 1, false); }
  };
  const paste = (e, i) => {
    const t = e.clipboardData.getData("text");
    if (!t.includes("\n")) return;
    e.preventDefault();
    const lines = t.split(/\r?\n/).map(clean).filter(Boolean);
    const cur = list[i] ? [list[i]] : [];
    const all = [...list.slice(0, i), ...cur, ...lines, ...list.slice(i + 1)];
    set(maxPoints ? all.slice(0, maxPoints) : all);
    focus(i + cur.length + lines.length - 1);
  };
  const drop = (i) => {
    const f = drag.current;
    drag.current = null;
    if (f == null || f === i) return;
    const n = [...list];
    const [m] = n.splice(f, 1);
    n.splice(i, 0, m);
    set(n);
  };
  if (readOnly) {
    return list.filter(Boolean).length ? <ol className="space-y-2" data-testid={testid}>{list.filter(Boolean).map((p, i) => <li key={i} className="flex gap-4"><span className="w-8 shrink-0 text-right font-serif text-[21px] font-bold leading-7 text-ink [font-variant-numeric:lining-nums_tabular-nums]">{i + 1}</span>
      <span className="whitespace-pre-wrap text-[15px] leading-7 text-ink">{p}</span></li>)}</ol>
      : <p className="text-sm text-ink/60" data-testid={`${testid}-empty`}>No notes yet</p>;
  }
  return <ol className="space-y-1" data-testid={testid}>{list.map((p, i) => <li key={i} className="group flex items-start gap-1 rounded-xl transition-colors sm:gap-2 sm:px-1"
    draggable onDragStart={() => { drag.current = i; }} onDragOver={(e) => e.preventDefault()} onDrop={() => drop(i)} data-testid={`${testid}-point-${i + 1}`}>
    <span className="mt-2 hidden h-7 w-5 shrink-0 cursor-grab items-center justify-center text-ink/30 opacity-0 transition-opacity group-hover:opacity-100 sm:flex" aria-hidden><GripVertical className="h-4 w-4" /></span>
    <span className="w-7 shrink-0 pt-1.5 text-right font-serif text-[21px] font-bold leading-7 text-ink [font-variant-numeric:lining-nums_tabular-nums] sm:w-8" aria-hidden>{i + 1}</span>
    <div className="min-w-0 flex-1"><textarea ref={(el) => { refs.current[i] = el; grow(el); }} rows={1} value={p} maxLength={maxLen} placeholder={i === 0 ? placeholder : ""} aria-label={`Point ${i + 1}`}
      onChange={(e) => { grow(e.target); set(list.map((x, j) => (j === i ? e.target.value : x))); }} onKeyDown={(e) => key(e, i)} onPaste={(e) => paste(e, i)}
      style={{ outline: "none" }}
      className="min-h-[40px] w-full resize-none overflow-hidden rounded-lg border-0 bg-transparent px-2 py-1.5 text-[15px] leading-7 text-ink shadow-none ring-0 placeholder:text-ink/45 focus:bg-white focus:ring-2 focus:ring-[#5AB4E5]/45" data-testid={`${testid}-input-${i + 1}`} />
      {AMOUNT.test(p) && <p className="px-2 pb-1 text-xs text-ink/65" data-testid={`${testid}-amount-${i + 1}`}>Amounts never print in the book or show on TV</p>}</div>
  </li>)}</ol>;
}
