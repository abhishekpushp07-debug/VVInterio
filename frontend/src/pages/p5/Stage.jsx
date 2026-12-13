import { EditorialCollage } from "../p8/Collage";
import { BrandLogo } from "../../components/BrandLogo";
import { Fragment, useState } from "react";
import { Play } from "lucide-react";
import { Cover, Palette } from "../p6/InDesignChapter";
import { ProductImg } from "../p6/common";
import { range } from "../../lib/calc";
import LookFilm from "../../components/LookFilm";
import { tvMedia } from "../p6/common";

export const CHAPTERS = [
  { key: "welcome", title: "Welcome" },
  { key: "flat", title: "Your flat" },
  { key: "indesign", title: "InDesign" },
  { key: "customise", title: "Customise" },
  { key: "moodboards", title: "Mood boards" },
  { key: "review", title: "Review" },
];

export const Reveal = ({ text, className }) => <h1 className={`reveal font-serif font-medium tracking-tight text-ink ${className || ""}`} aria-label={text}>
  {text.split(" ").map((w, i) => <Fragment key={`${w}-${i}`}>{i > 0 && " "}<span aria-hidden style={{ animationDelay: `${i * 90}ms` }}>{w}</span></Fragment>)}</h1>;

function Film({ film, onPlay }) {
  const [on, setOn] = useState(false);
  if (!film) return <div className="pearl flex aspect-video w-full items-center justify-center rounded-[32px] text-center" data-testid="welcome-film-placeholder"><div><div className="font-serif text-3xl text-ink/70">A short film will play here</div><p className="mt-2 text-sm text-ink/50">The studio's welcome film appears once it is chosen in Films.</p></div></div>;
  if (on) return <iframe title={film.title} src={`https://www.youtube-nocookie.com/embed/${film.video_id}?autoplay=1&rel=0`} className="aspect-video w-full rounded-[32px]" allow="autoplay; encrypted-media; picture-in-picture" allowFullScreen data-testid="welcome-film-iframe" />;
  return <button type="button" onClick={() => { setOn(true); onPlay?.(); }} className="group relative block aspect-video w-full overflow-hidden rounded-[32px]" data-testid="welcome-film-play">
    <img src={film.thumbnail} alt={film.title} className="h-full w-full object-cover" /><span className="absolute inset-0 flex items-center justify-center"><span className="glow-primary flex h-20 w-20 items-center justify-center rounded-full"><Play className="h-8 w-8" /></span></span></button>;
}

function TvInDesign({ v, t }) {
  if (v.film) return <div className="mx-auto max-w-[1500px]" data-testid="tv-film"><LookFilm m={v.film.manifest} tv sync={{ playing: v.film.playing, pos: v.film.pos }} src={(id) => tvMedia(id, t, "large")} /></div>;
  const st = v.styles.find((x) => x.style_id === v.focus_style);
  if (st) {
    const rooms = v.focus_room ? [...st.rooms.filter((r) => r.room_id === v.focus_room), ...st.rooms.filter((r) => r.room_id !== v.focus_room)] : st.rooms;
    const r = rooms[0];
    return <div className="space-y-6" data-testid="tv-indesign-tour"><Reveal text={st.name} className="text-5xl xl:text-6xl" /><Palette colors={st.palette} />
      {r && <div className="grid gap-8 xl:grid-cols-[2fr_1fr]"><Cover cover={r.cover} tvToken={t} className="aspect-[16/10] w-full rounded-[32px]" />
        <div className="space-y-3"><div className="font-serif text-4xl text-ink" data-testid="tv-tour-room">{r.name}</div><div className="text-lg text-ink/55">{r.L} × {r.W} ft</div>
          {r.retained && <div className="text-lg text-ink/80">Yours (retained): {r.retained}</div>}
          <ul className="space-y-1 text-lg text-ink/75">{r.items.map((i) => <li key={i.slot}>· {i.title}</li>)}</ul>
          {r.price && <div className="font-semibold text-ink">{range(r.price)} · GST extra</div>}</div></div>}</div>;
  }
  return <div className="space-y-6" data-testid="tv-indesign"><Reveal text={v.theme_label} className="text-5xl xl:text-6xl" />
    <div className="grid grid-cols-5 gap-5">{v.styles.map((x) => <div key={x.style_id} className={`glass overflow-hidden rounded-[26px] ${x.chosen ? "ring-2 ring-blush-edge" : ""}`} data-testid={`tv-style-${x.style_id}`}>
      {x.hero ? <div className="relative aspect-[4/3] w-full overflow-hidden" data-testid={`tv-style-hero-${x.style_id}`}><img src={x.hero.source === "unsplash" ? x.hero.display?.src : `${process.env.REACT_APP_BACKEND_URL}/api/public/designs/picture/${x.hero.id}/large`} alt={x.name} className="h-full w-full object-cover" />
        {x.label && <span className="absolute left-3 top-3 rounded-full bg-white/90 px-3 py-1 text-sm font-semibold text-forest">{x.label}</span>}</div>
        : <Cover cover={x.rooms[0]?.cover} tvToken={t} className="aspect-[4/3] w-full" />}
      <div className="space-y-2 p-4"><div className="font-serif text-2xl text-ink">{x.name}</div><p className="text-sm text-ink/60">{x.story.join(" ")}</p><Palette colors={x.palette} />
        {!x.prepared && <div className="text-sm font-semibold text-brass">Being prepared</div>}{x.chosen && <div className="text-sm font-semibold text-ink">Chosen</div>}
        {x.price && <div className="text-sm font-semibold text-ink" data-testid={`tv-price-${x.style_id}`}>{range(x.price)} · GST extra</div>}</div></div>)}</div></div>;
}

function TvCustomise({ v, t }) {
  if (!v.chosen) return <div data-testid="tv-customise-empty"><Reveal text="Choose an InDesign style first" className="text-5xl" /></div>;
  const r = v.rooms.find((x) => x.room_id === v.focus_room) || v.rooms[0];
  if (!r) return null;
  return <div className="space-y-6" data-testid="tv-customise"><p className="text-lg text-ink/55" data-testid="tv-design-number">{v.chosen.label ? `${v.chosen.label} · ` : ""}{v.chosen.name}</p><Reveal text={r.name} className="text-5xl xl:text-6xl" />
    <div className="grid grid-cols-4 gap-5">{[...r.lines, ...r.extras.map((e) => ({ key: e.id, slot: "Extra", item: e.item, extra: true }))].map((l) => <div key={l.key}
      className={`glass overflow-hidden rounded-[26px] ${v.focus_item && l.item?.key === v.focus_item ? "ring-2 ring-blush-edge" : ""}`} data-testid={`tv-line-${l.key}`}>
      <ProductImg id={l.item?.hero_asset} tvToken={t} className="aspect-[4/3] w-full" />
      <div className="p-4"><div className="text-xs uppercase tracking-[0.14em] text-ink/50">{l.slot}</div><div className="text-lg font-semibold text-ink">{l.retained ? `Yours (retained): ${r.retained}` : l.item?.title}</div>
        {l.changed && <div className="text-sm font-semibold text-rose-500">Changed</div>}</div></div>)}</div></div>;
}

function TvBoards({ v, review }) {
  const b = v.board;
  return <div className="space-y-6" data-testid="tv-moodboards">
    {b?.type === "editorial" ? <EditorialCollage b={b} tvToken={v.tvToken} showMood={false} /> : b ? <><Reveal text={b.name} className="text-5xl xl:text-6xl" /><div className="flex overflow-hidden rounded-[32px]">{b.roles.map((r) => <div key={r.role} className="flex-1"><div style={{ background: r.hex }} className="h-[38vh]" /><div className="bg-white/80 p-4"><div className="text-xl font-semibold text-ink">{r.name}</div><div className="text-ink/55">{r.role} · {r.hex}</div></div></div>)}</div>
      <p className="text-xl text-ink/70">{b.material_direction}</p></> : <Reveal text={review ? "Your selection" : "Mood boards"} className="text-5xl xl:text-6xl" />}
    {review?.total && <div className="font-serif text-5xl text-ink" data-testid="tv-review-total">{range(review.total)} <span className="text-xl text-ink/55">GST extra</span></div>}
    <div className="grid grid-cols-4 gap-4">{v.rooms.map((r) => <div key={r.room_id} className="glass rounded-[22px] p-4" data-testid={`tv-board-room-${r.room_id}`}><div className="font-serif text-2xl text-ink">{r.room}</div>
      <div className="mt-2 flex h-4 overflow-hidden rounded-full">{r.board?.roles.map((x) => <span key={x.role} className="flex-1" style={{ background: x.hex }} />)}</div><div className="mt-1 text-sm text-ink/60">{r.board?.name} · {r.state}</div></div>)}</div></div>;
}

export function Stage({ s, onPlay, tvToken }) {
  const ch = CHAPTERS.find((c) => c.key === s.chapter) || CHAPTERS[0];
  if ((ch.key === "moodboards" || ch.key === "review") && s.moodboards) return <TvBoards v={{ ...s.moodboards, tvToken }} review={s.review} />;
  if (ch.key === "indesign" && s.indesign) return <TvInDesign v={s.indesign} t={tvToken} />;
  if (ch.key === "customise" && s.customise) return <TvCustomise v={s.customise} t={tvToken} />;
  if (ch.key === "welcome") return <div key="welcome" className="space-y-8" data-testid="chapter-welcome"><BrandLogo className="h-14 sm:h-16" testid="welcome-brand-logo" /><Reveal text={`Welcome, ${s.family}`} className="text-5xl sm:text-6xl xl:text-7xl" />
    {s.flat && <p className="text-lg text-ink/60" data-testid="welcome-flat-line">{[s.flat.project, s.flat.label, s.flat.flat_type?.name].filter(Boolean).join(" · ")}</p>}<Film film={s.welcome_film} onPlay={onPlay} /></div>;
  if (ch.key === "flat") {
    const total = s.rooms.reduce((a, r) => a + (r.L || 0) * (r.W || 0), 0) || 1;
    return <div key="flat" className="space-y-6" data-testid="chapter-flat"><Reveal text={s.flat ? `Flat ${s.flat.label}` : "Your flat"} className="text-5xl xl:text-6xl" />
      {s.flat?.flat_type && <p className="text-lg text-ink/60">{s.flat.flat_type.name} · {s.flat.flat_type.bhk} · {Number(s.flat.flat_type.carpet_sqft).toLocaleString("en-IN")} sq ft carpet</p>}
      <div className="flex flex-wrap gap-3">{s.rooms.map((r, i) => <div key={r.name} style={{ flexGrow: Math.max(1, Math.round(((r.L * r.W) / total) * 40)), animationDelay: `${i * 50}ms` }}
        className={`animate-rise min-w-[150px] rounded-[26px] p-5 ${r.scope === "deferred" ? "glass border-2 border-dashed !border-ink/25" : "pearl"}`} data-testid={`stage-room-${i}`}>
        <div className="flex items-start justify-between gap-2"><div className={`font-serif text-2xl ${r.scope === "deferred" ? "text-ink/60" : "text-ink"}`}>{r.name}</div>{r.scope === "deferred" && <span className="droplet-teal rounded-full px-2.5 py-0.5 text-[11px] font-semibold uppercase tracking-[0.14em]" data-testid={`stage-room-later-${i}`}>Later</span>}</div>
        <div className="mt-1 text-sm text-ink/55">{r.L} × {r.W} ft · {Math.round(r.L * r.W)} sq ft</div>
        {r.retained && <div className="mt-2 text-sm text-ink/75" data-testid={`stage-room-retained-${i}`}>Yours (retained): {r.retained}</div>}</div>)}</div></div>;
  }
  return <div key={ch.key} className="flex min-h-[50vh] flex-col items-start justify-center gap-4" data-testid={`chapter-${ch.key}`}><span className="droplet-pill rounded-full px-4 py-1.5 text-xs font-semibold uppercase tracking-[0.18em] text-ink">Coming next</span>
    <Reveal text={ch.title} className="text-6xl xl:text-7xl" /><p className="max-w-xl text-lg text-ink/60">{ch.next}</p></div>;
}
