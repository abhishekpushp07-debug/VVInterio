import { lazy, Suspense, useState } from "react";
import { NotebookPen } from "lucide-react";
import { stepCount, useNotes2 } from "./notes2";

const Panel = lazy(() => import("./StepNotesPanel"));  // NOTE2: the editor loads only when Notes is first opened

// NOTE2 — "Notes · N" in the sticky meeting bar (never over the walkthrough, hearts or ⓘ)
export function NotesButton({ sid, step, room, roomWise }) {
  const d = useNotes2(sid);
  const [open, setOpen] = useState(null);  // the step + room at the moment Notes was tapped (a late sub-tab change never moves an open panel)
  const n = stepCount(d, step);
  return <>
    <button type="button" onClick={() => setOpen({ step, room: typeof room === "function" ? room() : room, roomWise })} className="inline-flex min-h-[44px] items-center gap-2 rounded-full bg-white/70 px-4 text-sm font-semibold text-ink ring-1 ring-ink/10 transition-colors hover:bg-white max-sm:min-h-[40px] max-sm:px-3"
      aria-label={`Notes for this step${n ? ` · ${n}` : ""}`} data-testid="note2-step-btn" data-step={step}>
      <NotebookPen className="h-4 w-4" /><span className="max-sm:sr-only">Notes</span>{n > 0 && <span className="rounded-full bg-[#F4E3C7] px-1.5 text-xs text-[#7A4B0B]" data-testid="note2-step-count">{n}</span>}
    </button>
    {open && <Suspense fallback={null}><Panel sid={sid} step={open.step} room={open.room} roomWise={open.roomWise} d={d} onClose={() => setOpen(null)} /></Suspense>}
  </>;
}
