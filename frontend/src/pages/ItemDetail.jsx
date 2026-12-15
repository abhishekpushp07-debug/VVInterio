import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft, Expand } from "lucide-react";
import { api, errMsg } from "../lib/api";
import { Chip, Photo } from "../components/glass";
import { Dialog, DialogContent, DialogTitle } from "../components/ui/dialog";
import { cn } from "../lib/utils";
import Approvals from "../components/Approvals";
import { CheckFit } from "../components/CheckFit";
import { useAuth } from "../lib/auth";
import { TrashButton } from "../components/TrashButton";

const Meta = ({ label, value, testid }) => (
  <div className="border-t border-sand py-4">
    <dt className="text-[11px] font-semibold uppercase tracking-[0.14em] text-forest/55">{label}</dt>
    <dd className="mt-1.5 text-[15px] leading-relaxed text-ink" data-testid={testid}>{value || <span className="text-ink/40">Not in source</span>}</dd>
  </div>
);

export default function ItemDetail() {
  const { key } = useParams();
  const [it, setIt] = useState(null);
  const { user } = useAuth();
  const [error, setError] = useState("");
  const [sel, setSel] = useState(0);
  const [zoom, setZoom] = useState(false);
  useEffect(() => {
    setIt(null);
    setSel(0);
    api.get(`/library/items/${encodeURIComponent(key)}`).then((r) => setIt(r.data)).catch((e) => setError(errMsg(e)));
  }, [key]);
  if (error) return <div className="rounded-2xl border border-red-200 bg-red-50 p-5 text-red-800" data-testid="item-error">{error}</div>;
  if (!it) return <div className="h-[60vh] lg-skeleton rounded-3xl" />;
  const view = it.images[sel];
  const cap = (s) => (s ? s.charAt(0).toUpperCase() + s.slice(1) : s);
  return (
    <div data-testid="item-detail">
      <Link to={`/library?family=${it.family}`} data-testid="item-back-link"
        className="mb-6 inline-flex min-h-[44px] items-center gap-2 rounded-xl pr-3 text-sm font-semibold text-forest/70 hover:text-forest">
        <ArrowLeft className="h-4 w-4" /> {it.family_name}
      </Link>
      <div className="grid gap-10 xl:grid-cols-[minmax(0,1.35fr)_minmax(320px,1fr)]">
        <div className="min-w-0">
          <button type="button" onClick={() => setZoom(true)} className="group relative block w-full overflow-hidden rounded-[28px] glass" data-testid="item-hero" aria-label="Enlarge image">
            <Photo id={view?.asset_id} alt={view?.alt || it.title} variant="large" ratio="aspect-[4/3]" fit="natural" eager className="bg-white" focal={view?.focal} />
            <span className="glass absolute bottom-4 right-4 flex min-h-[44px] items-center gap-2 rounded-2xl px-4 text-[13px] font-semibold text-forest">
              <Expand className="h-4 w-4" /> Enlarge
            </span>
          </button>
          <div className="mt-2 px-1 text-xs text-ink/50" data-testid="item-view-caption">{view?.caption || [view?.role, view?.imgn].filter(Boolean).join(" · ")}</div>
          <div className="mt-6 grid grid-cols-3 gap-3 sm:grid-cols-4 lg:grid-cols-6" data-testid="item-views">
            {it.images.map((im, i) => (
              <button key={im.view_id || `${im.asset_id}-${i}`} type="button" onClick={() => setSel(i)} data-testid={`item-view-${i}`} aria-label={`Show ${im.alt || im.caption || im.role}`}
                className={cn("overflow-hidden rounded-2xl border-2 bg-white transition-[border-color,transform] duration-200 hover:-translate-y-0.5",
                  i === sel ? "border-brass" : "border-transparent")}>
                <Photo id={im.asset_id} alt={im.alt || ""} variant="thumb" ratio="aspect-square" fit="object-contain" className="bg-white" />
              </button>
            ))}
          </div>
        </div>
        <div className="min-w-0">
          <div className="eyebrow mb-3">{it.family_name}</div>
          <h1 className="display text-4xl leading-[1.05] sm:text-5xl" data-testid="item-title">{it.title}</h1>
          {["Owner", "Designer"].includes(user?.role) && <TrashButton kind="item" id={it.key} label={it.title} onDone={() => window.history.back()} testid="item-delete-btn" />}
          <div className="mt-5 flex flex-wrap gap-2">
            <Chip tone="brass" data-testid="item-status">{cap(it.status)}</Chip>
            <Chip tone="soft" data-testid="item-theme">Theme: {(it.approved_themes?.length ? it.approved_themes : [it.theme]).map(cap).join(", ")}</Chip>
            <Chip tone="soft" data-testid="item-audience">Design audience: {cap(it.audience)}</Chip>
          </div>
          <dl className="mt-8">
            <Meta label="Form" value={it.form} testid="item-form" />
            <Meta label="Finish" value={it.finish} testid="item-finish" />
            <Meta label="Source room" value={it.rooms?.join(", ") || it.source_room} testid="item-source-room" />
            <Meta label="Dimension text" value={it.dimension_text} testid="item-dimension" />
            {it.collection && <Meta label="Collection" value={`${it.collection} · ${it.sub_collection}`} testid="item-collection" />}
            {it.detail && <Meta label="Detail" value={it.detail} testid="item-detail-text" />}
          </dl>
          <div className="mt-6 flex flex-wrap items-center gap-2 border-t border-sand pt-5">
            <Chip tone="line" data-testid="item-source-chip">{it.source_label} · {it.key}</Chip>
            <Chip tone="soft">{it.images.length} {it.images.length === 1 ? "view" : "views"}</Chip>
          </div>
          {it.source === "concept"
            ? <p className="mt-6 text-sm text-ink/70" data-testid="concept-level-note">AI concept — VV Interio · approved for {(it.approved_themes || []).map(cap).join(", ")} only (manage in Growth review)</p>
            : <div className="mt-6"><Approvals itemKey={it.key} /></div>}
          {(it.source === "concept" || ["beds", "benches", "builtinbench", "dbench"].includes(it.family)) && <CheckFit itemKey={it.key} />}
          {it.source === "studio" && <Link to={`/design-studio/design/${encodeURIComponent(it.key)}`} className="mt-4 inline-flex min-h-[44px] items-center text-sm font-semibold text-forest underline-offset-4 hover:underline" data-testid="open-design-editor">Open in design editor</Link>}
          <details className="mt-6 rounded-2xl glass p-4" data-testid="item-raw-text">
            <summary className="flex min-h-[44px] cursor-pointer items-center text-sm font-semibold text-forest">Raw source text</summary>
            <pre className="mt-3 max-h-80 overflow-auto whitespace-pre-wrap break-words font-mono text-[11px] leading-relaxed text-ink/70">{JSON.stringify(JSON.parse(it.raw_text || "{}"), null, 2)}</pre>
          </details>
        </div>
      </div>
      <Dialog open={zoom} onOpenChange={setZoom}>
        <DialogContent className="max-h-[94vh] max-w-[min(96vw,1400px)] overflow-hidden border-0 bg-paper p-3 sm:p-5" data-testid="item-zoom-dialog">
          <DialogTitle className="sr-only">{it.title}</DialogTitle>
          <Photo id={view?.asset_id} variant="large" ratio="h-[min(80vh,1000px)]" fit="natural" eager className="rounded-2xl bg-white" />
          <div className="px-1 text-sm text-ink/60">{it.title} · {view?.role}</div>
        </DialogContent>
      </Dialog>
    </div>
  );
}
