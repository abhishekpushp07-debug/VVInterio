import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft } from "lucide-react";
import { api, errMsg } from "../../lib/api";
import { Chip, PageHead } from "../../components/glass";
import { imgUrl, useViewer } from "../../components/viewer/Viewer";
import { Credit, picSrc, picViewItem, useTaxonomy } from "../id1/common";

const List = ({ title, items, testid }) => (
  <div data-testid={testid}><div className="text-[11px] font-semibold uppercase tracking-[0.14em] text-forest/60">{title}</div><p className="mt-1 text-sm text-ink/80">{(items || []).join(" · ") || "—"}</p></div>
);

function RoomRow({ room, d, onView }) {
  return (
    <section className="glass grid gap-4 rounded-[24px] p-4 md:grid-cols-[220px_minmax(0,1fr)]" data-testid={`design-room-${room.slot}`}>
      <div><h3 className="font-serif text-2xl text-forest">{room.label}</h3><p className="text-xs text-ink/60">{d.label} · {d.name}</p></div>
      <div className="grid gap-3 sm:grid-cols-2">{room.pictures.map((p) => (
        <figure key={p.id} className="min-w-0" data-testid={`design-pic-${p.id}`}>
          <button type="button" onClick={() => onView(p)} className="block aspect-[4/3] w-full overflow-hidden rounded-2xl bg-paper-2" aria-label={`Open ${room.label} picture`}>
            <img src={picSrc(p, "card")} alt={`${room.label} — ${d.name}`} loading="lazy" className="h-full w-full object-cover transition-transform duration-300 hover:scale-[1.03]" /></button>
          <figcaption className="mt-1.5 text-xs leading-snug text-ink/65">{p.bed_size && ["master_bedroom", "bedroom", "kids"].includes(p.room_class) && <span className="mr-1 rounded-full bg-white/80 px-2 py-0.5 font-semibold text-forest" data-testid={`design-pic-size-${p.id}`}>{p.bed_size}</span>}<Credit p={p} />{p.coherence != null && <span className="ml-1 text-ink/45">· fit {Math.round(p.coherence * 100)}%</span>}</figcaption>
        </figure>))}</div>
    </section>
  );
}

export default function DesignPage() {
  const { code } = useParams();
  const [d, setD] = useState(null);
  const [err, setErr] = useState(null);
  const t = useTaxonomy();
  const { open } = useViewer();
  useEffect(() => { setD(null); api.get(`/designs/${code}`).then((r) => setD(r.data)).catch((e) => setErr(errMsg(e))); }, [code]);
  if (err) return <div className="glass rounded-3xl p-8" data-testid="design-error">{err}</div>;
  if (!d) return <div className="h-96 lg-skeleton rounded-3xl" />;
  const rooms = d.room_pictures.filter((r) => r.pictures.length);
  const all = rooms.flatMap((r) => r.pictures.map((p) => ({ p, r })));
  const view = (p) => open(all.map(({ p: x, r }) => ({ ...picViewItem(x, t), caption: `${d.label} · ${d.name} · ${r.label}` })), Math.max(0, all.findIndex((x) => x.p.id === p.id)));
  return (
    <div className="space-y-6 pb-24" data-testid="design-page">
      <Link to="/studio/designs" className="inline-flex items-center gap-1 text-sm text-ink/70 hover:text-forest" data-testid="design-back"><ArrowLeft className="h-4 w-4" />All designs</Link>
      <PageHead eyebrow={`${d.label} · ${d.code}`} title={d.name} testid="design-title">
        <Chip tone={d.status === "Live" ? "ok" : "soft"} data-testid="design-status">{d.status}</Chip>
      </PageHead>
      <div className="grid gap-5 lg:grid-cols-[minmax(0,1.4fr)_minmax(0,1fr)]">
        <button type="button" onClick={() => d.hero && view(d.hero)} className="relative aspect-[16/10] overflow-hidden rounded-[28px] bg-paper-2" data-testid="design-hero">
          {d.hero && <img src={picSrc(d.hero, "large")} alt={`${d.label} ${d.name} hero`} className="absolute inset-0 h-full w-full object-cover" />}
          <span className="absolute left-4 top-4 rounded-full bg-white/90 px-3 py-1 text-sm font-semibold text-forest" data-testid="design-number">{d.label}</span>
        </button>
        <div className="glass space-y-4 rounded-[28px] p-5">
          <p className="font-serif text-lg italic text-ink/80" data-testid="design-story">{(d.story || [])[0]}</p>
          <div className="flex flex-wrap gap-2" data-testid="design-palette">{d.palette.map((c) => <span key={c.hex} className="inline-flex items-center gap-1.5 rounded-full bg-white/70 py-1 pl-1 pr-3 text-xs"><span className="h-5 w-5 rounded-full ring-1 ring-black/10" style={{ background: c.hex }} />{c.name}</span>)}</div>
          <List title="Materials" items={d.materials} testid="design-materials" />
          <List title="Mood" items={d.mood_words} testid="design-mood" />
          <List title="Signature elements" items={d.signature} testid="design-signature" />
          {d.missing?.length > 0 && <p className="text-sm text-amber-800" data-testid="design-missing">Draft — needs {d.missing.join(", ")}</p>}
          <div data-testid="design-poster"><div className="text-[11px] font-semibold uppercase tracking-[0.14em] text-forest/60">Anchor poster {d.poster.board && `· ${d.poster.board.startsWith("MB-") ? d.poster.board : `MB-${d.poster.board}`}`}</div>
            {d.poster.render ? <img src={imgUrl(d.poster.render.asset_id, "card")} alt="Anchor poster" className="mt-2 w-40 rounded-xl shadow-sm" data-testid="design-poster-img" /> : <p className="mt-1 text-sm text-ink/60">Not rendered yet</p>}</div>
        </div>
      </div>
      {d.prices?.length > 0 && (
        <section className="glass rounded-[24px] p-5" data-testid="design-prices">
          <h3 className="font-serif text-2xl text-forest">Indicative price by flat type</h3>
          <p className="text-xs text-ink/60">From the price engine · GST extra · rounded</p>
          <div className="mt-3 grid gap-2 sm:grid-cols-2 lg:grid-cols-3">{d.prices.map((p) => (
            <div key={p.package_id} className="flex items-center justify-between gap-3 rounded-2xl bg-white/70 px-4 py-2.5 text-sm" data-testid={`design-price-${p.package_id}`}>
              <span className="min-w-0 truncate"><b className="font-semibold text-ink">{p.flat_type}</b> <span className="text-ink/60">· {p.society}</span></span>
              <span className="shrink-0 font-semibold text-forest">₹{(p.low / 1e7).toFixed(1)}–{(p.high / 1e7).toFixed(1)} L</span></div>))}</div>
        </section>)}
      <div className="space-y-4" data-testid="design-rooms">{rooms.map((r) => <RoomRow key={r.slot} room={r} d={d} onView={view} />)}</div>
    </div>
  );
}
