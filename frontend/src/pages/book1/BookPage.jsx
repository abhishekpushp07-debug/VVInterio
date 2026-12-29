// BOOK1: one page of "Your beautiful home as imagined" — editorial, calm paper, serif titles, large pictures. Shared by Present, the TV and the share link. No prices.
const calm = (e) => { e.currentTarget.style.visibility = "hidden"; };  // LIVE1 JRN-1842: a missing picture stays a calm tile
const Pic = ({ src, alt, className = "", testid }) => (src ? <img onError={calm} src={src} alt={alt || ""} loading="lazy" className={`h-full w-full object-cover ${className}`} data-testid={testid} />
  : <div className={`h-full w-full bg-[#ECE5D9] ${className}`} />);

const Gentle = ({ note, testid }) => <div className="grid h-full min-h-[240px] place-items-center rounded-[20px] border border-dashed border-[#C9BBA6]" data-testid={testid}>
  <p className="px-6 text-center font-serif text-2xl italic text-[#7A7065] sm:text-3xl">{note}</p></div>;

const Swatches = ({ sw, big }) => <div className={`grid gap-x-6 gap-y-3 ${big ? "grid-cols-2 sm:grid-cols-4" : "grid-cols-2"}`}>{sw.map((s) => <div key={s.hex + s.name} className="flex items-center gap-2.5">
  <span className={`${big ? "h-12 w-12" : "h-5 w-5"} shrink-0 rounded-full border border-[#C9BBA6]`} style={{ background: s.hex }} /><span className="text-xs text-[#7A7065]">{s.name || s.hex}</span></div>)}</div>;

const Head = ({ p }) => <header className="mb-6"><h2 className="font-serif text-4xl leading-none text-[#1F1A14] sm:text-5xl" data-testid="book-page-title">{p.title}</h2>
  {(p.size || p.flat_type) && <p className="mt-2 text-xs tracking-wide text-[#7A7065]" data-testid="book-page-sub">{p.size || p.flat_type}</p>}</header>;

const Points = ({ points, start = 1, testid, small }) => <ol className={`gap-x-10 ${points.length > 3 ? "md:columns-2" : ""}`} data-testid={testid}>{points.map((t, i) => <li key={i} className={`flex break-inside-avoid items-start gap-3 ${small ? "pb-1.5" : "pb-3"}`} data-testid={`${testid}-${start + i}`}>
  <span className={`w-7 shrink-0 text-right font-serif font-bold text-[#1F1A14] [font-variant-numeric:lining-nums_tabular-nums] ${small ? "text-lg leading-6" : "text-[22px] leading-7"}`}>{start + i}</span>
  <span className={`min-w-0 whitespace-pre-wrap break-words text-[#1F1A14] ${small ? "text-sm leading-6" : "text-base leading-7"}`}>{t}</span></li>)}</ol>;

const NotesBlock = ({ p }) => (p.notes?.length ? <section className="mt-7 border-t border-[#C9BBA6]/70 pt-4" data-testid="book-room-notes">
  <div className="mb-2 flex items-baseline justify-between"><p className="text-[10px] font-bold uppercase tracking-[0.2em] text-[#7A7065]">Notes</p>
    {p.notes_more && <p className="font-serif text-sm italic text-[#7A7065]" data-testid="book-room-notes-more">continued on the next page</p>}</div>
  <Points points={p.notes} testid="book-room-note" small /></section> : null);

function Selections({ p, himg }) {  // PRE5 "Your selections": large images shown whole, names, size · material · finish. No prices
  const n = p.items.length;
  return <><p className="mb-2 text-[10px] font-bold uppercase tracking-[0.2em] text-[#7A7065]" data-testid="book-sel-eyebrow">{p.eyebrow}</p><Head p={p} />
    {n ? <div className={`grid gap-5 ${n === 1 ? "" : n === 2 ? "sm:grid-cols-2" : "grid-cols-2 md:grid-cols-3"}`} data-testid="book-sel-items">{p.items.map((it, i) => <figure key={i} className="min-w-0 space-y-1.5" data-testid={`book-sel-item-${i}`}>
      <div className={`${n === 1 ? "h-[min(48vh,440px)]" : "aspect-[4/3]"} overflow-hidden rounded-[12px] bg-[#ECE5D9]`}>{himg(it) ? <img onError={calm} src={himg(it)} alt={it.title} loading="lazy" className="h-full w-full object-contain p-2" /> : null}</div>
      <figcaption><p className="truncate text-sm font-semibold text-[#1F1A14]">{it.title}</p>{it.label && <p className="truncate text-xs text-[#7A7065]">{it.label}</p>}{it.details && <p className="truncate text-xs text-[#7A7065]">{it.details}</p>}</figcaption></figure>)}</div>
      : <Gentle note={p.note || "Still to choose"} />}
    <NotesBlock p={p} />
    {p.missing?.length > 0 && <p className="mt-5 font-serif text-lg italic text-[#7A7065]" data-testid="book-sel-missing">Still to choose: {p.missing.join(", ")}</p>}</>;
}

function Room({ p, img, himg }) {
  if (p.empty) return <><Head p={p} /><Gentle note={p.note} testid="book-room-empty" /><NotesBlock p={p} /></>;
  const shown = [...p.hearts, ...(p.pieces || [])];  // the family's hearts first, then the chosen design's own pieces
  const main = p.design ? img(p.design) : himg(shown[0]);
  const rest = p.design ? shown : shown.slice(1);
  return <><Head p={p} /><div className="grid gap-7 md:grid-cols-[1.35fr_1fr]">
    <div className="aspect-[4/3] overflow-hidden rounded-[16px] bg-[#ECE5D9] md:aspect-auto md:h-[min(56vh,520px)]"><Pic src={main} alt={p.title} testid="book-room-design" className={!p.design && p.hearts[0]?.kind === "poster" ? "!object-contain p-3" : ""} /></div>
    <div className="space-y-5">
      {!p.design && p.hearts[0] && <div><p className="text-[10px] font-bold uppercase tracking-[0.2em] text-[#7A7065]">You loved</p><p className="font-serif text-2xl text-[#1F1A14]" data-testid="book-room-loved-title">{p.hearts[0].title}</p></div>}
      {rest.length > 0 && <div className="grid grid-cols-2 gap-2.5">{rest.slice(0, 4).map((h, i) => <figure key={i} className="aspect-[4/3] overflow-hidden rounded-[10px]" title={h.title}><Pic src={himg(h)} alt={h.title} testid={`book-room-pic-${i}`} /></figure>)}</div>}
      {p.board && <div><p className="font-serif text-xl text-[#1F1A14]">{p.board}</p>{p.mood && <p className="text-xs text-[#7A7065]">{p.mood}</p>}</div>}
      {p.swatches?.length > 0 && <Swatches sw={p.swatches.slice(0, 6)} />}
      {p.materials && <p className="text-xs text-[#7A7065]">{p.materials}</p>}
      {p.items?.length > 0 && <div data-testid="book-room-items"><p className="mb-1 text-[10px] font-bold uppercase tracking-[0.2em] text-[#7A7065]">Chosen</p>
        <ul className="space-y-0.5 text-sm text-[#1F1A14]">{p.items.slice(0, 6).map((x) => <li key={x}>{x}</li>)}{p.items.length > 6 && <li className="text-[#7A7065]">and {p.items.length - 6} more</li>}</ul></div>}
    </div></div><NotesBlock p={p} /></>;
}

export function BookPage({ p, img, himg }) {
  const k = p.kind;
  return <article className="relative w-full overflow-hidden rounded-[6px] bg-[#F7F3EC] text-[#1F1A14] shadow-[0_30px_80px_-40px_rgba(31,26,20,0.45)]" data-testid={`book-page-${p.n}`} data-kind={k}>
    {k === "cover" ? <div className="grid md:min-h-[560px] md:grid-cols-[0.85fr_1fr]">
      <div className="flex flex-col justify-center gap-5 p-8 sm:p-14"><p className="text-[11px] font-bold uppercase tracking-[0.22em] text-[#7A7065]" data-testid="book-cover-family">{p.family}</p>
        <h1 className="font-serif text-5xl leading-[1.02] sm:text-6xl" data-testid="book-cover-title">{p.title}</h1><p className="font-serif text-2xl text-[#7A7065]">{p.title_hi}</p>
        <span className="h-px w-16 bg-[#C9BBA6]" /><p className="text-sm">{p.place}</p><p className="text-xs text-[#7A7065]">{[p.style, p.date].filter(Boolean).join(" · ")}</p></div>
      <div className="aspect-[4/3] md:aspect-auto"><Pic src={img(p.hero)} alt="Book cover" testid="book-cover-hero" /></div></div>
      : <div className="p-7 sm:p-12">
        {k === "home" && <><Head p={p} /><div className="grid gap-8 md:grid-cols-[1.2fr_1fr]">
          <div className="grid min-h-[260px] place-items-center rounded-[16px] bg-white/50">{p.plan ? <img onError={calm} src={img(p.plan)} alt="Your plan" className="max-h-[52vh] w-full object-contain" /> : <Gentle note="Your plan appears here" />}</div>
          <ul className="divide-y divide-[#C9BBA6]/70" data-testid="book-home-rooms">{p.rooms.map((r) => <li key={r.name} className="flex items-baseline justify-between py-2.5"><span className="font-serif text-xl">{r.name}</span><span className="text-xs text-[#7A7065]">{r.size}</span></li>)}</ul></div></>}
        {k === "planpage" && <><Head p={p} /><div className="grid min-h-[300px] place-items-center rounded-[16px] bg-white/50" data-testid="book-planpage">{p.asset_id ? <img onError={calm} src={img(p.asset_id)} alt={p.title} className="max-h-[62vh] w-full object-contain" /> : <Gentle note="Your plan appears here" />}</div></>}
        {k === "room" && <Room p={p} img={img} himg={himg} />}
        {k === "selections" && <Selections p={p} himg={himg} />}
        {(k === "notes" || k === "remarks") && <>{p.eyebrow && <p className="mb-2 text-[10px] font-bold uppercase tracking-[0.2em] text-[#7A7065]">{p.eyebrow}</p>}<Head p={p} />
          <div className="border-t border-[#C9BBA6]/70 pt-6"><Points points={p.points} start={p.start} testid={`book-${k}-point`} /></div></>}
        {k === "pending" && <div className="space-y-6"><div><h2 className="font-serif text-4xl text-[#1F1A14] sm:text-5xl">{p.title}</h2><p className="mt-2 font-serif text-xl text-[#7A7065]">{p.title_hi}</p></div>
          <Gentle note={p.note} testid="book-pending" /></div>}
        {k === "palette" && <><Head p={p} />{p.swatches.length ? <Swatches sw={p.swatches} big /> : <Gentle note="Your colours appear here once rooms are designed" />}
          {p.materials.length > 0 && <p className="mt-8 text-sm text-[#7A7065]">{p.materials.join(" · ")}</p>}</>}
        {k === "loved" && <><Head p={p} />{p.hearts.length ? <div className="grid grid-cols-2 gap-4 md:grid-cols-3">{p.hearts.map((h, i) => <figure key={i} className="space-y-1.5" data-testid={`book-loved-${i}`}>
          <div className="aspect-[4/3] overflow-hidden rounded-[12px]"><Pic src={himg(h)} alt={h.title} /></div><figcaption className="text-xs text-[#7A7065]">{h.title}</figcaption></figure>)}</div> : <Gentle note={p.note} testid="book-loved-empty" />}
          {p.more > 0 && <p className="mt-5 font-serif text-lg italic text-[#7A7065]" data-testid="book-loved-more">and {p.more} more you loved</p>}</>}
        {k === "closing" && <div className="grid min-h-[420px] place-items-center text-center"><div className="space-y-3"><p className="font-serif text-4xl sm:text-5xl">{p.title}</p><p className="text-sm text-[#7A7065]">{p.contact}</p></div></div>}
      </div>}
    {k !== "cover" && <footer className="flex justify-between px-7 pb-5 text-[10px] uppercase tracking-[0.2em] text-[#7A7065] sm:px-12"><span>Your beautiful home as imagined</span><span data-testid="book-page-number">{p.n} / {p.total}</span></footer>}
  </article>;
}
