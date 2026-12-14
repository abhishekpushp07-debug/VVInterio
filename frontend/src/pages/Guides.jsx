import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { api } from "../lib/api";
import { Chip, Empty, PageHead, Segmented } from "../components/glass";
import { Accordion, AccordionContent, AccordionItem, AccordionTrigger } from "../components/ui/accordion";

const TABS = [{ value: "guides", label: "Room guides" }, { value: "checklist", label: "Planning checklist" }, { value: "proposed", label: "Proposed families" }];

const Guide = ({ g }) => (
  <article className="rounded-[24px] border border-sand bg-white/60 p-6 md:p-8" data-testid={`guide-${g.order}`}>
    <div className="eyebrow">Room guide {String(g.order + 1).padStart(2, "0")}</div>
    <h3 className="display mt-2 text-3xl" data-testid={`guide-area-${g.order}`}>{g.area}</h3>
    <blockquote className="mt-4 border-l-2 border-brass pl-4 font-serif text-xl italic leading-snug text-forest/90" data-testid={`guide-question-${g.order}`}>{g.question}</blockquote>
    <p className="mt-5 text-[15px] leading-relaxed text-ink/75">{g.instructions}</p>
    {g.coordination && <p className="mt-3 text-sm leading-relaxed text-ink/55">{g.coordination}</p>}
    <div className="mt-5 flex flex-wrap gap-2" data-testid={`guide-families-${g.order}`}>
      {g.linked.map((p) => <Chip key={p.code} tone="line"><span className="font-mono text-brass">{p.code}</span> {p.name || ""} · {p.state}</Chip>)}
    </div>
  </article>
);

function Checklist({ data }) {
  if (!data.groups.length) return <Empty title="Checklist not imported yet" testid="checklist-empty"><p className="text-sm text-ink/60">The owner imports it with the whole-flat catalogue.</p></Empty>;
  return (
    <div>
      <div className="mb-6 text-sm text-ink/60" data-testid="checklist-counts">{data.groups.length} groups · {data.questions} questions</div>
      <Accordion type="multiple" defaultValue={["g0"]} className="space-y-3">
        {data.groups.map((g) => (
          <AccordionItem key={g.order} value={`g${g.order}`} className="rounded-2xl border border-sand bg-white/60 px-5" data-testid={`checklist-group-${g.order}`}>
            <AccordionTrigger className="min-h-[56px] font-serif text-2xl text-forest hover:no-underline">
              <span>{g.group} <span className="ml-2 font-sans text-xs font-semibold text-ink/45">{g.lines.length}</span></span>
            </AccordionTrigger>
            <AccordionContent>
              <div className="space-y-5 pb-3">
                {g.lines.map((l) => (
                  <div key={l.source_key} className="border-t border-sand pt-4" data-testid={`checklist-q-${l.source_key}`}>
                    <div className="text-[15px] font-semibold text-ink">{l.question}</div>
                    <div className="mt-1 text-xs text-ink/50">Legacy label: {l.label}</div>
                    <div className="mt-3 flex flex-wrap gap-1.5">{l.answer_options.map((o) => <Chip key={o} tone="soft">{o}</Chip>)}</div>
                    {(l.family_links.length > 0 || l.unresolved_links.length > 0) && (
                      <div className="mt-3 flex flex-wrap items-center gap-2 text-xs">
                        <span className="text-ink/45">Links</span>
                        {l.family_links.map((f) => (
                          <Link key={f.key} to={`/library?family=${f.key}`} className="inline-flex min-h-[32px] items-center rounded-full border border-forest/15 bg-white px-3 font-semibold text-forest hover:border-forest/40" data-testid={`checklist-link-${l.source_key}-${f.key}`}>{f.name}</Link>
                        ))}
                        {l.unresolved_links.map((u) => <Chip key={u} tone="danger">{u} · unresolved</Chip>)}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </AccordionContent>
          </AccordionItem>
        ))}
      </Accordion>
    </div>
  );
}

export default function Guides() {
  const [sp, setSp] = useSearchParams();
  const tab = sp.get("tab") || "guides";
  const [guides, setGuides] = useState([]);
  const [check, setCheck] = useState({ groups: [], questions: 0 });
  const [prop, setProp] = useState([]);
  useEffect(() => {
    api.get("/library/guides").then((r) => setGuides(r.data.guides)).catch(() => {});
    api.get("/library/checklist").then((r) => setCheck(r.data)).catch(() => {});
    api.get("/library/proposed-families").then((r) => setProp(r.data.families)).catch(() => {});
  }, []);
  return (
    <div>
      <PageHead eyebrow="Planning" title="Guides & checklist" testid="guides-title" />
      <Segmented options={TABS} value={tab} onChange={(v) => setSp({ tab: v }, { replace: true })} testid="guides-tab" className="mb-10" />
      {tab === "guides" && <div className="grid gap-6 xl:grid-cols-2" data-testid="guide-list">{guides.map((g) => <Guide key={g.order} g={g} />)}</div>}
      {tab === "checklist" && <Checklist data={check} />}
      {tab === "proposed" && (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3" data-testid="proposed-list">
          {prop.map((p) => (
            <div key={p.code} className="rounded-2xl border border-sand bg-white/55 p-5" data-testid={`proposed-${p.code}`}>
              <div className="flex items-center justify-between"><span className="font-mono text-xs text-brass">{p.code}</span><Chip tone="soft">{p.state}</Chip></div>
              <div className="mt-2 font-serif text-xl text-forest">{p.name}</div>
              <div className="text-xs uppercase tracking-[0.1em] text-ink/50">{p.area}</div>
              <div className="mt-3 space-y-1 text-[13px] text-ink/70">
                {Object.entries(p.theme_briefs || {}).map(([k, v]) => <div key={k}><span className="font-semibold text-forest">{k}</span> · {v}</div>)}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
