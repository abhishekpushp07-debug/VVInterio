import { useEffect, useState } from "react";
import { BookOpen, Home, LayoutGrid, Palette, ShoppingBag, Sparkles } from "lucide-react";
import { Segmented } from "../glass";

const ICONS = { welcome: Sparkles, flat: Home, indesign: LayoutGrid, moodboards: Palette, customise: ShoppingBag, review: BookOpen };
const SHORT = { "Choose items": "Items" };

const usePhone = () => {
  const q = "(max-width: 639px)";
  const [m, setM] = useState(() => window.matchMedia(q).matches);
  useEffect(() => { const mq = window.matchMedia(q); const f = (e) => setM(e.matches); mq.addEventListener("change", f); return () => mq.removeEventListener("change", f); }, []);
  return m;
};

// SIM2 JRN-657: on a phone all 6 chapters show at once in a 3×2 grid (no sideways scrolling)
export function ChapterBar({ value, onChange, chapters, className }) {
  const phone = usePhone();
  if (!phone) return <Segmented value={value} onChange={onChange} testid="present-chapters" options={chapters.map((c) => ({ value: c.key, label: c.title }))} className={className} />;
  return <div className="grid w-full grid-cols-3 gap-1.5" role="tablist" data-testid="present-chapters">
    {chapters.map((c) => { const I = ICONS[c.key] || Sparkles; const on = c.key === value;
      return <button key={c.key} type="button" role="tab" aria-selected={on} onClick={() => onChange(c.key)} data-testid={`present-chapters-${c.key}`}
        className={`flex min-h-[44px] items-center justify-center gap-1.5 rounded-2xl px-2 text-xs font-semibold transition-colors duration-200 ${on ? "droplet-pill text-ink" : "text-ink/70 hover:bg-white/50"}`}>
        <I className="h-4 w-4 shrink-0" /><span className="truncate">{SHORT[c.title] || c.title}</span></button>; })}
  </div>;
}
