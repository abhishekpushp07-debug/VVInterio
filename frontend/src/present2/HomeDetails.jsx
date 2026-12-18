import { useEffect, useState } from "react";
import { api, BASE } from "../lib/api";
import { Walkthrough } from "./Welcome";

/* PRE1 Your home: only this flat — code, tower, floor, flat type, spaces (ft-in + m), plans — and its walkthrough on Gallery */
export function HomeDetails({ sid, s, patch, onWalk }) {
  const [d, setD] = useState(null);
  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => { api.get(`/present2/${sid}/home`).then((r) => { setD(r.data); onWalk?.(!!r.data.walkthrough); }).catch(() => setD(null)); }, [sid]);
  if (!d || !d.code) return null;
  const plans = Object.entries(d.plans || {}).filter(([, p]) => p?.file);
  return <section className="mx-auto mb-10 grid max-w-[1500px] gap-6 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.4fr)]" data-testid="p2-home">
    <div className="space-y-5">
      <h1 className="font-serif text-5xl text-ink" data-testid="p2-home-code">{d.code}</h1>
      <p className="text-base text-ink/65" data-testid="p2-home-meta">{[d.tower, d.floor, d.flat_type].filter(Boolean).join(" · ")}</p>
      {!!d.spaces.length && <ul className="divide-y divide-ink/10" data-testid="p2-home-spaces">{d.spaces.map((x) => <li key={x.name} className="flex justify-between gap-4 py-2 text-sm">
        <span className="font-semibold">{x.name}</span><span className="text-ink/55">{x.size || "—"}</span></li>)}</ul>}
      {!!plans.length && <div className="flex flex-wrap gap-2" data-testid="p2-home-plans">{plans.map(([k, p]) => <a key={k} href={`${BASE}/api${p.file}`} target="_blank" rel="noreferrer"
        className="rounded-full border border-ink/15 px-4 py-2 text-xs font-semibold hover:bg-ink hover:text-white" data-testid={`p2-home-plan-${k}`}>{k.toUpperCase()} plan</a>)}</div>}
    </div>
    {d.walkthrough && <div className="aspect-video overflow-hidden rounded-[24px]" data-testid="p2-home-walk"><Walkthrough w={d.walkthrough} view="gallery" mode={s.walk} onMode={(m) => patch({ walk: m })} testid="p2-home-walk" /></div>}
  </section>;
}
