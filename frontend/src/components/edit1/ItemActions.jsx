import { useState } from "react";
import { Pencil, Trash2 } from "lucide-react";
import { toast } from "sonner";
import { api, errMsg } from "../../lib/api";
import { AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent, AlertDialogDescription, AlertDialogFooter, AlertDialogHeader, AlertDialogTitle } from "../ui/alert-dialog";

// EDIT1: the visible Edit + Delete pair on every uploaded item / link card (hidden for roles that can't change it — pass canEdit).
// Delete asks "Delete <name>?" (with where it is used, when a usage URL is given), runs the item's own archive / remove, then a 10 s Undo.
export function ItemActions({ name, canEdit, onEdit, onDelete, onUndo, usage, testid, className = "", compact = false, btnClass = null, deleteTestid = null }) {
  const [ask, setAsk] = useState(null);
  const [busy, setBusy] = useState(false);
  if (!canEdit) return null;
  const open = async (e) => {
    e.stopPropagation();
    setAsk({ lines: [], frozen: "" });
    if (usage) api.get(usage).then((r) => setAsk({ lines: r.data.lines, frozen: r.data.frozen })).catch(() => {});
  };
  const del = async () => {
    setBusy(true);
    try {
      const r = await onDelete();
      setAsk(null);
      toast.success(`Deleted ${name}`, { duration: 10000, action: onUndo ? { label: "Undo", onClick: () => Promise.resolve(onUndo(r)).then(() => toast.success("Restored")).catch((er) => toast.error(errMsg(er))) } : undefined });
    } catch (er) { toast.error(errMsg(er)); } finally { setBusy(false); }
  };
  const pill = btnClass || (compact ? "grid h-8 w-8 place-items-center rounded-full bg-white/95 text-ink/80 shadow-sm transition-colors hover:bg-white"
    : "inline-flex h-8 items-center gap-1 rounded-full bg-white/95 px-2.5 text-[11px] font-semibold text-ink/80 shadow-sm transition-colors hover:bg-white");
  return <>
    <span className={`flex gap-1 ${className}`}>
      {onEdit && <button type="button" onClick={(e) => { e.stopPropagation(); onEdit(); }} className={pill} aria-label={`Edit ${name}`} title="Edit" data-testid={`${testid}-edit`}><Pencil className="h-3.5 w-3.5" />{!compact && !btnClass && "Edit"}</button>}
      <button type="button" onClick={open} className={`${pill} !text-[#A2384B]`} aria-label={`Delete ${name}`} title="Delete" data-testid={deleteTestid || `${testid}-delete`}><Trash2 className="h-3.5 w-3.5" />{!compact && !btnClass && "Delete"}</button>
    </span>
    <AlertDialog open={!!ask} onOpenChange={(o) => !o && setAsk(null)}>
      <AlertDialogContent data-testid={`${testid}-delete-dialog`}>
        <AlertDialogHeader>
          <AlertDialogTitle>Delete {name}?</AlertDialogTitle>
          <AlertDialogDescription asChild>
            <div className="space-y-2 text-sm">
              <p>It goes from every staff and customer screen at once. You can Undo for 10 seconds, or Restore it from History / Archived for 30 days.</p>
              {ask?.lines?.length > 0 && <ul className="list-disc space-y-1 pl-5 text-ink" data-testid={`${testid}-delete-usage`}>{ask.lines.map((l) => <li key={l}>{l}</li>)}</ul>}
              {ask?.frozen && <p className="text-ink/60">{ask.frozen}</p>}
            </div>
          </AlertDialogDescription>
        </AlertDialogHeader>
        <AlertDialogFooter>
          <AlertDialogCancel data-testid={`${testid}-delete-cancel`}>Keep it</AlertDialogCancel>
          <AlertDialogAction onClick={(e) => { e.preventDefault(); del(); }} disabled={busy} className="bg-[#A2384B] hover:bg-[#8d2f40]" data-testid={`${testid}-delete-confirm`}>{busy ? "Deleting…" : "Delete"}</AlertDialogAction>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  </>;
}
