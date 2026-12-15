import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { toast } from "sonner";
import { Check, Keyboard, RotateCcw, X } from "lucide-react";
import { api, errMsg } from "../../lib/api";
import { useAuth } from "../../lib/auth";
import { Chip, PageHead, PrimaryButton, QuietButton } from "../../components/glass";
import { useViewer } from "../../components/viewer/Viewer";
import { label, picSrc, picViewItem, SOURCE_LABEL, useTaxonomy } from "./common";
import { TrashButton } from "../../components/TrashButton";

const STATUSES = ["Candidate", "Unsure", "Pre-approved", "Approved", "Rejected"];
const KEYS = [["A", "approve"], ["R", "reject"], ["C", "room class"], ["S", "style"], ["H", "hero angle"], ["Space", "select"], ["⇧A / ⇧R", "bulk"], ["Enter", "viewer"], ["U", "undo"], ["← → ↑ ↓", "move"]];

function Sel({ value, onChange, options, testid, all = "All" }) {
  return (
    <select value={value || ""} onChange={(e) => onChange(e.target.value || null)} data-testid={testid}
      className="h-10 rounded-full glass px-3 text-sm text-ink focus-visible:outline focus-visible:outline-2 focus-visible:outline-[#1F74B3]">
      {all && <option value="">{all}</option>}
      {options.map((o) => <option key={o.id} value={o.id}>{o.label}</option>)}
    </select>
  );
}

function Card({ p, t, focused, selected, onFocus, testid, onDeleted }) {
  return (
    <div onClick={onFocus} onFocus={onFocus} tabIndex={0} role="button" aria-pressed={selected} aria-label={`${label(t.rooms, p.room_class)} · ${label(t.styles, p.style)}`} data-testid={testid} data-focused={focused ? "true" : undefined}
      className={`relative cursor-pointer overflow-hidden rounded-[20px] border bg-white/70 transition-[box-shadow,transform] duration-150 ${focused ? "border-[#1F74B3] shadow-[0_0_0_3px_rgba(58,154,214,0.35)]" : "border-sand"} ${selected ? "ring-4 ring-[#E8A9BC]" : ""}`}>
      <div className="relative aspect-[4/3] bg-paper-2">
        <img src={picSrc(p, "card")} alt={p.title || "Room picture"} loading="lazy" decoding="async" className="absolute inset-0 h-full w-full object-cover"
          style={p.focal ? { objectPosition: `${p.focal.x * 100}% ${p.focal.y * 100}%` } : undefined} />
        <span className="absolute left-2 top-2"><Chip tone="line">{SOURCE_LABEL[p.source] || p.source}</Chip></span>
        {selected && <span className="absolute right-2 top-2 rounded-full bg-[#FBE6EC] p-1"><Check className="h-4 w-4" /></span>}
      </div>
      <div className="space-y-1 p-3">
        <div className="flex items-center justify-between gap-2 text-sm font-semibold text-ink"><span className="truncate" data-testid={`${testid}-room`}>{label(t.rooms, p.room_class)}</span>
          <span className="text-xs font-normal text-ink/60">{Math.round((p.room_conf || 0) * 100)}%</span></div>
        <div className="flex items-center justify-between gap-2 text-xs text-ink/60"><span className="truncate" data-testid={`${testid}-style`}>{label(t.styles, p.style)}</span>
          <span className="flex gap-0.5">{(p.palette || []).slice(0, 5).map((c) => <i key={c.hex} className="h-3 w-3 rounded-full border border-white" style={{ background: c.hex }} title={c.name} />)}</span></div>
        {p.status === "Rejected" && <div className="truncate text-[11px] text-[#B42318]" data-testid={`${testid}-reason`}>{(p.reject_reasons || []).join(", ")}</div>}
        {p.angle === "hero" && <Chip tone="pink">Hero</Chip>}
        {p.auto_approved && p.status === "Pre-approved" && <Chip tone="ok" data-testid={`${testid}-auto`}>Auto-approved by studio</Chip>}
        {p.unsure && p.status === "Candidate" && <Chip tone="soft" data-testid={`${testid}-unsure`} title={(p.unsure_reasons || []).join(", ")}>Unsure</Chip>}
        {p.reported && <Chip tone="pink" data-testid={`${testid}-reported`}>Reported wrong</Chip>}
        {onDeleted && <div className="flex justify-end"><TrashButton kind="picture" id={p.id} label={["this picture", p.room, p.source].filter(Boolean).join(" · ")} onDone={onDeleted} compact testid={`${testid}-delete`} /></div>}
      </div>
    </div>
  );
}

export default function Curation() {
  const { user } = useAuth();
  const t = useTaxonomy();
  if (!t) return <div className="h-96 lg-skeleton rounded-3xl" />;
  if (!["Owner", "Designer"].includes(user?.role) || t.denied) return <div className="glass rounded-[26px] p-8" data-testid="curation-no-access"><h1 className="font-serif text-3xl">Picture queue</h1><p className="mt-2 text-sm text-ink/70">Only the Owner or a Designer can curate pictures.</p></div>;
  return <Queue t={t} />;
}

function Queue({ t }) {
  const [sp, setSp] = useSearchParams();
  const f = { status: sp.get("status") || "Candidate", room: sp.get("room"), style: sp.get("style"), source: sp.get("source"), sort: sp.get("sort") || "rank" };
  const setF = (k, v) => { const n = new URLSearchParams(sp); if (v) n.set(k, v); else n.delete(k); setSp(n, { replace: true }); };
  const [data, setData] = useState({ items: [], total: 0 });
  const [idx, setIdx] = useState(0);
  const [sel, setSel] = useState(new Set());
  const [picker, setPicker] = useState(null);
  const [session, setSession] = useState({ n: 0, start: null });
  const undo = useRef([]);
  const grid = useRef(null);
  const { open } = useViewer();
  const key = JSON.stringify(f);
  const seq = useRef(0);
  const load = useCallback(() => { const n = ++seq.current; return api.get("/pictures", { params: { status: f.status === "Unsure" ? "Candidate" : f.status, unsure: f.status === "Unsure" || undefined, room: f.room || undefined, style: f.style || undefined, source: f.source || undefined, sort: f.sort, limit: 120 } })
    .then((r) => { if (n !== seq.current) return; setData(r.data); setIdx(0); setSel(new Set()); }).catch((e) => toast.error(errMsg(e))); }, [key]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => { load(); }, [load]);
  const [models, setModels] = useState(null);
  useEffect(() => { api.get("/pictures/models").then((r) => setModels(r.data)).catch(() => {}); }, []);
  const items = data.items;
  const cur = items[idx];

  const act = useCallback(async (ids, action, extra = {}) => {
    if (!ids.length) return;
    const leaves = (action === "approve" && f.status !== "Approved") || (action === "reject" && f.status !== "Rejected") || action === "restore";
    const prev = items.filter((p) => ids.includes(p.id));
    setData((d) => ({ total: leaves ? d.total - ids.length : d.total, items: leaves ? d.items.filter((p) => !ids.includes(p.id)) : d.items.map((p) => (ids.includes(p.id) ? { ...p, ...(extra.room_class ? { room_class: extra.room_class } : {}), ...(extra.style ? { style: extra.style } : {}), ...(extra.angle ? { angle: extra.angle } : {}) } : p)) }));
    if (leaves) { setIdx((i) => Math.max(0, Math.min(i, items.length - ids.length - 1))); setSel(new Set()); }
    if (["approve", "reject"].includes(action)) { undo.current.push(prev); setSession((s) => ({ n: s.n + ids.length, start: s.start || Date.now() })); }
    try { await api.post("/pictures/decide", { ids, action, ...extra }); } catch (e) { toast.error(errMsg(e)); load(); }
  }, [items, f.status, load]);

  const report = useCallback(async (p) => {
    try { await api.post(`/pictures/${p.id}/report`, { reason: "wrong picture" }); toast.success("Hidden everywhere and moved back to the queue", { position: "top-center" }); load(); } catch (e) { toast.error(errMsg(e)); }
  }, [load]);
  const viewItems = useCallback(() => items.map((p) => picViewItem(p, t, ["Approved", "Pre-approved"].includes(p.status) ? [{ label: "Wrong picture", onClick: () => report(p), close: true, testid: "viewer-wrong-picture" }] : [])), [items, t, report]);
  const targets = useCallback(() => (sel.size ? [...sel] : cur ? [cur.id] : []), [sel, cur]);
  const cols = () => { const g = grid.current; return g ? getComputedStyle(g).gridTemplateColumns.split(" ").length : 4; };

  useEffect(() => {
    const h = (e) => {
      if (picker || e.target.closest("input,select,textarea,[role=dialog]") || e.metaKey || e.ctrlKey || e.altKey) return;
      const k = e.key.toLowerCase();
      const mv = { arrowright: 1, l: 1, arrowleft: -1, arrowdown: cols(), j: cols(), arrowup: -cols(), k: -cols() }[k];
      if (mv) { e.preventDefault(); setIdx((i) => Math.max(0, Math.min(items.length - 1, i + mv))); return; }
      if (!cur) return;
      if (k === "a") { e.preventDefault(); act(e.shiftKey ? [...sel] : targets(), "approve"); }
      else if (k === "r" || k === "x") { e.preventDefault(); act(e.shiftKey ? [...sel] : targets(), "reject"); }
      else if (k === " ") { e.preventDefault(); setSel((s) => { const n = new Set(s); if (n.has(cur.id)) n.delete(cur.id); else n.add(cur.id); return n; }); }
      else if (k === "h") { e.preventDefault(); act(targets(), "angle", { angle: "hero" }); }
      else if (k === "c") { e.preventDefault(); setPicker("room"); }
      else if (k === "s") { e.preventDefault(); setPicker("style"); }
      else if (k === "enter" || k === "v") { e.preventDefault(); open(viewItems(), idx); }
      else if (k === "u") {
        e.preventDefault();
        const last = undo.current.pop();
        if (!last) return;
        const back = (p) => (p.status === "Rejected" ? { action: "reject", reason: (p.reject_reasons || [])[0] } : p.status === "Approved" ? { action: "approve" } : p.status === "Pre-approved" && p.auto_approved ? { action: "undo_auto" } : { action: "restore" });
        const groups = {};
        last.forEach((p) => { const b = back(p); const key = JSON.stringify(b); (groups[key] = groups[key] || { ...b, ids: [] }).ids.push(p.id); });
        Promise.all(Object.values(groups).map((g) => api.post("/pictures/decide", g))).then(load);
        setSession((s) => ({ ...s, n: Math.max(0, s.n - last.length) }));
        toast("Undone");
      }
    };
    window.addEventListener("keydown", h);
    return () => window.removeEventListener("keydown", h);
  }, [items, idx, cur, sel, picker, act, targets, open, t, load, viewItems]);

  useEffect(() => { grid.current?.querySelector(`[data-testid="pic-card-${idx}"]`)?.scrollIntoView({ block: "nearest" }); }, [idx]);
  // preload the next large pictures so the viewer opens instantly
  useEffect(() => { items.slice(idx + 1, idx + 4).forEach((p) => { const im = new Image(); im.src = picSrc(p, "large"); }); }, [idx, items]);
  const rate = useMemo(() => (session.start && session.n > 1 ? Math.round((session.n / Math.max(1 / 6, (Date.now() - session.start) / 60000))) : null), [session]);

  return (
    <div className="space-y-6" data-testid="curation-page">
      <PageHead eyebrow="Design · pictures" title="Picture queue" testid="curation-title">
        <QuietButton onClick={load} data-testid="curation-reload"><RotateCcw className="h-4 w-4" />Reload</QuietButton>
      </PageHead>
      {models && !models.installed && <div className="rounded-2xl border border-blush-edge bg-blush px-4 py-3 text-sm" data-testid="curation-models-missing">{models.message} — auto-approval and sourcing batches are unavailable; reviewing pictures by hand still works.</div>}
      <div className="flex flex-wrap items-center gap-2" data-testid="curation-filters">
        <Sel value={f.status} onChange={(v) => setF("status", v)} options={STATUSES.map((s) => ({ id: s, label: s }))} all={null} testid="filter-status" />
        <Sel value={f.room} onChange={(v) => setF("room", v)} options={t.rooms} all="All rooms" testid="filter-room" />
        <Sel value={f.style} onChange={(v) => setF("style", v)} options={t.styles} all="All styles" testid="filter-style" />
        <Sel value={f.source} onChange={(v) => setF("source", v)} options={Object.entries(SOURCE_LABEL).map(([id, l]) => ({ id, label: l }))} all="All sources" testid="filter-source" />
        <Sel value={f.sort} onChange={(v) => setF("sort", v)} options={[{ id: "rank", label: "VV first, then confidence" }, { id: "confidence", label: "Most confident" }, { id: "low", label: "Least confident" }, { id: "fit", label: "Indian fit" }, { id: "newest", label: "Newest" }]} all={null} testid="filter-sort" />
        <span className="ml-auto text-sm text-ink/70" data-testid="curation-total">{data.total.toLocaleString("en-IN")} {f.status.toLowerCase()}</span>
        <Chip tone="ok" data-testid="curation-session">Reviewed {session.n}{rate ? ` · ${rate}/min` : ""}</Chip>
      </div>
      <div className="flex flex-wrap items-center gap-x-4 gap-y-1 rounded-2xl glass px-4 py-2 text-xs text-ink/70" data-testid="curation-keys">
        <Keyboard className="h-4 w-4" />{KEYS.map(([k, l]) => <span key={k}><kbd className="rounded-md glass px-1.5 py-0.5 font-mono text-[11px] text-ink">{k}</kbd> {l}</span>)}
      </div>
      {sel.size > 0 && <div className="flex flex-wrap items-center gap-2 rounded-2xl border border-blush-edge bg-blush px-4 py-2 text-sm" data-testid="curation-bulk-bar">
        <b>{sel.size} selected</b>
        <PrimaryButton onClick={() => act([...sel], "approve")} data-testid="bulk-approve"><Check className="h-4 w-4" />Approve</PrimaryButton>
        <QuietButton onClick={() => act([...sel], "reject")} data-testid="bulk-reject"><X className="h-4 w-4" />Reject</QuietButton>
        <Sel value={null} onChange={(v) => v && act([...sel], "room", { room_class: v })} options={t.rooms} all="Set room class…" testid="bulk-room" />
        <Sel value={null} onChange={(v) => v && act([...sel], "style", { style: v })} options={t.styles} all="Tag style…" testid="bulk-style" />
        <QuietButton onClick={() => setSel(new Set(items.map((p) => p.id)))} data-testid="bulk-select-all">Select all {items.length}</QuietButton>
        <QuietButton onClick={() => setSel(new Set())} data-testid="bulk-clear">Clear</QuietButton>
      </div>}
      {picker && cur && <div className="flex flex-wrap items-center gap-2 rounded-2xl glass p-3 text-sm" data-testid="curation-picker">
        <b>{picker === "room" ? "Room class" : "Style"} for {targets().length} picture{targets().length > 1 ? "s" : ""}:</b>
        <select autoFocus size={1} defaultValue={picker === "room" ? cur.room_class : cur.style} data-testid="picker-select"
          onKeyDown={(e) => { if (e.key === "Escape") setPicker(null); if (e.key === "Enter") { const v = e.currentTarget.value; act(targets(), picker, picker === "room" ? { room_class: v } : { style: v }); setPicker(null); } }}
          className="h-10 rounded-full border border-[#1F74B3] bg-white px-3">
          {(picker === "room" ? t.rooms : t.styles).map((o) => <option key={o.id} value={o.id}>{o.label}</option>)}
        </select>
        <PrimaryButton onClick={(e) => { const v = e.currentTarget.parentElement.querySelector("select").value; act(targets(), picker, picker === "room" ? { room_class: v } : { style: v }); setPicker(null); }} data-testid="picker-apply">Apply (Enter)</PrimaryButton>
        <QuietButton onClick={() => setPicker(null)} data-testid="picker-cancel">Cancel (Esc)</QuietButton>
      </div>}
      {!items.length ? <div className="rounded-[26px] glass p-10 text-center text-sm text-ink/60" data-testid="curation-empty">Nothing here — run a sourcing batch from Picture coverage.</div>
        : <div ref={grid} className="grid grid-cols-2 gap-3 md:grid-cols-3 lg:grid-cols-4 2xl:grid-cols-5" data-testid="curation-grid">
          {items.map((p, i) => <Card key={p.id} p={p} t={t} focused={i === idx} selected={sel.has(p.id)} onFocus={() => setIdx(i)} testid={`pic-card-${i}`} onDeleted={load} />)}
        </div>}
      {cur && <div className="sticky bottom-20 z-10 flex flex-wrap items-center gap-2 rounded-2xl lg-glass lg-noblur p-3 text-sm sm:bottom-3 sm:pr-48" data-testid="curation-focus-bar">
        <span className="min-w-0 flex-1 truncate"><b>{label(t.rooms, cur.room_class)}</b> · {label(t.styles, cur.style)} · {cur.width}×{cur.height} · Indian fit {Math.round((cur.indian_fit || 0) * 100)}%</span>
        <PrimaryButton onClick={() => act(targets(), "approve")} data-testid="focus-approve"><Check className="h-4 w-4" />Approve (A)</PrimaryButton>
        <QuietButton onClick={() => act(targets(), "reject")} data-testid="focus-reject"><X className="h-4 w-4" />Reject (R)</QuietButton>
        <QuietButton onClick={() => open(viewItems(), idx)} data-testid="focus-view">View (Enter)</QuietButton>
      </div>}
    </div>
  );
}
