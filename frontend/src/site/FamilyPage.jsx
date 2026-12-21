import { BASE as API_BASE } from "../lib/api";
import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { CalendarCheck2, FileText, Heart, PlayCircle } from "lucide-react";
import { pget } from "./SiteShell";
import { Eyebrow, H1, H2 } from "./Home";
import { PublicFilm } from "./Flat";
import { OfferCountdown } from "../pages/p10_3/Offers";

const BASE = API_BASE;

export default function FamilyPage() {
  const { token } = useParams();
  const [d, setD] = useState(null);
  const [err, setErr] = useState("");
  const [film, setFilm] = useState(false);
  useEffect(() => { pget(`/public/microsite/${token}`).then(setD).catch((e) => setErr(e.message || "This page has expired")); }, [token]);
  useEffect(() => { const m = document.createElement("meta"); m.name = "robots"; m.content = "noindex, nofollow"; document.head.appendChild(m); return () => m.remove(); }, []);
  if (err) return <div className="mx-auto max-w-3xl px-4 py-16"><p className="glass rounded-[28px] p-6 font-serif text-2xl text-[#6B1F2A]" role="alert" data-testid="family-page-gone">{err}</p></div>;
  if (!d) return <div className="mx-auto max-w-5xl px-4 py-16"><div className="h-64 animate-pulse rounded-3xl bg-white/60" /></div>;
  return (
    <div className="mx-auto max-w-5xl space-y-10 px-4 py-12 sm:px-6" data-testid="family-page">
      <div><Eyebrow>{[d.society, d.flat].filter(Boolean).join(" · ") || "VV Interio"}</Eyebrow><div className="mt-3"><H1 testid="family-page-title">Namaste {d.name}</H1></div>
        <p className="mt-3 text-ink/70">Your private VV Interio page{d.look?.theme ? ` — your ${d.look.theme} look` : ""}. Link valid till {d.expires_label}.</p></div>
      <OfferCountdown offer={d.offer} testid="family-page-offer" />
      <div className="grid gap-4 sm:grid-cols-2">
        {d.film_pid && <button type="button" onClick={() => setFilm(true)} className="glass flex min-h-[72px] items-center gap-3 rounded-[24px] p-5 text-left font-semibold" data-testid="family-page-film"><PlayCircle className="h-6 w-6 text-[#6B1F2A]" />Watch your look film</button>}
        {d.selection_ref && <a href={`${BASE}/api/public/microsite/${token}/pdf`} target="_blank" rel="noopener noreferrer" className="glass flex min-h-[72px] items-center gap-3 rounded-[24px] p-5 font-semibold" data-testid="family-page-pdf"><FileText className="h-6 w-6 text-[#17628D]" />Selection {d.selection_ref} (PDF)</a>}
        <Link to={d.book_url} className="flex min-h-[72px] items-center gap-3 rounded-[24px] bg-[#6B1F2A] p-5 font-semibold text-white" data-testid="family-page-book"><CalendarCheck2 className="h-6 w-6" />Book your next step</Link>
      </div>
      {!!d.favourites.length && <section data-testid="family-page-favourites"><H2>Your favourites</H2>
        <ul className="mt-4 grid gap-2 sm:grid-cols-2">{d.favourites.map((x, i) => <li key={i} className="flex items-center gap-2 rounded-2xl bg-white/80 px-4 py-3"><Heart className="h-4 w-4 text-[#6B1F2A]" />{x.name}</li>)}</ul></section>}
      {film && <PublicFilm pid={d.film_pid} onClose={() => setFilm(false)} />}
    </div>
  );
}
