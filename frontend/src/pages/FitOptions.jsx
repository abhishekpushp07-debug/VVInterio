import { BASE as API_BASE } from "../lib/api";
import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { RefreshCw } from "lucide-react";
import { toast } from "sonner";
import { api, errMsg } from "../lib/api";
import { LgBubbles, StatusPill } from "../components/kit";
import { PageHead, PrimaryButton, QuietButton } from "../components/glass";
import { FitOptionCard } from "../components/fit";
import { Quantities } from "../components/space/Space";
import { useAuth } from "../lib/auth";
import { OptionTools, useFlat } from "../components/fm2/Curate";
import { CurateBar } from "../components/fm2/CurateBar";
import { MinProgress, MissingBar, RegenerateButton } from "../components/fm2b/Fm2b";

function copy(text) {
  navigator.clipboard?.writeText(text).then(() => toast.success("Prompt copied"), () => toast.error("Copy failed"));
}

function Drop({ o, onDone }) {
  const [busy, setBusy] = useState(false);
  const send = async (files) => {
    if (!files?.length) return;
    const fd = new FormData();
    [...files].forEach((f) => fd.append("files", f));
    setBusy(true);
    try { const r = await api.post(`/fit/options/${o.id}/drop`, fd); toast.success(`${r.data.stored} picture(s) stored as VV originals. The judge waits (paid AI is off)`); onDone(); }
    catch (e) { toast.error(errMsg(e)); } finally { setBusy(false); }
  };
  return (
    <label className="glass-well flex min-h-[56px] cursor-pointer items-center justify-center rounded-xl border border-dashed border-ink/20 p-2 text-center text-[11px] text-ink/60"
      onDragOver={(e) => e.preventDefault()} onDrop={(e) => { e.preventDefault(); send(e.dataTransfer.files); }} data-testid={`fit-drop-${o.id}`}>
      {busy ? <LgBubbles label="Storing" /> : "Drop picture (PNG, JPG, WebP, ZIP, PDF)"}
      <input type="file" multiple className="hidden" onChange={(e) => send(e.target.files)} data-testid={`fit-drop-input-${o.id}`} />
    </label>
  );
}

function Kit({ o, onDone }) {
  return <div className="mt-auto space-y-2 pt-1">
    {o.made?.length > 0 && <p className="text-ink/55" data-testid={`fit-made-${o.id}`}>{o.made.length} VV original(s): {o.made.map((p) => (p.judge?.pass ? "passed" : p.judge?.pending ? "judge waits" : "not passed")).join(", ")}</p>}
    <QuietButton className="min-h-[36px] w-full px-3 text-xs" onClick={() => copy(o.kit.prompt)} data-testid={`fit-copy-${o.id}`}>Copy prompt</QuietButton>
    <Drop o={o} onDone={onDone} />
  </div>;
}

function Ranking({ ranking }) {
  const lv = { minimal: "Minimal", modern: "Modern", royal: "Luxe" };
  return <section className="glass rounded-[26px] p-5" data-testid="fit-ranking">
    <div className="eyebrow mb-3">Made for your flat · top 3 per level of {Object.values(ranking || {})[0]?.length || 0}</div>
    <div className="grid gap-4 md:grid-cols-3">{Object.entries(lv).map(([k, l]) => <div key={k} data-testid={`fit-ranking-${k}`}><div className="mb-1 font-serif text-xl text-ink">{l}</div>
      <ol className="space-y-1 text-sm text-ink/75">{((ranking || {})[k] || []).slice(0, 3).map((x) => <li key={x.style_id}><b>{x.style_id}</b> · fits {x.ok}/{x.total}{x.misses[0] ? <span className="block text-xs text-ink/50">{x.misses[0]}</span> : null}</li>)}</ol></div>)}</div>
  </section>;
}

function Detail({ lid }) {
  const { user } = useAuth();
  const [d, setD] = useState(null);
  const [err, setErr] = useState("");
  const load = useCallback(() => api.get(`/fit/layouts/${lid}`).then((r) => setD(r.data)).catch((e) => setErr(errMsg(e))), [lid]);
  const [flat, setFlat] = useFlat(lid);
  useEffect(() => { load(); }, [load]);
  if (err) return <p className="p-8 text-ink/70" data-testid="fit-error">{err}</p>;
  if (!d) return <div className="p-8"><LgBubbles label="Loading fitted options" /></div>;
  const rebuild = async () => { try { const r = await api.post(`/fit/layouts/${lid}/rebuild`); toast.success(r.data.message); setTimeout(load, 4000); } catch (e) { toast.error(errMsg(e)); } };
  return (
    <div className="space-y-8" data-testid="fit-layout-page">
      <PageHead eyebrow="Fitted options" title={`${d.flat_type.name} · ${d.flat_type.code}`} testid="fit-layout-head">
        <div className="flex flex-wrap gap-2"><Link to="/studio/fit" className="text-sm font-semibold text-ink/60 underline" data-testid="fit-back">All flat types</Link>
          <PrimaryButton onClick={rebuild} data-testid="fit-rebuild-btn"><RefreshCw className="h-4 w-4" />Rebuild options</PrimaryButton></div>
      </PageHead>
      <p className="-mt-6 text-xs text-ink/55" data-testid="fit-like-rule">{d.like_rule}. Built {d.built_at?.slice(0, 16).replace("T", " ")} UTC in {d.seconds}s.</p>
      <CurateBar lid={lid} code={d.flat_type.code} flat={flat} setFlat={setFlat} onDone={load} />
      <MissingBar lid={lid} onDone={load} />
      <Ranking ranking={d.ranking} />
      {d.rooms.map((r) => <section key={r.room_id} className="space-y-4" data-testid={`fit-room-${r.room_id}`}>
        <div className="flex flex-wrap items-baseline gap-3"><h2 className="font-serif text-3xl text-ink">{r.name}</h2><span className="text-sm text-ink/60">{r.size}</span>
          {r.assumed ? <StatusPill tone="amber" data-testid={`fit-assumed-${r.room_id}`}>Door / window positions assumed</StatusPill> : <StatusPill tone="sky">Doors / windows from the plan</StatusPill>}</div>
        {r.categories.map((c) => <div key={c.category} className="space-y-2" data-testid={`fit-cat-${r.room_id}-${c.category.replace(/\s/g, "-").toLowerCase()}`}>
          <div className="flex flex-wrap items-center gap-3 text-sm font-semibold text-ink/70"><span>{c.label || c.category}</span><MinProgress c={c} testid={`fm2b-progress-${r.room_id}-${c.category.replace(/[^a-z]/gi, "").toLowerCase()}`} /></div>
          <div className="flex snap-x items-stretch gap-3 overflow-x-auto pb-2">{c.options.map((o) => <FitOptionCard key={o.id} o={o} staff testid={`fit-opt-${o.id}`} onOpen={() => window.open(`${API_BASE}${o.sketch}`, "_blank")}>
            {flat && <OptionTools o={o} room={r} cat={c} flat={flat} setFlat={setFlat} onDone={load} />}
            <RegenerateButton o={o} lid={lid} onDone={load} />
            {["Owner", "Consultant"].includes(user?.role) && <Quantities o={o} testid={`fit-qty-${o.id}`} />}
            {!o.picture && o.kit && <Kit o={o} onDone={load} />}</FitOptionCard>)}</div>
        </div>)}
      </section>)}
    </div>
  );
}

function List() {
  const [d, setD] = useState(null);
  const [q, setQ] = useState("");
  const [err, setErr] = useState("");
  useEffect(() => { api.get("/fit/layouts").then((r) => setD(r.data)).catch((e) => setErr(errMsg(e))); }, []);
  if (err) return <p className="p-8 text-ink/70" data-testid="fit-error">{err}</p>;
  if (!d) return <div className="p-8"><LgBubbles label="Loading flat types" /></div>;
  const rows = d.layouts.filter((l) => `${l.project} ${l.code} ${l.name}`.toLowerCase().includes(q.toLowerCase()));
  return (
    <div className="space-y-6" data-testid="fit-list-page">
      <PageHead eyebrow="Design" title="Fitted options" testid="fit-list-head" />
      <p className="-mt-6 text-sm text-ink/65">{d.layouts.filter((l) => l.current).length} of {d.layouts.length} flat types fitted · {d.groups} room groups ("rooms like yours", ±4″)</p>
      <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search project, code or name" className="glass w-full max-w-md rounded-full px-4 py-2.5 text-sm" data-testid="fit-search" />
      <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">{rows.map((l) => <Link key={l.id} to={`/studio/fit/${l.id}`} className="glass block rounded-[22px] p-4 transition-transform duration-200 hover:-translate-y-0.5" data-testid={`fit-layout-${l.id}`}>
        <div className="text-xs text-ink/50">{l.project}</div><div className="font-serif text-xl text-ink">{l.code}</div><div className="text-sm text-ink/65">{l.name}</div>
        <div className="mt-2 text-xs text-ink/55">{l.rooms} rooms fitted · {l.current ? `built in ${l.seconds}s` : "waiting to build"}</div>
        {l.minimums?.cells > 0 && <div className="mt-1 text-xs text-ink/60" data-testid={`fit-layout-min-${l.id}`}>Minimums {l.minimums.full} / {l.minimums.cells}{l.minimums.below.length ? ` · ${l.minimums.below.join(" · ")}` : " · all met"}</div>}</Link>)}</div>
    </div>
  );
}

export default function FitOptions() {
  const { lid } = useParams();
  return lid ? <Detail lid={lid} /> : <List />;
}
