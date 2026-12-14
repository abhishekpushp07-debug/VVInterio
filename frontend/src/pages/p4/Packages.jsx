import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { toast } from "sonner";
import { api, errMsg } from "../../lib/api";
import { useAuth } from "../../lib/auth";
import { Chip, PageHead, Photo, PrimaryButton, QuietButton } from "../../components/glass";
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "../../components/ui/dialog";

const inp = "glass h-11 rounded-xl px-3 text-sm";
const run = async (fn, ok) => { try { const r = await fn(); if (ok) toast.success(ok); return r; } catch (e) { toast.error(errMsg(e)); return null; } };
const tone = { Active: "forest", Draft: "brass", "No package": "line" };

export function PackageGrid() {
  const [g, setG] = useState(null);
  const [th, setTh] = useState([]);
  const load = () => { api.get("/layout-grid").then((r) => setG(r.data)); api.get("/themes").then((r) => setTh(r.data.themes)); };
  useEffect(() => { load(); }, []);
  const create = (layout, theme) => run(() => api.post("/packages", { layout_key: layout, theme }), "Package created").then((r) => r && window.location.assign(`/packages/${r.data.id}`));
  if (!g) return <div className="h-96 animate-pulse rounded-3xl bg-paper-2" />;
  return (
    <div className="space-y-8">
      <PageHead eyebrow="Projects" title="Theme packages" testid="packages-title"><Chip tone="forest" data-testid="grid-cell-count">{g.cell_count} layout × theme cells</Chip></PageHead>
      <div className="flex flex-wrap gap-3" data-testid="theme-labels">{th.map((t) => <ThemeLabel key={t.code} t={t} onSaved={load} />)}</div>
      <div className="overflow-x-auto rounded-3xl border border-sand bg-white/70">
        <table className="w-full min-w-[760px] text-sm" data-testid="layout-grid">
          <thead className="bg-paper-2 text-left text-[11px] uppercase tracking-[0.14em] text-ink/55"><tr><th className="p-3">Layout</th>{th.map((t) => <th key={t.code} className="p-3">{t.label}</th>)}</tr></thead>
          <tbody>{g.rows.map((r) => <tr key={r.layout} className="border-t border-sand"><td className="p-3"><Link to={`/layouts/${r.layout}`} className="font-mono font-semibold text-forest underline">{r.layout}</Link> <span className="text-xs text-ink/50">{r.bhk}</span></td>
            {r.cells.map((c) => <td key={c.theme} className="p-2" data-testid={`cell-${r.layout}-${c.theme}`}><div className="flex flex-wrap items-center gap-2"><Chip tone={tone[c.status]}>{c.status}</Chip>
              <span className="text-xs text-ink/55" data-testid={`cell-coverage-${r.layout}-${c.theme}`}>{c.rooms_with_views}/{c.rooms} rooms with views</span>
              {c.package_id ? <Link to={`/packages/${c.package_id}`} className="text-xs font-semibold text-brass underline" data-testid={`cell-action-${r.layout}-${c.theme}`}>{c.action}</Link>
                : <button type="button" onClick={() => create(r.layout, c.theme)} className="min-h-[36px] text-xs font-semibold text-brass underline" data-testid={`cell-action-${r.layout}-${c.theme}`}>{c.action}</button>}</div></td>)}</tr>)}</tbody>
        </table>
      </div>
    </div>
  );
}

function ThemeLabel({ t, onSaved }) {
  const [v, setV] = useState(t.label);
  return <div className="glass flex items-center gap-2 rounded-2xl px-3 py-2" data-testid={`theme-${t.code}`}><span className="font-mono text-xs text-ink/50">{t.code}</span>
    <input className={`${inp} w-36`} value={v} onChange={(e) => setV(e.target.value)} aria-label={`Label for ${t.code}`} data-testid={`theme-label-input-${t.code}`} />
    <QuietButton onClick={() => run(() => api.patch(`/themes/${t.code}`, { label: v }), "Label saved — code unchanged").then(onSaved)} data-testid={`theme-label-save-${t.code}`}>Save</QuietButton></div>;
}

function Slot({ s, rev, roomId, draft, onChanged }) {
  const [alt, setAlt] = useState(null);
  const open = () => api.get(`/package-revs/${rev.id}/rooms/${roomId}/slots/${s.id}/eligible`).then((r) => setAlt(r.data));
  const choose = (key) => run(() => api.post(`/package-revs/${rev.id}/rooms/${roomId}/slots`, { ...s, included: { item_key: key, variant_id: null } }), "Default set").then(() => { setAlt(null); onChanged(); });
  const c = s.constraints || {};
  return (
    <div className="rounded-2xl border border-sand bg-white/70 p-3" data-testid={`slot-${roomId}-${s.id}`}>
      <div className="flex gap-3">
        <div className="w-20 shrink-0"><Photo id={s.included_item?.hero_asset} variant="thumb" ratio="aspect-square" className="rounded-xl" view={s.included_item && { caption: s.included_item.title, actions: [{ label: "Open item", href: `/library/item/${s.included_item.key}` }] }} /></div>
        <div className="min-w-0 flex-1 space-y-1 text-sm">
          <div className="flex flex-wrap items-center gap-1"><b className="text-forest">{s.name}</b><Chip tone="soft" data-testid={`slot-count-${roomId}-${s.id}`}>{s.count_label}</Chip><Chip tone={s.kind === "Optional" ? "line" : "soft"}>{s.kind}</Chip>{s.required && <Chip tone="brass">Required</Chip>}{s.empty_extra && <Chip tone="line">Empty extra · no charge</Chip>}</div>
          <div className="truncate text-ink/70" data-testid={`slot-default-${roomId}-${s.id}`}>{s.included_item ? s.included_item.title : s.empty_extra ? "Deliberately empty" : "No default yet"}</div>
          <div className="text-xs text-ink/50">{[c.width_mm && `≤ ${c.width_mm.toLocaleString("en-IN")} mm`, c.hand && `${c.hand}-hand`, c.materials?.join("/")].filter(Boolean).join(" · ")}{s.components?.length ? ` · includes ${s.components.join(", ")}` : ""}</div>
          <button type="button" onClick={open} className="min-h-[32px] text-xs font-semibold text-brass underline" data-testid={`slot-eligible-${roomId}-${s.id}`}>{s.eligible_count} eligible alternatives</button>
        </div>
      </div>
      <Dialog open={!!alt} onOpenChange={(o) => !o && setAlt(null)}>
        <DialogContent className="max-h-[90vh] max-w-2xl overflow-y-auto border-0 bg-paper p-6" data-testid="eligible-dialog">
          <DialogTitle className="display text-3xl">{s.name} — compatible designs</DialogTitle>
          <DialogDescription>{alt?.eligible_count} eligible · excluded by width {alt?.excluded.width}, hand {alt?.excluded.hand}, material {alt?.excluded.material}</DialogDescription>
          <div className="grid gap-2 sm:grid-cols-2">{alt?.items.map((i) => <div key={i.key} className="flex gap-2 rounded-xl border border-sand bg-white p-2" data-testid={`eligible-${i.key}`}>
            <div className="w-16 shrink-0"><Photo id={i.hero_asset} variant="thumb" ratio="aspect-square" className="rounded-lg" view={{ caption: i.title, actions: [{ label: "Open item", href: `/library/item/${i.key}` }] }} /></div>
            <div className="min-w-0 text-xs"><div className="truncate font-semibold text-forest">{i.title}</div><div className="text-ink/55">{i.spec?.width_mm} mm · {i.spec?.hand} · {i.spec?.material}</div>
              {draft && <button type="button" onClick={() => choose(i.key)} className="mt-1 min-h-[32px] font-semibold text-brass underline" data-testid={`choose-default-${i.key}`}>Make default</button>}</div></div>)}</div>
        </DialogContent>
      </Dialog>
    </div>
  );
}

function AddSlot({ rev, roomId, onChanged }) {
  const [v, setV] = useState({ name: "", families: "", count: 1, unit: "piece", required: false, width: "", hand: "", empty_extra: false });
  const add = () => run(() => api.post(`/package-revs/${rev.id}/rooms/${roomId}/slots`, { name: v.name, families: v.families.split(",").map((x) => x.trim()).filter(Boolean), count: Number(v.count), unit: v.unit, required: v.required, empty_extra: v.empty_extra,
    constraints: { ...(v.width ? { width_mm: Number(v.width) } : {}), ...(v.hand ? { hand: v.hand } : {}) } }), "Slot added").then((r) => r && onChanged());
  return <div className="grid gap-2 rounded-2xl border border-dashed border-forest/20 p-3 sm:grid-cols-3" data-testid="add-slot-form">
    <input className={inp} placeholder="Slot name" value={v.name} onChange={(e) => setV({ ...v, name: e.target.value })} data-testid="slot-name-input" aria-label="Slot name" />
    <input className={inp} placeholder="Families e.g. bedside" value={v.families} onChange={(e) => setV({ ...v, families: e.target.value })} data-testid="slot-families-input" aria-label="Catalogue families" />
    <div className="flex gap-2"><input type="number" min="1" className={`${inp} w-16`} value={v.count} onChange={(e) => setV({ ...v, count: e.target.value })} data-testid="slot-count-input" aria-label="Count" />
      <select className={inp} value={v.unit} onChange={(e) => setV({ ...v, unit: e.target.value })} data-testid="slot-unit-select" aria-label="Unit"><option value="piece">Piece</option><option value="pair">Pair</option><option value="set">Set</option></select></div>
    <input type="number" className={inp} placeholder="Max width mm" value={v.width} onChange={(e) => setV({ ...v, width: e.target.value })} data-testid="slot-width-input" aria-label="Max width in mm" />
    <select className={inp} value={v.hand} onChange={(e) => setV({ ...v, hand: e.target.value })} data-testid="slot-hand-select" aria-label="Hand"><option value="">Any hand</option><option value="left">Left-hand</option><option value="right">Right-hand</option></select>
    <div className="flex flex-wrap gap-3 text-xs"><label className="flex min-h-[44px] items-center gap-1"><input type="checkbox" checked={v.required} onChange={(e) => setV({ ...v, required: e.target.checked })} data-testid="slot-required-check" />Required</label>
      <label className="flex min-h-[44px] items-center gap-1"><input type="checkbox" checked={v.empty_extra} onChange={(e) => setV({ ...v, empty_extra: e.target.checked })} data-testid="slot-empty-check" />Empty extra</label></div>
    <QuietButton onClick={add} disabled={!v.name || !v.families} data-testid="slot-add-btn">Add slot</QuietButton></div>;
}

export function PackageEditor() {
  const { id } = useParams();
  const { user } = useAuth();
  const [p, setP] = useState(null);
  const [room, setRoom] = useState(null);
  const [cmp, setCmp] = useState(null);
  const [prev, setPrev] = useState(null);
  const [rev, setRev] = useState(null);
  const [spot, setSpot] = useState(null);
  const load = useCallback(() => api.get(`/packages/${id}`, { params: { rev } }).then((r) => { setP(r.data); setRoom((x) => x || r.data.revision.rooms[0]?.room_id); }), [id, rev]);
  useEffect(() => { load(); }, [load]);
  if (!p) return <div className="h-96 animate-pulse rounded-3xl bg-paper-2" />;
  const r = p.revision;
  const draft = r.status === "draft";
  const rm = r.rooms.find((x) => x.room_id === room) || r.rooms[0];
  const canPublish = ["Owner", "Publisher"].includes(user?.role);
  return (
    <div className="space-y-8" data-testid="package-editor">
      <PageHead eyebrow={`${p.layout_key} · ${p.theme_label}`} title={`Package revision ${r.rev}`} testid="package-title">
        <Chip tone={draft ? "brass" : r.status === "active" ? "forest" : "line"} data-testid="package-status">{r.status}</Chip>
        {!draft && <QuietButton onClick={() => run(() => api.post(`/packages/${id}/revisions`), "Draft revision created").then(() => { setRev(null); load(); })} data-testid="new-draft-btn">New draft revision</QuietButton>}
        {draft && canPublish && <PrimaryButton onClick={() => run(() => api.post(`/package-revs/${r.id}/activate`), "Revision activated").then(load)} data-testid="activate-btn">Activate revision</PrimaryButton>}
        <QuietButton onClick={() => api.get(`/package-revs/${r.id}/preview`).then((x) => setPrev(x.data))} data-testid="preview-btn">Preview with B-502</QuietButton>
      </PageHead>
      <div className="flex flex-wrap items-center gap-2">{p.revisions.map((x) => <button key={x.rev} type="button" onClick={() => setRev(x.rev)} className={`min-h-[36px] rounded-full border px-3 text-xs font-semibold ${x.rev === r.rev ? "border-blush-edge bg-blush text-ink" : "border-sand"}`} data-testid={`pkg-rev-${x.rev}`}>rev {x.rev} · {x.status}</button>)}
        {p.revisions.length > 1 && <QuietButton onClick={() => api.get(`/packages/${id}/compare`, { params: { a: p.revisions.at(-2).rev, b: p.revisions.at(-1).rev } }).then((x) => setCmp(x.data))} data-testid="compare-btn">Compare last two</QuietButton>}
        {["minimal", "modern", "royal"].filter((t) => t !== p.theme).map((t) => <QuietButton key={t} onClick={() => run(() => api.post(`/package-revs/${r.id}/copy-to`, { theme: t })).then((pv) => pv && window.confirm(`${pv.data.message}.\n${pv.data.slots_to_copy} slots; ${pv.data.options_not_copied.length} options not approved for ${t} will be left empty${pv.data.required_left_empty.length ? ` (required: ${pv.data.required_left_empty.join(", ")})` : ""}.`) && run(() => api.post(`/package-revs/${r.id}/copy-to`, { theme: t, confirm: true })).then((x) => x && toast.success(`${x.data.slots_copied} slots copied to ${t}`)))} data-testid={`copy-to-${t}`}>Copy structure to {t}</QuietButton>)}
        <Link to={`/layouts/${p.layout_key}`} className="text-sm font-semibold text-brass underline">Plan</Link></div>
      {cmp && <div className="rounded-2xl border border-brass/30 bg-brass-tint p-4 text-sm" data-testid="compare-result"><b>rev {cmp.a} → rev {cmp.b}</b>{cmp.changes.map((c, i) => <div key={i} data-testid={`change-${c.type}-${i}`}>{c.room_id} · {c.what}: <span className="line-through">{c.before_item?.title || c.before || "—"}</span> → <b>{c.after_item?.title || c.after || "—"}</b> ({c.type})</div>)}{!cmp.changes.length && <div>No changes</div>}</div>}
      <div className="flex gap-2 overflow-x-auto pb-1 scrollbar-none">{r.rooms.map((x) => <button key={x.room_id} type="button" onClick={() => setRoom(x.room_id)} className={`min-h-[44px] shrink-0 rounded-full border px-4 text-xs font-semibold ${rm.room_id === x.room_id ? "border-blush-edge bg-blush text-ink" : "border-sand"}`} data-testid={`pkg-room-${x.room_id}`}>{x.room_id} · {x.name}</button>)}</div>
      <div className="grid gap-6 xl:grid-cols-[1.2fr_1fr]" data-testid="room-canvas">
        <div className="space-y-3">
          <div className="relative overflow-hidden rounded-[26px] bg-white" data-testid="scene">
            <Photo id={rm.scene_asset} variant="large" ratio="aspect-[4/3]" fit="natural" className="bg-white" view={{ caption: rm.name, label: "AI visualisation" }} />
            {rm.hotspots.map((h) => <span key={h.id} className={`absolute -translate-x-1/2 -translate-y-1/2 rounded-full px-2 py-1 text-[11px] font-semibold shadow ${spot === h.id ? "bg-brass text-white ring-4 ring-brass/30" : h.kind === "Decorative" ? "bg-white/90 text-ink/60" : "bg-forest text-paper"}`} style={{ left: `${h.x * 100}%`, top: `${h.y * 100}%` }} data-testid={`hotspot-${h.id}`}>{h.label}</span>)}
          </div>
          <ul className="space-y-1 text-sm" data-testid="hotspot-text-controls">{rm.hotspots.map((h) => <li key={h.id}><button type="button" onClick={() => setSpot(spot === h.id ? null : h.id)} aria-pressed={spot === h.id} className={`flex min-h-[40px] w-full items-center justify-between rounded-xl px-3 hover:bg-white ${spot === h.id ? "bg-white ring-1 ring-brass/40" : ""}`} data-testid={`hotspot-text-${h.id}`}><span>{h.label}</span><Chip tone={h.kind === "Decorative" ? "line" : "soft"}>{h.kind}{h.kind === "Decorative" ? " · not estimated" : ""}</Chip></button></li>)}</ul>
          {rm.rationale && <p className="text-sm italic text-ink/65" data-testid="room-rationale">{rm.rationale}</p>}
        </div>
        <div className="space-y-3" data-testid="decision-list">
          {rm.slots.map((s) => <Slot key={s.id} s={s} rev={r} roomId={rm.room_id} draft={draft} onChanged={load} />)}
          {draft && <AddSlot rev={r} roomId={rm.room_id} onChanged={load} />}
          {!draft && <p className="text-xs text-ink/55" data-testid="immutable-note">This revision is {r.status} and cannot be edited — start a new draft revision.</p>}
        </div>
      </div>
      <Dialog open={!!prev} onOpenChange={(o) => !o && setPrev(null)}>
        <DialogContent className="max-h-[90vh] max-w-3xl overflow-y-auto border-0 bg-paper p-6" data-testid="preview-dialog">
          <DialogTitle className="display text-3xl">Preview · {prev?.unit} · {prev?.theme_label}</DialogTitle>
          <DialogDescription>Every room's included default, resolved in {prev?.ms} ms{prev?.reason ? ` — ${prev.reason}` : ""}.</DialogDescription>
          <div className="space-y-2">{prev?.rooms.map((x) => <div key={x.room_id} className="rounded-xl border border-sand bg-white p-3 text-sm" data-testid={`preview-room-${x.room_id}`}><b>{x.room_id} · {x.name}</b>
            {x.lines.map((l) => <div key={l.key} className="flex justify-between gap-2 text-xs"><span>{l.slot}: {l.item?.title || "—"}</span><span className="text-ink/55">{l.status}</span></div>)}</div>)}</div>
        </DialogContent>
      </Dialog>
    </div>
  );
}
