import { useState } from "react";
import { CalendarDays, X } from "lucide-react";
import { Calendar } from "./ui/calendar";
import { Popover, PopoverContent, PopoverTrigger } from "./ui/popover";

const toIso = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
const fromIso = (s) => { const [y, m, d] = s.split("-").map(Number); return new Date(y, m - 1, d); };
export const ddmm = (s) => (s ? s.split("-").reverse().join("/") : "");

export function DateField({ value, onChange, label, testid, className = "", future = false }) {
  const [open, setOpen] = useState(false);
  return (
    <div className={`flex min-w-0 items-center gap-1 ${className}`}>
      <Popover open={open} onOpenChange={setOpen}>
        <PopoverTrigger asChild>
          <button type="button" aria-label={label} data-testid={testid} data-value={value || ""}
            className="glass flex h-11 min-w-[150px] flex-1 items-center gap-2 rounded-xl px-3 text-left text-sm">
            <CalendarDays className="h-4 w-4 shrink-0 text-forest/60" /><span className={value ? "text-ink" : "text-ink/45"}>{value ? ddmm(value) : "dd/mm/yyyy"}</span>
          </button>
        </PopoverTrigger>
        <PopoverContent className="w-auto bg-white p-0" align="start" data-testid={`${testid}-calendar`}>
          <Calendar mode="single" selected={value ? fromIso(value) : undefined} defaultMonth={value ? fromIso(value) : undefined} weekStartsOn={1} disabled={future ? { before: new Date(new Date().setHours(0, 0, 0, 0)) } : undefined}
            onSelect={(d) => { if (d) { onChange(toIso(d)); setOpen(false); } }} />
        </PopoverContent>
      </Popover>
      {value && <button type="button" onClick={() => onChange("")} aria-label={`Clear ${label}`} data-testid={`${testid}-clear`} className="flex h-11 w-9 items-center justify-center rounded-xl text-ink/50 hover:bg-white/60"><X className="h-4 w-4" /></button>}
    </div>
  );
}
