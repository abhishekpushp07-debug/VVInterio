import { BASE as API_BASE } from "../../lib/api";
import { useCallback, useEffect, useRef, useState } from "react";
import { toast } from "sonner";
import { ArrowDown, ArrowUp, Check, EyeOff, History, Images, Pencil, Pin, Undo2, X } from "lucide-react";
import { api, errMsg } from "../../lib/api";
import { Dialog, DialogContent, DialogHeader, DialogTitle } from "../ui/dialog";
import { PrimaryButton, QuietButton } from "../glass";
import { PicImg } from "../../pages/id1/common";
import { absPic } from "../fit";

const sel = "glass-well min-h-[40px] rounded-full px-3 text-xs";
const ROOMS = [["", "Any room"], ["living", "Living"], ["bedroom", "Bedroom"], ["master_bedroom", "Master bedroom"], ["kids", "Kids"], ["dining", "Dining"], ["kitchen", "Kitchen"], ["study", "Study"], ["foyer", "Foyer"], ["ceiling", "Ceiling"]];
const KIND = { Beds: "bed", Sofa: "sofa", Kitchen: "", Storage: "", "False ceiling": "ceiling" };
const roomOf = (name = "") => { const n = name.toLowerCase(); return n.includes("master") ? "master_bedroom" : n.includes("bed") ? "bedroom" : n.includes("kitchen") ? "kitchen" : n.includes("living") ? "living" : n.includes("dining") ? "dining" : ""; };

function TagFix({ card, onDone }) {
  const [f, setF] = useState("ceiling_type");
  const [v, setV] = useState("");
  const go = async () => { try { await api.post(`/fm2/cards/${card.id}/tag`, { field: f, value: v }); toast.success("Tag fixed — matching uses it from now on"); onDone(); } catch (e) { toast.error(errMsg(e)); } };
  return <div className="flex flex-wrap gap-1.5 pt-1" data-testid={`fm2-tagfix-${card.id}`}>
    <select value={f} onChange={(e) => setF(e.target.value)} className={sel} aria-label="Tag" data-testid={`fm2-tagfix-field-${card.id}`}>{["ceiling_type", "bed_type", "sofa_type", "storage_type", "kitchen_shape", "room_class", "size_band"].map((x) => <option key={x}>{x}</option>)}</select>
    <input value={v} onChange={(e) => setV(e.target.value)} placeholder="right value, e.g. slat wall" className={`${sel} w-36`} aria-label="Right value" data-testid={`fm2-tagfix-value-${card.id}`} />
    <QuietButton disabled={!v.trim()} onClick={go} className="min-h-[36px] px-3 text-xs" data-testid={`fm2-tagfix-save-${card.id}`}>Save tag</QuietButton></div>;
}

// REQ-914/915: search picture cards, warn (never block) when a card disagrees with the option
export function ChooseDialog({ open, onClose, option, room, category, onPick, title }) {
  const [f, setF] = useState({ room: category === "False ceiling" ? "" : roomOf(room), level: option?.level || "", size: "", kind: KIND[category] || "", colour: "" });
  const seq = useRef(0);
  const ctl = useRef(null);
  const [cards, setCards] = useState(null);
  const [page, setPage] = useState(0);
  const [more, setMore] = useState(false);
  const [fix, setFix] = useState("");
  const load = useCallback((pg = 0) => {  // newest request wins: older ones are cancelled and their late answers ignored
    const my = ++seq.current;
    ctl.current?.abort();
    ctl.current = new AbortController();
    if (!pg) setCards(null);
    api.get("/fm2/library", { params: { ...Object.fromEntries(Object.entries(f).filter(([, v]) => v)), option: option?.id, page: pg }, signal: ctl.current.signal })
      .then((r) => { if (my !== seq.current) return; setCards((c) => (pg ? [...(c || []), ...r.data.cards] : r.data.cards)); setMore(r.data.more); setPage(pg); })
      .catch((e) => { if (my === seq.current && e?.code !== "ERR_CANCELED") toast.error(errMsg(e)); });
  }, [f, option]);
  useEffect(() => { if (!open) return undefined; const t = setTimeout(() => load(0), 300); return () => clearTimeout(t); }, [open, load]);
  useEffect(() => () => ctl.current?.abort(), []);
  const set = (k) => (e) => { setCards(null); setF({ ...f, [k]: e.target.value }); };
  return <Dialog open={open} onOpenChange={(v) => !v && onClose()}><DialogContent className="max-h-[90vh] max-w-5xl overflow-y-auto" data-testid="fm2-choose-dialog">
    <DialogHeader><DialogTitle>{title || `Choose from library · ${room} · ${category} ${option?.n || ""}`}</DialogTitle></DialogHeader>
    <div className="flex flex-wrap gap-2">
      <select value={f.room} onChange={set("room")} className={sel} aria-label="Room" data-testid="fm2-filter-room">{ROOMS.map(([k, l]) => <option key={k} value={k}>{l}</option>)}</select>
      <select value={f.level} onChange={set("level")} className={sel} aria-label="Level" data-testid="fm2-filter-level"><option value="">Any level</option><option value="minimal">Minimal</option><option value="modern">Modern</option><option value="royal">Luxe</option></select>
      <select value={f.size} onChange={set("size")} className={sel} aria-label="Size band" data-testid="fm2-filter-size"><option value="">Any size</option><option value="S">Small</option><option value="M">Medium</option><option value="L">Large</option></select>
      <input value={f.kind} onChange={set("kind")} placeholder="Furniture type (bed, sofa, wardrobe…)" className={`${sel} w-56`} aria-label="Furniture type" data-testid="fm2-filter-kind" />
      <input value={f.colour} onChange={set("colour")} placeholder="Colour" className={`${sel} w-32`} aria-label="Colour" data-testid="fm2-filter-colour" />
    </div>
    {!cards ? <div className="h-48 lg-skeleton rounded-2xl" /> : cards.length === 0 ? <p className="text-sm text-ink/60" data-testid="fm2-choose-empty">No pictures match — loosen a filter.</p> :
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4" data-testid="fm2-choose-grid">{cards.map((c) => <figure key={c.id} className="overflow-hidden rounded-2xl bg-white/70" data-testid={`fm2-card-${c.id}`}>
        <button type="button" onClick={() => onPick(c)} className="block w-full" data-testid={`fm2-pick-${c.id}`}><div className="aspect-[4/3] w-full overflow-hidden"><PicImg p={absPic(c.picture)} className="h-full w-full" alt={c.room} /></div></button>
        <figcaption className="space-y-1 p-2 text-[11px] text-ink/70">
          <div>{c.room} · size {c.size_band} · {c.level || "any level"}</div><div className="truncate">{Object.values(c.types).join(" · ")}</div>
          {c.warnings.map((w) => <div key={w} className="font-semibold text-amber-800" data-testid={`fm2-warn-${c.id}`}>⚠ {w}</div>)}
          <button type="button" className="underline" onClick={() => setFix(fix === c.id ? "" : c.id)} data-testid={`fm2-tagfix-open-${c.id}`}>Fix a wrong tag</button>
          {fix === c.id && <TagFix card={c} onDone={() => { setFix(""); load(0); }} />}
        </figcaption></figure>)}</div>}
    {cards && more && <QuietButton onClick={() => load(page + 1)} data-testid="fm2-choose-more">Show more pictures</QuietButton>}
  </DialogContent></Dialog>;
}

function EditDialog({ o, open, onClose, onDone }) {
  const [cap, setCap] = useState(o.caption);
  const [note, setNote] = useState(o.note || "");
  const [hist, setHist] = useState(null);
  useEffect(() => { if (open) { setCap(o.caption); setNote(o.note || ""); api.get(`/fm2/options/${o.id}/history`).then((r) => setHist(r.data)); } }, [open, o]);
  const save = async () => {
    const body = {};
    if (cap !== o.caption) body.caption = cap === o.auto_caption ? "" : cap;
    if (note !== (o.note || "")) body.note = note;
    if (!Object.keys(body).length) { onClose(); return; }
    try { await api.patch(`/fm2/options/${o.id}`, body); toast.success("Saved"); onDone(); onClose(); } catch (e) { toast.error(errMsg(e)); }
  };
  const undo = async () => { try { const r = await api.post(`/fm2/options/${o.id}/undo`); toast.success(`Undone: ${r.data.undone.field}`); onDone(); onClose(); } catch (e) { toast.error(errMsg(e)); } };
  return <Dialog open={open} onOpenChange={(v) => !v && onClose()}><DialogContent className="max-w-xl" data-testid="fm2-edit-dialog">
    <DialogHeader><DialogTitle>Option {o.n} · caption, staff note, history</DialogTitle></DialogHeader>
    <label className="block text-xs font-semibold text-ink/60">Fit caption (the family sees this)
      <input value={cap} onChange={(e) => setCap(e.target.value)} className="glass-well mt-1 min-h-[44px] w-full rounded-2xl px-3 text-sm" data-testid="fm2-caption-input" /></label>
    <label className="block text-xs font-semibold text-ink/60">Private staff note (never in the meeting or on the TV)
      <textarea value={note} onChange={(e) => setNote(e.target.value)} rows={3} className="glass-well mt-1 w-full rounded-2xl p-3 text-sm" data-testid="fm2-note-input" /></label>
    <div className="flex flex-wrap gap-2"><PrimaryButton onClick={save} data-testid="fm2-edit-save">Save</PrimaryButton>
      <QuietButton disabled={!hist?.history?.length} onClick={undo} data-testid="fm2-undo"><Undo2 className="h-4 w-4" />Undo last change</QuietButton></div>
    <div className="text-xs text-ink/60" data-testid="fm2-also-used">Also used in {hist?.also_used ?? "…"} {hist?.also_used === 1 ? "room" : "rooms"} like this (±4″)</div>
    <ul className="max-h-48 space-y-1 overflow-y-auto text-xs" data-testid="fm2-history">{(hist?.history || []).map((h, i) => <li key={i} className="rounded-xl bg-white/60 px-2 py-1">
      {new Date(h.at).toLocaleString("en-IN", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" })} · {h.by} · {h.field}{h.field === "vv" ? ` ${h.new}` : ""}</li>)}</ul>
  </DialogContent></Dialog>;
}

// Per option: choose / approve / reject / pin / hide / move / caption + note + history (REQ-914..925)
export function OptionTools({ o, room, cat, flat, setFlat, onDone }) {
  const [choose, setChoose] = useState(false);
  const [edit, setEdit] = useState(false);
  const key = `${room.group_id}:${cat.category}`;
  const pick = async (c) => {
    try {
      const r = await api.post(`/fm2/options/${o.id}/choose`, { picture_id: c.id });
      const used = `also used in ${r.data.also_used} ${r.data.also_used === 1 ? "room" : "rooms"} like this`;
      if (r.data.warnings.length) toast.warning(`Set (${used}), with a warning: ${r.data.warnings.join(" · ")}`, { duration: 8000 }); else toast.success(`Set · ${used}`);
      setChoose(false); onDone();
    } catch (e) { toast.error(errMsg(e)); }
  };
  const verdict = async (p, v) => { try { await api.post(`/fm2/vv/${p.id}/${v}`); toast.success(v === "approve" ? "Approved — shows in meetings as VV visualisation" : "Rejected"); onDone(); } catch (e) { toast.error(errMsg(e)); } };
  const patch = async (body) => { try { await api.patch(`/fm2/layouts/${flat.layout_id}`, body); setFlat({ ...flat, ...body }); onDone(); } catch (e) { toast.error(errMsg(e)); } };
  const toggle = (k) => patch({ [k]: (flat[k] || []).includes(o.id) ? flat[k].filter((x) => x !== o.id) : [...(flat[k] || []), o.id] });
  const move = (dir) => {
    const ids = cat.options.map((x) => x.id);
    const i = ids.indexOf(o.id); const j = i + dir;
    if (j < 0 || j >= ids.length) return;
    [ids[i], ids[j]] = [ids[j], ids[i]];
    patch({ order: { ...(flat.order || {}), [key]: ids } });
  };
  const btn = "inline-flex min-h-[32px] items-center gap-1 rounded-full px-2.5 text-[11px] font-semibold transition-colors";
  return <div className="space-y-1.5 pt-1" data-testid={`fm2-tools-${o.id}`}>
    <div className="flex flex-wrap gap-1">
      <button type="button" onClick={() => setChoose(true)} className={`${btn} pearl text-ink`} data-testid={`fm2-choose-${o.id}`}><Images className="h-3.5 w-3.5" />Choose from library</button>
      <button type="button" onClick={() => toggle("pins")} aria-pressed={o.pinned} className={`${btn} ${o.pinned ? "droplet-pill text-ink" : "glass text-ink/65"}`} data-testid={`fm2-pin-${o.id}`}><Pin className="h-3.5 w-3.5" />{o.pinned ? "Pinned" : "Pin"}</button>
      <button type="button" onClick={() => toggle("hidden")} aria-pressed={o.hidden} className={`${btn} ${o.hidden ? "droplet-pill text-ink" : "glass text-ink/65"}`} data-testid={`fm2-hide-${o.id}`}><EyeOff className="h-3.5 w-3.5" />{o.hidden ? "Hidden" : "Hide"}</button>
      <button type="button" onClick={() => move(-1)} aria-label="Move earlier" className={`${btn} glass text-ink/65`} data-testid={`fm2-up-${o.id}`}><ArrowUp className="h-3.5 w-3.5" /></button>
      <button type="button" onClick={() => move(1)} aria-label="Move later" className={`${btn} glass text-ink/65`} data-testid={`fm2-down-${o.id}`}><ArrowDown className="h-3.5 w-3.5" /></button>
      <button type="button" onClick={() => setEdit(true)} className={`${btn} glass text-ink/65`} data-testid={`fm2-edit-${o.id}`}><Pencil className="h-3.5 w-3.5" />Caption · note</button>
      <button type="button" onClick={() => setEdit(true)} aria-label="History" className={`${btn} glass text-ink/65`} data-testid={`fm2-history-${o.id}`}><History className="h-3.5 w-3.5" /></button>
    </div>
    {o.note && <p className="rounded-xl bg-amber-50 px-2 py-1 text-[11px] text-amber-900" data-testid={`fm2-note-${o.id}`}>Staff note: {o.note}</p>}
    {(o.made || []).map((p) => { const ok = p.judge?.pass; const done = p.judge?.manual || ok; return <div key={p.id} className="flex flex-wrap items-center gap-1.5 text-[11px]" data-testid={`fm2-review-${p.id}`}>
      <img src={`${API_BASE}/api/fm2/vv/${p.id}.jpg`} alt="Dropped VV picture" className="h-9 w-12 rounded-lg object-cover" />
      <span className="text-ink/60" data-testid={`fm2-verdict-${p.id}`}>{ok ? "Approved" : done ? "Rejected" : "Waiting for your review"}</span>
      {!ok && <button type="button" onClick={() => verdict(p, "approve")} className={`${btn} pearl text-ink`} data-testid={`fm2-approve-${p.id}`}><Check className="h-3.5 w-3.5" />Approve</button>}
      {(ok || !done) && <button type="button" onClick={() => verdict(p, "reject")} className={`${btn} glass text-ink/65`} data-testid={`fm2-reject-${p.id}`}><X className="h-3.5 w-3.5" />Reject</button>}
      {ok && <button type="button" onClick={async () => { try { await api.post(`/fm2/options/${o.id}/choose`, { vv_id: p.id }); toast.success("This VV picture is now the option's picture"); onDone(); } catch (e) { toast.error(errMsg(e)); } }} className={`${btn} glass text-ink/65`} data-testid={`fm2-use-vv-${p.id}`}>Use this one</button>}
    </div>; })}
    <ChooseDialog open={choose} onClose={() => setChoose(false)} option={o} room={room.name} category={cat.category} onPick={pick} />
    <EditDialog o={o} open={edit} onClose={() => setEdit(false)} onDone={onDone} />
  </div>;
}

export function useFlat(lid) {
  const [flat, setFlat] = useState(null);
  useEffect(() => { api.get(`/fm2/layouts/${lid}`).then((r) => setFlat(r.data)); }, [lid]);
  return [flat, setFlat];
}
