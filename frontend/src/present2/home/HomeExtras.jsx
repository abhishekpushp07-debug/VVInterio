import { useState } from "react";
import { House, Layers } from "lucide-react";
import { SafeImg } from "../../components/SafeImg";
import { src } from "../cards/Card";
import { Sheet, SheetContent, SheetDescription, SheetHeader, SheetTitle } from "../../components/ui/sheet";

// HOME H2 REQ-3061 / 3067: a hearted Home design on the Heart page — colour chips, "Finishes (N)" with swatches, Open in Home. No prices.
export function HomeExtras({ it, t, a }) {
  const [open, setOpen] = useState(false);
  const h = it.home || {};
  const fin = h.finishes || [];
  return <span className="flex w-full flex-wrap items-center gap-1.5" data-testid={`${t}-home`}>
    {(h.colours || []).length > 0 && <span className="flex items-center gap-1" data-testid={`${t}-colours`}>{h.colours.slice(0, 8).map((c, i) => <span key={`${c.hex}${i}`} title={[c.part, c.name].filter(Boolean).join(" · ")} className="h-4 w-4 rounded-full ring-1 ring-black/10" style={{ background: c.hex }} />)}</span>}
    {fin.length > 0 && <button type="button" onClick={() => setOpen(true)} className="inline-flex min-h-[36px] items-center gap-1 rounded-full px-2 text-xs font-semibold text-ink/70 hover:bg-ink/5" data-testid={`${t}-finishes`}><Layers className="h-3.5 w-3.5" />Finishes ({fin.length})</button>}
    {h.link && a.openHome && <button type="button" onClick={() => a.openHome(h.link)} className="inline-flex min-h-[36px] items-center gap-1 rounded-full px-2 text-xs font-semibold text-[#17628D] hover:bg-ink/5" data-testid={`${t}-open-home`}><House className="h-3.5 w-3.5" />Open in Home</button>}
    <Sheet open={open} onOpenChange={setOpen}><SheetContent side="right" className="glass w-full max-w-md overflow-y-auto" data-testid={`${t}-finishes-sheet`}>
      <SheetHeader><SheetTitle className="font-serif text-2xl">Colours &amp; finishes</SheetTitle><SheetDescription>{[it.title, it.room].filter(Boolean).join(" · ")}</SheetDescription></SheetHeader>
      <ul className="mt-5 space-y-3">{fin.map((f, i) => <li key={i} className="flex items-center gap-3 rounded-2xl bg-white/60 p-2.5" data-testid={`${t}-finish-${i}`}>
        {f.swatch_asset ? <SafeImg src={src(`/api/media/${f.swatch_asset}/card`)} alt={f.finish} className="h-12 w-16 shrink-0 rounded-xl object-cover" />
          : <span className="h-12 w-16 shrink-0 rounded-xl ring-1 ring-black/10" style={{ background: f.hex || "#EEE" }} />}
        <span className="min-w-0"><span className="block text-[11px] font-semibold uppercase tracking-[0.12em] text-ink/45">{f.where}</span><span className="block text-sm text-ink">{f.finish}</span></span></li>)}</ul>
    </SheetContent></Sheet>
  </span>;
}
