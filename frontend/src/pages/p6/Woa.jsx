import { useCallback, useEffect, useState } from "react";
import { Link, NavLink, useParams } from "react-router-dom";
import { toast } from "sonner";
import { Search, X } from "lucide-react";
import { api, errMsg, media } from "../../lib/api";
import { useAuth } from "../../lib/auth";
import { Chip, PageHead, QuietButton, Segmented } from "../../components/glass";
import { StatusPill, Toggle } from "../../components/kit";
import { HeartBtn, ProductImg, openFamily, useOpenFamily } from "./common";
import { filterCats, orderMain } from "../../lib/catsearch";
import { CatSearch, NoCat } from "../../present2/InspoBrowse";

const LEVELS = [{ value: "", label: "All levels" }, { value: "minimal", label: "Minimal" }, { value: "modern", label: "Modern" }, { value: "royal", label: "Luxe" }];
const PS = "vv_public_safe";
export const usePublicSafe = () => {
  const [on, setOn] = useState(() => localStorage.getItem(PS) === "1");
  useEffect(() => { const h = () => setOn(localStorage.getItem(PS) === "1"); window.addEventListener("vv-public-safe", h); return () => window.removeEventListener("vv-public-safe", h); }, []);
  return [on, (v) => { localStorage.setItem(PS, v ? "1" : "0"); window.dispatchEvent(new Event("vv-public-safe")); }];
};

export function WoaNav() {
  const { user } = useAuth();
  const fam = useOpenFamily();
  const [ps, setPs] = usePublicSafe();
  const link = ({ isActive }) => `rounded-full px-4 py-2 text-sm font-semibold transition-colors ${isActive ? "droplet-pill text-ink" : "text-ink/65 hover:text-ink"}`;
  return <div className="space-y-3">
    <nav className="glass-chrome flex max-w-full flex-wrap items-center gap-1 rounded-[26px] p-1.5" aria-label="World of Aesthetics" data-testid="woa-menu">
      <NavLink end to="/woa" className={link} data-testid="woa-menu-rooms">Shop by room</NavLink>
      <NavLink to="/woa/categories" className={link} data-testid="woa-menu-categories">Shop by category</NavLink>
      <NavLink to="/boards" className={link} data-testid="woa-menu-moodboards">Inspiration boards</NavLink>
      <NavLink to="/films" className={link} data-testid="woa-menu-films">Inspiration & films</NavLink>
      <span className="mx-1 hidden h-5 w-px bg-ink/10 sm:block" />
      <NavLink to="/woa/favourites" className={link} data-testid="woa-menu-favourites">Favourites</NavLink>
      {user?.role === "Owner" && <NavLink to="/woa/report" className={link} data-testid="woa-menu-report">Most favourited</NavLink>}
    </nav>
    <div className="flex flex-wrap items-center gap-3 text-sm">
      {fam ? <span className="pearl flex items-center gap-2 rounded-full py-1 pl-4 pr-1" data-testid="woa-open-family">Saving to <b>{fam.name}</b>
        <button type="button" onClick={() => openFamily.set(null)} className="glass flex h-7 w-7 items-center justify-center rounded-full" aria-label="Close family" data-testid="woa-close-family"><X className="h-3.5 w-3.5" /></button></span>
        : <span className="text-ink/60" data-testid="woa-guest-mode">No family open — hearts go to your guest board</span>}
      {user?.role === "Owner" && <Lib1Switch />}
      <span className="ml-auto flex items-center gap-2 font-semibold text-ink/70"><Toggle checked={ps} onChange={setPs} label="Public-safe mode" testid="woa-public-safe" />Public-safe mode</span>
    </div></div>;
}

export async function toggleHeart(fam, item, roomCode) {
  if (!fam) { const r = await api.post("/woa/guest", { item_key: item.key, room: roomCode }); toast.success(r.data.favourite ? "Saved to your guest board" : "Removed from guest board"); return r.data.favourite; }
  const f = await api.get(`/families/${fam.id}/favourites`, { params: { unit_id: fam.unit_id } });
  const mine = Object.values(f.data.by_room).flat().find((x) => x.item_key === item.key);
  const room = roomCode && (await api.get(`/families/${fam.id}`)).data.flats.find((x) => x.unit_id === f.data.unit_id)?.rooms.find((r) => r.area_type === roomCode && r.scope === "in");
  await api.patch(`/families/${fam.id}/selection`, { unit_id: f.data.unit_id, version: f.data.version, ...(mine ? { op: "fav_remove", target_id: mine.id } : { op: "fav_add", item_key: item.key, room_id: room?.room_id }) });
  toast.success(mine ? `Removed from ${fam.name}` : `Saved to ${fam.name}`);
  return !mine;
}

function Lib1Switch() {
  const [d, setD] = useState(null);
  useEffect(() => { api.get("/woa/lib1-switch").then((r) => setD(r.data)).catch(() => {}); }, []);
  if (!d) return null;
  const flip = async (on) => { const r = await api.put("/woa/lib1-switch", { on }); setD(r.data); toast.success(on ? "Board products and library images are in World of Aesthetics" : "World of Aesthetics is back to its original aisles"); setTimeout(() => window.location.reload(), 400); };
  return <span className="flex items-center gap-2 font-semibold text-ink/70" data-testid="woa-lib1-switch-wrap"><Toggle checked={d.on} onChange={flip} label="Board products & library" testid="woa-lib1-switch" />
    Board products & library <span className="text-xs font-normal text-ink/50" data-testid="woa-lib1-switch-count">{d.docs.toLocaleString()} cards · {d.new_aisles.length} new aisles</span></span>;
}

export function ItemCard({ i, fam, roomCode, onHeart }) {
  return <div className="glass flex flex-col overflow-hidden rounded-[22px]" data-testid={`woa-item-${i.key}`}>
    <Link to={`/woa/item/${encodeURIComponent(i.key)}`} className="block"><ProductImg id={i.hero_asset} w={i.image?.w} alt={i.title} className="aspect-[4/3] w-full" /></Link>
    <div className="flex flex-1 flex-col gap-1.5 p-3"><div className="flex items-start justify-between gap-2"><Link to={`/woa/item/${encodeURIComponent(i.key)}`} className="text-sm font-semibold text-ink hover:underline">{i.title}</Link>
      <HeartBtn on={i.favourite} testid={`woa-heart-${i.key}`} onClick={async () => { try { onHeart(i.key, await toggleHeart(fam, i, roomCode)); } catch (e) { toast.error(errMsg(e)); } }} /></div>
      <div className="text-xs text-ink/55">{i.family_name}</div>
      {i.credit && <div className="text-[11px] italic text-ink/50" data-testid={`woa-credit-${i.key}`}>{i.credit}</div>}
      <div className="flex flex-wrap gap-1">{fam && i.fits && <StatusPill tone="sky" data-testid={`woa-fits-${i.key}`}>Fits your flat</StatusPill>}</div></div></div>;
}

export function Grid({ params, roomCode, testid = "woa-grid" }) {
  const fam = useOpenFamily();
  const [ps] = usePublicSafe();
  const [level, setLevel] = useState("");
  const [q, setQ] = useState("");
  const [colour, setColour] = useState("");
  const [material, setMaterial] = useState("");
  const [d, setD] = useState(null);
  const [n, setN] = useState(48);
  const load = useCallback(() => api.get("/woa/items", { params: { ...params, level: level || undefined, q: q || undefined, colour: colour || undefined, material: material || undefined, public_safe: ps, family_id: fam?.id, limit: n } }).then((r) => setD(r.data)),
    [JSON.stringify(params), level, q, colour, material, ps, fam?.id, n]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => { const t = setTimeout(() => load().catch((e) => { toast.error(errMsg(e)); setD((x) => x || { items: [], count: 0, error: errMsg(e) }); }), q ? 250 : 0); return () => clearTimeout(t); }, [load, q]);  // never an endless spinner
  return <div className="space-y-4" data-testid={testid}>
    <div className="flex flex-wrap items-center gap-2">
      <Segmented value={level} onChange={setLevel} testid="woa-level" options={LEVELS} />
      <div className="glass flex h-10 min-w-[180px] flex-1 items-center gap-2 rounded-full px-3"><Search className="h-4 w-4 text-ink/40" /><input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search" className="flex-1 bg-transparent text-sm outline-none" aria-label="Search" data-testid="woa-search" /></div>
      <select value={colour} onChange={(e) => setColour(e.target.value)} className="glass h-10 rounded-full px-3 text-sm" aria-label="Colour" data-testid="woa-colour"><option value="">Any colour</option>{["white", "ivory", "cream", "beige", "grey", "black", "walnut", "oak", "teak", "brass", "gold", "blue", "pink", "cognac", "brown", "natural", "charcoal"].map((c) => <option key={c}>{c}</option>)}</select>
      <select value={material} onChange={(e) => setMaterial(e.target.value)} className="glass h-10 rounded-full px-3 text-sm" aria-label="Material" data-testid="woa-material"><option value="">Any material</option>{["leather", "linen", "velvet", "cotton", "boucle", "wool", "oak", "walnut", "teak", "marble", "glass", "brass", "metal", "cane", "rattan", "laminate", "veneer", "lacquer", "stone", "fabric", "wood"].map((c) => <option key={c}>{c}</option>)}</select>
    </div>
    {!d ? <div className="grid grid-cols-2 gap-4 md:grid-cols-3 xl:grid-cols-4">{[...Array(8)].map((_, i) => <div key={i} className="aspect-[4/5] lg-skeleton rounded-[22px]" />)}</div>
      : d.error ? <p className="text-sm text-[#A2384B]" role="alert" data-testid="woa-error">{d.error}</p>
      : !d.items.length ? <p className="text-sm text-ink/55" data-testid="woa-empty">{ps ? "No matching items with Public rights yet." : "No matching items"}</p>
        : <>{d.note && <p className="text-xs text-ink/65" role="status" data-testid="woa-note">{d.note}</p>}<div className="text-xs text-ink/55" data-testid="woa-count">{d.count} items</div>
          <div className="grid grid-cols-2 gap-4 md:grid-cols-3 xl:grid-cols-4">{d.items.map((i) => <ItemCard key={i.key} i={i} fam={fam} roomCode={roomCode} onHeart={(k, on) => setD({ ...d, items: d.items.map((x) => (x.key === k ? { ...x, favourite: on } : x)) })} />)}</div>
          {d.count > d.items.length && <QuietButton onClick={() => setN(n + 48)} data-testid="woa-more-btn">Show more</QuietButton>}</>}
  </div>;
}

export function WoaHome({ by = "rooms" }) {
  const { code } = useParams();
  const [m, setM] = useState(null);
  useEffect(() => { api.get("/woa/menu").then((r) => setM(r.data)); }, []);
  const [q, setQ] = useState("");
  const cats = by === "categories";  // INSP6: categories main items first, with a search by name + synonyms
  const all = by === "rooms" ? m?.rooms : m?.categories && orderMain(m.categories);
  const list = cats && q ? filterCats(all || [], q) : all;
  const cur = all?.find((x) => x.code === code);
  return <div className="space-y-6 pb-24" data-testid="woa-page">
    <PageHead eyebrow="World of Aesthetics" title={cur ? cur.name : by === "rooms" ? "Shop by room" : "Shop by category"} testid="woa-title" />
    <WoaNav />
    {cats && <CatSearch q={q} setQ={setQ} testid="woa-cat-search" />}
    {cats && q && list && !list.length && <NoCat q={q} onClear={() => setQ("")} testid="woa-cat-nomatch" />}
    <div className="flex flex-wrap gap-2" data-testid={`woa-${by}-list`}>{list?.map((x) => <Link key={x.code} to={`/woa/${by}/${x.code}`} data-testid={`woa-${by}-${x.code}`}
      className={`rounded-full px-3.5 py-1.5 text-sm transition-colors ${x.code === code ? "droplet-pill font-semibold" : "glass hover:bg-white/70"}`}>{x.name} <span className="text-ink/45">{x.count}</span></Link>)}</div>
    {code ? <Grid params={by === "rooms" ? { room: code } : { category: code }} roomCode={by === "rooms" ? code : undefined} /> : <Grid params={{}} />}
  </div>;
}

export function WoaItem() {
  const { key } = useParams();
  const fam = useOpenFamily();
  const [ps] = usePublicSafe();
  const [d, setD] = useState(null);
  const [recent, setRecent] = useState([]);
  const [img, setImg] = useState(0);
  const [hearted, setHearted] = useState(false);
  useEffect(() => { setD(null); setImg(0); api.get(`/woa/items/${key}`, { params: { public_safe: ps, family_id: fam?.id } }).then((r) => { setD(r.data); setHearted(r.data.favourite); return api.get("/woa/recent"); }).then((r) => setRecent(r.data.items.filter((x) => x.key !== key))).catch((e) => setD({ error: errMsg(e) })); }, [key, ps, fam?.id]);
  if (!d) return <div className="h-96 lg-skeleton rounded-3xl" />;
  if (d.error) return <div className="space-y-4"><WoaNav /><p className="text-ink/60" data-testid="woa-item-error">{d.error}</p></div>;
  const cur = d.images[img] || d.images[0];
  return <div className="space-y-6 pb-24" data-testid="woa-item-page">
    <WoaNav />
    <div className="grid gap-8 lg:grid-cols-[3fr_2fr]">
      <div className="space-y-3"><div className="glass flex min-h-[320px] items-center justify-center rounded-[28px] p-4">
        {cur && <ProductImg id={cur.asset_id} w={cur.w} variant="large" alt={`${d.title} — ${cur.role}`} className="w-full" view={{ testid: "woa-main-open", index: img, items: (d.images || [cur]).map((x) => ({ asset_id: x.asset_id, src: media(x.asset_id, "large"), thumb: media(x.asset_id, "thumb"), caption: `${d.title} · ${x.role || ""}`, credit: d.family_name })) }} />}</div>
        <div className="flex flex-wrap gap-2" data-testid="woa-item-views">{d.images.map((x, i) => <button key={x.asset_id} type="button" onClick={() => setImg(i)} aria-label={x.role} data-testid={`woa-view-${i}`}
          className={`overflow-hidden rounded-xl ${i === img ? "ring-2 ring-blush-edge" : ""}`}><ProductImg id={x.asset_id} variant="thumb" className="h-16 w-20" /></button>)}</div></div>
      <div className="space-y-3"><div className="eyebrow">{d.family_name}</div><h1 className="font-serif text-4xl text-ink" data-testid="woa-item-title">{d.title}</h1>
        <p className="text-sm text-ink/70">{d.finish}</p>
        {d.credit && <p className="text-sm italic text-ink/60" data-testid="woa-item-credit">{d.credit}</p>}
        <div className="flex flex-wrap gap-1.5">{(d.approved_themes || []).map((t) => <Chip key={t}>{t === "royal" ? "Luxe" : t[0].toUpperCase() + t.slice(1)}</Chip>)}{d.materials.map((m) => <Chip key={m} tone="pink">{m}</Chip>)}</div>
        {d.spec?.width_mm && <div className="text-sm text-ink/60">Width ≈ {d.spec.width_mm} mm (estimate)</div>}
        <div className="flex gap-2"><HeartBtn testid="woa-item-heart" on={hearted} onClick={() => toggleHeart(fam, d).then(setHearted).catch((e) => toast.error(errMsg(e)))} /><QuietButton onClick={() => { navigator.clipboard?.writeText(window.location.href); toast.success("Link copied"); }} data-testid="woa-copy-link">Copy link</QuietButton></div>
      </div></div>
    <section className="space-y-3"><div className="eyebrow">Similar products</div><div className="grid grid-cols-2 gap-3 md:grid-cols-4" data-testid="woa-similar">{d.similar.map((x) => <Link key={x.key} to={`/woa/item/${encodeURIComponent(x.key)}`} className="glass overflow-hidden rounded-2xl"><ProductImg id={x.hero_asset} className="aspect-[4/3] w-full" /><div className="p-2 text-xs font-semibold">{x.title}</div></Link>)}</div></section>
    {recent.length > 0 && <section className="space-y-3"><div className="eyebrow">Recently viewed</div><div className="flex gap-3 overflow-x-auto pb-2" data-testid="woa-recent">{recent.map((x) => <Link key={x.key} to={`/woa/item/${encodeURIComponent(x.key)}`} className="glass w-40 shrink-0 overflow-hidden rounded-2xl"><ProductImg id={x.hero_asset} variant="thumb" className="aspect-[4/3] w-full" /><div className="p-2 text-xs">{x.title}</div></Link>)}</div></section>}
  </div>;
}

export function WoaReport() {
  const [d, setD] = useState(null);
  useEffect(() => { api.get("/woa/report/most-favourited").then((r) => setD(r.data)).catch((e) => setD({ error: errMsg(e) })); }, []);
  return <div className="space-y-6 pb-24" data-testid="woa-report"><PageHead eyebrow="World of Aesthetics" title="Most favourited" testid="woa-report-title" /><WoaNav />
    {d?.error ? <p data-testid="woa-report-denied">{d.error}</p> : !d ? <div className="h-40 lg-skeleton rounded-3xl" /> :
      <ol className="space-y-2">{d.items.map((x, i) => <li key={x.key} className="pearl flex items-center gap-3 rounded-full py-1.5 pl-2 pr-5" data-testid={`report-row-${i}`}><span className="w-8 text-center font-serif text-xl">{i + 1}</span><ProductImg id={x.hero_asset} variant="thumb" className="h-10 w-12 rounded-lg" />
        <span className="flex-1 text-sm font-semibold">{x.title}</span><span className="text-xs text-ink/60">{x.families} families · {x.guest} guest</span></li>)}{!d.items.length && <p className="text-sm text-ink/55">No favourites yet.</p>}</ol>}</div>;
}
