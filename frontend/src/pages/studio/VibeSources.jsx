import { useEffect, useMemo, useState } from "react";
import { toast } from "sonner";
import { api, errWithRef, media } from "../../lib/api";
import { PageHead } from "../../components/glass";
import { SafeImg } from "../../components/SafeImg";

// VB2 — Studio → Vibe Board sources: what each source holds, what shows and why the rest doesn't (read only; no board record is changed).
const SRC = { homevibe: "Home Vibe", design: "Designs", inspirational: "Inspirational", palette: "Colour palettes" };
const WHY = { no_picture: "No picture", not_loading: "Picture doesn't load", too_small: "Picture under 800 px", test: "Test board", rejected: "Rejected", duplicate: "Duplicate picture",
  not_approved: "Not approved", checking: "Being checked" };

export default function VibeSources() {
  const [d, setD] = useState(null);
  const [only, setOnly] = useState("excluded");
  const [busy, setBusy] = useState(false);
  const load = () => api.get("/vb2/sources").then((r) => setD(r.data)).catch((e) => toast.error(errWithRef(e, "Couldn't load the sources")));
  useEffect(() => { load(); }, []);
  const rows = useMemo(() => (d?.boards || []).filter((b) => (only === "all" ? true : only === "included" ? b.included : !b.included)), [d, only]);
  const recheck = () => { setBusy(true); api.post("/vb2/sources/recheck", {}, { timeout: 300000 }).then(load).catch((e) => toast.error(errWithRef(e, "Re-check failed"))).finally(() => setBusy(false)); };
  if (!d) return <div className="h-40 animate-pulse rounded-[28px] bg-paper-2" data-testid="vb2-sources-loading" />;
  return <div className="space-y-8" data-testid="vb2-sources">
    <PageHead eyebrow="Studio · Vibe Board" title="Vibe Board sources" testid="vb2-sources-title" />
    <p className="max-w-2xl text-sm text-ink/65">The Vibe Board shows {d.shown} vibes. A board shows only with a real picture that loads, at least {d.min_side} px on its short side, that isn't a test, rejected or a repeat of a board already shown. Nothing here changes a board.</p>
    <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4" data-testid="vb2-sources-summary">
      {Object.entries(d.per_source).map(([k, p]) => <div key={k} className="rounded-[22px] bg-white/80 p-5 ring-1 ring-ink/10" data-testid={`vb2-src-${k}`}>
        <p className="text-xs font-semibold uppercase tracking-[0.18em] text-ink/45">{SRC[k] || k}</p>
        <p className="mt-2 font-serif text-3xl text-ink"><span data-testid={`vb2-src-${k}-included`}>{p.included}</span><span className="text-base text-ink/45"> of {p.total} shown</span></p>
        <ul className="mt-2 space-y-0.5 text-xs text-ink/60">{Object.entries(p.excluded).map(([w, n]) => <li key={w} data-testid={`vb2-src-${k}-why-${w}`}>{WHY[w] || w}: {n}</li>)}</ul>
      </div>)}
    </div>
    <div className="flex flex-wrap items-center gap-2">
      {["excluded", "included", "all"].map((k) => <button key={k} type="button" onClick={() => setOnly(k)} className={`min-h-[40px] rounded-full px-4 text-sm ${only === k ? "bg-ink text-white" : "bg-white text-ink ring-1 ring-ink/15"}`} data-testid={`vb2-only-${k}`}>{k[0].toUpperCase() + k.slice(1)}</button>)}
      <button type="button" onClick={recheck} disabled={busy} className="ml-auto min-h-[40px] rounded-full px-4 text-sm font-semibold text-ink ring-1 ring-ink/20 disabled:opacity-40" data-testid="vb2-recheck">{busy ? "Checking pictures…" : "Re-check pictures"}</button>
    </div>
    <div className="overflow-hidden rounded-[22px] bg-white/80 ring-1 ring-ink/10" data-testid="vb2-sources-list">
      {rows.slice(0, 400).map((b) => <div key={b.code} className="flex items-center gap-4 border-b border-ink/5 px-4 py-2.5 last:border-0" data-testid={`vb2-board-${b.code}`}>
        <div className="h-12 w-12 shrink-0 overflow-hidden rounded-xl bg-paper-2">{b.asset_id && <SafeImg src={media(b.asset_id, "thumb")} alt="" title="" small className="h-full w-full object-cover" />}</div>
        <div className="min-w-0 flex-1"><p className="truncate text-sm font-semibold text-ink">{b.title || b.code}</p><p className="text-xs text-ink/50">{b.code} · {SRC[b.source]} · {b.status}{b.w ? ` · ${b.w}×${b.h}` : ""}</p></div>
        <span className={`shrink-0 rounded-full px-3 py-1 text-xs font-semibold ${b.included ? "bg-emerald-50 text-emerald-900" : "bg-amber-50 text-amber-900"}`} data-testid={`vb2-board-${b.code}-why`}>
          {b.included ? "Shown" : (WHY[b.reason?.split(" ")[0]] || b.reason) + (b.reason?.startsWith("duplicate") ? ` · ${b.reason.slice(13)}` : "")}</span>
      </div>)}
      {!rows.length && <p className="px-6 py-10 text-center text-sm text-ink/55" data-testid="vb2-sources-empty">Nothing here.</p>}
    </div>
  </div>;
}
