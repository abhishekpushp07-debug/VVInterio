import { useCallback, useEffect, useMemo, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { Search, Wand2 } from "lucide-react";
import { api } from "../../lib/api";
import { range } from "../../lib/calc";
import { Chip, PageHead, Photo, PrimaryButton, QuietButton, Segmented } from "../../components/glass";
import { run, sqft } from "./Societies";
import { media } from "../../lib/api";
import { EditorialSummary, ProgressRing } from "../../components/kit";
import { PicImg } from "../id1/common";

const lakh = (p) => `₹${(p.low / 1e7).toFixed(1)}–${(p.high / 1e7).toFixed(1)} L`;

const TONE = { Ready: "ok", Draft: "pink", Missing: "line" };
const areaTxt = (s) => (s ? `${s.L} × ${s.W} ft · ${Math.round(s.L * s.W)} sq ft` : "");
const Swatches = ({ p, className = "h-3 w-3" }) => <span className="inline-flex gap-1">{(p || []).map((h) => <span key={h} className={`${className} rounded-full ring-1 ring-black/10`} style={{ background: h }} />)}</span>;

function MiniCell({ c, row }) {
  const tid = `mx-${row.code}-${c.style_id}`;
  if (c.readiness === "Missing") return <Link to={`/flat-types/${row.flat_type_id}`} className="flex min-h-[110px] items-center justify-center rounded-xl border border-dashed border-forest/20 text-[11px] text-ink/50" data-testid={tid}>Missing</Link>;
  return <Link to={`/packages/${c.package_id}`} className="group block overflow-hidden rounded-xl border border-sand bg-white transition-[box-shadow,transform] duration-300 hover:-translate-y-0.5 hover:shadow-md" data-testid={tid}>
    <div className="relative">{c.picture ? <PicImg p={c.picture} className={`aspect-[16/10] w-full ${c.readiness === "Draft" ? "opacity-60" : ""}`} testid={`${tid}-picture`} /> : <Photo id={c.cover_asset} variant="card" ratio="aspect-[16/10]" className={c.readiness === "Draft" ? "opacity-60" : ""} />}
      <Chip tone={TONE[c.readiness]} className="absolute left-1 top-1 !px-1.5 !py-0 text-[10px]" data-testid={`${tid}-status`}>{c.readiness}</Chip></div>
    <div className="space-y-0.5 p-1.5"><div className="line-clamp-2 min-h-[26px] break-words text-[10.5px] font-semibold leading-[13px] text-forest" title={c.style}>{c.label ? `${c.label} · ` : ""}{c.style}</div>
      <div className="text-[10px] text-ink/55">{c.rooms_filled}/{c.rooms_in_scope} rooms</div>
      {c.price ? <div className="whitespace-nowrap text-[10px] font-semibold tracking-tight text-ink" title={range(c.price)} data-testid={`${tid}-price`}>{lakh(c.price)}</div> : <div className="truncate text-[10px] text-ink/60" title={(c.reasons || []).join("; ")}>{(c.reasons || [])[0] || "Draft"}</div>}</div></Link>;
}

export function SocietyMatrix() {
  const { id } = useParams();
  const nav = useNavigate();
  const [block, setBlock] = useState("");
  const [m, setM] = useState(null);
  const [flat, setFlat] = useState("");
  useEffect(() => { api.get(`/societies/${id}/matrix`, { params: { block: block || undefined } }).then((r) => setM(r.data)); }, [id, block]);
  if (!m) return <div className="h-96 animate-pulse rounded-3xl bg-paper-2" />;
  return (
    <div className="space-y-8" data-testid="society-matrix">
      <PageHead eyebrow={<Link to={`/masters/${id}`} className="underline">Project (society) · {m.society.name}</Link>} title="InDesign matrix" testid="matrix-title">
        <ProgressRing value={(m.coverage.active / Math.max(1, m.coverage.cells)) * 100} size={52} label="Looks active" testid="matrix-ring" /><Chip tone="ok" data-testid="matrix-coverage">{m.coverage.active}/{m.coverage.cells} looks active</Chip>
        <form onSubmit={(e) => { e.preventDefault(); flat && nav(`/societies/${id}/flats/${flat.trim().toUpperCase()}`); }} className="glass flex h-11 items-center gap-2 rounded-xl px-3">
          <Search className="h-4 w-4 text-ink/40" /><input value={flat} onChange={(e) => setFlat(e.target.value)} placeholder="Open a flat e.g. C-1102" className="w-40 bg-transparent text-sm outline-none" aria-label="Flat" data-testid="open-flat-input" />
          <button type="submit" className="text-xs font-semibold text-brass" data-testid="open-flat-btn">Open</button></form>
      </PageHead>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <Segmented value={block} onChange={setBlock} testid="matrix-tower" options={[{ value: "", label: "All towers" }, ...m.towers.map((b) => ({ value: b, label: `Tower ${b}` }))]} />
        <span className="text-xs text-ink/60" data-testid="matrix-price-note">{m.price_label} · rate book v{m.rate_book_version}</span>
      </div>
      <div className="overflow-x-auto pb-3 [scrollbar-width:thin]"><div className="min-w-[1180px] space-y-3 2xl:min-w-0">
        <div className="grid grid-cols-[132px_repeat(3,minmax(0,1fr))] gap-2 px-1 text-[11px] font-semibold uppercase tracking-[0.18em] text-ink/55"><div>Flat type</div>{m.categories.map((c) => <div key={c.code} data-testid={`mx-cat-${c.code}`}>{c.label} · 5 styles</div>)}</div>
        {m.rows.map((r) => <div key={r.flat_type_id} className="grid grid-cols-[132px_repeat(3,minmax(0,1fr))] gap-2 rounded-[22px] bg-teal/60 p-1.5" data-testid={`mx-row-${r.code}`}>
          <Link to={`/flat-types/${r.flat_type_id}`} className="pearl sticky left-0 z-10 flex flex-col justify-center rounded-2xl p-3"><span className="font-serif text-3xl leading-none text-forest">{r.code}</span><span className="mt-1 text-xs text-ink/75">{r.name}</span>
            <span className="mt-2 text-xs text-ink/55">{r.bhk} · {sqft(r.carpet_sqft)}</span><span className="text-xs text-ink/55" data-testid={`mx-flats-${r.code}`}>{r.flat_count} flats · {r.blocks.join(" ") || "—"}</span></Link>
          {r.categories.map((g) => <div key={g.theme} className="grid grid-cols-5 gap-1">{g.cells.map((c) => <MiniCell key={c.style_id} c={c} row={r} />)}</div>)}
        </div>)}
      </div></div>
    </div>
  );
}

function Cover({ c, tid }) {
  if (c.kind === "render") return <Photo id={c.asset_id} variant="large" ratio="aspect-[4/3]" view={{ caption: "Room render", label: "AI visualisation" }} />;
  return <div className="relative aspect-[4/3] overflow-hidden bg-teal" data-testid={tid}>
    <div className="grid h-full grid-cols-2 grid-rows-2 gap-0.5">{c.products.slice(0, c.reference ? 3 : 4).map((a, n) => <Photo key={a} id={a} variant="card" ratio="h-full" className="h-full" view={{ caption: "Product in this look", index: n, items: c.products.map((x) => ({ asset_id: x, src: media(x, "large"), thumb: media(x, "thumb"), caption: "Product in this look" })) }} />)}
      {c.reference && <div className="relative"><Photo id={c.reference.asset_id} variant="card" ratio="h-full" className="h-full" view={{ caption: "Reference" }} /><span className="absolute bottom-1 left-1 rounded bg-white/90 px-1.5 py-0.5 text-[9px] font-semibold text-ink" data-testid={`${tid}-ref`}>{c.reference.label}</span></div>}</div>
    <div className="absolute right-2 top-2 rounded-full bg-white/85 px-2 py-1 backdrop-blur"><Swatches p={c.palette} className="h-2.5 w-2.5" /></div>
  </div>;
}

export function LookRows({ data, focus }) {
  const rooms = data.rooms.filter((r) => !focus || r.room_id === focus);
  return <div className="space-y-10">{rooms.map((room) => <section key={room.room_id} className="space-y-3" data-testid={`look-room-${room.room_id}`}>
    <div className="flex flex-wrap items-baseline gap-3"><h3 className="display text-3xl">{room.name}</h3><span className="text-xs text-ink/55" data-testid={`look-room-size-${room.room_id}`}>{room.area_name} · {areaTxt(room.size)}</span>{room.differs && <Chip tone="pink">Differs from type</Chip>}</div>
    <div className="grid grid-cols-5 gap-3">{data.styles.map((st) => {
      const lr = st.prepared && st.rooms.find((x) => x.room_id === room.room_id);
      if (!st.prepared) return <div key={st.style_id} className="flex min-h-[200px] items-center justify-center rounded-[20px] border border-dashed border-forest/20 bg-teal/50 p-4 text-center font-serif text-base text-ink/50" data-testid={`look-preparing-${st.style_id}-${room.room_id}`}>{st.message}</div>;
      if (!lr) return <div key={st.style_id} className="rounded-[20px] border border-sand p-4 text-xs text-ink/50">Not in this look</div>;
      return <article key={st.style_id} className="overflow-hidden rounded-[20px] bg-white shadow-[0_18px_40px_-30px_rgba(31,42,55,0.5)]" data-testid={`look-card-${st.style_id}-${room.room_id}`}>
        <Cover c={lr.cover} tid={`look-cover-${st.style_id}-${room.room_id}`} />
        <ul className="space-y-1 p-3">{lr.items.map((it) => <li key={it.slot} className="text-[11px] leading-snug"><b className="text-forest">{it.title}</b><span className="block text-ink/55">{it.slot} · {it.size.basis}</span></li>)}</ul>
        <div className="border-t border-sand px-3 py-2 font-serif text-base text-forest" data-testid={`look-room-price-${st.style_id}-${room.room_id}`}>{lr.price ? range(lr.price) : "Not priced"}</div></article>;
    })}</div></section>)}</div>;
}

function StyleHeads({ d }) {
  return <div className="grid grid-cols-5 gap-3">{d.styles.map((st, i) => <div key={st.style_id} style={{ animationDelay: `${i * 60}ms` }} className="animate-rise rounded-[22px] border border-sand bg-white/90 p-4" data-testid={`style-head-${st.style_id}`}>
    <div className="flex items-center justify-between"><span className="text-[10px] font-semibold uppercase tracking-[0.16em] text-ink/50">{d.theme_label} · {i + 1}</span><Swatches p={st.palette} /></div>
    <div className="mt-1 font-serif text-2xl leading-tight text-forest">{st.name}</div>
    {st.story.map((l) => <p key={l} className="text-[11px] leading-snug text-ink/65">{l}</p>)}
    <div className="mt-3 font-serif text-lg text-ink" data-testid={`style-total-${st.style_id}`}>{st.prepared ? range(st.price) : st.message}</div></div>)}</div>;
}

export function FlatLooks() {
  const { id, label } = useParams();
  const [theme, setTheme] = useState("minimal");
  const [d, setD] = useState(null);
  const [focus, setFocus] = useState("");
  useEffect(() => { api.get(`/societies/${id}/flats/${label}`, { params: { theme } }).then((r) => setD(r.data)); }, [id, label, theme]);
  const opts = useMemo(() => [{ value: "", label: "Every room" }, ...((d?.rooms) || []).map((r) => ({ value: r.room_id, label: r.name }))], [d]);
  if (!d) return <div className="h-96 animate-pulse rounded-3xl bg-paper-2" />;
  const ft = d.flat_type;
  return (
    <div className="space-y-8" data-testid="flat-looks">
      <header className="pearl relative overflow-hidden rounded-[34px] px-7 py-9 text-ink md:px-12">
        <div className="pointer-events-none absolute -right-20 -top-24 h-80 w-80 rounded-full bg-sky/25 blur-3xl" /><div className="pointer-events-none absolute -bottom-28 left-1/3 h-72 w-72 rounded-full bg-blush/60 blur-3xl" />
        <div className="relative animate-rise">
          <div className="text-[11px] font-semibold uppercase tracking-[0.24em] text-brass" data-testid="flat-eyebrow"><Link to={`/societies/${id}/looks`} className="hover:underline">{d.society.name}</Link> · Tower {d.flat.tower?.code}{d.flat.floor ? ` · Floor ${d.flat.floor}` : ""}</div>
          <h1 className="mt-3 font-serif text-6xl font-medium leading-none tracking-tight text-ink sm:text-7xl" data-testid="flat-label">{d.flat.label}</h1>
          {ft ? <p className="mt-4 text-base text-ink/70" data-testid="flat-type-line">{ft.code} · {ft.name} · {ft.bhk} · {sqft(ft.carpet_sqft)} carpet{ft.super_sqft ? ` · ${sqft(ft.super_sqft)} super built-up` : ""}{ft.facing ? ` · ${ft.facing} facing` : ""}</p> : <p className="mt-4" data-testid="flat-unmapped">{d.message}</p>}
          {ft && <div className="mt-5 text-[11px] uppercase tracking-[0.16em] text-ink/55" data-testid="flat-price-label">{d.price_label}</div>}
        </div>
      </header>
      {ft && <>
        <EditorialSummary testid="flat-summary" strong={`${d.rooms.length} rooms · ${d.styles.length} styles`} rest={(() => { const ps = d.styles.filter((x) => x.prepared && x.price); return ps.length ? `· from ₹${(Math.min(...ps.map((x) => x.price.low)) / 1e7).toFixed(1)} lakh in ${d.theme_label}` : ""; })()} />
        <Segmented value={theme} onChange={(t) => { setTheme(t); setFocus(""); }} testid="flat-category" options={d.categories.map((c) => ({ value: c.code, label: c.label }))} />
        <div className="overflow-x-auto pb-2"><div className="min-w-[1180px] space-y-8"><StyleHeads d={d} />
          <div className="flex flex-wrap items-center gap-3"><span className="eyebrow">Compare one area</span><Segmented value={focus} onChange={setFocus} testid="flat-focus" options={opts} /></div>
          <LookRows data={d} focus={focus} /></div></div>
      </>}
    </div>
  );
}

function RoomRow({ r, lay, areas, onSaved }) {
  const [v, setV] = useState({ area_type: r.area_type, L: r.size?.L || "", W: r.size?.W || "" });
  const dirty = v.area_type !== r.area_type || Number(v.L) !== r.size?.L || Number(v.W) !== r.size?.W;
  const save = () => run(() => api.patch(`/layouts/${lay.key}/revisions/${lay.revision.rev}/rooms/${r.id}`, { area_type: v.area_type, L: Number(v.L), W: Number(v.W) }), "Room saved").then((x) => x && onSaved());
  return <tr className="border-t border-sand" data-testid={`ft-room-${r.id}`}><td className="p-2.5 font-semibold text-forest">{r.display_name || r.name}</td>
    <td className="p-2.5"><select className="rounded-lg border border-sand bg-white px-2 py-1 text-xs" value={v.area_type || ""} onChange={(e) => setV({ ...v, area_type: e.target.value })} aria-label="Area type" data-testid={`ft-room-area-${r.id}`}>{areas.map((a) => <option key={a.code} value={a.code}>{a.name}</option>)}</select></td>
    <td className="p-2.5"><input type="number" className="w-16 rounded-lg border border-sand px-2 py-1 text-xs" value={v.L} onChange={(e) => setV({ ...v, L: e.target.value })} aria-label="Length" data-testid={`ft-room-l-${r.id}`} /> × <input type="number" className="w-16 rounded-lg border border-sand px-2 py-1 text-xs" value={v.W} onChange={(e) => setV({ ...v, W: e.target.value })} aria-label="Width" data-testid={`ft-room-w-${r.id}`} /> ft</td>
    <td className="p-2.5 text-right">{dirty && <QuietButton onClick={save} data-testid={`ft-room-save-${r.id}`}>Save</QuietButton>}</td></tr>;
}

export function FlatTypePage() {
  const { id } = useParams();
  const [f, setF] = useState(null);
  const [areas, setAreas] = useState([]);
  const [rd, setRd] = useState(null);
  const [cmp, setCmp] = useState({ theme: "minimal", area: "" });
  const [cd, setCd] = useState(null);
  const load = useCallback(() => { api.get(`/flat-types/${id}`).then((r) => setF(r.data)); api.get(`/flat-types/${id}/readiness`).then((r) => setRd(r.data)); }, [id]);
  useEffect(() => { load(); api.get("/area-types").then((r) => setAreas(r.data.area_types)); }, [load]);
  useEffect(() => { if (cmp.area) api.get(`/flat-types/${id}/compare`, { params: cmp }).then((r) => setCd(r.data)); }, [id, cmp]);
  if (!f) return <div className="h-96 animate-pulse rounded-3xl bg-paper-2" />;
  const gen = () => run(() => api.post(`/flat-types/${id}/looks`, {}), (r) => `${r.data.created} created · ${r.data.skipped} skipped (${r.data.seconds}s)`).then((r) => r && load());
  const cats = [...new Set(f.looks.map((l) => l.theme))];
  return (
    <div className="space-y-8" data-testid="flat-type-page">
      <PageHead eyebrow={<Link to={`/masters/${f.society?.id}`} className="underline">{f.society?.name}</Link>} title={`${f.code} · ${f.name}`} testid="ft-title">
        <PrimaryButton onClick={gen} data-testid="create-15-looks-btn"><Wand2 className="h-4 w-4" />Create all 15 InDesign looks</PrimaryButton>
      </PageHead>
      <div className="flex flex-wrap gap-2 text-sm"><Chip>{f.bhk}</Chip><Chip>{sqft(f.carpet_sqft)} carpet</Chip>{f.super_sqft && <Chip>{sqft(f.super_sqft)} super</Chip>}{f.facing && <Chip>{f.facing} facing</Chip>}{f.ceiling_ft && <Chip>{f.ceiling_ft} ft ceiling</Chip>}<Chip tone="ok" data-testid="ft-flat-count">{f.flat_count} flats · towers {f.blocks.join(" ")}</Chip></div>
      <div className="grid gap-4 lg:grid-cols-3">{cats.map((c) => <div key={c} className="pearl rounded-[22px] p-4" data-testid={`ft-looks-${c}`}><div className="mb-2 flex items-center justify-between"><span className="eyebrow">{f.looks.find((l) => l.theme === c).label}</span><ProgressRing size={60} label="Active" testid={`ft-ring-${c}`} value={(f.looks.filter((l) => l.theme === c && l.status === "Active").length / 5) * 100} /></div>
        {f.looks.filter((l) => l.theme === c).map((l) => <div key={l.style_id} className="flex items-center justify-between border-t border-white/70 py-1.5 text-sm">{l.package_id ? <Link to={`/packages/${l.package_id}`} className="font-semibold text-forest underline">{l.style}</Link> : <span>{l.style}</span>}<Chip tone={l.status === "Active" ? "ok" : l.status === "Draft" ? "pink" : "line"} data-testid={`ft-look-${l.style_id}`}>{l.status}</Chip></div>)}</div>)}</div>
      {rd?.duplicates.length > 0 && <div className="rounded-2xl border border-blush-edge bg-blush p-3 text-xs" data-testid="ft-duplicates">Shared hero products: {rd.duplicates.map((x) => `${x.styles.join(" & ")} (${x.area_type.replace(/_/g, " ")})`).join(" · ")}</div>}
      <div className="overflow-x-auto rounded-3xl border border-sand bg-white/80"><table className="w-full min-w-[640px] text-sm"><thead className="bg-paper-2 text-left text-[11px] uppercase tracking-[0.14em] text-ink/55"><tr><th className="p-2.5">Room</th><th className="p-2.5">Area type</th><th className="p-2.5">Size</th><th /></tr></thead>
        <tbody>{f.rooms.map((r) => <RoomRow key={`${r.id}-${r.area_type}-${r.size?.L}-${r.size?.W}`} r={r} lay={f} areas={areas} onSaved={load} />)}</tbody></table></div>
      <section className="space-y-4"><div className="flex flex-wrap items-center gap-3"><span className="eyebrow">Compare one area across styles</span>
        <Segmented value={cmp.theme} onChange={(t) => setCmp({ ...cmp, theme: t })} testid="cmp-category" options={[{ value: "minimal", label: "Minimal" }, { value: "modern", label: "Modern" }, { value: "royal", label: "Luxe" }]} />
        <select className="glass h-11 rounded-xl px-3 text-sm" value={cmp.area} onChange={(e) => setCmp({ ...cmp, area: e.target.value })} aria-label="Area" data-testid="cmp-area">{[["", "Choose an area"], ...[...new Set(f.rooms.map((r) => r.area_type))].map((a) => [a, areas.find((x) => x.code === a)?.name || a])].map(([k, l]) => <option key={k} value={k}>{l}</option>)}</select></div>
        {cd && cmp.area && <div className="overflow-x-auto"><div className="min-w-[1180px] space-y-6"><StyleHeads d={cd} /><LookRows data={cd} /></div></div>}</section>
    </div>
  );
}
