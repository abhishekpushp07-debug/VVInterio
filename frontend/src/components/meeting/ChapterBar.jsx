import { useEffect, useState } from "react";
import { BookOpen, Gem, Home, House, Images, LayoutGrid, Heart, Palette, Sparkles } from "lucide-react";
import { Segmented } from "../glass";

export const ICONS = { welcome: Sparkles, flat: Home, home: House, indesign: LayoutGrid, inspiration: Images, jewels: Gem, moodboards: Palette, customise: Heart, review: BookOpen };
const SHORT = { "Choose items": "Heart", "Home Jewels": "Jewels" };  // HJ3: "Jewels" on phones  // HRT1: older saved titles read Heart too

const usePhone = () => {
  const q = "(max-width: 639px)";
  const [m, setM] = useState(() => window.matchMedia(q).matches);
  useEffect(() => { const mq = window.matchMedia(q); const f = (e) => setM(e.matches); mq.addEventListener("change", f); return () => mq.removeEventListener("change", f); }, []);
  return m;
};

// SIM2 JRN-657 / INSP2: on a phone all 7 chapters show at once, 4 + 3 (no sideways scrolling)
export function ChapterBar({ value, onChange, chapters, className, compact }) {  // compact = the icon + label row that fits one header row at 1024–1279 (every chapter)
  const phone = usePhone();
  if (!phone && !compact) return <Segmented value={value} onChange={onChange} testid="present-chapters" options={chapters.map((c) => ({ value: c.key, label: c.title }))} className={className} />;
  return <div className={`grid gap-1 ${compact && !phone ? `min-w-0 flex-1 ${className || ""}` : "w-full"}`} style={{ gridTemplateColumns: `repeat(${Math.max(6, chapters.length)}, minmax(0, 1fr))` }} role="tablist" data-testid="present-chapters">  {/* INSP5: one slim row on phones */}
    {chapters.map((c) => { const I = ICONS[c.key] || Sparkles; const on = c.key === value;
      return <button key={c.key} type="button" role="tab" aria-selected={on} onClick={() => onChange(c.key)} data-testid={`present-chapters-${c.key}`}
        className={`flex min-h-[44px] min-w-0 flex-col items-center justify-center gap-0.5 rounded-2xl px-0.5 py-1 text-[9.5px] font-semibold leading-tight tracking-tight transition-colors duration-200 ${on ? "droplet-pill text-ink" : "text-ink/70 hover:bg-white/50"}`}>
        <I className="h-4 w-4 shrink-0" /><span className="truncate">{SHORT[c.title] || c.title}</span></button>; })}
  </div>;
}
