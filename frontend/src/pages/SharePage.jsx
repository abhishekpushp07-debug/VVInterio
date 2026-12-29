import { useCallback, useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import axios from "axios";
import { BASE } from "../lib/api";
import { BookReader } from "./book1/BookReader";
import { BrandLogo } from "../components/BrandLogo";

// FM5 F5.2: the family's private share page — loved designs + hearted pictures; no prices, no staff names
const img = (token, im) => (im?.asset_id ? `${BASE}/api/public/share/${token}/media/${im.asset_id}` : im?.url || null);

function useNoIndex() {
  useEffect(() => {
    const m = document.createElement("meta");
    m.name = "robots"; m.content = "noindex, nofollow";
    document.head.appendChild(m);
    return () => m.remove();
  }, []);
}

const Card = ({ src, title, sub, children, testid }) => <figure className="overflow-hidden rounded-[22px] bg-white/80 shadow-sm" data-testid={testid}>
  {src ? <img src={src} alt={title} loading="lazy" className="aspect-[4/3] w-full object-cover" /> : <div className="aspect-[4/3] w-full bg-[#EFE8DC]" />}
  <figcaption className="space-y-1 p-4"><p className="font-serif text-xl text-[#2B2620]">{title}</p>{sub && <p className="text-sm text-[#2B2620]/60">{sub}</p>}{children}</figcaption>
</figure>;

function Homes({ d, token }) {  // HOME H2 REQ-3080: hearted Home designs (picture, look, space, colours) — no prices
  if (!d.homes?.length) return null;
  return <section className="mx-auto mt-10 max-w-5xl space-y-4" data-testid="share-homes"><h2 className="text-lg font-semibold text-[#2B2620]">Your Home designs</h2>
    <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">{d.homes.map((h, i) => <Card key={i} src={img(token, h.image)} title={h.title} sub={h.room} testid={`share-home-${i}`}>
      {h.colours?.length > 0 && <div className="flex gap-1.5 pt-1">{h.colours.map((c, j) => <span key={`${c}${j}`} className="h-5 w-5 rounded-full border border-black/5" style={{ background: c }} />)}</div>}</Card>)}</div></section>;
}

export default function SharePage() {
  const { token } = useParams();
  const [d, setD] = useState(null);
  const [gone, setGone] = useState(false);
  const [book, setBook] = useState(null);
  const [list, setList] = useState(false);
  const [bookErr, setBookErr] = useState(false);
  const [trying, setTrying] = useState(false);
  const loadBook = useCallback(() => { setTrying(true); axios.get(`${BASE}/api/public/share/${token}/book`).then((r) => { setBook(r.data); setBookErr(false); }).catch(() => setBookErr(true)).finally(() => setTrying(false)); }, [token]);
  useEffect(() => { loadBook(); }, [loadBook]);
  useNoIndex();
  useEffect(() => { axios.get(`${BASE}/api/public/share/${token}`).then((r) => setD(r.data)).catch(() => setGone(true)); }, [token]);
  if (gone) return <main className="grid min-h-screen place-items-center bg-[#F6F1E8] px-6" data-testid="share-gone">
    <div className="max-w-md space-y-2 text-center"><p className="font-serif text-3xl text-[#2B2620]">This link is no longer active</p><p className="text-[#2B2620]/65">Shared links work for 7 days. Ask the studio for a new one.</p></div></main>;
  if (!d) return <main className="min-h-screen bg-[#F6F1E8]" aria-busy="true" data-testid="share-loading" />;
  const big = (id) => (id ? `${BASE}/api/public/share/${token}/media/${id}?variant=large` : null);
  if (bookErr && !list) return <main className="grid min-h-screen place-items-center bg-[#EFE9DF] px-6" data-testid="share-book-error">  {/* BOOK1: a calm retry, never a silent switch */}
    <div className="max-w-md space-y-4 text-center"><p className="font-serif text-3xl text-[#2B2620]">Your book is taking a moment</p>
      <p className="text-[#2B2620]/65">Please try again. Your saved designs are still here.</p>
      <div className="flex justify-center gap-3"><button type="button" onClick={loadBook} disabled={trying} className="rounded-full bg-[#1F1A14] px-5 py-2 text-sm text-[#F7F3EC] hover:bg-black disabled:opacity-60" data-testid="share-book-retry-btn">{trying ? "Trying…" : "Try again"}</button>
        <button type="button" onClick={() => setList(true)} className="rounded-full border border-[#C9BBA6] px-5 py-2 text-sm text-[#2B2620] hover:bg-white" data-testid="share-book-list-btn">See the list</button></div></div></main>;
  if (book && !list) return <main className="min-h-screen bg-[#EFE9DF] px-4 py-8 sm:px-10" data-testid="share-book">  {/* BOOK1: the read-only book */}
    <div className="mx-auto mb-6 flex max-w-5xl justify-center"><BrandLogo className="h-14" testid="share-book-brand-logo" /></div>  {/* REL3: the VV logo, as on the other share pages */}
    <BookReader book={book} img={big} himg={(h) => (h?.asset_id ? big(h.asset_id) : h?.img || null)} onList={() => setList(true)} />
    <Homes d={d} token={token} />
    <footer className="mx-auto mt-10 max-w-5xl text-center text-xs text-[#2B2620]/50">Private link · works until {new Date(d.expires_at).toLocaleDateString("en-IN", { day: "numeric", month: "long" })}</footer></main>;
  return <main className="min-h-screen bg-[#F6F1E8] px-5 py-10 sm:px-10" data-testid="share-page">
    <header className="mx-auto max-w-5xl space-y-2"><BrandLogo className="h-14" testid="share-page-brand-logo" /><p className="text-xs font-semibold uppercase tracking-[0.2em] text-[#8A6A3B]">VV Interio · for the {d.family}</p>
      <h1 className="font-serif text-4xl text-[#2B2620] sm:text-5xl" data-testid="share-title">Your saved designs</h1>
      {(book || bookErr) && <button type="button" onClick={() => { setList(false); if (!book) loadBook(); }} className="rounded-full border border-[#C9BBA6] px-4 py-1.5 text-sm text-[#2B2620] hover:bg-white" data-testid="share-book-view-btn">Book view</button>}
      <p className="text-[#2B2620]/65" data-testid="share-flat">{[d.project, d.flat, d.flat_type].filter(Boolean).join(" · ")}</p></header>
    <section className="mx-auto mt-8 max-w-5xl space-y-4"><h2 className="text-lg font-semibold text-[#2B2620]">Designs you loved</h2>
      {d.designs.length ? <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">{d.designs.map((x) => <Card key={x.id} src={img(token, x.image)} title={x.name} sub={`${x.level}${x.chosen ? " · your choice" : ""}`} testid={`share-design-${x.id}`}>
        {x.story && <p className="text-sm text-[#2B2620]/70">{x.story}</p>}
        {x.palette?.length > 0 && <div className="flex gap-1.5 pt-1">{x.palette.map((h) => <span key={h} className="h-5 w-5 rounded-full border border-black/5" style={{ background: h }} />)}</div>}</Card>)}</div>
        : <p className="text-[#2B2620]/60" data-testid="share-no-designs">No designs saved yet.</p>}</section>
    {d.hearts.length > 0 && <section className="mx-auto mt-10 max-w-5xl space-y-4"><h2 className="text-lg font-semibold text-[#2B2620]">Pictures you hearted</h2>
      <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">{d.hearts.map((h, i) => <Card key={i} src={img(token, h.image)} title={h.title ? h.title[0].toUpperCase() + h.title.slice(1) : "Inspiration"} testid={`share-heart-${i}`} />)}</div></section>}
    <Homes d={d} token={token} />
    <footer className="mx-auto mt-12 max-w-5xl text-xs text-[#2B2620]/50">Private link · works until {new Date(d.expires_at).toLocaleDateString("en-IN", { day: "numeric", month: "long" })}</footer>
  </main>;
}
