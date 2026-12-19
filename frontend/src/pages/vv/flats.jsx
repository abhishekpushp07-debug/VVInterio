import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { toast } from "sonner";
import { api, errMsg } from "../../lib/api";
import { Dialog, DialogContent, DialogTitle, DialogDescription } from "../../components/ui/dialog";
import { AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent, AlertDialogDescription, AlertDialogFooter, AlertDialogTitle } from "../../components/ui/alert-dialog";
import { Switch } from "../../components/ui/switch";
import { VvButton, VvQuiet, cx, errCode } from "./kit";
import { plural } from "../../components/TrashButton";

/* "<Tower> already has N of N — add anyway?" before passing the target (REQ-1607) */
export function useOverConfirm() {
  const [ask, setAsk] = useState(null);
  const run = async (send) => {
    try { return await send(false); }
    catch (e) {
      if (errCode(e) !== "over_target") throw e;
      return new Promise((resolve, reject) => {
        let settled = false;  // the dialog closing after "Add anyway" must not resolve as Cancel
        setAsk({ msg: errMsg(e), yes: () => { if (settled) return; settled = true; setAsk(null); send(true).then(resolve, reject); },
          no: () => { if (settled) return; settled = true; setAsk(null); resolve(null); } });
      });
    }
  };
  const node = <AlertDialog open={!!ask} onOpenChange={(o) => !o && ask?.no()}>
    <AlertDialogContent className="vv" data-testid="vv-over-dialog">
      <AlertDialogTitle>Past the target</AlertDialogTitle>
      <AlertDialogDescription data-testid="vv-over-message">{ask?.msg}</AlertDialogDescription>
      <AlertDialogFooter>
        <AlertDialogCancel onClick={() => ask?.no()} data-testid="vv-over-cancel">Cancel</AlertDialogCancel>
        <AlertDialogAction onClick={() => ask?.yes()} className="vv-btn rounded-full" data-testid="vv-over-confirm">Add anyway</AlertDialogAction>
      </AlertDialogFooter>
    </AlertDialogContent>
  </AlertDialog>;
  return [run, node];
}

export function AddFlat({ tid, onAdded }) {
  const [code, setCode] = useState("");
  const [busy, setBusy] = useState(false);
  const [run, confirm] = useOverConfirm();
  const save = async (e) => {
    e.preventDefault();
    if (!code.trim()) return;
    setBusy(true);
    try {
      const r = await run((over) => api.post(`/vv/towers/${tid}/flats`, { code, confirm_over: over }));
      if (r) { toast.success(`${r.data.code} added · ${r.data.floor_label}`); setCode(""); onAdded(); }
    } catch (er) { toast.error(errMsg(er)); } finally { setBusy(false); }
  };
  return <form onSubmit={save} className="flex items-center gap-2" data-testid="vv-add-flat">
    <input value={code} onChange={(e) => setCode(e.target.value)} placeholder="Flat code, e.g. 1203" maxLength={20} className="glass min-h-[44px] w-44 rounded-2xl px-4 text-sm text-ink" data-testid="vv-add-flat-input" />
    <VvButton type="submit" loading={busy} data-testid="vv-add-flat-btn">Add flat</VvButton>{confirm}
  </form>;
}

const TONE = { new: "border-sky/50 bg-sky-tint", duplicate: "bg-paper-2 text-ink/50 line-through", unreadable: "vv-tint" };

export function PasteCodes({ tid, open, onOpenChange, onAdded }) {
  const [text, setText] = useState("");
  const [pv, setPv] = useState(null);
  const [unread, setUnread] = useState(false);
  const [busy, setBusy] = useState(false);
  const [run, confirm] = useOverConfirm();
  const preview = async (inc = unread) => {
    try { setPv((await api.post(`/vv/towers/${tid}/paste/preview`, { text, include_unreadable: inc })).data); } catch (e) { toast.error(errMsg(e)); }
  };
  const add = async () => {
    setBusy(true);
    try {
      const r = await run((over) => api.post(`/vv/towers/${tid}/paste`, { text, include_unreadable: unread, confirm_over: over }));
      if (r) { toast.success(`${plural(r.data.added, "flat")} added · ${r.data.count} of ${r.data.target}`); setText(""); setPv(null); onOpenChange(false); onAdded(); }
    } catch (e) { toast.error(errMsg(e)); } finally { setBusy(false); }
  };
  return <Dialog open={open} onOpenChange={(o) => { onOpenChange(o); if (!o) setPv(null); }}>
    <DialogContent className="vv max-h-[88vh] max-w-2xl overflow-y-auto" data-testid="vv-paste-dialog">
      <DialogTitle className="display text-2xl">Paste codes</DialogTitle>
      <DialogDescription>One per line, or separated by commas.</DialogDescription>
      <textarea value={text} onChange={(e) => { setText(e.target.value); setPv(null); }} rows={7} placeholder={"101\n102\n1203\nG01"} className="glass w-full rounded-2xl p-4 font-mono text-sm text-ink" data-testid="vv-paste-input" />
      {!pv ? <VvButton onClick={() => preview()} disabled={!text.trim()} className="self-start" data-testid="vv-paste-preview-btn">Preview</VvButton> : <>
        <div className="flex flex-wrap gap-2 text-sm font-semibold" data-testid="vv-paste-summary">
          <span className="rounded-full border border-sky/50 bg-sky-tint px-3 py-1" data-testid="vv-paste-new">{pv.new} new</span>
          <span className="rounded-full bg-paper-2 px-3 py-1" data-testid="vv-paste-dup">{pv.duplicate} already added</span>
          <span className="vv-tint rounded-full border px-3 py-1" data-testid="vv-paste-unread">{pv.unreadable} unreadable</span>
        </div>
        <ul className="flex max-h-56 flex-wrap gap-1.5 overflow-y-auto" data-testid="vv-paste-rows">
          {pv.rows.map((r, i) => <li key={i} title={r.note || r.floor_label} className={cx("rounded-lg border px-2 py-1 text-xs", TONE[r.status])} data-testid={`vv-paste-row-${r.status}`}>
            {r.code}{r.status === "new" && <span className="ml-1 text-ink/50">· {r.floor_label}</span>}{r.note && <span className="ml-1">· {r.note}</span>}</li>)}
        </ul>
        {pv.unreadable > 0 && <label className="flex items-center gap-3 text-sm"><Switch checked={unread} onCheckedChange={(v) => { setUnread(v); preview(v); }} data-testid="vv-paste-unread-toggle" />Also add the unreadable ones under "Floor not set"</label>}
        <div className="flex gap-2">
          <VvButton onClick={add} loading={busy} disabled={!pv.will_add} data-testid="vv-paste-add-btn">Add {pv.will_add} flat{pv.will_add === 1 ? "" : "s"}</VvButton>
          <VvQuiet onClick={() => setPv(null)} data-testid="vv-paste-back">Edit list</VvQuiet>
        </div>
      </>}
      {confirm}
    </DialogContent>
  </Dialog>;
}

export function EditFlat({ flat, onClose, onSaved, readOnly }) {
  const [code, setCode] = useState(flat?.code || "");
  const [floor, setFloor] = useState(flat?.floor ?? "");
  const [busy, setBusy] = useState(false);
  if (!flat) return null;
  const save = async (e) => {
    e.preventDefault();
    setBusy(true);
    const body = { code: code.trim() !== flat.code ? code.trim() : undefined };
    if (String(floor) !== String(flat.floor ?? "")) { if (floor === "") body.floor_not_set = true; else body.floor = Number(floor); }
    try { const r = await api.patch(`/vv/flats/${flat.id}`, body); toast.success(`${r.data.code} saved · ${r.data.floor_label}`); onSaved(); onClose(); }
    catch (er) { toast.error(errMsg(er)); } finally { setBusy(false); }
  };
  const remove = async () => {
    try { await api.delete(`/vv/flats/${flat.id}`); toast.success(`${flat.code} removed`); onSaved(); onClose(); } catch (er) { toast.error(errMsg(er)); }
  };
  return <Dialog open onOpenChange={(o) => !o && onClose()}>
    <DialogContent className="vv max-w-md" data-testid="vv-edit-dialog">
      <DialogTitle className="display text-2xl">Flat {flat.code}</DialogTitle>
      <DialogDescription>{flat.used || "Not used by any family yet"}</DialogDescription>
      <FlatCustomer flat={flat} />
      {!readOnly && <form onSubmit={save} className="grid gap-3">
        <label className="text-sm font-semibold text-ink/70">Code<input value={code} onChange={(e) => setCode(e.target.value)} maxLength={20} className="glass mt-1 min-h-[44px] w-full rounded-2xl px-4 text-base font-normal text-ink" data-testid="vv-edit-code" /></label>
        <label className="text-sm font-semibold text-ink/70">Floor <span className="font-normal text-ink/45">(0 = Ground, empty = Floor not set)</span>
          <input type="number" min={0} max={200} value={floor} onChange={(e) => setFloor(e.target.value)} className="glass mt-1 min-h-[44px] w-full rounded-2xl px-4 text-base font-normal text-ink" data-testid="vv-edit-floor" /></label>
        <div className="mt-2 flex flex-wrap items-center justify-between gap-2">
          <VvButton type="submit" loading={busy} data-testid="vv-edit-save">Save</VvButton>
          <VvQuiet type="button" onClick={remove} data-testid="vv-edit-remove">Remove flat</VvQuiet>
        </div>
      </form>}
    </DialogContent>
  </Dialog>;
}

function FlatCustomer({ flat }) {  // VVC1 REQ-2085: the flat's family → Open profile, or Connect customer with this flat prefilled
  const [d, setD] = useState(null);
  useEffect(() => { api.get(`/vv/units/${flat.id}/customer`).then((r) => setD(r.data)).catch(() => {}); }, [flat.id]);
  if (!d) return null;
  const q = `project=${d.project}`;
  return <div className="flex flex-wrap items-center justify-between gap-2 rounded-2xl border border-forest/10 bg-white/70 px-4 py-2" data-testid="vv-flat-customer">
    <span className="text-sm font-semibold" data-testid="vv-flat-customer-name">{d.family ? `${d.family.name}${d.family.vv ? ` · ${d.family.stage}` : ""}` : "No customer"}</span>
    {d.family ? (d.family.vv && <Link to={`/vv/customers/${d.family.id}?${q}`} className="vv-quiet inline-flex min-h-[44px] items-center rounded-full px-4 text-sm font-semibold" data-testid="vv-flat-open-profile">Open profile</Link>)
      : d.can_edit && <Link to={`/vv/customers?${q}&add=1&unit=${flat.id}&flat=${encodeURIComponent(d.name)}`} className="vv-quiet inline-flex min-h-[44px] items-center rounded-full px-4 text-sm font-semibold" data-testid="vv-flat-connect-customer">Connect customer</Link>}
  </div>;
}
