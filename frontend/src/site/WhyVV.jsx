import { useEffect, useState } from "react";
import { pget, useSite } from "./SiteShell";
import { Eyebrow, H1, H2 } from "./Home";

export default function WhyVV() {
  const { t } = useSite();
  const [d, setD] = useState(null);
  useEffect(() => { pget("/public/why-vv").then(setD).catch(() => setD({ blocks: [], comparison: [] })); }, []);
  if (!d) return <div className="mx-auto max-w-5xl px-4 py-16"><div className="h-64 animate-pulse rounded-3xl bg-white/60" /></div>;
  return (
    <div className="mx-auto max-w-5xl space-y-10 px-4 py-12 sm:px-6" data-testid="page-why-vv">
      <div><Eyebrow>VV Interio</Eyebrow><div className="mt-3"><H1 testid="why-vv-title">{t("nav_why")}</H1></div></div>
      {!d.blocks.length && !d.comparison.length && <p className="text-ink/70" data-testid="why-vv-empty">{t("why_soon")}</p>}
      <div className="grid gap-5 md:grid-cols-2">{d.blocks.map((b) => (
        <section key={b.key} className="glass rounded-[28px] p-6" data-testid={`why-block-${b.key}`}><H2>{b.title}</H2>
          <p className="mt-3 whitespace-pre-line text-ink/80">{b.body}</p>
          {!!b.items.length && <ul className="mt-3 list-disc space-y-1 pl-5 text-ink/80">{b.items.map((i) => <li key={i}>{i}</li>)}</ul>}</section>))}</div>
      {!!d.comparison.length && <div className="overflow-x-auto rounded-[28px] border border-[#E6DED2] bg-white/80"><table className="w-full min-w-[520px] text-sm" data-testid="why-comparison">
        <thead className="text-left text-xs uppercase tracking-[0.14em] text-ink/55"><tr><th className="p-4" /><th className="p-4">{t("why_factory")}</th><th className="p-4">{t("why_local")}</th></tr></thead>
        <tbody>{d.comparison.map((r, i) => <tr key={i} className="border-t border-[#E6DED2]"><td className="p-4 font-semibold">{r.aspect}</td><td className="p-4">{r.factory}</td><td className="p-4">{r.local}</td></tr>)}</tbody></table></div>}
    </div>
  );
}
