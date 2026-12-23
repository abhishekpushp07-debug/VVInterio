import { useEffect, useRef } from "react";
import { ChevronLeft, ChevronRight } from "lucide-react";

// LIVE2 REQ-2646/2647: phone / browser back inside the meeting closes one open level (drill-down or viewer) at a time.
// Each open level owns one history entry; at a chapter's top level a guard entry asks "Leave the meeting?".
const stack = [];
let skip = 0;
let guard = null;
let bound = false;

function onPop() {
  if (skip > 0) { skip -= 1; return; }
  const top = stack.pop();
  if (top) { top.close(); return; }
  if (guard) guard();
}

function bind() {
  if (bound || typeof window === "undefined") return;
  window.addEventListener("popstate", onPop);
  window.history.scrollRestoration = "manual";  // LIVE3: our levels restore their own scroll; the browser must not jump to the entry's old offset
  bound = true;
}

const push = (mark) => window.history.pushState({ ...(window.history.state || {}), ...mark }, "");

export function useBackLevel(open, close) {
  const ref = useRef(close);
  ref.current = close;
  useEffect(() => {
    if (!open) return undefined;
    bind();
    const item = { close: () => ref.current() };
    stack.push(item);
    push({ vvLevel: stack.length });
    return () => {  // closed on screen (or unmounted): drop this level's history entry quietly
      const i = stack.indexOf(item);
      if (i < 0) return;
      stack.splice(i, 1);
      skip += 1;
      window.history.back();
    };
  }, [open]);
}

export function useLeaveGuard(onAsk) {
  const ref = useRef(onAsk);
  ref.current = onAsk;
  useEffect(() => {
    bind();
    push({ vvGuard: true });
    guard = () => { push({ vvGuard: true }); ref.current(); };
    return () => { guard = null; };
  }, []);
}

export function leaveMeeting(go) {  // go: navigate explicitly (to the family's profile) — never history-back, which can land on /present → meeting
  guard = null;
  stack.length = 0;
  go();
}

// "‹ Back · Inspiration › World of Aesthetics › Sofas" — Back goes one level up, a crumb jumps to its level
export function Crumbs({ items, onBack, testid = "crumbs", dark = false }) {
  const tone = dark ? "text-white/70 hover:text-white" : "text-ink/55 hover:text-ink";
  return <nav aria-label="Where you are" className="flex min-w-0 flex-wrap items-center gap-x-1.5 gap-y-1 text-sm" data-testid={testid}>
    <button type="button" onClick={onBack} className={`flex min-h-[44px] items-center gap-1 rounded-full pr-2 font-semibold ${dark ? "text-white" : "text-ink"}`} data-testid={`${testid}-back`}>
      <ChevronLeft className="h-4 w-4" />Back</button>
    <span className={dark ? "text-white/40" : "text-ink/30"}>·</span>
    {items.map((c, i) => <span key={`${c.label}-${i}`} className="flex min-w-0 items-center gap-1.5">
      {i > 0 && <ChevronRight className={`h-3.5 w-3.5 shrink-0 ${dark ? "text-white/40" : "text-ink/30"}`} />}
      {c.onClick && i < items.length - 1
        ? <button type="button" onClick={c.onClick} className={`min-h-[44px] truncate transition-colors duration-200 ${tone}`} data-testid={`${testid}-${i}`}>{c.label}</button>
        : <span className={`truncate font-semibold ${dark ? "text-white" : "text-ink"}`} data-testid={`${testid}-${i}`}>{c.label}</span>}
    </span>)}
  </nav>;
}
