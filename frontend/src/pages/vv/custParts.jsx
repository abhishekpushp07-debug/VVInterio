import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { toast } from "sonner";
import { Search } from "lucide-react";
import { api, errMsg } from "../../lib/api";
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "../../components/ui/dialog";
import { VvButton, VvQuiet, cx } from "./kit";

// VVC1: shared bits for VV → Customers — tabs, error fields, flat picker with Move here + Undo, add customer.
export const errFields = (e) => Object.fromEntries((e?.response?.data?.error?.fields || []).map((f) => { const i = f.indexOf(":"); return i > 0 ? [f.slice(0, i), f.slice(i + 1)] : [f, true]; }));
export const q = (pid) => (pid ? `?project=${pid}` : "");
const input = "glass mt-1 min-h-[44px] w-full rounded-2xl px-4 text-base font-normal text-ink";

export function VvTabs({ pid, active, towers = true }) {
  const tab = (to, label, key) => <Link to={to} className={cx("inline-flex min-h-[44px] items-center rounded-full px-5 text-sm font-semibold transition-colors", active === key ? "vv-btn" : "vv-quiet")} data-testid={`vv-tab-${key}`}>{label}</Link>;
  return <nav className="mb-8 flex flex-wrap gap-2" data-testid="vv-tabs">{towers && tab(`/vv${q(pid)}`, "Towers", "towers")}{tab(`/vv/customers${q(pid)}`, "Families of Veena Vatika", "customers")}</nav>;
}

export function Duplicate({ dup, pid }) {
  if (!dup) return null;
  const to = dup.vv ? `/vv/customers/${dup.existing}${q(dup.vv)}` : null;
  return <div className="rounded-2xl border border-red-300 bg-red-50 p-3 text-sm text-red-900" data-testid="vv-dup-phone">
    This phone belongs to <b>{dup.name}</b> ({dup.place}). {to ? <Link to={to} className="font-semibold underline" data-testid="vv-dup-open">Open</Link> : <span className="text-red-800/80">Ask the Owner to move it into Veena Vatika.</span>}
  </div>;
}

// connect a flat; an owned flat asks "Move here?" (Owner / Sales Manager) and gives Undo
export async function connectFlat(fid, unit, { onDone, ask }) {
  const post = (move) => api.post(`/vv/customers/${fid}/flats`, { unit_id: unit.unit_id, move });
  const undoMove = (u) => api.post(`/vv/customers/${fid}/flats/${u.unit_id}/undo-move`, { back_to: u.from }).then(() => { toast.success(`${unit.name} is back with ${u.from_name}`); onDone(); }).catch((e) => toast.error(errMsg(e)));
  const done = (r) => {
    const u = r.data.undo;
    onDone(r.data);
    if (u?.kind === "move") toast.success(`${unit.name} moved here`, { duration: 10000, action: { label: "Undo", onClick: () => undoMove(u) } });
    else toast.success(`${unit.name} connected`, { action: { label: "Undo", onClick: () => api.post(`/vv/customers/${fid}/flats/${unit.unit_id}/unlink`).then(() => onDone()) } });
  };
  try { done(await post(false)); } catch (e) {
    const f = errFields(e);
    if (e?.response?.data?.error?.code !== "flat_owned") return toast.error(errMsg(e));
    if (f.can_move !== "1") return toast.error(errMsg(e));
    if (await ask(`${unit.name} belongs to ${f.name} — Move here?`)) { try { done(await post(true)); } catch (er) { toast.error(errMsg(er)); } }
  }
}

export function FlatPicker({ pid, open, onClose, onPick, title = "Connect a flat" }) {
  const [towers, setTowers] = useState([]);
  const [tower, setTower] = useState("");
  const [text, setText] = useState("");
  const [rows, setRows] = useState(null);
  useEffect(() => { if (open) api.get(`/vv/projects/${pid}/flat-picker`, { params: { q: "__towers__" } }).then((r) => { setTowers(r.data.towers); setTower((t) => t || r.data.towers.find((x) => x.name === "Olive")?.id || r.data.towers[0]?.id || ""); }); }, [open, pid]);
  useEffect(() => { if (open && tower) { const t = setTimeout(() => api.get(`/vv/projects/${pid}/flat-picker`, { params: { tower, q: text } }).then((r) => setRows(r.data.flats)), 150); return () => clearTimeout(t); } }, [open, pid, tower, text]);
  return <Dialog open={open} onOpenChange={(o) => !o && onClose()}>
    <DialogContent className="vv max-w-lg" data-testid="vv-flat-picker">
      <DialogTitle className="display text-2xl">{title}</DialogTitle>
      <DialogDescription>Pick the tower, then the flat. A flat has one owner family.</DialogDescription>
      <div className="flex flex-wrap gap-2">{towers.map((t) => <button key={t.id} onClick={() => setTower(t.id)} className="vv-chip min-h-[44px] rounded-full px-4 text-sm font-semibold" data-on={tower === t.id} data-testid={`vv-picker-tower-${t.name.toLowerCase()}`}>{t.name}</button>)}</div>
      <div className="glass flex min-h-[44px] items-center gap-2 rounded-full px-4"><Search className="h-4 w-4 text-ink/40" /><input value={text} onChange={(e) => setText(e.target.value)} placeholder="Flat code, e.g. 116" className="flex-1 bg-transparent text-base outline-none" data-testid="vv-picker-search" /></div>
      <ul className="max-h-[46vh] space-y-1.5 overflow-y-auto pr-1" data-testid="vv-picker-flats">
        {(rows || []).map((u) => <li key={u.unit_id}><button onClick={() => onPick(u)} className="flex min-h-[48px] w-full items-center justify-between gap-3 rounded-2xl border border-forest/10 bg-white/70 px-4 text-left hover:bg-white" data-testid={`vv-picker-flat-${u.code}`}>
          <span className="font-semibold">{u.name}</span><span className={cx("truncate text-xs", u.owner ? "text-ink/70" : "text-ink/40")}>{u.owner ? u.owner.name : "No family"}</span></button></li>)}
        {rows && !rows.length && <li className="p-3 text-sm text-ink/55">No flat with that code in this tower.</li>}
      </ul>
    </DialogContent>
  </Dialog>;
}

export function AddCustomer({ pid, open, onClose, unit, onSaved, ask }) {
  const blank = { name: "", mobile: "", members: [{ name: "", relation: "Self", phone: "", email: "", primary: true }] };
  const [b, setB] = useState(blank);
  const [dup, setDup] = useState(null);
  const [busy, setBusy] = useState(false);
  useEffect(() => { if (open) { setB(blank); setDup(null); } }, [open]);  // eslint-disable-line react-hooks/exhaustive-deps
  const mem = (i, k, v) => setB((x) => ({ ...x, members: x.members.map((m, j) => (j === i ? { ...m, [k]: v } : k === "primary" && v ? { ...m, primary: false } : m)) }));
  const save = async (e, move = false) => {
    e?.preventDefault();
    setBusy(true); setDup(null);
    const body = { name: b.name, mobile: b.mobile, members: b.members.filter((m) => m.name.trim()), unit_id: unit?.unit_id, move };
    try { const r = await api.post(`/vv/projects/${pid}/customers`, body); toast.success(`${r.data.name} added${unit ? ` · ${unit.name}` : ""}`); onSaved(r.data); }
    catch (er) {
      const f = errFields(er), code = er?.response?.data?.error?.code;
      if (code === "duplicate_phone") setDup(f);
      else if (code === "flat_owned" && f.can_move === "1" && await ask(`${unit.name} belongs to ${f.name} — Move here?`)) { setBusy(false); return save(null, true); }
      else toast.error(errMsg(er));
    } finally { setBusy(false); }
  };
  return <Dialog open={open} onOpenChange={(o) => !o && onClose()}>
    <DialogContent className="vv max-h-[92vh] max-w-lg overflow-y-auto" data-testid="vv-add-customer">
      <DialogTitle className="display text-2xl">Add family</DialogTitle>
      <DialogDescription>{unit ? `For ${unit.name}` : "Family name and the primary phone are enough to start."}</DialogDescription>
      <form onSubmit={save} className="grid gap-3">
        <label className="text-sm font-semibold text-ink/70">Family name<input value={b.name} onChange={(e) => setB({ ...b, name: e.target.value })} placeholder="Sharma" maxLength={80} required className={input} data-testid="vv-add-name" /></label>
        <label className="text-sm font-semibold text-ink/70">Primary phone<input value={b.mobile} onChange={(e) => setB({ ...b, mobile: e.target.value })} inputMode="tel" placeholder="10-digit mobile" required className={input} data-testid="vv-add-mobile" /></label>
        <Duplicate dup={dup} pid={pid} />
        <div className="text-sm font-semibold text-ink/70">Members</div>
        {b.members.map((m, i) => <div key={i} className="grid grid-cols-2 gap-2 rounded-2xl border border-forest/10 p-3" data-testid={`vv-add-member-${i}`}>
          <input value={m.name} onChange={(e) => mem(i, "name", e.target.value)} placeholder="Name" className={input} data-testid={`vv-add-member-name-${i}`} />
          <input value={m.relation} onChange={(e) => mem(i, "relation", e.target.value)} placeholder="Relation" className={input} data-testid={`vv-add-member-relation-${i}`} />
          <input value={m.phone} onChange={(e) => mem(i, "phone", e.target.value)} placeholder="Phone (optional)" inputMode="tel" className={input} data-testid={`vv-add-member-phone-${i}`} />
          <input value={m.email} onChange={(e) => mem(i, "email", e.target.value)} placeholder="Email (optional)" type="email" className={input} data-testid={`vv-add-member-email-${i}`} />
          <label className="col-span-2 flex min-h-[44px] items-center gap-2 text-sm"><input type="radio" checked={m.primary} onChange={() => mem(i, "primary", true)} className="h-5 w-5" data-testid={`vv-add-member-primary-${i}`} />Primary contact</label>
        </div>)}
        <VvQuiet type="button" onClick={() => setB({ ...b, members: [...b.members, { name: "", relation: "", phone: "", email: "", primary: false }] })} data-testid="vv-add-member">+ Add member</VvQuiet>
        <VvButton type="submit" loading={busy} data-testid="vv-add-save">Save family</VvButton>
      </form>
    </DialogContent>
  </Dialog>;
}

export function useAsk() {
  const [s, setS] = useState(null);
  const ask = (text) => new Promise((res) => setS({ text, res }));
  const close = (v) => { s?.res(v); setS(null); };
  const node = <Dialog open={!!s} onOpenChange={(o) => !o && close(false)}>
    <DialogContent className="vv max-w-sm" data-testid="vv-ask">
      <DialogTitle className="display text-xl">{s?.text}</DialogTitle>
      <DialogDescription>You can Undo right after.</DialogDescription>
      <div className="flex flex-wrap gap-2"><VvButton onClick={() => close(true)} data-testid="vv-ask-yes">Move here</VvButton><VvQuiet onClick={() => close(false)} className="min-h-[44px]" data-testid="vv-ask-no">Cancel</VvQuiet></div>
    </DialogContent>
  </Dialog>;
  return [ask, node];
}
