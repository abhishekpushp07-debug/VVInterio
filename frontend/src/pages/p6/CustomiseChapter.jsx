import { useEffect, useState } from "react";
import { toast } from "sonner";
import { AlertTriangle, Plus, RotateCcw, Search, Star, Trash2, Undo2 } from "lucide-react";
import { api, errMsg } from "../../lib/api";
import { Chip, PrimaryButton, QuietButton, Segmented } from "../../components/glass";
import { StatusPill } from "../../components/kit";
import { Sheet, SheetContent, SheetHeader, SheetTitle } from "../../components/ui/sheet";
import { HeartBtn, ProductImg, StaleBanner, useSelection } from "./common";

function Alternatives({ fid, unitId, room, line, op, onItem, close, tone }) {
  const [q, setQ] = useState("");
  const [colour, setColour] = useState(tone || "");
  const [material, setMaterial] = useState("");
  const [d, setD] = useState(null);
  const [apply, setApply] = useState(null);
  useEffect(() => {
    const t = setTimeout(() => api.get(`/families/${fid}/customise/alternatives`, { params: { unit_id: unitId, room_id: room.room_id, slot_id: line.slot_id, q, colour, material } })
      .then((r) => setD(r.data)).catch((e) => toast.error(errMsg(e))), 200);
    return () => clearTimeout(t);
  }, [fid, unitId, room.room_id, line.slot_id, q, colour, material]);
  const favFor = (k) => line.favourites?.find((f) => f.item_key === k);
  const preview = async (k) => { const r = await op({ op: "apply_rooms", item_key: k }); if (r) setApply({ key: k, ...r, pick: r.rooms.filter((x) => !x.already).map((x) => x.room_id) }); };
  return <div className="space-y-4" data-testid="alternatives-panel">
    <div className="grid gap-2 sm:grid-cols-[1fr_auto_auto]">
      <div className="glass flex h-10 items-center gap-2 rounded-full px-3"><Search className="h-4 w-4 text-ink/40" /><input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search this room's options" className="flex-1 bg-transparent text-sm outline-none" aria-label="Search" data-testid="alt-search" /></div>
      <select value={colour} onChange={(e) => setColour(e.target.value)} className="glass h-10 rounded-full px-3 text-sm" aria-label="Colour" data-testid="alt-colour"><option value="">Any colour</option>{tone && <option value={tone}>Board tones</option>}{d?.colours.map((c) => <option key={c}>{c}</option>)}</select>
      <select value={material} onChange={(e) => setMaterial(e.target.value)} className="glass h-10 rounded-full px-3 text-sm" aria-label="Material" data-testid="alt-material"><option value="">Any material</option>{d?.materials.map((c) => <option key={c}>{c}</option>)}</select>
    </div>
    {apply && <div className="pearl space-y-2 rounded-2xl p-4" data-testid="apply-rooms-preview"><div className="text-sm font-semibold">Apply {apply.item} to:</div>
      {apply.rooms.map((x) => <label key={x.room_id + x.slot_id} className="flex items-center gap-2 text-sm"><input type="checkbox" disabled={x.already} checked={x.already || apply.pick.includes(x.room_id)}
        onChange={(e) => setApply({ ...apply, pick: e.target.checked ? [...apply.pick, x.room_id] : apply.pick.filter((r) => r !== x.room_id) })} data-testid={`apply-room-${x.room_id}`} />{x.room} · {x.slot}{x.already && " (already)"}</label>)}
      <div className="flex gap-2"><PrimaryButton onClick={async () => { if (await op({ op: "apply_rooms", item_key: apply.key, rooms: apply.pick, confirm: true })) { setApply(null); close(); } }} data-testid="apply-rooms-confirm">Apply to {apply.pick.length} rooms</PrimaryButton><QuietButton onClick={() => setApply(null)}>Cancel</QuietButton></div></div>}
    {!d ? <div className="h-40 animate-pulse rounded-2xl bg-paper-2" /> : !d.items.length ? <p className="text-sm text-ink/55" data-testid="alt-empty">No matching items</p> :
      <div className="grid gap-3 sm:grid-cols-2">{d.items.map((i) => { const fav = favFor(i.key); const cur = line.item?.key === i.key; return <div key={i.key} className={`glass overflow-hidden rounded-2xl ${cur ? "ring-2 ring-blush-edge" : ""}`} data-testid={`alt-${i.key}`}>
        <button type="button" onClick={() => onItem(i.key)} className="block w-full"><ProductImg id={i.hero_asset} alt={i.title} className="aspect-[4/3] w-full" /></button>
        <div className="space-y-2 p-3"><div className="flex items-start justify-between gap-2"><div className="text-sm font-semibold text-ink">{i.title}</div>
          <HeartBtn on={!!fav} testid={`alt-heart-${i.key}`} onClick={() => op(fav ? { op: "fav_remove", target_id: fav.id } : { op: "fav_add", item_key: i.key, room_id: room.room_id, slot_id: line.slot_id }, { ok: fav ? "Removed from favourites" : "Saved to favourites" })} /></div>
          <div className="flex flex-wrap gap-1">{i.favourite && <StatusPill tone="pink">Favourite</StatusPill>}{fav?.final && <StatusPill tone="sky">Final pick</StatusPill>}
            {i.check_fit && <StatusPill tone="amber" data-testid={`alt-checkfit-${i.key}`}><AlertTriangle className="mr-1 inline h-3 w-3" />Check fit</StatusPill>}</div>
          <div className="flex flex-wrap gap-1.5">
            <PrimaryButton disabled={cur} onClick={async () => { if (await op({ op: "swap", room_id: room.room_id, slot_id: line.slot_id, item_key: i.key }, { ok: "Changed in your flat", undo: () => op({ op: "undo_last" }) })) close(); }} data-testid={`alt-use-${i.key}`}>{cur ? "In your flat" : "Use in my flat"}</PrimaryButton>
            <QuietButton onClick={() => op({ op: "extra_add", room_id: room.room_id, item_key: i.key }, { ok: "Added as extra" })} data-testid={`alt-extra-${i.key}`}><Plus className="h-4 w-4" />Extra</QuietButton>
            {fav && <QuietButton onClick={() => op({ op: "fav_final", target_id: fav.id })} data-testid={`alt-final-${i.key}`}><Star className="h-4 w-4" />{fav.final ? "Unpick" : "Final pick"}</QuietButton>}
            <QuietButton onClick={() => preview(i.key)} data-testid={`alt-apply-${i.key}`}>Apply to rooms…</QuietButton></div></div></div>; })}</div>}
  </div>;
}

function Line({ l, room, open, op }) {
  const [note, setNote] = useState(l.note || "");
  return <div className="glass grid grid-cols-[96px_1fr] gap-3 rounded-2xl p-3 sm:grid-cols-[120px_1fr_auto]" data-testid={`line-${l.key}`}>
    <ProductImg id={l.item?.hero_asset} alt={l.item?.title} className="aspect-square w-full rounded-xl" view={l.item && { caption: l.item.title, credit: l.item.family_name, testid: `line-img-open-${l.key}`,
      actions: [{ label: "Open item", href: `/woa/item/${l.item.key}` }, { label: "Heart", primary: true, onClick: () => op({ op: "fav_add", item_key: l.item.key, room_id: room.room_id, slot_id: l.slot_id }, { ok: `${l.item.title} saved` }) }] }} />
    <div className="min-w-0 space-y-1"><div className="text-xs uppercase tracking-[0.14em] text-ink/50">{l.slot} · {l.item?.family_name}</div>
      <div className="font-semibold text-ink" data-testid={`line-title-${l.key}`}>{l.retained ? `Yours (retained): ${room.retained}` : l.item?.title || "—"}</div>
      <div className="text-xs text-ink/55">{l.count_label}</div>
      <div className="flex flex-wrap gap-1">{l.changed && <StatusPill tone="pink" data-testid={`line-changed-${l.key}`}>Changed</StatusPill>}{l.retained && <StatusPill tone="sky" data-testid={`line-retained-${l.key}`}>Retained</StatusPill>}
        {l.favourites?.length > 0 && <Chip>{l.favourites.length} favourite{l.favourites.length > 1 ? "s" : ""}</Chip>}</div>
      {!l.retained && <input value={note} onChange={(e) => setNote(e.target.value)} onBlur={() => note !== (l.note || "") && op({ op: "item_note", target_id: l.key, note }, { ok: "Note saved" })} placeholder="Note for this item" className="mt-1 w-full rounded-lg border border-sand bg-white/70 px-2 py-1 text-xs" aria-label="Item note" data-testid={`line-note-${l.key}`} />}
    </div>
    {!l.retained && <div className="col-span-2 flex flex-wrap gap-1.5 sm:col-span-1 sm:flex-col">
      <PrimaryButton onClick={() => open(l)} data-testid={`line-open-${l.key}`}>Alternatives</PrimaryButton>
      {l.changed && <QuietButton onClick={() => op({ op: "restore", room_id: room.room_id, slot_id: l.slot_id }, { ok: "Included item restored" })} data-testid={`line-restore-${l.key}`}><RotateCcw className="h-4 w-4" />Restore included</QuietButton>}</div>}
  </div>;
}

export default function CustomiseChapter({ fid, unitId, onFocus, goInDesign, onItem, tones, clearTones }) {
  const { data: d, op, stale, load } = useSelection(fid, unitId, "customise");
  const [roomId, setRoomId] = useState(null);
  const [line, setLine] = useState(null);
  const room = d?.rooms?.find((r) => r.room_id === roomId) || d?.rooms?.[0];
  useEffect(() => { onFocus({ room_id: room?.room_id, item_key: line?.item?.key }); }, [room?.room_id, line?.key]); // eslint-disable-line react-hooks/exhaustive-deps
  if (!d) return <div className="h-96 animate-pulse rounded-3xl bg-paper-2" />;
  if (!d.chosen) return <div className="flex min-h-[40vh] flex-col items-start justify-center gap-4" data-testid="customise-no-style"><h2 className="font-serif text-5xl text-ink">Choose an InDesign style first</h2>
    <PrimaryButton onClick={goInDesign} data-testid="customise-go-indesign">Go to InDesign</PrimaryButton></div>;
  const cur = line && room?.lines.find((x) => x.key === line.key);
  return (
    <div className="space-y-5" data-testid="chapter-customise">
      <StaleBanner stale={stale} reload={load} />
      <div className="flex flex-wrap items-center gap-3"><span className="font-serif text-2xl text-ink">{d.chosen.name}</span>
        <Segmented value={room?.room_id} onChange={setRoomId} testid="customise-rooms" options={d.rooms.map((r) => ({ value: r.room_id, label: r.changes ? `${r.name} · ${r.changes}` : r.name }))} />
        <QuietButton onClick={() => op({ op: "undo_last" }, { ok: "Last change undone" })} data-testid="undo-last-btn"><Undo2 className="h-4 w-4" />Undo last change</QuietButton></div>
      {tones?.length > 0 && <div className="pearl flex flex-wrap items-center gap-2 rounded-full px-4 py-2 text-sm" data-testid="customise-tones">Filtered to this board's tones: {tones.map((t) => <Chip key={t}>{t}</Chip>)}<button type="button" className="underline" onClick={clearTones} data-testid="customise-tones-clear">Clear</button></div>}
      {d.dropped?.length > 0 && <div className="pearl rounded-2xl p-4 text-sm" data-testid="could-not-carry"><b>Could not carry over:</b> {d.dropped.map((x) => `${x.room} · ${x.slot} (${x.item})`).join("; ")}</div>}
      {room && <div className="grid gap-6 xl:grid-cols-[2fr_1fr]">
        <section className="min-w-0 space-y-3" data-testid={`customise-room-${room.room_id}`}>
          <div className="flex items-baseline gap-3"><h2 className="display text-3xl">{room.name}</h2><span className="text-sm text-ink/55">{room.L} × {room.W} ft</span>
            <span className="text-sm font-semibold text-ink/70" data-testid="room-change-counter">{room.changes} change{room.changes === 1 ? "" : "s"}</span></div>
          {room.lines.map((l) => <Line key={l.key} l={l} room={room} open={setLine} op={op} />)}
          {room.extras.map((e) => <div key={e.id} className="glass flex items-center gap-3 rounded-2xl p-3" data-testid={`extra-${e.id}`}><ProductImg id={e.item?.hero_asset} className="h-16 w-16 rounded-xl" view={e.item && { caption: e.item.title, actions: [{ label: "Open item", href: `/woa/item/${e.item.key}` }] }} />
            <div className="flex-1"><div className="text-xs uppercase tracking-[0.14em] text-ink/50">Extra · {e.item?.family_name}</div><div className="font-semibold">{e.item?.title}</div></div>
            <QuietButton onClick={() => op({ op: "extra_remove", target_id: e.id }, { ok: "Extra removed" })} data-testid={`extra-remove-${e.id}`}><Trash2 className="h-4 w-4" />Remove</QuietButton></div>)}
        </section>
        <aside className="glass h-fit space-y-3 rounded-[28px] p-5" data-testid="customise-side">
          <div className="eyebrow">Favourites for this room</div>
          {room.favourites.length ? room.favourites.map((f) => <div key={f.id} className="flex items-center gap-2 text-sm" data-testid={`room-fav-${f.id}`}><ProductImg id={f.item?.hero_asset} className="h-10 w-10 rounded-lg" view={f.item && { caption: f.item.title, actions: [{ label: "Open item", href: `/woa/item/${f.item.key}` }] }} /><span className="flex-1">{f.item?.title}</span>{f.final && <StatusPill tone="sky">Final pick</StatusPill>}</div>)
            : <p className="text-sm text-ink/55">Hearts saved for {room.name} appear here and lead the alternatives.</p>}
          <div className="eyebrow pt-2">Change log</div>
          <ul className="max-h-72 space-y-1.5 overflow-auto text-xs text-ink/70" data-testid="change-log">{d.changes.length ? d.changes.map((c) => <li key={c.id}><span className="text-ink/45">{c.ist}</span> · <b>{c.actor}</b> · {c.room} · {c.slot}: {c.old || "—"} → {c.new || "—"} <i>({c.kind}{c.undone ? ", undone" : ""}{c.previous_look ? ", previous look" : ""})</i></li>) : <li>No changes yet.</li>}</ul>
        </aside></div>}
      <Sheet open={!!cur} onOpenChange={(o) => !o && setLine(null)}>
        <SheetContent side="right" className="w-full overflow-y-auto sm:max-w-2xl" data-testid="alternatives-sheet">
          <SheetHeader><SheetTitle>{cur?.slot} · {room?.name}</SheetTitle></SheetHeader>
          {cur && <div className="mt-4"><Alternatives fid={fid} unitId={unitId} room={room} line={cur} op={op} onItem={onItem} tone={tones?.join(",")} close={() => setLine(null)} /></div>}
        </SheetContent></Sheet>
    </div>
  );
}
