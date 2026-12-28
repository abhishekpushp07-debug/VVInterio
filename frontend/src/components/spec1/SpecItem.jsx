import { useState } from "react";
import { Eye, EyeOff, Pencil, RotateCcw } from "lucide-react";
import { toast } from "sonner";
import { ItemActions } from "../edit1/ItemActions";
import { api, errMsg } from "../../lib/api";
import { Chip, Photo, PrimaryButton, QuietButton } from "../glass";
import { Dialog, DialogContent, DialogHeader, DialogTitle } from "../ui/dialog";
import { Switch } from "../ui/switch";
import { TagSelects } from "./TagSelects";

const Icon = ({ label, onClick, testid, children }) => <button type="button" onClick={onClick} aria-label={label} title={label}
  className="rounded-full p-2 text-ink/60 transition-colors duration-150 hover:bg-white hover:text-ink" data-testid={testid}>{children}</button>;

function EditDialog({ it, tags, onClose, onSaved }) {
  const [v, setV] = useState({ category_id: it.category_id, room_id: it.room_id, level: it.level, caption: it.caption || "", private: !!it.private });
  const [busy, setBusy] = useState(false);
  const save = async () => { setBusy(true); try { await api.patch(`/spec/items/${it.id}`, v); toast.success("Saved"); onSaved(); } catch (e) { toast.error(errMsg(e)); } finally { setBusy(false); } };
  return <Dialog open onOpenChange={(o) => !o && onClose()}><DialogContent data-testid="spec-edit-dialog">
    <DialogHeader><DialogTitle>Edit picture</DialogTitle></DialogHeader>
    <Photo id={it.asset_id} variant="card" ratio="aspect-[4/3]" className="rounded-2xl" />
    <TagSelects tags={tags} value={v} onChange={(p) => setV({ ...v, ...p })} testid="spec-edit" />
    <input value={v.caption} onChange={(e) => setV({ ...v, caption: e.target.value })} placeholder="Caption (optional)" maxLength={200} className="glass h-11 w-full rounded-xl px-3 text-sm" data-testid="spec-edit-caption" />
    <label className="flex items-center gap-3 text-sm text-ink/75"><Switch checked={v.private} onCheckedChange={(c) => setV({ ...v, private: c })} data-testid="spec-edit-private" />Private to this place</label>
    <div className="flex gap-2"><PrimaryButton onClick={save} loading={busy} data-testid="spec-edit-save">Save</PrimaryButton><QuietButton onClick={onClose} data-testid="spec-edit-cancel">Cancel</QuietButton></div>
  </DialogContent></Dialog>;
}

// SPEC1: one picture — category · room, level, caption, "Shown in N flats", and Owner/Designer actions
export function SpecItem({ it, tags, canEdit, sel, onSel, onFlats, onHide, onChange, flatId, testid }) {
  const [edit, setEdit] = useState(false);
  const act = async (path, body, msg) => { try { await api.post(path, body); toast.success(msg); onChange(); } catch (e) { toast.error(errMsg(e)); } };
  const archived = !!it.archived_at;
  return <li className={`glass relative overflow-hidden rounded-[20px] ${it.hidden ? "opacity-50" : ""}`} data-testid={testid}>
    {onSel && <input type="checkbox" checked={sel} onChange={(e) => onSel(e.target.checked)} className="absolute left-3 top-3 z-10 h-5 w-5" aria-label="Select picture" data-testid={`${testid}-select`} />}
    <Photo id={it.asset_id} variant="card" ratio="aspect-[4/3]" alt={it.caption || it.category} view={{ caption: it.caption || `${it.category} · ${it.room}` }} />
    <div className="space-y-1.5 p-3">
      <div className="flex flex-wrap gap-1"><Chip data-testid={`${testid}-category`}>{it.category} · {it.room}</Chip>{it.level !== "any" && <Chip tone="sky" data-testid={`${testid}-level`}>{it.level_label}</Chip>}
        {it.private && <Chip data-testid={`${testid}-private`}>Private</Chip>}</div>
      {it.caption && <p className="text-sm text-ink/75" data-testid={`${testid}-caption`}>{it.caption}</p>}
      {it.origin_label && <p className="text-xs text-ink/55" data-testid={`${testid}-origin`}>{it.origin_label}</p>}
      {it.from && <p className="text-xs font-semibold text-ink/55" data-testid={`${testid}-from`}>{it.from}{it.hidden ? " · hidden here" : ""}</p>}
      <div className="flex items-center justify-between gap-1">
        {!archived && !it.from ? <button type="button" onClick={onFlats} className="text-xs font-semibold text-brass underline" data-testid={`${testid}-shown`}>Shown in {it.shown_in} flat{it.shown_in === 1 ? "" : "s"}</button> : <span />}
        {canEdit && <div className="flex">
          {archived ? <QuietButton onClick={() => act(`/spec/items/${it.id}/restore`, {}, "Restored")} data-testid={`${testid}-restore`}><RotateCcw className="h-4 w-4" />Restore</QuietButton>
            : it.from ? <Icon label={it.hidden ? "Show in this flat again" : "Hide from this flat"} onClick={() => act(`/spec/items/${it.id}/hide`, { flats: [flatId], hidden: !it.hidden }, it.hidden ? "Shown here again" : "Hidden from this flat")} testid={`${testid}-hide-here`}>
              {it.hidden ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}</Icon>
              : <>
                <Icon label="Edit" onClick={() => setEdit(true)} testid={`${testid}-edit`}><Pencil className="h-4 w-4" /></Icon>
                {it.place_kind !== "flat" && <Icon label="Hide from flats…" onClick={onHide} testid={`${testid}-hide`}><EyeOff className="h-4 w-4" /></Icon>}
                <ItemActions canEdit name={it.name || it.caption || "this picture"} testid={testid} deleteTestid={`${testid}-archive`}
                  btnClass="rounded-full p-2 text-ink/60 transition-colors duration-150 hover:bg-white hover:text-ink"
                  onDelete={() => api.post(`/spec/items/${it.id}/archive`, {}).then((r) => { onChange(); return r; })}
                  onUndo={() => api.post(`/spec/items/${it.id}/restore`, {}).then(onChange)} /></>}
        </div>}
      </div>
    </div>
    {edit && <EditDialog it={it} tags={tags} onClose={() => setEdit(false)} onSaved={() => { setEdit(false); onChange(); }} />}
  </li>;
}
