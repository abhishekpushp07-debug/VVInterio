import { BASE as API_BASE } from "../../lib/api";
import { WALK_BELOW_BAR, WalkBar, Walkthrough } from "../../present2/Welcome";
import { EditorialCollage } from "../p8/Collage";
import { BrandLogo } from "../../components/BrandLogo";
import { Fragment } from "react";
import { Cover, Palette } from "../p6/InDesignChapter";
import { ProductImg } from "../p6/common";
import { range } from "../../lib/calc";
import LookFilm from "../../components/LookFilm";
import { tvMedia } from "../p6/common";
import { tvPic } from "../p6/FitViews";
import { CinemaPlayer } from "../../components/meeting/Cinema";
import { FilmsSection, PlansSection } from "./YourFlat";
import { BookPage } from "../book1/BookPage";
import { DraftMark } from "../book1/BookReader";
import { WelcomeTableau } from "../../components/meeting/WelcomeTableau";
import { TvGallery } from "../../present2/TvGallery";
import { TvVibe } from "../../present2/vibe/TvVibe";
import { ftin } from "../../lib/ftin";

// FIT1 REQ-815: the TV follows Fits my rooms / World of Aesthetics: pictures and fit captions only (no specs, prices or staff notes)
const TvFitVisual = ({ o, t, className }) => (o.picture ? <img src={tvPic(o.picture, t)} alt={o.caption} className={`object-cover ${className}`} /> : null);  // LIB1: never a to-scale sketch on the TV

// PRES2 REQ-830: the TV follows the tapped board and each room's swatches
function TvColours({ v, t }) {
  const sw = (c, big) => <div key={c.hex} className="flex-1"><div style={{ background: c.hex }} className={big ? "h-40" : "h-16"} />{big && <div className="bg-white/85 px-3 py-2 text-lg"><b>{c.name}</b></div>}</div>;
  const fr = v.rooms.find((r) => r.room_id === v.focus_room);
  return <div className="space-y-8" data-testid="tv-colours"><Reveal text="Colours for your home" className="text-5xl xl:text-6xl" /><p className="text-xl text-ink/65">{v.label}</p>
    {v.board && <div className="grid gap-8 xl:grid-cols-[1fr_2fr]" data-testid="tv-colours-board"><img src={tvMedia(v.board.asset_id, t, "large")} alt={v.board.name} className="w-full rounded-[32px] object-cover" />
      <div className="space-y-4"><div className="font-serif text-4xl text-ink">{fr ? `${fr.room} · ` : ""}{v.board.name}</div>
        <div className="flex overflow-hidden rounded-[28px]">{((fr?.palette?.board === v.board.code && fr.palette.colours) || v.board.colours).map((c) => sw(c, true))}</div></div></div>}
    <div className="grid grid-cols-2 gap-5 xl:grid-cols-3">{v.rooms.filter((r) => r.palette).map((r) => <div key={r.room_id} className="glass rounded-[26px] p-4" data-testid={`tv-colours-room-${r.room_id}`}>
      <div className="mb-2 font-serif text-2xl text-ink">{r.room}</div><div className="flex overflow-hidden rounded-2xl">{r.palette.colours.map((c) => sw(c))}</div>
      <div className="mt-2 text-sm text-ink/60">{r.palette.colours.map((c) => c.name).join(" · ")}</div></div>)}</div></div>;
}

function TvFit({ f, v, t }) {
  if (f.mode === "posters") return f.poster ? <div className="grid gap-8 xl:grid-cols-[3fr_2fr]" data-testid="tv-poster"><img src={tvMedia(f.poster.asset_id, t, "large")} alt={f.poster.name} className="max-h-[85vh] w-full rounded-[32px] object-contain" />
    <div className="space-y-4 self-center"><div className="font-serif text-5xl text-ink">{f.poster.name}</div><div className="flex overflow-hidden rounded-[24px]">{f.poster.colours.map((c) => <div key={c.hex} className="flex-1"><div style={{ background: c.hex }} className="h-28" /><div className="bg-white/85 px-3 py-2 text-base"><b>{c.name}</b></div></div>)}</div>
      {f.poster.designs[0] && <p className="text-2xl text-ink/70">Part of the design {f.poster.designs[0].name}</p>}</div></div>
    : <div className="space-y-6" data-testid="tv-posters"><Reveal text="Mood posters" className="text-5xl xl:text-6xl" /><div className="grid grid-cols-6 gap-4">{f.cards.map((c) => <img key={c.code} src={tvMedia(c.asset_id, t, "card")} alt={c.name} className="aspect-[3/4] w-full rounded-[22px] object-cover" />)}</div></div>;
  if (f.mode === "woa") return <div className="space-y-6" data-testid="tv-woa"><Reveal text="World of Aesthetics" className="text-5xl xl:text-6xl" /><p className="text-xl text-ink/70" data-testid="tv-woa-label">{f.label}</p>
    <div className="grid grid-cols-4 gap-5">{f.cards.map((c) => <div key={`${c.kind}-${c.id}`} className="glass overflow-hidden rounded-[26px]"><img src={c.picture ? tvPic(c.picture, t) : tvMedia(c.asset_id, t, "large")} alt={c.title || c.source} className="aspect-[4/3] w-full object-cover" />
      <div className="p-3 text-sm text-ink/65">{c.source} · inspiration</div></div>)}</div></div>;
  if (f.option) return <div className="grid gap-8 xl:grid-cols-[2fr_1fr]" data-testid="tv-fit-option"><TvFitVisual o={f.option} t={t} className="aspect-[16/10] w-full rounded-[32px]" />
    <div className="space-y-3"><div className="font-serif text-4xl text-ink">{f.option.room} · {f.option.category}</div><p className="text-2xl text-ink/80" data-testid="tv-fit-caption">{f.option.caption}</p>
      {["VV visualisation", "Similar look"].includes(f.option.source) && <p className="text-lg font-semibold text-ink/60" data-testid="tv-fit-label">{f.option.source === "Similar look" ? "Similar look — sized for your room" : f.option.source}</p>}</div></div>;
  const made = f.made_for_flat.map((id) => v.styles.find((x) => x.style_id === id)).filter(Boolean);  // keep the fit-rank order the tablet shows
  const r = f.room;
  return <div className="space-y-6" data-testid="tv-fit"><Reveal text="Made for your flat" className="text-5xl xl:text-6xl" />
    <div className="grid grid-cols-3 gap-5">{made.map((x) => <div key={x.style_id} className="glass overflow-hidden rounded-[26px]" data-testid={`tv-fit-style-${x.style_id}`}>
      {x.hero ? <img src={x.hero.source === "unsplash" ? x.hero.display?.src : `${API_BASE}/api/public/designs/picture/${x.hero.id}/large?token=${encodeURIComponent(t)}`} alt={x.name} className="aspect-[4/3] w-full object-cover" /> : <Cover cover={x.rooms[0]?.cover} tvToken={t} className="aspect-[4/3] w-full" />}
      <div className="p-4 font-serif text-2xl text-ink">{x.label ? `${x.label} · ` : ""}{x.name}</div></div>)}</div>
    {r && <div className="space-y-3"><div className="font-serif text-3xl text-ink">{r.name} · {r.size}</div>
      <div className="grid grid-cols-4 gap-4">{r.categories[0].options.slice(0, 4).map((o) => <div key={o.id} className="glass overflow-hidden rounded-[22px]"><TvFitVisual o={o} t={t} className="aspect-[4/3] w-full" /><p className="p-3 text-sm text-ink/75">{o.caption}</p></div>)}</div></div>}
  </div>;
}

export const CHAPTERS = [
  { key: "welcome", title: "Welcome" },
  { key: "flat", title: "Your home" },  // SIM2: one plain chapter bar (keys unchanged so the TV and saved sessions follow)
  { key: "indesign", title: "InDesign" },  // PRE1: Designs · Inspiration · Home Vibe · Room by Room · Colours as sub-tabs
  { key: "inspiration", title: "Inspiration" },  // INSP2: between Designs and Colours
  // PRE1: the Colours chapter moved into InDesign → Colours ("moodboards" stays a valid key for old meetings)
  { key: "jewels", title: "Home Jewels" },  // HJ3: shown only while approved jewels exist and the Owner setting is on
  { key: "customise", title: "Heart" },
  { key: "review", title: "Summary" },
];

export const Reveal = ({ text, className }) => <h1 className={`reveal font-serif font-medium tracking-tight text-ink ${className || ""}`} aria-label={text}>
  {text.split(" ").map((w, i) => <Fragment key={`${w}-${i}`}>{i > 0 && " "}<span aria-hidden style={{ animationDelay: `${i * 90}ms` }}>{w}</span></Fragment>)}</h1>;


const TvHeart = ({ h }) => h?.chip ? <div className="fixed right-10 top-10 z-10 flex items-center gap-2 rounded-full bg-[#A2384B] px-6 py-3 text-2xl font-semibold text-white shadow-xl" data-testid="tv-heart-chip">♥ {h.chip}</div> : null;
// MEAS1: the tablet's "Your home" spaces on the TV — name, ft-in and metres; no amounts
const TvSpaces = ({ spaces }) => <div className="mt-8 grid grid-cols-2 gap-4 xl:grid-cols-3" data-testid="tv-spaces">{spaces.map((x, i) => {
  const [ft, m] = (x.size || "").split(" · ");
  return <div key={`${x.name}-${i}`} style={{ animationDelay: `${i * 50}ms` }} className="animate-rise pearl rounded-[26px] p-6" data-testid={`tv-space-${i}`}>
    <div className="font-serif text-3xl text-ink">{x.name}</div>
    {x.size ? <><div className="mt-2 text-2xl text-ink/75" data-testid={`tv-space-ftin-${i}`}>{ft}</div><div className="mt-1 text-base text-ink/50">{m}</div></> : <div className="mt-2 text-lg text-ink/45">Size to be measured</div>}</div>;
})}</div>;
// MEAS1 / LIVE3: a calm "Your home" column beside the walkthrough (never on it)
const TvSpacesPanel = ({ spaces }) => <div className="pointer-events-none absolute bottom-0 right-0 top-14 w-[440px] overflow-hidden bg-ink p-7 text-white" data-testid="tv-spaces-panel">
  <div className="text-[11px] font-semibold uppercase tracking-[0.18em] text-white/60">Your home</div>
  {spaces.slice(0, 10).map((x, i) => <div key={`${x.name}-${i}`} className="mt-3" data-testid={`tv-spaces-panel-${i}`}><div className="font-serif text-xl leading-tight">{x.name}</div><div className="text-sm text-white/75">{x.size || "Size to be measured"}</div></div>)}</div>;
const TvWaiting = ({ family }) => <div className="flex min-h-[60vh] flex-col items-start justify-center gap-4" data-testid="tv-waiting">
  <Reveal text={`${family || "Welcome"} · Waiting for the presentation`} className="text-5xl xl:text-6xl" /></div>;  // IND2 REQ-2153: never a blank TV

function TvMade({ m, t }) {  // IND3
  return <div className="space-y-6" data-testid="tv-made-tour"><TvHeart h={m.heart} /><Reveal text={m.name} className="text-5xl xl:text-6xl" />
    <div className="grid gap-8 xl:grid-cols-[2fr_1fr]"><img src={tvMedia(m.hero.asset_id, t, "large")} alt={m.name} className="aspect-[16/10] w-full rounded-[32px] object-cover" />
      <div className="space-y-3"><div className="text-lg font-semibold text-brass">Made for your flat{m.category ? ` · ${m.category}` : ""}</div>{m.story && <p className="text-xl text-ink/75">{m.story}</p>}</div></div>
    {m.rooms.length > 0 && <div className="grid grid-cols-4 gap-5">{m.rooms.map((r) => <figure key={r.key} className="glass overflow-hidden rounded-[24px]"><img src={tvMedia(r.asset_id, t, "card")} alt={r.room} className="aspect-[4/3] w-full object-cover" />
      <figcaption className="p-3 font-serif text-2xl text-ink">{r.room}</figcaption></figure>)}</div>}</div>;
}

function TvInDesign({ v, t, family }) {
  if (!v.film && !v.styles?.length && !v.fit) return <TvWaiting family={family} />;
  if (v.film) return <div className="mx-auto max-w-[1500px]" data-testid="tv-film"><LookFilm m={v.film.manifest} tv sync={{ playing: v.film.playing, pos: v.film.pos }} src={(id) => tvMedia(id, t, "large")} /></div>;
  const mm = v.focus_made && v.made?.find((x) => x.id === v.focus_made);  // IND3: a "Made for your flat" InDesign open on the tablet
  if (mm) return <TvMade m={{ ...mm, heart: v.heart }} t={t} />;
  const st = v.styles.find((x) => x.style_id === v.focus_style);
  if (!st && v.fit) return <TvFit f={v.fit} v={v} t={t} />;
  if (st) {
    const rooms = v.focus_room ? [...st.rooms.filter((r) => r.room_id === v.focus_room), ...st.rooms.filter((r) => r.room_id !== v.focus_room)] : st.rooms;
    const r = rooms[0];
    return <div className="space-y-6" data-testid="tv-indesign-tour"><TvHeart h={v.heart} /><Reveal text={st.name} className="text-5xl xl:text-6xl" /><Palette colors={st.palette} />
      {r && <div className="grid gap-8 xl:grid-cols-[2fr_1fr]"><Cover cover={r.cover} tvToken={t} className="aspect-[16/10] w-full rounded-[32px]" />
        <div className="space-y-3"><div className="font-serif text-4xl text-ink" data-testid="tv-tour-room">{r.name}</div><div className="text-lg text-ink/55">{ftin(r.L)} × {ftin(r.W)}</div>
          {r.retained && <div className="text-lg text-ink/80">Yours (retained): {r.retained}</div>}
          <ul className="space-y-1 text-lg text-ink/75">{r.items.map((i) => <li key={i.slot}>· {i.title}</li>)}</ul>
          {r.price && <div className="font-semibold text-ink">{range(r.price)} · GST extra</div>}</div></div>}</div>;
  }
  return <div className="space-y-6" data-testid="tv-indesign"><TvHeart h={v.heart} /><Reveal text={v.theme_label} className="text-5xl xl:text-6xl" />
    {v.made?.length > 0 && <div className="space-y-3" data-testid="tv-made-for-flat"><div className="font-serif text-3xl text-ink">Made for your flat</div>
      <div className="grid grid-cols-5 gap-5">{v.made.map((x) => <div key={x.id} className="glass overflow-hidden rounded-[26px]" data-testid={`tv-made-${x.id}`}><img src={tvMedia(x.hero.asset_id, t, "card")} alt={x.name} className="aspect-[4/3] w-full object-cover" />
        <div className="p-4 font-serif text-2xl text-ink">{x.name}</div></div>)}</div></div>}
    <div className="grid grid-cols-5 gap-5">{v.styles.map((x) => <div key={x.style_id} className={`glass overflow-hidden rounded-[26px] ${x.chosen ? "ring-2 ring-blush-edge" : ""}`} data-testid={`tv-style-${x.style_id}`}>
      {x.hero ? <div className="relative aspect-[4/3] w-full overflow-hidden" data-testid={`tv-style-hero-${x.style_id}`}><img src={x.hero.source === "unsplash" ? x.hero.display?.src : `${API_BASE}/api/public/designs/picture/${x.hero.id}/large?token=${encodeURIComponent(t)}`} alt={x.name} className="h-full w-full object-cover" />
        {x.label && <span className="absolute left-3 top-3 rounded-full bg-white/90 px-3 py-1 text-sm font-semibold text-forest">{x.label}</span>}</div>
        : <Cover cover={x.rooms[0]?.cover} tvToken={t} className="aspect-[4/3] w-full" />}
      <div className="space-y-2 p-4"><div className="font-serif text-2xl text-ink">{x.name}</div>{x.fit?.badge && <span className={`inline-block rounded-full px-3 py-1 text-sm font-semibold ${x.fit.fits ? "bg-sky-100 text-sky-900" : "bg-amber-100 text-amber-900"}`} data-testid={`tv-style-fit-${x.style_id}`}>{x.fit.badge}</span>}<p className="text-sm text-ink/60">{x.story.join(" ")}</p><Palette colors={x.palette} />
        {!x.prepared && <div className="text-sm font-semibold text-brass">Being prepared</div>}{x.chosen && <div className="text-sm font-semibold text-ink">Chosen</div>}
        {x.price && <div className="text-sm font-semibold text-ink" data-testid={`tv-price-${x.style_id}`}>{range(x.price)} · GST extra</div>}</div></div>)}</div></div>;
}

function TvCustomise({ v, t }) {
  if (!v.chosen) return <div data-testid="tv-customise-empty"><Reveal text="Choose an InDesign style first" className="text-5xl" /></div>;
  const r = v.rooms.find((x) => x.room_id === v.focus_room) || v.rooms[0];
  if (!r) return null;
  return <div className="space-y-6" data-testid="tv-customise"><p className="text-lg text-ink/55" data-testid="tv-design-number">{v.chosen.label ? `${v.chosen.label} · ` : ""}{v.chosen.name}</p><Reveal text={r.name} className="text-5xl xl:text-6xl" />
    <div className="grid grid-cols-4 gap-5">{[...r.lines, ...r.extras.map((e) => ({ key: e.id, slot: e.source === "add" ? "Added" : "Extra", item: e.item, off: e.off })),
      ...(r.touches || []).map((x) => ({ key: x.key, slot: x.group, item: x.item, off: x.off })), ...(r.custom || []).map((x) => ({ key: x.id, slot: "Custom item", item: { title: x.name, hero_asset: x.asset_id }, remarks: x.remarks, off: x.off }))].map((l) => <div key={l.key}
      className={`glass overflow-hidden rounded-[26px] transition-opacity ${l.off ? "opacity-40 grayscale" : ""} ${v.focus_item && l.item?.key === v.focus_item ? "ring-2 ring-blush-edge" : ""}`} data-testid={`tv-line-${l.key}`} data-off={l.off ? "true" : "false"}>
      <ProductImg id={l.item?.hero_asset} tvToken={t} className="aspect-[4/3] w-full" />
      <div className="p-4"><div className="text-xs uppercase tracking-[0.14em] text-ink/50">{l.slot}</div><div className="text-lg font-semibold text-ink">{l.retained ? `Yours (retained): ${r.retained}` : l.item?.title}</div>
        {l.remarks && <div className="text-sm text-ink/60">{l.remarks}</div>}
        {l.off ? <div className="text-sm font-semibold text-ink/60">Not taking</div> : l.changed && <div className="text-sm font-semibold text-rose-500">Changed</div>}</div></div>)}</div></div>;
}

function TvBoards({ v, review }) {
  const b = v.board;
  return <div className="space-y-6" data-testid="tv-moodboards">
    {b?.type === "editorial" ? <EditorialCollage b={b} tvToken={v.tvToken} showMood={false} /> : b ? <><Reveal text={b.name} className="text-5xl xl:text-6xl" /><div className="flex overflow-hidden rounded-[32px]">{b.roles.map((r) => <div key={r.role} className="flex-1"><div style={{ background: r.hex }} className="h-[38vh]" /><div className="bg-white/80 p-4"><div className="text-xl font-semibold text-ink">{r.name}</div><div className="text-ink/55">{r.role} · {r.hex}</div></div></div>)}</div>
      <p className="text-xl text-ink/70">{b.material_direction}</p></> : <Reveal text={review ? "Your selection" : "Colours"} className="text-5xl xl:text-6xl" />}
    {review?.total && <div className="font-serif text-5xl text-ink" data-testid="tv-review-total">{range(review.total)} <span className="text-xl text-ink/55">GST extra</span></div>}
    <div className="grid grid-cols-4 gap-4">{v.rooms.map((r) => <div key={r.room_id} className="glass rounded-[22px] p-4" data-testid={`tv-board-room-${r.room_id}`}><div className="font-serif text-2xl text-ink">{r.room}</div>
      <div className="mt-2 flex h-4 overflow-hidden rounded-full">{r.board?.roles.map((x) => <span key={x.role} className="flex-1" style={{ background: x.hex }} />)}</div><div className="mt-1 text-sm text-ink/60">{r.board?.name} · {r.state}</div></div>)}</div></div>;
}

// INSP1 REQ-1285: the board opened in Present's gallery, full screen; poster, room, level and colours only
const TvInspiration = ({ b, t }) => <div className="grid items-center gap-10 xl:grid-cols-[3fr_2fr]" data-testid="tv-inspiration">
  <img src={tvMedia(b.asset_id, t, "large")} alt={`${b.title} · ${b.room}`} className="max-h-[86vh] w-full rounded-[32px] object-contain" data-testid="tv-inspiration-img" />
  <div className="space-y-5"><div className="eyebrow">{b.room} · {b.level_label}</div><div className="font-serif text-6xl text-ink" data-testid="tv-inspiration-title">{b.title}</div>
    {b.story && <p className="text-2xl leading-relaxed text-ink/70">{b.story}</p>}
    <div className="flex overflow-hidden rounded-[28px]">{b.palette.map((c) => <div key={c.role + c.hex} className="flex-1"><div style={{ background: c.hex }} className="h-36" /><div className="bg-white/85 px-3 py-2 text-lg"><b>{c.name}</b></div></div>)}</div></div></div>;

export function Stage({ s, onPlay, tvToken }) {
  if (s.vibe) return <div className="mx-auto flex h-full max-w-[1100px] justify-center overflow-y-auto" data-testid="tv-vibe"><img src={tvMedia(s.vibe.asset_id, tvToken, "large")} alt={s.vibe.title} className="w-full max-w-[900px] object-contain" /></div>;
  if (s.book) return <div className="relative mx-auto max-w-[1500px]" data-testid="tv-book">{s.book.draft && <DraftMark when={s.book.draft} tv />}<BookPage p={s.book} img={(id) => tvMedia(id, tvToken, "large")} himg={(h) => (h?.asset_id ? tvMedia(h.asset_id, tvToken, "large") : h?.img || null)} /></div>;
  if (s.inspiration) return <><TvHeart h={s.inspiration.heart} /><TvInspiration b={s.inspiration} t={tvToken} /></>;
  if (s.made && tvToken) return <TvMade m={s.made} t={tvToken} />;  // IND3
  if (s.vb1 && tvToken) return <TvVibe v={s.vb1} t={tvToken} />;  // VB1
  const ch = CHAPTERS.find((c) => c.key === s.chapter) || (s.chapter === "moodboards" ? { key: "moodboards", title: "Colours" } : CHAPTERS[0]);
  if ((ch.key === "moodboards" || (ch.key === "indesign" && s.sub === "colours")) && s.colours) return <><TvHeart h={s.colours.heart} /><TvColours v={s.colours} t={tvToken} /></>;
  if (tvToken && ch.key === "flat" && s.gallery) return <><TvGallery g={s.gallery} token={tvToken} />{s.spaces?.length > 0 && <TvSpaces spaces={s.spaces} />}</>;  // GAL1 (+ MEAS1 spaces below)
  if (tvToken && s.walkthrough && (ch.key === "welcome" || ch.key === "flat")) return <div className="fixed inset-0 bg-ink" data-testid={`tv-p2-${ch.key}`}><WalkBar project={s.flat?.project} tower={s.flat?.label} testid="tv-p2-names" /><div className={`${WALK_BELOW_BAR} ${ch.key === "flat" && s.spaces?.length > 0 ? "right-[440px]" : ""}`}><Walkthrough w={s.walkthrough} view={ch.key === "welcome" ? "auto" : "gallery"} mode={s.walk} tv testid="tv-p2-walk" /></div>
    {ch.key === "flat" && s.spaces?.length > 0 && <TvSpacesPanel spaces={s.spaces} />}</div>;
  if ((ch.key === "moodboards" || ch.key === "review") && s.moodboards) return <TvBoards v={{ ...s.moodboards, tvToken }} review={s.review} />;
  if (ch.key === "indesign" && s.indesign) return <TvInDesign v={s.indesign} t={tvToken} family={s.family} />;
  if (ch.key === "customise" && s.customise) return <TvCustomise v={s.customise} t={tvToken} />;
  if (ch.key === "inspiration") return <div key="inspiration" className="flex min-h-[50vh] flex-col items-start justify-center gap-4" data-testid="tv-chapter-inspiration">
    <Reveal text="Inspiration for your home" className="text-6xl xl:text-7xl" /></div>;  // INSP2: a picture opened with Show on TV arrives through the viewer mirror
  if (ch.key === "welcome") return <div key="welcome" className="space-y-8" data-testid="chapter-welcome"><BrandLogo className="h-14 sm:h-16" testid="welcome-brand-logo" /><Reveal text={s.guest ? "Welcome" : `Welcome, ${s.family}`} className="text-5xl sm:text-6xl xl:text-7xl" />
    {s.flat && <p className="text-lg text-ink/60" data-testid="welcome-flat-line">{[s.flat.project, s.flat.label && `Flat ${s.flat.label}`, s.flat.flat_type?.bhk].filter(Boolean).join(" · ")}</p>}
    {s.welcome_film ? <CinemaPlayer film={s.welcome_film} onPlay={onPlay} playing={!!s.play?.welcome_playing} tv={!!tvToken} testid="welcome-film" /> : <WelcomeTableau tv={!!tvToken} />}</div>;
  if (ch.key === "flat") {
    const total = s.rooms.reduce((a, r) => a + (r.L || 0) * (r.W || 0), 0) || 1;
    const yf = s.your_flat || {};
    return <div key="flat" className="space-y-8" data-testid="chapter-flat"><Reveal text={s.flat ? `Flat ${s.flat.label}` : "Your flat"} className="text-5xl xl:text-6xl" />
      {s.flat?.flat_type && <p className="text-lg text-ink/60">{[s.flat.flat_type.bhk, s.flat.flat_type.carpet_sqft && `${Number(s.flat.flat_type.carpet_sqft).toLocaleString("en-IN")} sq ft carpet`].filter(Boolean).join(" · ")}</p>}
      <FilmsSection films={yf.films} level={s.play?.film_level} playing={!!s.play?.film_playing} tv />
      <PlansSection plans={yf.plans} src={(id) => tvMedia(id, tvToken, "large")} tv />
      {s.spaces?.length > 0 ? <TvSpaces spaces={s.spaces} /> : <div className="flex flex-wrap gap-3">{s.rooms.map((r, i) => <div key={r.name} style={{ flexGrow: Math.max(1, Math.round(((r.L * r.W) / total) * 40)), animationDelay: `${i * 50}ms` }}
        className={`animate-rise min-w-[150px] rounded-[26px] p-5 ${r.scope === "deferred" ? "glass border-2 border-dashed !border-ink/25" : "pearl"}`} data-testid={`stage-room-${i}`}>
        <div className="flex items-start justify-between gap-2"><div className={`font-serif text-2xl ${r.scope === "deferred" ? "text-ink/60" : "text-ink"}`}>{r.name}</div>{r.scope === "deferred" && <span className="droplet-teal rounded-full px-2.5 py-0.5 text-[11px] font-semibold uppercase tracking-[0.14em]" data-testid={`stage-room-later-${i}`}>Later</span>}</div>
        <div className="mt-1 text-sm text-ink/55">{ftin(r.L)} × {ftin(r.W)} · {Math.round(r.L * r.W)} sq ft</div>
        {r.retained && <div className="mt-2 text-sm text-ink/75" data-testid={`stage-room-retained-${i}`}>Yours (retained): {r.retained}</div>}</div>)}</div>}</div>;
  }
  if (tvToken) return <TvWaiting family={s.family} />;
  return <div key={ch.key} className="flex min-h-[50vh] flex-col items-start justify-center gap-4" data-testid={`chapter-${ch.key}`}><span className="droplet-pill rounded-full px-4 py-1.5 text-xs font-semibold uppercase tracking-[0.18em] text-ink">Coming next</span>
    <Reveal text={ch.title} className="text-6xl xl:text-7xl" /><p className="max-w-xl text-lg text-ink/60">{ch.next}</p></div>;
}
