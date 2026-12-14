import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { Pause, Play, X } from "lucide-react";
import { FilmStage, useFilmClock } from "../components/FilmStage";
import { imgUrl, Img, pget, useSite } from "./SiteShell";
import { Enquiry } from "./Enquiry";
import { toast } from "sonner";
import { AI_LABEL, useViewer } from "../components/viewer/Viewer";
import { Eyebrow, H1, H2 } from "./Home";

const src = (id) => imgUrl(`/api/public/img/${id}/large`);

function PublicFilm({ pid, onClose }) {
  const { t } = useSite();
  const [m, setM] = useState(null);
  useEffect(() => { pget(`/public/looks/${pid}/film`).then(setM).catch(() => setM(false)); }, [pid]);
  return <div className="fixed inset-0 z-50 flex items-center justify-center bg-[#1F2A37]/40 p-3 backdrop-blur-sm" role="dialog" aria-modal="true" data-testid="public-film-dialog">
    <div className="w-full max-w-5xl rounded-[26px] bg-[#FCFBF8] p-3 sm:p-5">
      <div className="mb-3 flex items-center justify-between"><p className="font-serif text-2xl text-[#6B1F2A]">{m ? `${m.style} · ${m.level}` : t("loading")}</p>
        <button type="button" onClick={onClose} className="inline-flex h-11 w-11 items-center justify-center rounded-full bg-white" aria-label={t("close")} data-testid="public-film-close"><X className="h-5 w-5" /></button></div>
      {m ? <Player m={m} /> : m === false ? <p className="text-sm">{t("error")}</p> : <div className="aspect-video animate-pulse rounded-[22px] bg-white" />}
    </div>
  </div>;
}

function Player({ m }) {
  const { t } = useSite();
  const { t: pos, playing, setPlaying, seek, still } = useFilmClock(m);
  useEffect(() => { if (!still) setPlaying(true); }, []); // eslint-disable-line react-hooks/exhaustive-deps
  return <div className="space-y-3"><FilmStage m={m} src={src} t={pos} still={still} />
    {!still && <div className="flex items-center gap-3"><button type="button" onClick={() => { if (pos >= m.total_s) seek(0); setPlaying(!playing); }} className="droplet-pill inline-flex min-h-[44px] items-center gap-2 rounded-full px-5 text-sm font-semibold" data-testid="public-film-play">{playing ? <Pause className="h-4 w-4" /> : <Play className="h-4 w-4" />}{playing ? t("pause") : t("play_film")}</button>
      <input type="range" min={0} max={m.total_s} step={0.1} value={pos} onChange={(e) => seek(Number(e.target.value))} className="flex-1 accent-[#6B1F2A]" aria-label="Film position" data-testid="public-film-seek" /></div>}</div>;
}

function useLookGallery() {
  const { open } = useViewer();
  return async (l) => {
    try {
      const g = await pget(`/public/looks/${l.package_id}/gallery`);
      const more = g.design_slug ? [{ label: `See ${g.design_label}`, to: `/designs/${g.design_slug}`, testid: "viewer-see-design" }] : [];
      const items = g.rooms.flatMap((r) => r.images.map((im) => ({ src: imgUrl(im.large), thumb: imgUrl(im.src), caption: im.caption || `${g.name} · ${r.room}`, label: g.label === "AI visualisation" ? AI_LABEL.concept : g.label || undefined, alt: im.alt || `${g.name} — ${r.room}`,
        credit: im.credit && (im.credit_url ? <a href={im.credit_url} target="_blank" rel="noopener noreferrer" className="underline" data-testid="viewer-pic-credit">{im.credit}</a> : im.credit),
        actions: [{ label: "Get this look", to: `/book-visit?look=${l.style_id}`, primary: true, testid: "viewer-get-book-visit" }, { label: "Get my estimate", to: "/price-calculator", testid: "viewer-get-estimate" }, ...more] })));
      if (items.length) open(items, 0); else toast(`${l.name}: room images coming soon`);
    } catch (e) { toast.error(e.message || "Could not open the look"); }
  };
}

export function LookCard({ l, onFilm }) {
  const { t } = useSite();
  const gallery = useLookGallery();
  return <article className="glass overflow-hidden rounded-2xl" data-testid={`look-${l.style_id}`}>
    <button type="button" onClick={() => gallery(l)} className="group block w-full cursor-zoom-in overflow-hidden" aria-label={`Open the ${l.name} look gallery`} data-testid={`look-gallery-${l.style_id}`}>
      <Img im={l.image} alt={l.name} sizes="(max-width: 640px) 100vw, 33vw" className="aspect-[4/3] w-full transition-transform duration-500 group-hover:scale-[1.03]" /></button>
    <div className="space-y-2 p-4">{l.label && <div className="text-[11px] font-semibold uppercase tracking-[0.16em] text-[#B08D57]" data-testid={`look-number-${l.style_id}`}>{l.label}</div>}<h3 className="font-serif text-2xl text-[#6B1F2A]">{l.name}</h3>
      <div className="flex gap-1.5" aria-label="Palette">{l.palette.slice(0, 5).map((c) => <span key={c} className="h-5 w-5 rounded-full border border-[#E6DED2]" style={{ background: c }} />)}</div>
      {l.price_from && <p className="text-sm font-semibold text-ink" data-testid={`look-price-${l.style_id}`}>{l.price_from}</p>}
      <button type="button" onClick={() => onFilm(l.package_id)} className="inline-flex min-h-[44px] items-center gap-2 rounded-full border border-[#B08D57]/50 bg-white/80 px-4 text-sm font-semibold text-[#6B1F2A]" data-testid={`look-film-${l.style_id}`}><Play className="h-4 w-4" />{t("play_film")}</button></div>
  </article>;
}

export function Levels({ levels, onFilm }) {
  return <div className="space-y-10">{levels.map((lv) => <section key={lv.level} data-testid={`level-${lv.level}`}><div className="flex items-baseline gap-3"><h3 className="font-serif text-3xl text-ink">{lv.label}</h3><span className="text-sm text-ink/55">{lv.looks.length} looks</span></div>
    <div className="mt-4 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">{lv.looks.map((l) => <LookCard key={l.style_id} l={l} onFilm={onFilm} />)}</div></section>)}</div>;
}

export default function FlatPage() {
  const { society, tower, number } = useParams();
  const { t } = useSite();
  const [d, setD] = useState(null);
  const [film, setFilm] = useState(null);
  useEffect(() => { setD(null); pget(`/public/flats/${society}/${tower}/${number}`).then(setD).catch((e) => setD({ error: e })); }, [society, tower, number]);
  if (!d) return <div className="mx-auto max-w-7xl px-4 py-16 sm:px-6"><div className="h-12 w-2/3 animate-pulse rounded-full bg-white" /></div>;
  if (d.error) return <div className="mx-auto max-w-3xl px-4 py-16 sm:px-6" data-testid="flat-page-not-found"><H1>{t("not_found_flat")}</H1>
    {(d.error.body?.error?.fields || []).length > 0 && <p className="mt-4 flex flex-wrap items-center gap-2 text-sm">{t("nearest")}: {d.error.body.error.fields.map((n) => <Link key={n} to={`/homes/${society}/${tower}/${n.toLowerCase()}`} className="min-h-[40px] rounded-full bg-white px-4 py-2 font-semibold text-[#1C6E9E]">{n}</Link>)}</p>}
    <Link to="/homes" className="mt-6 inline-flex font-semibold text-[#1C6E9E]">{t("find_flat")}</Link></div>;
  return <div className="mx-auto max-w-7xl px-4 py-10 sm:px-6" data-testid="flat-page">
    <Eyebrow><Link to={`/homes/${d.society.slug}`} className="hover:underline">{d.society.name}</Link> · {d.tower} · {t("flat")} {d.number}</Eyebrow>
    <div className="mt-3 flex flex-wrap items-end justify-between gap-4"><H1 testid="flat-type">{d.flat_type}</H1>
      <div className="flex flex-wrap gap-2"><Link to={`/book-visit?society=${encodeURIComponent(d.society.name)}&flat=${encodeURIComponent(`${d.tower_code}-${d.number}`)}`} className="inline-flex min-h-[48px] items-center rounded-full bg-[#6B1F2A] px-6 text-sm font-semibold text-white" data-testid="flat-book-visit-btn">{t("book")}</Link>
        <a href="#enquiry" className="droplet-pill inline-flex min-h-[48px] items-center rounded-full px-6 text-sm font-semibold" data-testid="flat-book-btn">{t("book")} · {t("estimate")}</a></div></div>
    <p className="mt-3 text-base text-ink/75" data-testid="flat-carpet">{d.bhk} · {d.carpet_sqft} sq ft {t("carpet")}{d.facing ? ` · ${d.facing}` : ""}</p>
    <section className="mt-8" data-testid="flat-rooms"><H2>{t("rooms")}</H2><ul className="mt-4 grid grid-cols-2 gap-2 sm:grid-cols-3 lg:grid-cols-5">{d.rooms.map((r) => <li key={r.name} className="glass rounded-2xl p-3 text-sm"><span className="block font-semibold">{r.name}</span><span className="text-ink/65">{r.size || "—"}</span></li>)}</ul></section>
    <section className="mt-12" data-testid="flat-looks"><H2>{t("looks")}</H2><div className="mt-6"><Levels levels={d.levels} onFilm={setFilm} /></div></section>
    <section id="enquiry" className="mt-16 scroll-mt-24"><Enquiry society={d.society.name} flat={`${d.tower_code}-${d.number}`} /></section>
    {film && <PublicFilm pid={film} onClose={() => setFilm(null)} />}
  </div>;
}

export { PublicFilm };
