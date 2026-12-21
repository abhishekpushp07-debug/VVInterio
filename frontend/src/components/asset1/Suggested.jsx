import { BASE as API_BASE } from "../../lib/api";
import { useState } from "react";
import { toast } from "sonner";
import { api, errMsg } from "../../lib/api";
import { Chip, Photo, PrimaryButton, QuietButton } from "../glass";
import { absPic } from "../fit";

const Option = ({ o, owner, done, onUse, onUndo, flats }) => (
  <li className="flex flex-wrap items-center gap-3 rounded-xl border border-sand bg-white/60 p-2 text-sm" data-testid={`suggest-opt-${o.option_id}`}>
    {o.picture ? (absPic(o.picture).display ? <img src={absPic(o.picture).display.src} alt={o.type || ""} className="h-14 w-20 rounded-lg object-cover" /> : <div className="h-14 w-20 overflow-hidden rounded-lg"><Photo id={o.picture.asset_id} variant="card" alt={o.type || ""} ratio="aspect-[10/7]" /></div>) : <img src={`${API_BASE}${o.sketch}`} alt="To-scale sketch" className="h-14 w-20 rounded-lg bg-white object-contain" />}
    <div className="min-w-0 flex-1"><p className="font-semibold text-ink">{o.type} <Chip>{o.tier}</Chip> <Chip>{o.level}</Chip></p>
      <p className="text-xs text-ink/60" data-testid={`suggest-size-${o.option_id}`}>{o.size_line}</p><p className="text-xs text-ink/50">{o.spacing_line}</p></div>
    {owner && o.picture && (done ? <QuietButton onClick={onUndo} className="min-h-[44px]" data-testid={`suggest-undo-${o.option_id}`}>Undo</QuietButton>
      : <PrimaryButton onClick={onUse} className="min-h-[44px]" data-testid={`suggest-use-${o.option_id}`}>Use for all rooms this size ({flats} {flats === 1 ? "flat" : "flats"})</PrimaryButton>)}
  </li>
);

export function Suggested({ fid, owner }) {
  const [d, setD] = useState(null);
  const [open, setOpen] = useState("");
  const [done, setDone] = useState({});
  const load = () => api.get(`/asset1/suggest/${fid}`).then((r) => setD(r.data)).catch((e) => toast.error(errMsg(e)));
  const use = async (o) => { try { await api.post(`/fm2/options/${o.option_id}/choose`, { picture_id: o.picture.id }); setDone((x) => ({ ...x, [o.option_id]: true })); toast.success("Set for every room this size — Undo if needed"); } catch (e) { toast.error(errMsg(e)); } };
  const undo = async (o) => { try { await api.post(`/fm2/options/${o.option_id}/undo`); setDone((x) => ({ ...x, [o.option_id]: false })); toast.success("Undone"); } catch (e) { toast.error(errMsg(e)); } };
  if (!d) return <div className="glass rounded-[24px] p-5" data-testid="suggest-panel"><QuietButton onClick={load} className="min-h-[44px]" data-testid="suggest-load">Show suggested assets</QuietButton></div>;
  return (
    <section className="glass space-y-3 rounded-[24px] p-5" data-testid="suggest-panel">
      <p className="text-base font-semibold text-ink">Suggested assets</p>
      <p className="text-sm text-ink/60">Approved assets ranked by the fit engine: exact fit, then rooms within 4″, then similar look within 12%, then sketches.</p>
      {d.note && <p className="text-sm text-ink/60" data-testid="suggest-note">{d.note}</p>}
      {d.rooms.map((r) => (
        <div key={r.room_id} className="rounded-2xl border border-sand bg-white/40">
          <button type="button" onClick={() => setOpen(open === r.room_id ? "" : r.room_id)} className="flex min-h-[44px] w-full items-center justify-between px-4 text-left text-sm font-semibold text-ink" data-testid={`suggest-room-${r.room_id}`}>
            <span>{r.name} · {r.size}</span><span className="text-ink/50">{r.categories.reduce((n, c) => n + c.options.length, 0)} options</span></button>
          {open === r.room_id && <div className="space-y-3 px-4 pb-4">{r.categories.map((c) => (
            <div key={c.category}><p className="mb-1 text-xs font-semibold uppercase tracking-[0.1em] text-ink/50">{c.category}</p>
              <ul className="space-y-2">{c.options.slice(0, 6).map((o) => <Option key={o.option_id} o={o} flats={r.shared_flats} owner={owner} done={done[o.option_id]} onUse={() => use(o)} onUndo={() => undo(o)} />)}</ul></div>))}</div>}
        </div>))}
    </section>
  );
}
