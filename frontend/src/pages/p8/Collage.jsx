import { RotateCcw } from "lucide-react";
import { media } from "../../lib/api";
import { tvMedia } from "../p6/common";
import { ViewTrigger } from "../../components/viewer/Viewer";

export const boardItems = (b, actions) => (b.images || []).filter((x) => x.asset_id && (x.status || "ready") === "ready").map((x) => ({
  asset_id: x.asset_id, src: media(x.asset_id, "large"), thumb: media(x.asset_id, "thumb"), caption: `${b.name} · ${x.caption}`, label: x.label, actions }));

const SCRIPT = { fontFamily: "'Pinyon Script', 'Cormorant Garamond', cursive" };
export const LEVEL = { minimal: "Minimal", modern: "Modern", royal: "Luxe" };

function Img({ b, slot, ctx, className = "", fit = "cover", frame }) {
  const im = (b.images || []).find((x) => x.slot === slot);
  if (!im) return null;
  const src = im.asset_id && (ctx.tvToken ? tvMedia(im.asset_id, ctx.tvToken, "large") : media(im.asset_id, slot.startsWith("tile") ? "card" : "large"));
  const body = src
    ? <img src={src} alt={`${im.caption} — ${im.label}`} loading="lazy" className={`h-full w-full ${fit === "cover" ? "object-cover" : "object-contain"}`} data-testid={`collage-img-${slot}`} />
    : <div className="flex h-full w-full flex-col items-center justify-center gap-2 bg-[#EFEAE1] p-3 text-center" data-testid={`collage-pending-${slot}`}>
      <span className="text-xs font-semibold text-ink/60">{im.status === "awaiting approval" ? "Awaiting designer approval" : im.status === "rejected" ? "Rejected — regenerate" : im.status === "generating" ? "Generating…" : "Pending generation"}</span>
      {ctx.onRetry && (im.failed || im.status === "Pending generation" || im.status === "rejected") && <button type="button" onClick={() => ctx.onRetry(slot)} className="droplet-pill inline-flex items-center gap-1 rounded-full px-3 py-1 text-xs font-semibold" data-testid={`collage-retry-${slot}`}><RotateCcw className="h-3 w-3" />Retry</button>}</div>;
  const items = src && !ctx.tvToken && !ctx.review ? boardItems(b, ctx.actions) : null;
  const at = items ? items.findIndex((x) => x.asset_id === im.asset_id) : -1;
  return <figure className={`relative overflow-hidden ${frame || ""} ${className}`}>
    {at >= 0 ? <ViewTrigger items={items} index={at} className="h-full w-full" testid={`collage-open-${slot}`} label={`Open ${im.caption} full screen`}>{body}</ViewTrigger> : body}
    {src && <figcaption className="pointer-events-none absolute bottom-1.5 left-1.5 rounded-full bg-white/85 px-2 py-0.5 text-[9px] font-semibold text-ink/70" data-testid={`collage-label-${slot}`}>{im.label}</figcaption>}
    {ctx.review && im.asset_id && ctx.review(im)}
  </figure>;
}

const List = ({ title, items, testid, gold }) => <div data-testid={testid}><div className={`mb-1.5 text-[10px] font-semibold uppercase tracking-[0.18em] ${gold ? "text-[#7A5A2E]" : "text-ink/55"}`}>{title}</div>
  <ul className="space-y-0.5 text-sm text-ink/80">{items.map((x) => <li key={x}>{x}</li>)}</ul></div>;

const Palette = ({ b, shape = "arch" }) => <div className="flex flex-wrap gap-3" data-testid="collage-palette">{b.roles.map((r) => <div key={r.hex + r.role} className="w-[72px] text-center" data-testid={`collage-chip-${r.hex.slice(1)}`}>
  <div style={{ background: r.hex }} className={`mx-auto h-16 w-14 border border-black/5 ${shape === "arch" ? "rounded-t-full" : shape === "circle" ? "h-14 rounded-full" : "rounded-lg"}`} />
  <div className="mt-1 text-[11px] font-semibold leading-tight text-ink">{r.name}</div><div className="text-[10px] text-ink/55">{r.hex}</div></div>)}</div>;

const Mood = ({ b, ctx }) => ctx.showMood && b.mood_words?.length ? <p className="mt-3 text-3xl text-[#6B4A3A]" style={SCRIPT} data-testid="collage-mood-words">{b.mood_words.join(" · ")}</p> : null;

function Minimal({ b, ctx }) {
  const polaroid = "bg-white p-2.5 pb-8 shadow-[0_12px_30px_-18px_rgba(30,30,30,0.45)]";
  const tape = (c, cls) => <span className={`absolute z-10 h-6 w-24 opacity-70 ${cls}`} style={{ background: c }} aria-hidden="true" />;
  return <div className="relative overflow-hidden rounded-[28px] p-5 sm:p-10" style={{ background: "#F7F3EC", backgroundImage: "radial-gradient(rgba(120,100,80,0.06) 1px, transparent 1px)", backgroundSize: "6px 6px" }} data-testid="collage-minimal">
    <div className="flex flex-wrap items-end justify-between gap-6"><div><h2 className="break-words font-serif text-3xl uppercase tracking-[0.08em] text-ink sm:text-5xl sm:tracking-[0.12em]">{b.name}</h2><p className="-mt-1 text-3xl text-[#8A6B52] sm:text-4xl" style={SCRIPT} data-testid="collage-subtitle">{b.subtitle}</p></div><Palette b={b} /></div>
    <div className="mt-8 grid gap-8 md:grid-cols-12">
      <div className="relative md:col-span-7">{tape(b.roles[1]?.hex, "-top-2 left-10 -rotate-6")}<Img b={b} slot="hero" ctx={ctx} frame={polaroid} className="aspect-[5/4] -rotate-1" /></div>
      <div className="space-y-6 md:col-span-5"><div className="relative">{tape(b.roles[2]?.hex, "-top-2 right-8 rotate-6")}<Img b={b} slot="flatlay" ctx={ctx} frame={polaroid} className="aspect-[5/4] rotate-1" /></div>
        <div className="grid grid-cols-3 gap-3">{["tile1", "tile2", "tile3"].map((t) => <Img key={t} b={b} slot={t} ctx={ctx} className="aspect-square rounded-md" />)}</div></div>
      <div className="grid gap-6 sm:grid-cols-2 md:col-span-7">{["room2", "room3"].map((t, i) => <Img key={t} b={b} slot={t} ctx={ctx} frame={polaroid} className={`aspect-[5/4] ${i ? "rotate-1" : "-rotate-1"}`} />)}</div>
      <div className="grid grid-cols-3 gap-3 md:col-span-5">{["furn1", "furn2", "light1"].map((t) => <Img key={t} b={b} slot={t} ctx={ctx} fit="contain" className="aspect-square rounded-xl bg-white" />)}</div>
    </div>
    <Text b={b} ctx={ctx} />
  </div>;
}

function Text({ b, ctx, gold }) {
  return <div className="mt-8 space-y-5"><p className="max-w-3xl font-serif text-xl italic text-ink/80" data-testid="collage-story">{b.story}</p>
    <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-5">
      <List title="Materials & finishes" items={b.materials} testid="collage-materials" gold={gold} /><List title="Furniture direction" items={b.furniture} testid="collage-furniture" gold={gold} />
      <List title="Lighting" items={b.lighting} testid="collage-lighting" gold={gold} /><List title="Feature wall" items={[b.feature_wall]} testid="collage-feature-wall" gold={gold} />
      <List title="Decor accents" items={b.decor} testid="collage-decor" gold={gold} /></div><Mood b={b} ctx={ctx} /></div>;
}

function Modern({ b, ctx }) {
  return <div className="overflow-hidden rounded-[28px] bg-white p-5 sm:p-8" data-testid="collage-modern">
    <div className="grid gap-4 md:grid-cols-12">
      <div className="md:col-span-4 md:pr-4"><div className="text-[10px] font-semibold uppercase tracking-[0.2em] text-ink/50">Modern · editorial board</div><h2 className="mt-2 font-serif text-5xl leading-none text-ink">{b.name}</h2>
        <p className="mt-1 text-3xl text-ink/60" style={SCRIPT} data-testid="collage-subtitle">{b.subtitle}</p><div className="mt-5 flex h-20 overflow-hidden rounded-2xl" data-testid="collage-palette">{b.roles.map((r) => <div key={r.hex} className="flex-1" style={{ background: r.hex }} title={`${r.name} ${r.hex}`} data-testid={`collage-chip-${r.hex.slice(1)}`} />)}</div>
        <div className="mt-1 grid grid-cols-3 gap-x-2 text-[10px] text-ink/60 sm:grid-cols-6">{b.roles.map((r) => <span key={r.hex}><b className="text-ink">{r.name}</b> {r.hex}</span>)}</div></div>
      <Img b={b} slot="hero" ctx={ctx} className="aspect-[4/3] rounded-2xl md:col-span-8" />
      <Img b={b} slot="flatlay" ctx={ctx} className="aspect-[4/3] rounded-2xl md:col-span-5" />
      <div className="grid grid-cols-3 gap-3 md:col-span-3 md:grid-cols-1">{["tile1", "tile2", "tile3"].map((t) => <Img key={t} b={b} slot={t} ctx={ctx} className="aspect-square rounded-xl md:aspect-[2/1]" />)}</div>
      <div className="grid gap-3 md:col-span-4">{["room2", "room3"].map((t) => <Img key={t} b={b} slot={t} ctx={ctx} className="aspect-[16/10] rounded-2xl" />)}</div>
      <div className="grid grid-cols-3 gap-3 md:col-span-12">{["furn1", "furn2", "light1"].map((t) => <Img key={t} b={b} slot={t} ctx={ctx} fit="contain" className="aspect-[5/4] rounded-2xl bg-[#F6F4F0]" />)}</div>
    </div><Text b={b} ctx={ctx} /></div>;
}

const Sec = ({ title, children, className = "", testid }) => <section className={`border border-[#C8A66A]/60 bg-white/70 p-4 ${className}`} data-testid={testid}><h3 className="mb-3 font-serif text-lg uppercase tracking-[0.16em] text-[#5A1A28]">{title}</h3>{children}</section>;

function Luxe({ b, ctx }) {
  return <div className="overflow-hidden rounded-[28px] border border-[#C8A66A] bg-[#F8F3EA] p-4 sm:p-6" data-testid="collage-luxe">
    <div className="grid gap-4 lg:grid-cols-12">
      <div className="relative lg:col-span-7"><Img b={b} slot="hero" ctx={ctx} className="aspect-[4/3] lg:aspect-auto lg:h-full" />
        <div className="absolute left-3 top-3 max-w-[70%] bg-[#F8F3EA]/90 px-4 py-3"><h2 className="break-words font-serif text-2xl uppercase leading-tight tracking-[0.08em] text-[#4A1420] sm:text-4xl">{b.name}</h2><p className="text-2xl text-[#7A5A2E]" style={SCRIPT} data-testid="collage-subtitle">{b.subtitle}</p></div></div>
      <div className="grid gap-4 lg:col-span-5"><Sec title="Colour palette" testid="collage-sec-palette"><Palette b={b} shape="circle" /></Sec>
        <Sec title="Materials & finishes" testid="collage-sec-materials"><div className="grid grid-cols-3 gap-2">{b.materials.map((m, k) => <div key={m}><Img b={b} slot={`tile${k + 1}`} ctx={ctx} className="aspect-square" /><div className="mt-1 font-serif text-sm leading-tight text-[#4A1420]" data-testid={`collage-material-${k + 1}`}>{m}</div></div>)}</div>
          </Sec></div>
      <Sec title="Furniture direction" className="lg:col-span-12" testid="collage-sec-furniture"><div className="grid grid-cols-2 gap-3 sm:grid-cols-4">{["furn1", "furn2"].map((t) => <Img key={t} b={b} slot={t} ctx={ctx} fit="contain" className="aspect-[5/4] bg-white" />)}
        <Img b={b} slot="flatlay" ctx={ctx} className="aspect-[5/4]" /><ul className="space-y-1 self-center text-sm text-ink/80">{b.furniture.map((f) => <li key={f}>{f}</li>)}</ul></div></Sec>
      <Sec title="Lighting" className="lg:col-span-3" testid="collage-sec-lighting"><Img b={b} slot="light1" ctx={ctx} fit="contain" className="aspect-square bg-white" /><ul className="mt-2 text-sm text-ink/80">{b.lighting.map((x) => <li key={x}>{x}</li>)}</ul></Sec>
      <Sec title="Feature wall concept" className="lg:col-span-5" testid="collage-sec-feature"><Img b={b} slot="room2" ctx={ctx} className="aspect-[16/10]" /><p className="mt-2 text-sm text-ink/80">{b.feature_wall}</p></Sec>
      <Sec title="Decor accents" className="lg:col-span-4" testid="collage-sec-decor"><Img b={b} slot="room3" ctx={ctx} className="aspect-[16/10]" /><ul className="mt-2 text-sm text-ink/80">{b.decor.map((x) => <li key={x}>{x}</li>)}</ul></Sec>
    </div>
    <p className="mt-5 max-w-3xl font-serif text-xl italic text-ink/80" data-testid="collage-story">{b.story}</p><Mood b={b} ctx={ctx} /></div>;
}

export function EditorialCollage({ b, tvToken, showMood = true, onRetry, review, actions }) {
  const ctx = { tvToken, showMood, onRetry, review, actions };
  const L = b.level === "royal" ? Luxe : b.level === "modern" ? Modern : Minimal;
  return <div data-testid={`editorial-collage-${b.code}`}><L b={b} ctx={ctx} /></div>;
}

export const heroOf = (b) => (b.images || []).find((x) => x.slot === "hero" && x.asset_id);
