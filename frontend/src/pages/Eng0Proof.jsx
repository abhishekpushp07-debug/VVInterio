import { useCallback, useEffect, useState } from "react";
import { toast } from "sonner";
import { api, BASE, errMsg, media } from "../lib/api";
import { useAuth } from "../lib/auth";
import { GlassPanel, LgBubbles, StatusPill } from "../components/kit";
import { PageHead, PrimaryButton, QuietButton } from "../components/glass";
import { Dialog, DialogContent, DialogTitle, DialogDescription } from "../components/ui/dialog";

const E = `${BASE}/api/eng0`;
const pct = (v) => (v == null ? "—" : `${v}%`);
const inr = (v) => `₹${Math.round(v || 0).toLocaleString("en-IN")}`;

function Totals({ t }) {
  const rows = [["Slots", `${t.slots} (${t.cells_with_10}/${t.cells} cells × 10)`], ["Filled from database", `${t.db_filled} · ${t.db_fill_pct}%`],
    ["Picture cards", t.cards], ["AI made / passed", `${t.ai_made} / ${t.ai_passed}`], ["₹ spent (cap ₹1,500)", inr(t.inr_spent)], ["Paid calls (gen + judge + prompts)", t.paid_calls],
    ["Walkway rule breaks", t.walkway_violations], ["Projected ₹ per flat type", t.projection ? `${inr(t.projection.inr_per_flat_type)} · ${t.projection.method}` : "—"]];
  const run = t.runs[t.runs.length - 1];
  return (
    <GlassPanel className="space-y-4" data-testid="eng0-totals">
      <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
        {rows.map(([k, v]) => <div key={k} className="pearl rounded-2xl p-3" data-testid={`eng0-total-${k.toLowerCase().replace(/[^a-z]+/g, "-")}`}><div className="text-[11px] text-ink/55">{k}</div><div className="font-semibold text-ink">{v}</div></div>)}
      </div>
      <div className="space-y-1 text-sm" data-testid="eng0-by-model">
        {Object.entries(t.ai_by_model_method).map(([k, r]) => <div key={k} className="flex flex-wrap gap-x-3"><b>{k}</b><span>made {r.made}</span><span>judged {r.judged}</span><span>passed {r.passed} ({pct(r.pass_pct)})</span><span>{inr(r.inr)}</span></div>)}
        {run && <div className="text-xs text-ink/55" data-testid="eng0-run-state">Last run: {run.state} · {run.made} pictures · {run.seconds ?? 0}s{run.stopped ? ` · ${run.stopped}` : ""}</div>}
      </div>
    </GlassPanel>
  );
}

function copy(text) {
  navigator.clipboard?.writeText(text).then(() => toast.success("Prompt copied"), () => toast.error("Copy failed"));
}

function TryList({ items }) {
  return (
    <GlassPanel className="space-y-3" data-testid="eng0-try-chatgpt">
      <h2 className="text-base font-semibold md:text-lg">Try in ChatGPT — 10 prompts</h2>
      <ol className="space-y-2">
        {items.map((k, i) => (
          <li key={k.slot_id} className="pearl flex items-start gap-3 rounded-2xl p-3 text-sm">
            <span className="font-semibold">{i + 1}.</span>
            <span className="flex-1"><b>{k.room} · {k.category}</b> — {k.prompt}</span>
            <QuietButton onClick={() => copy(k.prompt)} data-testid={`eng0-try-copy-${i + 1}`}>Copy prompt</QuietButton>
          </li>
        ))}
      </ol>
    </GlassPanel>
  );
}

const Judge = ({ j, testid }) => {
  if (!j) return null;
  if (j.pending || j.error) return <div className="text-xs text-ink/55" data-testid={testid}>{j.pending || j.error}</div>;
  return (
    <div className="text-xs" data-testid={testid}>
      <StatusPill tone={j.pass ? "sky" : "pink"}>{j.pass ? "Pass" : "Fail"} {j.mean}</StatusPill>
      <span className="ml-2 text-ink/55">{Object.entries(j.scores || {}).map(([k, v]) => `${k.replace(/_/g, " ")} ${v}`).join(" · ")}</span>
      {j.reasons?.length > 0 && <ul className="mt-1 list-disc pl-4 text-ink/70">{j.reasons.map((r) => <li key={r} className="line-clamp-3">{r}</li>)}</ul>}
    </div>
  );
};

const Made = ({ p }) => (
  <div className="space-y-1" data-testid={`eng0-made-${p.id}`}>
    <img src={`${E}/pic/${p.id}.jpg`} alt={`${p.room} ${p.category} by ${p.model}`} loading="lazy" className="aspect-[4/3] w-full rounded-xl object-cover" />
    <div className="text-[11px] font-semibold">{p.source === "owner" ? "Owner ChatGPT" : p.model} · {p.method}</div>
    <Judge j={p.judge} testid={`eng0-judge-${p.id}`} />
  </div>
);

function MadeList({ made, id }) {
  const [all, setAll] = useState(false);
  if (!made.length) return null;
  const sorted = [...made].sort((a, b) => (b.judge?.pass ? 1 : 0) - (a.judge?.pass ? 1 : 0) || (b.judge?.mean || 0) - (a.judge?.mean || 0));
  const shown = all ? sorted : sorted.slice(0, 1);
  return (
    <div className="space-y-2">
      {shown.map((p) => <Made key={p.id} p={p} />)}
      {made.length > 1 && <button type="button" className="text-[11px] font-semibold text-ink/60 underline" onClick={() => setAll(!all)} data-testid={`eng0-more-${id}`}>{all ? "Show best only" : `Show all ${made.length} pictures`}</button>}
    </div>
  );
}

function Drop({ slot, onDone }) {
  const [busy, setBusy] = useState(false);
  const send = async (files) => {
    if (!files?.length) return;
    const fd = new FormData();
    [...files].forEach((f) => fd.append("files", f));
    setBusy(true);
    try {
      const r = await api.post(`/eng0/slots/${slot.id}/drop`, fd);
      toast.success(`${r.data.stored} picture(s) stored as VV originals`);
      onDone();
    } catch (e) { toast.error(errMsg(e)); } finally { setBusy(false); }
  };
  return (
    <label className="glass-well flex min-h-[72px] cursor-pointer items-center justify-center rounded-xl border border-dashed border-ink/20 p-2 text-center text-xs text-ink/60"
      onDragOver={(e) => e.preventDefault()} onDrop={(e) => { e.preventDefault(); send(e.dataTransfer.files); }} data-testid={`eng0-drop-${slot.id}`}>
      {busy ? <LgBubbles label="Storing" /> : "Drop picture here (PNG, JPG, WebP, ZIP, PDF)"}
      <input type="file" multiple className="hidden" onChange={(e) => send(e.target.files)} data-testid={`eng0-drop-input-${slot.id}`} />
    </label>
  );
}

function Slot({ s, onOpen, onDone }) {
  const f = s.fill;
  return (
    <div className="lg-glass lg-t1 space-y-2 rounded-2xl p-3" data-testid={`eng0-slot-${s.id}`}>
      <div className="flex items-center justify-between text-[11px] font-semibold text-ink/70"><span>#{s.n} · {s.level_label}</span><span>{f ? "Database" : s.made.length ? `${s.made.length} made` : "Render kit"}</span></div>
      <button type="button" onClick={() => onOpen(s)} className="block w-full" data-testid={`eng0-sketch-btn-${s.id}`}>
        <img src={`${E}/sketch/${s.id}.png`} alt={`Sketch ${s.spec}`} loading="lazy" className="aspect-[4/3] w-full rounded-xl bg-white object-contain" />
      </button>
      <p className="text-xs text-ink/80" data-testid={`eng0-spec-${s.id}`}>{s.spec}{s.stepped_from ? ` (stepped down from ${s.stepped_from})` : ""}</p>
      <div className="flex flex-wrap gap-1">
        {s.relaxed && <StatusPill tone="amber" data-testid={`eng0-relaxed-${s.id}`}>Rule relaxed</StatusPill>}
        {s.variant_of && <StatusPill tone="ink" data-testid={`eng0-variant-${s.id}`}>Variant · same footprint</StatusPill>}
        {s.walkway_violations?.length > 0 && <StatusPill tone="red">{s.walkway_violations.length} walkway breaks</StatusPill>}
      </div>
      {f && (
        <div className="space-y-1" data-testid={`eng0-fill-${s.id}`}>
          <img src={f.src || media(f.asset_id)} alt={`Database picture for ${s.type}`} loading="lazy" className="aspect-[4/3] w-full rounded-xl object-cover" />
          <p className="text-[11px] text-ink/70" data-testid={`eng0-reason-${s.id}`}>{f.reason}</p>
        </div>
      )}
      {!f && (
        <div className="space-y-2">
          <p className="line-clamp-3 text-[11px] text-ink/60" data-testid={`eng0-prompt-${s.id}`}>{s.kit.prompt}</p>
          <QuietButton onClick={() => copy(s.kit.prompt)} data-testid={`eng0-copy-${s.id}`}>Copy prompt</QuietButton>
          <Drop slot={s} onDone={onDone} />
        </div>
      )}
      <MadeList made={s.made} id={s.id} />
    </div>
  );
}

const Tags = ({ card }) => (
  <div className="flex flex-wrap gap-1 text-[11px]" data-testid="eng0-card-tags">
    {Object.entries(card).filter(([k, v]) => !["id", "by", "presence", "levels", "status", "quality", "dated"].includes(k) && !(v && v.v === "none")).map(([k, v]) => (
      <span key={k} className="pearl rounded-full px-2 py-0.5">{k.replace(/_/g, " ")}: {typeof v === "object" && v !== null && !Array.isArray(v) ? `${v.v} ${Math.round((v.p || 0) * 100)}%` : Array.isArray(v) ? v.join(", ") : String(v)}</span>
    ))}
  </div>
);

function SlotDialog({ s, onClose }) {
  return (
    <Dialog open={!!s} onOpenChange={(o) => !o && onClose()}>
      <DialogContent className="glass lg-t3 max-h-[90vh] max-w-5xl overflow-y-auto rounded-[28px]" data-testid="eng0-slot-dialog">
        {s && <>
          <DialogTitle>#{s.n} · {s.level_label} · {s.type}</DialogTitle>
          <DialogDescription>{s.spec}</DialogDescription>
          <div className="grid gap-3 md:grid-cols-2">
            <img src={`${E}/sketch/${s.id}.png`} alt="Top-view sketch to scale" className="w-full rounded-xl bg-white" data-testid="eng0-dialog-sketch" />
            <img src={`${E}/greybox/${s.id}.png`} alt="Grey-box perspective render" className="w-full rounded-xl" data-testid="eng0-dialog-greybox" />
          </div>
          {s.fill && <Tags card={s.fill.card} />}
          {s.made.map((p) => p.card && <div key={p.id} className="space-y-1"><div className="text-xs font-semibold">Card · {p.model}</div>{p.card.error ? <div className="text-xs">{p.card.error}</div> : <Tags card={p.card} />}</div>)}
        </>}
      </DialogContent>
    </Dialog>
  );
}

function Cell({ c, onOpen, onDone }) {
  return (
    <section className="space-y-3" data-testid={`eng0-cell-${c.room_id}-${c.category.toLowerCase().replace(/ /g, "-")}`}>
      <h3 className="text-base font-semibold md:text-lg">{c.room} <span className="text-ink/55">{c.size} · band {c.band}</span> — {c.category}</h3>
      <p className="text-xs text-ink/55" data-testid={`eng0-openings-${c.room_id}-${c.category.toLowerCase().replace(/ /g, "-")}`}>
        {c.openings.map((o) => `${o.name || o.kind} (${{ N: "top", S: "bottom", E: "right", W: "left" }[o.wall]} wall, ${o.width.toFixed(1)} ft)`).join(" · ")}{c.unclear ? ` — Unclear on the plan: ${c.unclear}` : ""}
      </p>
      <div className="grid grid-cols-1 items-start gap-3 sm:grid-cols-2 lg:grid-cols-5">{c.slots.map((s) => <Slot key={s.id} s={s} onOpen={onOpen} onDone={onDone} />)}</div>
    </section>
  );
}

function AiList({ cells }) {
  const all = cells.flatMap((c) => c.slots.flatMap((s) => s.made.filter((p) => p.source === "ai")));
  if (!all.length) return null;
  return (
    <GlassPanel className="space-y-3" data-testid="eng0-ai-section">
      <h2 className="text-base font-semibold md:text-lg">Automatic pictures ({all.length})</h2>
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">{all.map((p) => <div key={p.id} className="pearl rounded-2xl p-2"><div className="text-[11px] text-ink/60">{p.room} · {p.category} · {p.level}</div><Made p={p} /></div>)}</div>
    </GlassPanel>
  );
}

export default function Eng0Proof() {
  const { user } = useAuth();
  const [d, setD] = useState(null);
  const [open, setOpen] = useState(null);
  const [err, setErr] = useState("");
  const load = useCallback(() => api.get("/eng0/sheet").then((r) => setD(r.data)).catch((e) => setErr(errMsg(e))), []);
  useEffect(() => { if (user?.role === "Owner") load(); }, [user, load]);
  if (user && user.role !== "Owner") return <p className="p-8 text-ink/70" data-testid="eng0-owner-only">Only the owner can open this page.</p>;
  if (err) return <p className="p-8" data-testid="eng0-error">{err}</p>;
  if (!d) return <div className="p-8"><LgBubbles label="Loading the proof sheet" /></div>;
  const run = async () => {
    try { await api.post("/eng0/run", { slots: 12 }); toast.success("Automatic sample started"); load(); } catch (e) { toast.error(errMsg(e)); }
  };
  return (
    <div className="space-y-8" data-testid="eng0-proof-sheet">
      <PageHead eyebrow="ENG0 · Fit & Render proof" title={`${d.flat_type.name} · ${d.flat_type.key}`} testid="eng0-head" />
      <div className="-mt-6 space-y-1">
        <p className="max-w-3xl text-sm text-ink/70" data-testid="eng0-choice">{d.choice}</p>
        <p className="text-xs text-ink/55">Walkways: {d.walkways}. {d.assumption}.</p>
      </div>
      <Totals t={d.totals} />
      <div className="flex flex-wrap items-center gap-3">
        <StatusPill tone={d.totals.switch_on ? "sky" : "ink"} data-testid="eng0-switch">ENG0 proof switch {d.totals.switch_on ? "ON" : "OFF"}</StatusPill>
        {d.totals.switch_on && <PrimaryButton onClick={run} data-testid="eng0-run-btn">Run automatic sample</PrimaryButton>}
        <QuietButton onClick={load} data-testid="eng0-refresh">Refresh</QuietButton>
      </div>
      <TryList items={d.try_in_chatgpt} />
      <AiList cells={d.cells} />
      {d.cells.map((c) => <Cell key={`${c.room_id}-${c.category}`} c={c} onOpen={setOpen} onDone={load} />)}
      <SlotDialog s={open} onClose={() => setOpen(null)} />
    </div>
  );
}
