import { useEffect, useState } from "react";
import { CalendarX2 } from "lucide-react";

export function SlotPicker({ days, value, onPick, onWaitlist, labels = {}, testid = "slot-picker" }) {
  const firstOpen = days.find((d) => d.slots.length)?.date || days[0]?.date;
  const [day, setDay] = useState(firstOpen);
  useEffect(() => { if (!days.some((d) => d.date === day)) setDay(firstOpen); }, [days, day, firstOpen]);
  const d = days.find((x) => x.date === day);
  return (
    <div className="min-w-0 space-y-4" data-testid={testid}>
      <div className="-mx-1 flex gap-2 overflow-x-auto px-1 pb-1" role="tablist" aria-label={labels.days || "Days"}>
        {days.map((x) => (
          <button key={x.date} type="button" role="tab" aria-selected={x.date === day} onClick={() => setDay(x.date)} data-testid={`slot-day-${x.date}`}
            className={`min-h-[56px] min-w-[72px] shrink-0 rounded-2xl border px-3 text-center text-xs font-semibold transition-colors ${x.date === day ? "border-[#1C6E9E] bg-[#1C6E9E] text-white" : x.slots.length ? "border-sand bg-white/80 text-ink hover:bg-white" : "border-sand bg-white/40 text-ink/40"}`}>
            <span className="block">{x.label.split(" ")[0]}</span><span className="block text-sm">{x.label.split(" ").slice(1).join(" ")}</span>
          </button>))}
      </div>
      {d && (d.slots.length ? (
        <div className="grid grid-cols-3 gap-2 sm:grid-cols-4 md:grid-cols-6" data-testid="slot-grid">
          {d.slots.map((s) => (
            <button key={s.start} type="button" onClick={() => onPick(s)} aria-pressed={value === s.start} data-testid={`slot-${s.start.slice(11, 16).replace(":", "")}`}
              className={`min-h-[48px] rounded-xl border text-sm font-semibold transition-colors ${value === s.start ? "border-[#6B1F2A] bg-[#6B1F2A] text-white" : "border-sand bg-white text-ink hover:border-[#1C6E9E]"}`}>{s.label}</button>))}
        </div>
      ) : (
        <div className="flex flex-wrap items-center gap-3 rounded-2xl border border-dashed border-sand bg-white/50 p-4 text-sm text-ink/70" data-testid="slot-day-empty">
          <CalendarX2 className="h-4 w-4" />{d.closed ? `${d.closed} — no visits this day` : (labels.full || "Fully booked")}
          {d.full && onWaitlist && <button type="button" onClick={() => onWaitlist(d.date)} className="min-h-[44px] rounded-full bg-[#1C6E9E] px-4 font-semibold text-white" data-testid="join-waitlist-btn">{labels.waitlist || "Join waitlist"}</button>}
        </div>))}
      <p className="text-xs text-ink/50">{labels.tz || "All times in IST (India Standard Time)"}</p>
    </div>
  );
}
