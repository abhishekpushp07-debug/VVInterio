import { useState } from "react";
import { toast } from "sonner";
import { Trash2 } from "lucide-react";
import { api, errMsg } from "../lib/api";
import { useAuth } from "../lib/auth";
import { QuietButton } from "./glass";
import { AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent, AlertDialogDescription, AlertDialogFooter, AlertDialogHeader, AlertDialogTitle } from "./ui/alert-dialog";

export const canEdit = (u) => ["Owner", "Designer"].includes(u?.role);
export const plural = (n, w) => `${n} ${w}${n === 1 ? "" : "s"}`;

export const restoreTrash = async (tid, after) => {
  try { const r = await api.post(`/trash/restore/${tid}`); toast.success(r.data.message); after?.(); } catch (e) { toast.error(errMsg(e)); }
};

// MAS1 REQ-869..871: delete = archive to Recently deleted, Undo in the toast, refused (with where) while in use
export function TrashButton({ kind, id, label, onDone, testid, compact }) {
  const [open, setOpen] = useState(false);
  const { user } = useAuth();
  const del = async () => {
    try {
      const r = await api.post(`/trash/delete/${kind}/${encodeURIComponent(id)}`);
      toast.success(r.data.message, { duration: 10000, action: { label: "Undo", onClick: () => restoreTrash(r.data.trash_id, onDone) } });
      onDone?.();
    } catch (e) { toast.error(errMsg(e), { duration: 9000 }); }
  };
  if (!canEdit(user)) return null;
  return <>
    <QuietButton onClick={(e) => { e.stopPropagation(); setOpen(true); }} data-testid={testid || `delete-${kind}-${id}`} aria-label={`Delete ${label}`}><Trash2 className="h-4 w-4" />{!compact && "Delete"}</QuietButton>
    <AlertDialog open={open} onOpenChange={setOpen}><AlertDialogContent data-testid={`delete-dialog-${kind}`}><AlertDialogHeader><AlertDialogTitle>Delete {label}?</AlertDialogTitle>
      <AlertDialogDescription>It moves to Recently deleted — you can undo or restore it there. It can't be deleted while something still uses it; we'll say where.</AlertDialogDescription></AlertDialogHeader>
      <AlertDialogFooter><AlertDialogCancel data-testid={`delete-cancel-${kind}`}>Keep</AlertDialogCancel><AlertDialogAction onClick={del} data-testid={`delete-confirm-${kind}`}>Delete</AlertDialogAction></AlertDialogFooter></AlertDialogContent></AlertDialog>
  </>;
}
