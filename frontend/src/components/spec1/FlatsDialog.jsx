import { useEffect, useState } from "react";
import { toast } from "sonner";
import { api, errMsg } from "../../lib/api";
import { PrimaryButton, QuietButton } from "../glass";
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from "../ui/dialog";

// SPEC1: "Shown in N flats" (view) and "Hide from flats…" (pick flats, select-all per tower; unticking restores)
export function FlatsDialog({ ids, mode, canEdit, onClose, onSaved }) {
  const [d, setD] = useState(null);
  const [m, setM] = useState(mode);
  const [pick, setPick] = useState(new Set());
  const [busy, setBusy] = useState(false);
  const many = ids.length > 1;
  useEffect(() => {
    api.get(`/spec/items/${ids[0]}/flats`).then((r) => { setD(r.data); if (!many) setPick(new Set(r.data.towers.flatMap((t) => t.flats.filter((f) => f.hidden).map((f) => f.id)))); })
      .catch((e) => { toast.error(errMsg(e)); onClose(); });
  }, [ids.join(",")]);  // eslint-disable-line react-hooks/exhaustive-deps
  const flip = (fid) => setPick((s) => { const n = new Set(s); if (n.has(fid)) n.delete(fid); else n.add(fid); return n; });
  const tower = (t, on) => setPick((s) => { const n = new Set(s); t.flats.forEach((f) => (on ? n.add(f.id) : n.delete(f.id))); return n; });
  const save = async () => {
    setBusy(true);
    try {
      for (const iid of ids) {
        const was = many ? new Set() : new Set(d.towers.flatMap((t) => t.flats.filter((f) => f.hidden).map((f) => f.id)));
        const hide = [...pick].filter((f) => !was.has(f)), show = [...was].filter((f) => !pick.has(f));
        if (hide.length) await api.post(`/spec/items/${iid}/hide`, { flats: hide, hidden: true });
        if (show.length) await api.post(`/spec/items/${iid}/hide`, { flats: show, hidden: false });
      }
      toast.success(pick.size ? `Hidden from ${pick.size} flat${pick.size === 1 ? "" : "s"}` : "Shown in every flat");
      onSaved();
    } catch (e) { toast.error(errMsg(e)); } finally { setBusy(false); }
  };
  return <Dialog open onOpenChange={(o) => !o && onClose()}>
    <DialogContent className="max-h-[85vh] overflow-y-auto" data-testid="spec-flats-dialog">
      <DialogHeader><DialogTitle>{m === "hide" ? `Hide from flats${many ? ` (${ids.length} pictures)` : ""}` : `Shown in ${d?.shown_in ?? "…"} of ${d?.total ?? "…"} flats`}</DialogTitle>
        <DialogDescription>{m === "hide" ? (many ? "Tick the flats that should not show these pictures. To show one again, open that picture's own Hide from flats…." : "Tick the flats that should not show this picture. Untick a flat to show it there again.") : "Hidden flats are marked."}</DialogDescription></DialogHeader>
      {d && <div className="space-y-4">{d.towers.map((t) => <div key={t.tower_id || "x"} data-testid={`spec-flats-tower-${t.code || "homes"}`}>
        <div className="mb-2 flex items-center gap-3"><span className="font-semibold text-ink">{t.tower}</span>
          {m === "hide" && <label className="flex items-center gap-1 text-xs text-ink/60"><input type="checkbox" checked={t.flats.every((f) => pick.has(f.id))} onChange={(e) => tower(t, e.target.checked)} data-testid={`spec-flats-all-${t.code || "homes"}`} />Select all</label>}</div>
        <div className="flex flex-wrap gap-2">{t.flats.map((f) => m === "hide"
          ? <label key={f.id} className={`flex min-h-[40px] items-center gap-2 rounded-xl px-3 text-sm ${pick.has(f.id) ? "bg-ink text-paper" : "bg-white/70 text-ink"}`} data-testid={`spec-flats-pick-${t.code || "homes"}-${f.code}`}>
            <input type="checkbox" checked={pick.has(f.id)} onChange={() => flip(f.id)} className="h-4 w-4" />{f.code}</label>
          : <span key={f.id} className={`rounded-xl px-3 py-2 text-sm ${f.hidden ? "bg-ink/10 text-ink/45 line-through" : "bg-white/70 text-ink"}`} data-testid={`spec-flats-flat-${t.code || "homes"}-${f.code}`}>{f.code}{f.hidden && <span className="ml-1 text-[10px] no-underline">hidden</span>}</span>)}</div>
      </div>)}</div>}
      <div className="flex flex-wrap gap-2 pt-2">
        {m === "hide" ? <PrimaryButton onClick={save} loading={busy} disabled={many && !pick.size} data-testid="spec-flats-save">{many ? `Hide ${ids.length} pictures from ${pick.size} flat${pick.size === 1 ? "" : "s"}` : "Save"}</PrimaryButton>
          : canEdit && <PrimaryButton onClick={() => setM("hide")} data-testid="spec-flats-edit">Hide from flats…</PrimaryButton>}
        <QuietButton onClick={onClose} data-testid="spec-flats-close">Close</QuietButton></div>
    </DialogContent>
  </Dialog>;
}
