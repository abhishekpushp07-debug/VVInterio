import { ChevronDown, Sparkles } from "lucide-react";
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuTrigger } from "../../components/ui/dropdown-menu";
import { ICONS } from "../../components/meeting/ChapterBar";

// HOME REQ-3108: the chapter switch inside Home's one slim bar (the full chapter row folds away on Home)
export function HomeChapters({ value, chapters, onChange }) {
  return <DropdownMenu modal={false}>
    <DropdownMenuTrigger asChild><button type="button" aria-label="Chapters" className="inline-flex h-10 shrink-0 items-center gap-1.5 rounded-full bg-white/70 px-3 text-sm font-semibold text-ink ring-1 ring-ink/10 transition-colors duration-150 hover:bg-white focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#1C6E9E] focus-visible:ring-offset-2 motion-reduce:transition-none" data-testid="home-chapters-btn">
      <span className="max-sm:sr-only">Chapters</span><ChevronDown className="h-4 w-4" /></button></DropdownMenuTrigger>
    <DropdownMenuContent align="start" className="z-[160] w-56 rounded-2xl border border-white/70 bg-white/95 text-ink shadow-xl backdrop-blur-xl" data-testid="home-chapters-menu">
      {chapters.map((c) => { const I = ICONS[c.key] || Sparkles;
        return <DropdownMenuItem key={c.key} onSelect={() => c.key !== value && onChange(c.key)} className={`min-h-[44px] cursor-pointer gap-2 ${c.key === value ? "font-semibold" : ""}`} aria-current={c.key === value ? "page" : undefined} data-testid={`home-chapters-${c.key}`}>
          <I className="h-4 w-4" />{c.title}</DropdownMenuItem>; })}
    </DropdownMenuContent>
  </DropdownMenu>;
}
