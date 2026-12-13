import { BrandLogo } from "../../components/BrandLogo";
import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { toast } from "sonner";
import { Share2, Trash2 } from "lucide-react";
import { api, errMsg, BASE } from "../../lib/api";
import { PageHead, PrimaryButton, QuietButton, Segmented } from "../../components/glass";
import { StatusPill } from "../../components/kit";
import { ProductImg, openFamily, useOpenFamily } from "./common";
import { WoaNav } from "./Woa";

function GuestBoard() {
  const [d, setD] = useState(null);
  const [fams, setFams] = useState([]);
  const [to, setTo] = useState("");
  const load = () => api.get("/woa/guest").then((r) => setD(r.data));
  useEffect(() => { load(); api.get("/families").then((r) => setFams(r.data.families)).catch(() => {}); }, []);
  const attach = async () => { try { const r = await api.post("/woa/guest/attach", { family_id: to }); toast.success(`Moved ${r.data.moved} favourites to ${r.data.family}`); const f = fams.find((x) => x.id === to); openFamily.set({ id: to, name: f?.name }); } catch (e) { toast.error(errMsg(e)); } };
  if (!d) return <div className="h-40 animate-pulse rounded-3xl bg-paper-2" />;
  return <div className="space-y-4" data-testid="guest-board"><div className="eyebrow">Guest board · {d.items.length}</div>
    <div className="grid grid-cols-2 gap-3 md:grid-cols-4">{d.items.map((i) => <Link key={i.item_key} to={`/woa/item/${encodeURIComponent(i.item_key)}`} className="glass overflow-hidden rounded-2xl" data-testid={`guest-item-${i.item_key}`}><ProductImg id={i.hero_asset} className="aspect-[4/3] w-full" /><div className="p-2 text-xs font-semibold">{i.title}</div></Link>)}</div>
    {!d.items.length && <p className="text-sm text-ink/55">Heart items while no family is open — they collect here.</p>}
    {d.items.length > 0 && <div className="flex flex-wrap items-center gap-2"><select value={to} onChange={(e) => setTo(e.target.value)} className="glass h-10 rounded-full px-3 text-sm" aria-label="Family" data-testid="guest-attach-family"><option value="">Choose a family…</option>{fams.map((f) => <option key={f.id} value={f.id}>{f.name} · {f.ref}</option>)}</select>
      <PrimaryButton disabled={!to} onClick={attach} data-testid="guest-attach-btn">Attach to family</PrimaryButton></div>}</div>;
}

export function FamilyFavourites({ fid: given }) {
  const fam = useOpenFamily();
  const fid = given || fam?.id;
  const [d, setD] = useState(null);
  const [by, setBy] = useState("room");
  const [link, setLink] = useState(null);
  const load = useCallback(() => api.get(`/families/${fid}/favourites`).then((r) => setD(r.data)), [fid]);
  useEffect(() => { load().catch((e) => toast.error(errMsg(e))); }, [load]);
  const op = async (body, ok) => { try { await api.patch(`/families/${fid}/selection`, { unit_id: d.unit_id, version: d.version, ...body }); toast.success(ok); load(); } catch (e) { toast.error(errMsg(e)); load(); } };
  const share = async () => { try { const r = await api.post(`/families/${fid}/favourites/share`, null, { params: { unit_id: d.unit_id } }); setLink(r.data); navigator.clipboard?.writeText(window.location.origin + r.data.path); toast.success("Share link copied (valid 7 days)"); } catch (e) { toast.error(errMsg(e)); } };
  if (!d) return <div className="h-40 animate-pulse rounded-3xl bg-paper-2" />;
  const groups = by === "room" ? d.by_room : d.by_category;
  return <div className="space-y-4" data-testid="family-favourites">
    <div className="flex flex-wrap items-center gap-3"><div className="font-serif text-2xl text-ink">{d.family} · {d.count} favourites</div>
      <Segmented value={by} onChange={setBy} testid="favs-group" options={[{ value: "room", label: "By room" }, { value: "category", label: "By category" }]} />
      <QuietButton onClick={share} data-testid="favs-share-btn"><Share2 className="h-4 w-4" />Share favourites</QuietButton>
      {link && <span className="flex items-center gap-2 text-xs"><a href={link.path} target="_blank" rel="noreferrer" className="underline" data-testid="favs-share-link">{link.path}</a>
        <button type="button" className="underline" onClick={() => api.delete(`/families/${fid}/favourites/share/${link.token}`).then(() => { setLink(null); toast.success("Link revoked"); })} data-testid="favs-share-revoke">Revoke</button></span>}</div>
    {Object.entries(groups).map(([g, rows]) => <section key={g} className="space-y-2" data-testid={`favs-group-${g}`}><div className="eyebrow">{g} · {rows.length}</div>
      {rows.map((r) => <div key={r.id} className="glass flex flex-wrap items-center gap-3 rounded-2xl p-2.5" data-testid={`fav-${r.id}`}><ProductImg id={r.hero_asset} variant="thumb" className="h-14 w-16 rounded-xl" />
        <Link to={`/woa/item/${encodeURIComponent(r.item_key)}`} className="flex-1 text-sm font-semibold hover:underline">{r.title}<div className="text-xs font-normal text-ink/55">{by === "room" ? r.category : r.room}</div></Link>
        {r.final && <StatusPill tone="sky">Final pick</StatusPill>}
        <select value={r.room_id || ""} onChange={(e) => op({ op: "fav_move", target_id: r.id, room_id: e.target.value || null }, "Moved")} className="rounded-lg border border-sand bg-white px-2 py-1 text-xs" aria-label="Room" data-testid={`fav-move-${r.id}`}>
          <option value="">Any room</option>{d.rooms.map((x) => <option key={x.room_id} value={x.room_id}>{x.name}</option>)}</select>
        <QuietButton onClick={() => op({ op: "fav_remove", target_id: r.id }, "Removed")} data-testid={`fav-remove-${r.id}`}><Trash2 className="h-4 w-4" /></QuietButton></div>)}</section>)}
    {!d.count && <p className="text-sm text-ink/55" data-testid="favs-empty">No favourites yet — heart items in World of Aesthetics or Customise.</p>}
  </div>;
}

export function Favourites() {
  const fam = useOpenFamily();
  return <div className="space-y-6 pb-24" data-testid="woa-favourites-page"><PageHead eyebrow="World of Aesthetics" title="Favourites" testid="woa-favourites-title" /><WoaNav />
    {fam ? <FamilyFavourites key={fam.id} /> : <GuestBoard />}</div>;
}

export function SharedFavourites() {
  const { token } = useParams();
  const [d, setD] = useState(null);
  useEffect(() => { fetch(`${BASE}/api/public/favourites/${token}`).then(async (r) => { const j = await r.json(); setD(r.ok ? j : { error: j.error?.message || "This link has expired" }); }); }, [token]);
  return <div className="mx-auto max-w-4xl space-y-6 px-5 py-10" data-testid="shared-favourites">
    <BrandLogo className="h-12" testid="shared-fav-brand-logo" />
    <div className="eyebrow">Favourites</div>
    {!d ? <div className="h-40 animate-pulse rounded-3xl bg-paper-2" /> : d.error ? <h1 className="font-serif text-4xl text-ink" data-testid="shared-expired">{d.error}</h1> : <>
      <h1 className="font-serif text-5xl text-ink">{d.family}</h1><p className="text-sm text-ink/60">{d.count} favourites · read-only</p>
      {Object.entries(d.by_room).map(([room, rows]) => <section key={room} className="space-y-2"><div className="eyebrow">{room}</div>
        {rows.map((r, i) => <div key={i} className="glass flex items-center gap-3 rounded-2xl p-3"><div className="flex-1"><div className="font-semibold">{r.title}</div><div className="text-xs text-ink/55">{r.category}</div></div>{r.final && <StatusPill tone="sky">Final pick</StatusPill>}</div>)}</section>)}</>}
  </div>;
}
