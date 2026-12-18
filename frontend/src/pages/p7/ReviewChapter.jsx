import { useEffect, useRef, useState } from "react";
import { toast } from "sonner";
import { Download, FileCheck2, Share2, Sparkles } from "lucide-react";
import { api, errMsg, media } from "../../lib/api";
import { inr } from "../../lib/calc";
import { Chip, PrimaryButton, QuietButton } from "../../components/glass";
import { StatusPill } from "../../components/kit";
import { ProductImg, StaleBanner, useSelection } from "../p6/common";
import { Roles } from "./MoodboardsChapter";
import { ReviewItems } from "./ReviewItems";

const rng = (t) => `${inr(t.low)} – ${inr(t.high)}`;

export function PriceAnalysis({ fid, unitId, detail, canExplain = true }) {
  const [p, setP] = useState(null);
  const [n, setN] = useState(null);
  const [busy, setBusy] = useState(false);
  useEffect(() => { api.get(`/families/${fid}/price`, { params: { unit_id: unitId } }).then((r) => setP(r.data)).catch((e) => toast.error(errMsg(e))); }, [fid, unitId]);
  const explain = async () => { setBusy(true); try { setN((await api.post(`/families/${fid}/price/narrative`, null, { params: { unit_id: unitId } })).data); } catch (e) { toast.error(errMsg(e)); } setBusy(false); };
  if (!p) return <div className="h-40 animate-pulse rounded-3xl bg-paper-2" />;
  if (!p.total) return <p className="text-sm text-ink/60">{p.message}</p>;
  const rows = (o) => Object.entries(o).map(([k, v]) => <div key={k} className="flex justify-between gap-3 border-t border-sand py-1.5 text-sm"><span>{k}</span><span className="tabular-nums">{rng(v)}</span></div>);
  return <section className="space-y-3" data-testid="price-analysis">
    <div className="flex flex-wrap items-baseline gap-3"><div className="font-serif text-4xl text-ink" data-testid="price-total">{rng(p.total)}</div><span className="text-sm font-semibold text-ink/60">GST extra</span>
      <Chip data-testid="price-change">vs style: {p.change.low >= 0 ? "+" : "−"}{rng({ low: Math.abs(p.change.low), high: Math.abs(p.change.high) })}</Chip>
      <span className="text-xs text-ink/45" data-testid="price-rate-book">Rate book v{p.rate_book_version} · bands v{p.bands_version}{p.bands_reviewed ? "" : " (starter, not reviewed)"}</span></div>
    <div className="grid gap-4 md:grid-cols-2"><div data-testid="price-by-room"><div className="eyebrow">By room</div>{rows(p.by_room)}</div><div data-testid="price-by-category"><div className="eyebrow">By category</div>{rows(p.by_category)}</div></div>
    <div className="pearl space-y-2 rounded-2xl p-4" data-testid="price-narrative"><div className="flex items-center justify-between"><div className="eyebrow">What drives the cost</div>
      {canExplain && <QuietButton onClick={explain} loading={busy} data-testid="price-explain-btn"><Sparkles className="h-4 w-4" />Explain</QuietButton>}</div>
      {n ? <><p className="text-sm text-ink/80" data-testid="price-narrative-text">{n.text || n.summary}</p>{!n.text && <p className="text-xs font-semibold text-ink/60" data-testid="price-narrative-message">{n.message}</p>}</> : <p className="text-xs text-ink/55">AI explains the engine's numbers; it never changes them.</p>}</div>
    {detail && <details className="text-xs" data-testid="price-breakdown"><summary className="cursor-pointer font-semibold">Full breakdown ({p.lines.length} lines)</summary><div className="mt-2 overflow-x-auto"><table className="w-full min-w-[720px]"><thead className="text-left text-ink/50"><tr><th>Room</th><th>Slot</th><th>Item</th><th>Kind</th><th>Qty×size</th>{p.lines[0]?.band_meta && <><th>Band</th><th>Source</th><th>Conf.</th></>}<th className="text-right">Amount</th></tr></thead>
      <tbody>{p.lines.map((x, i) => <tr key={i} className="border-t border-sand"><td>{x.room}</td><td>{x.slot}</td><td>{x.item}{x.kind === "swap" && <span className="text-ink/45"> (was {x.style_item})</span>}</td><td>{x.kind}</td><td>{x.qty}×{x.factor}</td>
        {x.band_meta && <><td>{x.band_meta.level === "royal" ? "Luxe" : x.band_meta.level} {rng(x.band)}</td><td>{x.band_meta.source}</td><td>{x.band_meta.confidence ?? "—"}</td></>}<td className="text-right tabular-nums">{rng(x.amount)}</td></tr>)}</tbody></table></div></details>}
  </section>;
}

async function openPdf(fid, ref) {
  const r = await api.get(`/families/${fid}/selections/${ref}/pdf`, { responseType: "blob" });
  window.open(URL.createObjectURL(new Blob([r.data], { type: "application/pdf" })), "_blank");
}

export default function ReviewChapter({ fid, unitId, showPrices, isOwner }) {
  const { data: d, op, stale, load } = useSelection(fid, unitId, "review");
  const [rem, setRem] = useState(null);
  const [busy, setBusy] = useState(false);
  const [share, setShare] = useState(null);
  const saved = useRef(null);
  const pending = useRef(null);
  useEffect(() => { if (d && rem === null) { setRem(d.remarks || ""); saved.current = d.remarks || ""; } }, [d, rem]);
  if (!d) return <div className="h-96 animate-pulse rounded-3xl bg-paper-2" />;
  if (!d.chosen && !d.style) return <div className="space-y-8 py-16" data-testid="review-no-style"><h2 className="font-serif text-5xl text-ink">Choose a design first</h2><LovedAndHearts d={d} /></div>;
  const lines = (rem || "").split("\n").length;
  const tooMany = lines > 7;
  const saveRem = async () => {
    if (pending.current) await pending.current;
    if (tooMany) return false;
    if (rem === saved.current) return true;
    const val = rem;
    pending.current = op({ op: "remarks", note: val }, { ok: "Remarks saved" }).then((r) => { pending.current = null; if (r) saved.current = val; return !!r; });
    return pending.current;
  };
  const confirm = async () => { setBusy(true); try { const r = await api.post(`/families/${fid}/confirm`, null, { params: { unit_id: unitId } }); toast.success(`Selection ${r.data.ref} confirmed`); await load(); } catch (e) { toast.error(errMsg(e)); } setBusy(false); };
  const doShare = async (ref) => { try { const r = await api.post(`/families/${fid}/selections/${ref}/share`, null, { params: { unit_id: unitId } }); setShare(r.data); navigator.clipboard?.writeText(r.data.url); toast.success("Link copied · WhatsApp text in the test outbox"); } catch (e) { toast.error(errMsg(e)); } };
  return (
    <div className="space-y-6" data-testid="chapter-review">
      <StaleBanner stale={stale} reload={load} />
      {d.next_step && <div className="pearl flex flex-wrap items-center gap-3 rounded-full px-5 py-2.5 text-sm font-semibold" data-testid="review-next-step"><FileCheck2 className="h-4 w-4" />{d.versions.at(-1).ref} confirmed · {d.next_step}</div>}
      <div className="grid gap-6 xl:grid-cols-[2fr_1fr]">
        <div className="min-w-0 space-y-6">
          <section data-testid="review-flat"><div className="eyebrow">Your flat</div><h2 className="font-serif text-4xl text-ink">{d.flat.label} · {d.flat.flat_type}</h2><p className="text-sm text-ink/60">{d.flat.project} · {d.flat.bhk} · {d.flat.carpet?.toLocaleString("en-IN")} sq ft carpet</p></section>
          <section className="space-y-3" data-testid="review-style"><div className="eyebrow">Your design</div><h3 className="font-serif text-3xl">{d.style.name} <span className="text-base text-ink/55">· {d.style.category}</span></h3>
            <div className="grid grid-cols-2 gap-3 md:grid-cols-3">{d.rooms.map((r) => <div key={r.room} className="glass overflow-hidden rounded-2xl" data-testid={`review-room-${r.room}`}><ProductImg id={r.pictures[0]} variant="card" alt={r.room} className="aspect-[4/3] w-full" view={{ caption: `${r.room} · ${d.style.name}`, testid: `review-room-open-${r.room}`, items: r.pictures.filter(Boolean).map((p) => ({ asset_id: p, src: media(p, "large"), thumb: media(p, "thumb"), caption: `${r.room} · ${d.style.name}` })) }} />
              <div className="space-y-1 p-3"><div className="text-sm font-semibold">{r.room} <span className="text-xs font-normal text-ink/50">{r.size}</span></div>
                {r.palette && <div className="space-y-1" data-testid={`review-colours-${r.room_id || r.room}`}><div className="flex h-5 overflow-hidden rounded-full">{r.palette.colours.map((x) => <span key={x.hex} className="flex-1" style={{ background: x.hex }} title={x.name} />)}</div>
                  <div className="text-[11px] text-ink/60">Colours: {r.palette.colours.map((x) => x.name).join(", ")}</div></div>}
                {r.board && <div className="flex items-center gap-2 text-xs"><span className="flex h-3 w-12 overflow-hidden rounded-full">{r.board.roles.map((x) => <span key={x.role} className="flex-1" style={{ background: x.hex }} />)}</span>{r.board.name}</div>}
                {r.mood_words && <div className="font-serif text-sm italic text-ink/75">“{r.mood_words}”</div>}</div></div>)}</div></section>
          <ReviewItems d={d} op={op} />
          <LovedAndHearts d={d} />
          <section data-testid="review-favourites"><div className="eyebrow">Favourites by category</div>{Object.keys(d.favourites).length ? Object.entries(d.favourites).map(([k, rows]) => <div key={k} className="mt-2 text-sm"><b>{k}:</b> {rows.map((x) => `${x.title}${x.final ? " (final)" : ""} — ${x.room}`).join(" · ")}</div>) : <p className="text-sm text-ink/55">{d.loved_designs?.length || d.hearts?.length ? "No pieces hearted yet." : "No favourites saved."}</p>}</section>
          {showPrices && <PriceAnalysis key={d.version} fid={fid} unitId={unitId} detail={isOwner} />}
        </div>
        <aside className="glass h-fit space-y-4 rounded-[28px] p-5" data-testid="review-side">
          <label className="grid gap-1 text-xs font-semibold text-ink/60">Remarks (5–7 lines · English or हिन्दी)
            <textarea rows={7} value={rem ?? ""} onChange={(e) => setRem(e.target.value)} onBlur={saveRem} className="glass rounded-xl p-3 text-sm leading-6" style={{ minHeight: "11rem" }} data-testid="review-remarks" /></label>
          {tooMany && <p role="alert" className="text-sm font-semibold text-red-700" data-testid="review-remarks-error">Keep remarks to 7 lines</p>}
          <PrimaryButton onClick={async () => { if (tooMany) return; if (await saveRem()) confirm(); }} loading={busy} disabled={tooMany} data-testid="review-confirm-btn">{d.versions.length ? "Confirm again (new version)" : "Confirm selection"}</PrimaryButton>
          {d.versions.length > 0 && <div className="space-y-2" data-testid="review-versions"><div className="eyebrow">Confirmed versions</div>{[...d.versions].reverse().map((v) => <div key={v.ref} className="flex flex-wrap items-center gap-2 text-sm" data-testid={`version-${v.ref}`}>
            <StatusPill tone="pink">{v.ref}</StatusPill><span className="text-xs text-ink/50">{v.ist}</span>
            <QuietButton onClick={() => openPdf(fid, v.ref).catch((e) => toast.error(errMsg(e)))} data-testid={`version-pdf-${v.ref}`}><Download className="h-4 w-4" />PDF</QuietButton>
            <QuietButton onClick={() => doShare(v.ref)} data-testid={`version-share-${v.ref}`}><Share2 className="h-4 w-4" />Share</QuietButton></div>)}</div>}
          {share && <div className="pearl space-y-1 rounded-2xl p-3 text-xs" data-testid="review-share-card"><a href={share.url} target="_blank" rel="noreferrer" className="break-all underline" data-testid="review-share-link">{share.url}</a><p className="text-ink/60">{share.whatsapp_text}</p></div>}
        </aside>
      </div>
    </div>
  );
}

// SIM2 REQ-984: loved designs + hearted pictures / posters stay in the Summary
function LovedAndHearts({ d }) {
  if (!d.loved_designs?.length && !d.hearts?.length) return null;
  return <section className="space-y-3" data-testid="review-loved">
    {!!d.loved_designs?.length && <div><div className="eyebrow">Designs you loved</div><div className="mt-2 flex flex-wrap gap-2">{d.loved_designs.map((x) => <span key={x.style_id} className="glass rounded-full px-3 py-1.5 text-sm font-semibold text-ink" data-testid={`review-loved-${x.style_id}`}>{x.name}{x.category ? ` · ${x.category}` : ""}</span>)}</div></div>}
    {!!d.hearts?.length && <div><div className="eyebrow">Pictures you hearted</div><div className="mt-2 grid grid-cols-3 gap-2 sm:grid-cols-5" data-testid="review-hearts">{d.hearts.map((h, i) => <figure key={i} className="glass overflow-hidden rounded-2xl" data-testid={`review-heart-${i}`}>
      {h.asset_id || h.img ? <img src={h.asset_id ? media(h.asset_id, "card") : h.img} alt={h.title} className="aspect-[4/3] w-full object-cover" loading="lazy" /> : <div className="aspect-[4/3] w-full bg-white/50" />}
      <figcaption className="truncate px-2 py-1 text-xs text-ink/70">{h.title}</figcaption></figure>)}</div></div>}
  </section>;
}
