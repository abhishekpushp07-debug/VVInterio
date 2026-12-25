import { NotesGroups } from "../../components/cus/NotesGroups";
import { groupNotes, useNotes2 } from "./notes2";

// NOTE2 — Summary: every step note + item note, grouped step › room (item notes beside their item); NOTE1 notes and Remarks stay below as before
export function StepNotesSummary({ sid }) {
  const d = useNotes2(sid);
  const gs = groupNotes(d);
  if (!d || d.error || d.no_flat || !gs.length) return null;
  return <section className="rounded-[28px] bg-white/80 p-6 ring-1 ring-ink/10 sm:p-8" data-testid="note2-summary">
    <p className="text-[11px] font-semibold uppercase tracking-[0.22em] text-ink/50">Notes from every step</p>
    <h3 className="mt-1 font-serif text-3xl text-ink">What the family said</h3>
    <div className="mt-4"><NotesGroups groups={gs} testid="note2-summary-groups" /></div>
  </section>;
}
