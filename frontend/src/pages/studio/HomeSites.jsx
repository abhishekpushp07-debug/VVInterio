import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../../lib/api";
import { PageHead } from "../../components/glass";

// HOME H6 REQ-3154/3155: "How Home works" (plain words) + the rollout board of every VV tower and model
const STATUS = { ready: ["Ready", "bg-[#E4F2E9] text-[#2F7D4F]"], update: ["Update available", "bg-[#FBEDEB] text-[#8C1D18]"], "not-connected": ["Not connected", "bg-[#FFF3D6] text-[#7A5200]"],
  blocked: ["Can't open in frame", "bg-[#F6E3E6] text-[#8A2335]"], "no-link": ["No link", "bg-ink/5 text-ink/55"] };
const GUIDE = [
  ["Link lagaiye — add the link", "Open a tower or a model page in Veena Vatika and paste the published site's https address in the Home link box. A tower's link is used by all its models; a model's own link wins."],
  ["ChatGPT ko instruction dijiye", "Tap Copy instruction (new site) or Copy update (site already connected) and paste it into ChatGPT for that site. Publish the site again."],
  ["Test my site", "On the same box tap Test my site. Every ✓ is good; every ✗ says in one line what to ask ChatGPT for. Nothing is saved."],
  ["Rooms match", "Under the link, check each site room points to the right room of the flat (Living room, Kitchen …). Fix a wrong one once — it is remembered."],
  ["In the meeting", "♥ saves the design on screen for that room. Zoom shows it big (pinch / ± up to 4×) and saves nothing. Notes · N writes notes for that room. The TV follows the site by itself."],
  ["Into the PDF", "Hearted designs show in the Summary. On Confirm each one is frozen with its picture and colours, and the design book uses the latest one as that room's main picture."],
  ["If you see a Ref", "Something didn't work — tap Retry once. If it repeats, send the Ref (e.g. VV-1A2B3C…) to the builder; it is in Studio → Error log."],
];

function Board() {
  const [tests, setTests] = useState(false);
  const [d, setD] = useState(null);
  useEffect(() => { setD(null); api.get("/home6/rollout", { params: { tests } }).then((r) => setD(r.data)).catch(() => setD({ towers: [], count: {}, failed: true })); }, [tests]);
  return <section className="mt-12" data-testid="home-rollout">
    <div className="flex flex-wrap items-end justify-between gap-3"><div><div className="eyebrow">Rollout</div><h2 className="font-serif text-2xl text-ink md:text-3xl">Every tower and model</h2></div>
      <label className="flex min-h-[44px] items-center gap-2 text-sm text-ink/70"><input type="checkbox" checked={tests} onChange={(e) => setTests(e.target.checked)} data-testid="home-rollout-tests" />Show test projects</label></div>
    {d && <p className="mt-2 text-sm text-ink/60" data-testid="home-rollout-count">{Object.entries(STATUS).map(([k, [l]]) => `${d.count[k] || 0} ${l.toLowerCase()}`).join(" · ")}</p>}
    {!d ? <p className="mt-6 text-sm text-ink/55">Loading…</p> : d.failed ? <p className="mt-6 text-sm text-[#8C1D18]" role="alert">Couldn't load the board — try again.</p> :
      <div className="mt-6 space-y-4">{d.towers.map((t) => <div key={t.tower_id} className="rounded-2xl bg-white/70 p-4 ring-1 ring-ink/10" data-testid={`home-rollout-tower-${t.tower_id}`}>
        <div className="flex flex-wrap items-center gap-2"><Link to={`/vv/towers/${t.tower_id}`} className="font-semibold text-ink underline-offset-4 hover:underline">{t.tower}</Link>
          <span className="text-xs text-ink/50">{t.project}{t.test_only ? " · test" : ""}</span><Chip s={t.tower_link} label="Tower link: " /></div>
        {t.models.length === 0 ? <p className="mt-2 text-sm text-ink/50">No models yet</p> :
          <ul className="mt-3 grid gap-2 sm:grid-cols-2 lg:grid-cols-3">{t.models.map((m) => <li key={m.id} className="flex items-center justify-between gap-2 rounded-xl bg-paper px-3 py-2 text-sm" data-testid={`home-rollout-model-${m.id}`} data-status={m.status}>
            <Link to={`/vv/models/${m.id}`} className="min-w-0 truncate text-ink hover:underline">{m.name}</Link>
            <span className="flex shrink-0 items-center gap-2">{m.hearts > 0 && <span className="text-xs tabular-nums text-ink/50">{m.hearts} ♥</span>}<Chip s={m.status} label={m.inherited ? "Tower's · " : ""} /></span></li>)}</ul>}
      </div>)}</div>}
  </section>;
}

function Chip({ s, label = "" }) {
  const [l, c] = STATUS[s] || STATUS["no-link"];
  return <span className={`rounded-full px-2.5 py-1 text-xs font-semibold ${c}`}>{label}{l}</span>;
}

export default function HomeSites() {
  return <main className="mx-auto max-w-6xl px-5 py-10 lg:px-10" data-testid="home-sites-page">
    <PageHead eyebrow="Studio · Home" title="How Home works" testid="home-sites-title" />
    <ol className="mt-8 grid gap-4 md:grid-cols-2" data-testid="home-guide">{GUIDE.map(([h, p], i) => <li key={h} className="rounded-2xl bg-white/70 p-5 ring-1 ring-ink/10" data-testid={`home-guide-${i + 1}`}>
      <div className="flex items-baseline gap-3"><span className="font-serif text-2xl text-ink/35">{i + 1}</span><h3 className="font-semibold text-ink">{h}</h3></div><p className="mt-2 text-sm leading-relaxed text-ink/70">{p}</p></li>)}</ol>
    <Board />
  </main>;
}
