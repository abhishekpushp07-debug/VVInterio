import { useEffect, useRef, useState } from "react";
import { toast } from "sonner";
import { AlertTriangle, Camera, Pencil, Plus, Search, Star, Trash2, X } from "lucide-react";
import { api, errMsg } from "../../lib/api";
import { PrimaryButton, QuietButton } from "../../components/glass";
import { StatusPill } from "../../components/kit";
import { HeartBtn, ProductImg } from "./common";

const inp = "glass h-10 rounded-full px-3 text-sm";

export function OffToggle({ off, onToggle, testid }) {
  return <button type="button" onClick={onToggle} aria-pressed={!off} data-testid={testid} data-off={off ? "true" : "false"}
    className={`inline-flex h-8 shrink-0 items-center gap-1.5 rounded-full px-3 text-xs font-semibold transition-colors duration-200 ${off ? "bg-ink/10 text-ink/60" : "droplet-pill text-ink"}`}>
    <span className={`h-3.5 w-6 rounded-full p-0.5 transition-colors duration-200 ${off ? "bg-ink/25" : "bg-[var(--vv-rose)]"}`}><span className={`block h-2.5 w-2.5 rounded-full bg-white transition-transform duration-200 ${off ? "" : "translate-x-2.5"}`} /></span>
    {off ? "Not taking" : "Taking"}</button>;
}

export const toggleOff = (op, key, off) => op({ op: "item_off", target_id: key, value: off ? "on" : "off" }, { ok: off ? "Back in the selection" : "Not taking — left out of totals and the PDF" });

function Filters({ v, set, d }) {
  return <div className="grid gap-2 sm:grid-cols-[minmax(0,1fr)_repeat(3,minmax(0,9rem))]">
    <div className="glass flex h-10 items-center gap-2 rounded-full px-3"><Search className="h-4 w-4 text-ink/40" /><input value={v.q} onChange={(e) => set({ ...v, q: e.target.value })} placeholder="Search by name" className="flex-1 bg-transparent text-sm outline-none" aria-label="Search" data-testid="alt-search" /></div>
    <select value={v.level} onChange={(e) => set({ ...v, level: e.target.value })} className={`${inp} w-full min-w-0`} aria-label="Level" data-testid="alt-level"><option value="">Any level</option>{d?.levels.map((x) => <option key={x.value} value={x.value}>{x.label}</option>)}</select>
    <select value={v.colour} onChange={(e) => set({ ...v, colour: e.target.value })} className={`${inp} w-full min-w-0`} aria-label="Colour" data-testid="alt-colour"><option value="">Any colour</option>{v.tone && <option value={v.tone}>Board tones</option>}{d?.colours.map((c) => <option key={c}>{c}</option>)}</select>
    <select value={v.material} onChange={(e) => set({ ...v, material: e.target.value })} className={`${inp} w-full min-w-0`} aria-label="Material" data-testid="alt-material"><option value="">Any material</option>{d?.materials.map((c) => <option key={c}>{c}</option>)}</select>
  </div>;
}

function OptionCard({ i, line, room, op, onItem, close, preview }) {
  const fav = line.favourites?.find((f) => f.item_key === i.key);
  const cur = line.item?.key === i.key;
  return <div className={`glass overflow-hidden rounded-2xl ${cur ? "ring-2 ring-blush-edge" : ""}`} data-testid={`alt-${i.key}`}>
    <button type="button" onClick={() => onItem(i.key)} className="block w-full"><ProductImg id={i.hero_asset} alt={i.title} className="aspect-[4/3] w-full" /></button>
    <div className="space-y-2 p-3"><div className="flex items-start justify-between gap-2"><div className="text-sm font-semibold text-ink">{i.title}</div>
      <HeartBtn on={!!fav} testid={`alt-heart-${i.key}`} onClick={() => op(fav ? { op: "fav_remove", target_id: fav.id } : { op: "fav_add", item_key: i.key, room_id: room.room_id, slot_id: line.slot_id }, { ok: fav ? "Removed from favourites" : "Saved to favourites" })} /></div>
      <div className="text-xs text-ink/55">{i.source} · {i.level_label}</div>
      <div className="flex flex-wrap gap-1">{i.favourite && <StatusPill tone="pink">Favourite</StatusPill>}{fav?.final && <StatusPill tone="sky">Final pick</StatusPill>}
        {i.fit === "tbc" ? <StatusPill tone="amber" data-testid={`alt-tbc-${i.key}`}>Size to be confirmed</StatusPill> : <StatusPill tone="sky" data-testid={`alt-fits-${i.key}`}>Fits {room.name}{i.size_note ? ` · ${i.size_note}` : ""}</StatusPill>}
        {i.check_fit && <StatusPill tone="amber"><AlertTriangle className="mr-1 inline h-3 w-3" />Check fit</StatusPill>}</div>
      <div className="flex flex-wrap gap-1.5">
        <PrimaryButton disabled={cur} onClick={async () => { if (await op({ op: "swap", room_id: room.room_id, slot_id: line.slot_id, item_key: i.key }, { ok: "Changed in your flat", undo: () => op({ op: "undo_last" }) })) close(); }} data-testid={`alt-use-${i.key}`}>{cur ? "In your flat" : "Use in my flat"}</PrimaryButton>
        {fav && <QuietButton onClick={() => op({ op: "fav_final", target_id: fav.id })} data-testid={`alt-final-${i.key}`}><Star className="h-4 w-4" />{fav.final ? "Unpick" : "Final pick"}</QuietButton>}
        {!i.key.startsWith("ref:") && <QuietButton onClick={() => preview(i.key)} data-testid={`alt-apply-${i.key}`}>Apply to rooms…</QuietButton>}</div></div></div>;
}

export function Options({ fid, unitId, room, line, op, onItem, close, tone }) {
  const [v, setV] = useState({ q: "", level: "", colour: tone || "", material: "", tone });
  const [d, setD] = useState(null);
  const [apply, setApply] = useState(null);
  useEffect(() => {
    const t = setTimeout(() => api.get(`/families/${fid}/customise/options`, { params: { unit_id: unitId, room_id: room.room_id, slot_id: line.slot_id, q: v.q, level: v.level, colour: v.colour, material: v.material } })
      .then((r) => setD(r.data)).catch((e) => toast.error(errMsg(e))), v.q ? 150 : 0);
    return () => clearTimeout(t);
  }, [fid, unitId, room.room_id, line.slot_id, v.q, v.level, v.colour, v.material]);
  const preview = async (k) => { const r = await op({ op: "apply_rooms", item_key: k }); if (r) setApply({ key: k, ...r, pick: r.rooms.filter((x) => !x.already).map((x) => x.room_id) }); };
  const grid = (list, testid) => <div className="grid gap-3 sm:grid-cols-2" data-testid={testid}>{list.map((i) => <OptionCard key={i.key} i={i} line={line} room={room} op={op} onItem={onItem} close={close} preview={preview} />)}</div>;
  return <div className="space-y-4" data-testid="alternatives-panel">
    <Filters v={v} set={setV} d={d} />
    {apply && <div className="pearl space-y-2 rounded-2xl p-4" data-testid="apply-rooms-preview"><div className="text-sm font-semibold">Apply {apply.item} to:</div>
      {apply.rooms.map((x) => <label key={x.room_id + x.slot_id} className="flex items-center gap-2 text-sm"><input type="checkbox" disabled={x.already} checked={x.already || apply.pick.includes(x.room_id)}
        onChange={(e) => setApply({ ...apply, pick: e.target.checked ? [...apply.pick, x.room_id] : apply.pick.filter((r) => r !== x.room_id) })} data-testid={`apply-room-${x.room_id}`} />{x.room} · {x.slot}{x.already && " (already)"}</label>)}
      <div className="flex gap-2"><PrimaryButton onClick={async () => { if (await op({ op: "apply_rooms", item_key: apply.key, rooms: apply.pick, confirm: true })) { setApply(null); close(); } }} data-testid="apply-rooms-confirm">Apply to {apply.pick.length} rooms</PrimaryButton><QuietButton onClick={() => setApply(null)}>Cancel</QuietButton></div></div>}
    {!d ? <div className="h-40 lg-skeleton rounded-2xl" /> : <>
      <p className="text-xs text-ink/55" data-testid="alt-count">{d.count} options fit {room.name}{d.hidden ? ` · ${d.hidden} hidden — too big for this room` : ""}</p>
      {!d.count && <p className="text-sm text-ink/55" data-testid="alt-empty">No matching items</p>}
      {d.matches.length > 0 && <section className="space-y-2"><div className="eyebrow" data-testid="alt-matches-title">Matches this design · {d.matches.length}</div>{grid(d.matches, "alt-matches")}</section>}
      {d.more.length > 0 && <section className="space-y-2"><div className="eyebrow" data-testid="alt-more-title">More from our library · {d.more.length}</div>{grid(d.more, "alt-more")}</section>}</>}
  </div>;
}

function CustomForm({ fid, init, onSave, onCancel }) {
  const [v, setV] = useState({ name: init?.name || "", remarks: init?.remarks || "", asset_id: init?.asset_id || "" });
  const [busy, setBusy] = useState(false);
  const file = useRef(null);
  const upload = async (f) => {
    if (!f) return;
    setBusy(true);
    try { const fd = new FormData(); fd.append("file", f); const r = await api.post(`/families/${fid}/custom-photo`, fd); setV((x) => ({ ...x, asset_id: r.data.asset_id })); } catch (e) { toast.error(errMsg(e)); }
    setBusy(false);
  };
  return <div className="space-y-3" data-testid="custom-form">
    <input value={v.name} onChange={(e) => setV({ ...v, name: e.target.value })} placeholder="Item name, e.g. Swing jhula" className={`${inp} w-full`} aria-label="Custom item name" data-testid="custom-name" />
    <textarea value={v.remarks} onChange={(e) => setV({ ...v, remarks: e.target.value })} rows={2} placeholder="Remarks, e.g. Brass chain, 4 ft" className="glass w-full rounded-2xl p-3 text-sm" aria-label="Remarks" data-testid="custom-remarks" />
    <div className="flex flex-wrap items-center gap-2">
      <input ref={file} type="file" accept="image/jpeg,image/png,image/webp" className="hidden" onChange={(e) => upload(e.target.files?.[0])} data-testid="custom-photo-input" />
      <QuietButton onClick={() => file.current?.click()} disabled={busy} data-testid="custom-photo-btn"><Camera className="h-4 w-4" />{v.asset_id ? "Change photo" : "Add photo (optional)"}</QuietButton>
      {v.asset_id && <><ProductImg id={v.asset_id} variant="thumb" className="h-12 w-12 rounded-lg" /><button type="button" className="text-xs underline" onClick={() => setV({ ...v, asset_id: "" })} data-testid="custom-photo-remove">Remove photo</button></>}
    </div>
    <div className="flex gap-2"><PrimaryButton disabled={!v.name.trim() || busy} onClick={() => onSave(v)} data-testid="custom-save">{init ? "Save" : "Add custom item"}</PrimaryButton>{onCancel && <QuietButton onClick={onCancel}>Cancel</QuietButton>}</div>
  </div>;
}

export function AddSheet({ fid, unitId, room, op, close }) {
  const [tab, setTab] = useState("library");
  const [cats, setCats] = useState(null);
  const [fam, setFam] = useState(null);
  const [q, setQ] = useState("");
  const [d, setD] = useState(null);
  useEffect(() => { api.get(`/families/${fid}/catalogue`, { params: { unit_id: unitId, room_id: room.room_id } }).then((r) => setCats(r.data.categories)).catch((e) => toast.error(errMsg(e))); }, [fid, unitId, room.room_id]);
  useEffect(() => {
    if (!fam && q.trim().length < 2) { setD(null); return undefined; }
    const t = setTimeout(() => api.get(`/families/${fid}/catalogue`, { params: { unit_id: unitId, room_id: room.room_id, family: fam?.family || "", q: fam ? "" : q } }).then((r) => setD(r.data)).catch((e) => toast.error(errMsg(e))), 200);
    return () => clearTimeout(t);
  }, [fid, unitId, room.room_id, fam, q]);
  const add = async (i) => { if (await op({ op: "lib_add", room_id: room.room_id, item_key: i.key }, { ok: `${i.title} added to ${room.name}`, undo: () => op({ op: "undo_last" }) })) close(); };
  const custom = async (v) => { if (await op({ op: "custom_add", room_id: room.room_id, value: v.name, note: v.remarks, item_key: v.asset_id || undefined }, { ok: `Custom item added to ${room.name}` })) close(); };
  return <div className="space-y-4" data-testid="add-panel">
    <div className="flex gap-2">{[["library", "From our libraries"], ["custom", "Custom item"]].map(([k, l]) => <button key={k} type="button" onClick={() => setTab(k)} data-testid={`add-tab-${k}`} aria-pressed={tab === k}
      className={`rounded-full px-4 py-2 text-sm font-semibold transition-colors duration-200 ${tab === k ? "droplet-pill text-ink" : "glass text-ink/60"}`}>{l}</button>)}</div>
    {tab === "custom" ? <CustomForm fid={fid} onSave={custom} /> : <>
      <div className="glass flex h-10 items-center gap-2 rounded-full px-3"><Search className="h-4 w-4 text-ink/40" /><input value={q} onChange={(e) => { setQ(e.target.value); setFam(null); }} placeholder="Search every library, e.g. fridge" className="flex-1 bg-transparent text-sm outline-none" aria-label="Search the libraries" data-testid="add-search" /></div>
      {fam ? <div className="flex items-center gap-2 text-sm" data-testid="add-family-chosen"><b>{fam.name}</b><button type="button" onClick={() => setFam(null)} aria-label="All categories" data-testid="add-family-clear"><X className="h-4 w-4" /></button></div>
        : !q && <div className="flex flex-wrap gap-1.5" data-testid="add-categories">{cats?.map((c) => <button key={c.family} type="button" onClick={() => setFam(c)} className="glass rounded-full px-3 py-1.5 text-xs font-semibold transition-transform duration-200 hover:-translate-y-px" data-testid={`add-cat-${c.family}`}>{c.name} · {c.count}</button>)}</div>}
      {d && <><p className="text-xs text-ink/55" data-testid="add-count">{d.count} fit {room.name}{d.hidden ? ` · ${d.hidden} too big` : ""}</p>
        {!d.count && <div className="pearl space-y-2 rounded-2xl p-4 text-sm" data-testid="add-empty">{d.message}<div><QuietButton onClick={() => setTab("custom")} data-testid="add-go-custom">Add as custom item</QuietButton></div></div>}
        <div className="grid gap-3 sm:grid-cols-2">{d.items.map((i) => <div key={i.key} className="glass flex gap-3 rounded-2xl p-3" data-testid={`add-item-${i.key}`}><ProductImg id={i.hero_asset} alt={i.title} className="h-20 w-20 shrink-0 rounded-xl" />
          <div className="min-w-0 flex-1 space-y-1"><div className="text-sm font-semibold">{i.title}</div><div className="text-xs text-ink/55">{i.family_name} · {i.source} · {i.level_label}</div>
            {i.fit === "tbc" && <StatusPill tone="amber">Size to be confirmed</StatusPill>}
            <PrimaryButton onClick={() => add(i)} data-testid={`add-use-${i.key}`}><Plus className="h-4 w-4" />Add</PrimaryButton></div></div>)}</div></>}
    </>}
  </div>;
}

export function CustomRow({ x, fid, op }) {
  const [edit, setEdit] = useState(false);
  const save = async (v) => { if (await op({ op: "custom_edit", target_id: x.id, value: v.name, note: v.remarks, item_key: v.asset_id || "" }, { ok: "Custom item updated" })) setEdit(false); };
  return <div className={`glass space-y-2 rounded-2xl p-3 transition-opacity ${x.off ? "opacity-50" : ""}`} data-testid={`custom-${x.id}`}>
    {edit ? <CustomForm fid={fid} init={x} onSave={save} onCancel={() => setEdit(false)} /> : <div className="flex flex-wrap items-center gap-3">
      {x.asset_id ? <ProductImg id={x.asset_id} className="h-16 w-16 rounded-xl" view={{ caption: x.name }} /> : <div className="flex h-16 w-16 items-center justify-center rounded-xl bg-paper-2 text-[10px] text-ink/45">No photo</div>}
      <div className="min-w-0 flex-1"><div className="text-xs uppercase tracking-[0.14em] text-ink/50">Custom item</div><div className="font-semibold" data-testid={`custom-name-${x.id}`}>{x.name}</div>
        {x.remarks && <div className="text-xs text-ink/60" data-testid={`custom-remarks-${x.id}`}>{x.remarks}</div>}</div>
      <OffToggle off={x.off} onToggle={() => toggleOff(op, x.id, x.off)} testid={`off-${x.id}`} />
      <QuietButton onClick={() => setEdit(true)} data-testid={`custom-edit-${x.id}`}><Pencil className="h-4 w-4" />Edit</QuietButton>
      <QuietButton onClick={() => op({ op: "custom_remove", target_id: x.id }, { ok: "Custom item removed" })} data-testid={`custom-remove-${x.id}`}><Trash2 className="h-4 w-4" />Remove</QuietButton></div>}
  </div>;
}

export function TouchRow({ t, op }) {
  return <div className={`glass flex items-center gap-3 rounded-2xl p-3 transition-opacity ${t.off ? "opacity-50" : ""}`} data-testid={`touch-${t.key}`}>
    <ProductImg id={t.item?.hero_asset} className="h-14 w-14 rounded-xl" view={t.item && { caption: t.item.title }} />
    <div className="min-w-0 flex-1"><div className="text-xs uppercase tracking-[0.14em] text-ink/50">{t.group} · {t.item?.family_name}</div><div className="truncate text-sm font-semibold">{t.item?.title}</div></div>
    <OffToggle off={t.off} onToggle={() => toggleOff(op, t.key, t.off)} testid={`off-${t.key}`} /></div>;
}

export function GapList() {
  const [d, setD] = useState(null);
  useEffect(() => { api.get("/customise/gaps").then((r) => setD(r.data)).catch((e) => toast.error(errMsg(e))); }, []);
  if (!d) return <div className="h-40 lg-skeleton rounded-2xl" />;
  return <div className="space-y-2" data-testid="gap-list"><p className="text-sm text-ink/60">{d.count} categories have fewer than {d.min} options · most used in meetings first. Staff only — never on the TV.</p>
    <div className="divide-y divide-sand">{d.categories.map((x) => <div key={x.family} className="flex items-center justify-between gap-3 py-2 text-sm" data-testid={`gap-${x.family}`}>
      <span className="font-semibold">{x.category}</span><span className="text-xs text-ink/55">{x.options} options · short by {x.short_by} · in {x.meetings} meeting rooms</span></div>)}</div></div>;
}


