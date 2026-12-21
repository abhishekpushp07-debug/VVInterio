import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { Search } from "lucide-react";
import { api, errMsg } from "../../lib/api";
import { SafeImg } from "../../components/SafeImg";
import { src } from "../../present2/cards/Card";
import { Swatch } from "../../present2/vibe/VibeCard";

// VB1 — Studio → Vibe search: type a board name or code, or a style or colour, to see which families chose it (Front desk: names and masked phones only).
function Result({ r, full }) {
  return <article className="glass rounded-3xl p-5" data-testid={`vb-search-result-${r.code}`}>
    <div className="flex items-start gap-4">
      <div className="h-24 w-20 shrink-0 overflow-hidden rounded-2xl bg-paper-2">{r.colours_only ? <div className="flex h-full flex-col">{r.palette.map((p, i) => <span key={i} className="flex-1" style={{ background: p.hex }} />)}</div>
        : <SafeImg src={src(r.thumb_url)} alt="" title={r.title} small className="h-full w-full object-cover" />}</div>
      <div className="min-w-0 flex-1"><p className="text-xs text-ink/50">{r.style} · {r.code}</p><h3 className="truncate font-serif text-2xl text-ink">{r.title}</h3>
        {!r.colours_only && <Swatch palette={r.palette} className="mt-2 h-1.5 max-w-[220px]" />}</div>
      <span className="shrink-0 rounded-full bg-ink px-3 py-1 text-xs font-semibold text-white" data-testid={`vb-search-usage-${r.code}`}>{r.usage} {r.usage === 1 ? "family" : "families"}</span>
    </div>
    {r.families.length > 0 && <ul className="mt-4 divide-y divide-ink/5 text-sm">{r.families.map((f) => <li key={f.family_id} className="flex flex-wrap items-baseline gap-x-4 gap-y-1 py-2" data-testid={`vb-search-family-${f.family_id}`}>
      {full ? <Link to={f.profile} className="font-semibold text-ink underline-offset-4 hover:underline">{f.name}</Link> : <span className="font-semibold text-ink">{f.name}</span>}
      <span className="text-ink/50">{f.phone}</span>
      {full && <><span className="text-ink/70">{f.flat}</span><span className="text-ink/60">{f.rooms.join(", ")}</span><span className="text-ink/50">{f.date}</span>{f.stage && <span className="rounded-full bg-paper-2 px-2 py-0.5 text-xs">{f.stage}</span>}</>}
    </li>)}</ul>}
  </article>;
}

export default function VibeSearch() {
  const [params] = useSearchParams();
  const [q, setQ] = useState(params.get("q") || "");
  const [d, setD] = useState(null);
  useEffect(() => {
    const t = setTimeout(() => api.get("/vb1/search", { params: { q, style: "", colour: "" } }).then((r) => setD(r.data)).catch((e) => setD({ error: errMsg(e) })), 250);
    return () => clearTimeout(t);
  }, [q]);
  return <main className="mx-auto max-w-5xl px-4 py-8 sm:px-8" data-testid="vb-search-page">
    <h1 className="font-serif text-4xl text-ink sm:text-5xl">Vibe search</h1>
    <p className="mt-2 text-sm text-ink/60">Which families chose a vibe — search a board name or code, a style or a colour.</p>
    <label className="mt-6 flex min-h-[52px] items-center gap-3 rounded-full bg-white px-5 ring-1 ring-ink/10 focus-within:ring-ink/40"><Search className="h-4 w-4 text-ink/40" />
      <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Japandi, MB-010, Luxe, Sage…" className="w-full bg-transparent text-sm outline-none" data-testid="vb-search-input" /></label>
    {d?.error && <p className="mt-6 text-sm text-[#A2384B]" role="alert" data-testid="vb-search-error">{d.error}</p>}
    {d && !d.error && <div className="mt-6 space-y-4" data-testid="vb-search-results">{d.results.length ? d.results.map((r) => <Result key={r.code} r={r} full={d.full} />)
      : <p className="text-sm text-ink/55" data-testid="vb-search-empty">No vibe matches that</p>}</div>}
  </main>;
}
