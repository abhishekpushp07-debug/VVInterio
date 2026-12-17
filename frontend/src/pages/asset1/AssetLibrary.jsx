import { useCallback, useEffect, useState } from "react";
import { toast } from "sonner";
import { api, errMsg } from "../../lib/api";
import { GlassSearch, PageHead, Photo, PrimaryButton, QuietButton, Segmented, Stat, Chip } from "../../components/glass";
import { useAuth } from "../../lib/auth";
import { ReviewQueue } from "./ReviewQueue";
import { CardActions } from "../insp1/CardActions";

const KINDS = { picture: "Picture", film: "Film", walkthrough: "Walkthrough", poster: "Poster", plan: "Plan", pano: "360° view", document: "Document", model: "3D model" };

const Pick = ({ label, value, opts, onChange, testid }) => (
  <label className="flex flex-col gap-1 text-xs font-semibold text-ink/60">{label}
    <select value={value} onChange={(e) => onChange(e.target.value)} className="min-h-[44px] rounded-xl border border-sand bg-white/70 px-3 text-sm text-ink" data-testid={testid}>
      <option value="">All</option>{(opts || []).map((o) => <option key={o} value={o}>{KINDS[o] || o}</option>)}
    </select></label>
);

const Card = ({ x }) => (
  <article className="glass overflow-hidden rounded-2xl" data-testid={`asset-${x.kind}-${x.id}`}>
    <div className="aspect-[4/3] bg-sand/40">{x.thumb ? <img src={x.thumb} alt={x.title} loading="lazy" className="h-full w-full object-cover" /> : x.asset_id ? <Photo id={x.asset_id} variant="card" alt={x.title} ratio="aspect-[4/3]" /> : <div className="grid h-full place-items-center text-sm text-ink/50">{KINDS[x.kind] || x.kind}</div>}</div>
    <div className="space-y-1 p-3 text-sm">
      <p className="line-clamp-1 font-semibold text-ink">{x.title || x.option || KINDS[x.kind]}</p>
      <div className="flex flex-wrap gap-1"><Chip>{KINDS[x.kind] || x.kind}</Chip>{x.room && <Chip>{x.room}</Chip>}{x.option && <Chip>{x.option}</Chip>}{x.level && <Chip>{x.level}</Chip>}</div>
      <p className="line-clamp-1 text-xs text-ink/55">{x.source}{x.credit ? ` · ${x.credit}` : ""}</p>
      {x.missing && (x.missing.length ? <p className="line-clamp-2 text-xs font-semibold text-amber-700" data-testid={`asset-needs-review-${x.id}`}>Needs review: {x.missing.join(", ")}</p>
        : <p className="text-xs font-semibold text-emerald-700" data-testid={`asset-complete-${x.id}`}>Card complete</p>)}
      {x.kind === "picture" && <CardActions kind="picture" id={x.id} room={x.room} compact />}
    </div>
  </article>
);

function Library() {
  const [f, setF] = useState({ kind: "", room: "", option: "", level: "", source: "", q: "" });
  const [d, setD] = useState(null);
  useEffect(() => { const t = setTimeout(() => api.get("/asset1/library", { params: f }).then((r) => setD(r.data)).catch((e) => toast.error(errMsg(e))), 250); return () => clearTimeout(t); }, [f]);
  const set = (k) => (v) => setF((o) => ({ ...o, [k]: v }));
  return (
    <section className="space-y-4" data-testid="asset-library">
      {d && <div className="grid grid-cols-2 gap-3 lg:grid-cols-6">{Object.entries(d.counts).map(([k, n]) => <Stat key={k} label={KINDS[k] || k} value={n} testid={`asset-count-${k}`} />)}</div>}
      <div className="glass grid grid-cols-2 gap-3 rounded-2xl p-4 lg:grid-cols-6">
        {["kind", "room", "option", "level", "source"].map((k) => <Pick key={k} label={{ kind: "Type", room: "Room", option: "Option type", level: "Level", source: "Source" }[k]} value={f[k]} opts={d?.facets[k]} onChange={set(k)} testid={`asset-filter-${k}`} />)}
        <GlassSearch value={f.q} onChange={set("q")} placeholder="Search title, option or credit" testid="asset-search" className="self-end" />
      </div>
      <p className="text-sm text-ink/60" data-testid="asset-total">{d ? `${d.total} assets${d.complete != null ? ` · ${d.complete} picture cards complete, ${d.needs_review} need review` : ""}` : "Loading…"}</p>
      <div className="grid grid-cols-2 gap-4 md:grid-cols-4 xl:grid-cols-6">{(d?.items || []).map((x) => <Card key={`${x.kind}-${x.id}`} x={x} />)}</div>
    </section>
  );
}

function Drafts({ owner }) {
  const [st, setSt] = useState("draft");
  const [cards, setCards] = useState([]);
  const [text, setText] = useState("");
  const load = useCallback(() => api.get("/asset1/cards", { params: { status: st } }).then((r) => setCards(r.data.cards)), [st]);
  useEffect(() => { load(); }, [load]);
  const imp = async () => {
    try { const r = await api.post("/asset1/import", { manifest: JSON.parse(text) }); toast.success(`${r.data.imported} new drafts · ${r.data.unchanged} already here · ${r.data.errors.length} not valid`); setText(""); load(); }
    catch (e) { toast.error(e instanceof SyntaxError ? "That is not valid JSON" : errMsg(e)); }
  };
  const decide = async (id, decision) => { try { await api.post(`/asset1/cards/${id}/review`, { decision }); load(); } catch (e) { toast.error(errMsg(e)); } };
  return (
    <section className="space-y-4" data-testid="asset-drafts">
      {owner && <div className="glass space-y-3 rounded-2xl p-4"><p className="text-sm font-semibold text-ink">Import asset cards (drafts only; nothing is placed)</p>
        <textarea value={text} onChange={(e) => setText(e.target.value)} rows={4} placeholder="Paste a manifest or card JSON" className="w-full rounded-xl border border-sand bg-white/70 p-3 font-mono text-xs" data-testid="asset-import-text" />
        <PrimaryButton onClick={imp} disabled={!text.trim()} className="min-h-[44px]" data-testid="asset-import-btn">Check and import</PrimaryButton></div>}
      <Segmented options={[{ value: "draft", label: "Drafts" }, { value: "approved", label: "Approved" }, { value: "rejected", label: "Rejected" }]} value={st} onChange={setSt} testid="asset-card-status" />
      <ul className="space-y-2">{cards.map((c) => (
        <li key={c.id} className="glass flex flex-wrap items-center gap-3 rounded-2xl p-3 text-sm" data-testid={`asset-card-${c.id}`}>
          <span className="font-semibold text-ink">{c.card.title || c.id}</span><Chip>{KINDS[c.card.kind] || c.card.kind}</Chip><Chip>{c.card.roomType}</Chip>{c.card.level && <Chip>{c.card.level}</Chip>}
          <span className="text-ink/55">{c.card.items?.length ? `${c.card.items.length} items measured` : "No item sizes yet"}</span>
          {owner && st === "draft" && <span className="ml-auto flex gap-2"><PrimaryButton onClick={() => decide(c.id, "approve")} className="min-h-[44px]" data-testid={`asset-approve-${c.id}`}>Approve</PrimaryButton>
            <QuietButton onClick={() => decide(c.id, "reject")} className="min-h-[44px]" data-testid={`asset-reject-${c.id}`}>Reject</QuietButton></span>}
        </li>))}</ul>
      {!cards.length && <p className="text-sm text-ink/55" data-testid="asset-cards-empty">Nothing here.</p>}
    </section>
  );
}

function Handoff() {
  const [busy, setBusy] = useState(false);
  const get = () => {
    setBusy(true);
    api.get("/asset1/handoff.zip", { responseType: "blob" }).then((r) => {
      const a = document.createElement("a");
      a.href = URL.createObjectURL(r.data);
      a.download = "vv-experience-handoff.zip";
      a.click();
      URL.revokeObjectURL(a.href);
    }).catch((e) => toast.error(errMsg(e))).finally(() => setBusy(false));
  };
  return <div className="glass max-w-2xl space-y-3 rounded-[22px] p-6" data-testid="handoff-panel">
    <h2 className="font-serif text-2xl text-ink">Experience-team handoff</h2>
    <p className="text-sm text-ink/65">One ZIP with Reply 005, the optionType vocabulary, the clearance rules, the asset-card and measure-sheet schemas, the schema differences and the sample room, plus SHA256SUMS. Owner only; send it through your usual channel.</p>
    <PrimaryButton onClick={get} disabled={busy} className="min-h-[44px]" data-testid="handoff-download">{busy ? "Preparing…" : "Download handoff ZIP"}</PrimaryButton>
  </div>;
}

export default function AssetLibrary() {
  const { user } = useAuth();
  const [tab, setTab] = useState("library");
  return (
    <div className="space-y-6" data-testid="asset-library-page">
      <PageHead eyebrow="Studio" title="Assets" testid="asset-head">Every picture, film, walkthrough, plan and poster VV has, in one place. Read-only: assigning happens on the flat page.</PageHead>
      <Segmented options={[{ value: "library", label: "Library" }, { value: "cards", label: "Imported cards" }, ...(user?.role === "Owner" ? [{ value: "review", label: "Needs review" }, { value: "handoff", label: "Handoff downloads" }] : [])]} value={tab} onChange={setTab} testid="asset-tabs" />
      {tab === "library" ? <Library /> : tab === "handoff" ? <Handoff /> : tab === "review" ? <ReviewQueue /> : <Drafts owner={user?.role === "Owner"} />}
    </div>
  );
}
