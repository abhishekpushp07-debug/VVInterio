import { BrandLogo } from "../../components/BrandLogo";
import { useEffect, useState } from "react";
import { Link, Outlet, useParams } from "react-router-dom";
import { ArrowUpRight, Download } from "lucide-react";
import { api, BASE, errMsg } from "../../lib/api";
import { FLOWS, publicImg } from "../../lib/calc";
import { ResultView } from "../../components/calc/Results";
import { Chip, QuietButton } from "../../components/glass";

export function PublicShell() {
  return (
    <div className="min-h-screen bg-paper text-ink" data-testid="public-shell">
      <header className="sticky top-0 z-30 border-b border-sand/70 bg-paper/80 backdrop-blur-xl">
        <div className="mx-auto flex h-16 max-w-[1400px] items-center justify-between gap-4 px-5 sm:px-8">
          <Link to="/price-calculator" className="font-serif text-[26px] font-medium tracking-tight text-forest" data-testid="public-wordmark">VV Interio</Link>
          <nav className="flex items-center gap-1 text-sm font-semibold text-forest/70">
            <Link to="/price-calculator" className="flex min-h-[44px] items-center rounded-xl px-3 hover:bg-white/70" data-testid="public-nav-calculator">Price calculator</Link>
          </nav>
        </div>
      </header>
      <main className="mx-auto max-w-[1400px] px-5 pb-24 pt-10 sm:px-8 sm:pt-14"><Outlet /></main>
      <footer className="border-t border-sand/70 py-10 text-center text-xs text-ink/45">VV Interio · Interior design studio · Indicative estimates only</footer>
    </div>
  );
}

export function Hub({ staff = false }) {
  const [hub, setHub] = useState(null);
  useEffect(() => { api.get("/public/hub", { withCredentials: false }).then((r) => setHub(r.data)); }, []);
  const base = staff ? "/calculator" : "/price-calculator";
  return (
    <div className="space-y-14" data-testid="calculator-hub">
      <div className="grid gap-8 lg:grid-cols-[1.1fr_1fr] lg:items-end">
        <div>
          <div className="eyebrow mb-4">Price calculator</div>
          <h1 className="font-serif text-4xl font-medium leading-[1.02] tracking-tight text-forest sm:text-5xl lg:text-6xl">What will your interiors cost?<br /><span className="italic text-brass">See all three levels at once.</span></h1>
        </div>
        <p className="max-w-xl text-base leading-relaxed text-ink/65">Minimal · Essentials, Modern · Premium and Luxe · Luxury side by side, with a transparent line-by-line breakdown. No phone number needed to see your estimate — save it, share it, or print it.</p>
      </div>
      <div className="grid gap-5 md:grid-cols-2 xl:grid-cols-6">
        {(hub?.flows || Object.keys(FLOWS).map((f) => ({ flow: f, name: FLOWS[f].name }))).map((x, i) => (
          <Link key={x.flow} to={`${base}/${FLOWS[x.flow].path}`} data-testid={`hub-card-${x.flow}`}
            className={`group relative flex min-h-[320px] flex-col justify-end overflow-hidden rounded-[32px] bg-forest text-paper shadow-[0_18px_50px_rgba(31,42,55,0.18)] transition-transform duration-300 hover:-translate-y-1 ${i < 2 ? "xl:col-span-3 xl:min-h-[420px]" : "xl:col-span-2"}`}>
            {x.photo && <img src={publicImg(x.photo.url)} alt={x.photo.alt} className="absolute inset-0 h-full w-full object-cover opacity-80 transition-[transform,opacity] duration-700 group-hover:scale-[1.03] group-hover:opacity-90" loading={i < 2 ? "eager" : "lazy"} />}
            <div className="absolute inset-0 bg-gradient-to-t from-[#17202B] via-[#17202B]/40 to-transparent" />
            {x.photo && <span className="absolute left-4 top-4 rounded-full bg-white/80 px-2.5 py-1 text-[10px] font-semibold text-forest backdrop-blur" data-testid={`hub-photo-label-${x.flow}`}>{x.photo.label}</span>}
            <div className="relative space-y-2 p-7">
              <div className="flex items-center justify-between"><h2 className="font-serif text-3xl sm:text-4xl">{x.name}</h2><ArrowUpRight className="h-6 w-6 transition-transform group-hover:-translate-y-1 group-hover:translate-x-1" /></div>
              <p className="max-w-sm text-sm text-paper/75">{FLOWS[x.flow].blurb}</p>
            </div>
          </Link>))}
      </div>
      <p className="rounded-2xl border border-brass/25 bg-brass-tint px-4 py-3 text-sm font-semibold text-brass" data-testid="hub-disclaimer">Indicative estimate — not a quotation. Final price after site measurement.</p>
    </div>
  );
}

const flat = (o, p = "") => Object.entries(o || {}).flatMap(([k, v]) => (v && typeof v === "object" ? flat(v, `${p}${k} `) : v === "" || v === false || v === 0 || v == null ? [] : [[`${p}${k}`.replace(/_/g, " "), v === true ? "Yes" : String(v)]]));

export function SharedEstimate() {
  const { token } = useParams();
  const [e, setE] = useState(null);
  const [error, setError] = useState("");
  useEffect(() => { api.get(`/public/estimates/${token}`, { withCredentials: false }).then((r) => setE(r.data)).catch((x) => setError(errMsg(x, "This estimate link is not available"))); }, [token]);
  if (error) return <div className="mx-auto max-w-xl py-24 text-center" data-testid="estimate-unavailable"><h1 className="font-serif text-4xl text-forest">{error}</h1><Link to="/price-calculator" className="mt-6 inline-block font-semibold text-brass underline">Start a new estimate</Link></div>;
  if (!e) return <div className="h-96 animate-pulse rounded-[30px] bg-paper-2" />;
  return (
    <div className="space-y-10" data-testid="shared-estimate">
      <BrandLogo className="h-12" testid="shared-estimate-brand-logo" />
      <div className="flex flex-wrap items-end justify-between gap-6">
        <div><div className="eyebrow mb-3">Saved estimate</div><h1 className="font-serif text-4xl font-medium text-forest sm:text-5xl lg:text-6xl">{e.flow_name}</h1>
          <div className="mt-4 flex flex-wrap gap-2"><Chip tone="forest" data-testid="shared-ref">{e.ref}</Chip><Chip tone="line" data-testid="shared-rate-version">Rate book v{e.rate_version}</Chip><Chip tone="soft">{e.created_label}</Chip><Chip tone="soft">{e.result.city.name} · contingency {e.result.contingency_pct}% · GST {e.result.gst ? "included" : "not included"}</Chip></div></div>
        <div className="flex flex-wrap gap-2"><Link to={`/book-visit?estimate=${encodeURIComponent(e.token)}`} className="inline-flex min-h-[44px] items-center rounded-full bg-[#6B1F2A] px-5 text-sm font-semibold text-white" data-testid="shared-book-visit-btn">Book a visit</Link>
          <QuietButton onClick={() => window.open(`${BASE}/api/public/estimates/${e.token}/pdf`, "_blank")} data-testid="shared-pdf-btn"><Download className="h-4 w-4" /> Download PDF</QuietButton></div>
      </div>
      <details className="glass rounded-2xl px-5 py-3 text-sm" data-testid="shared-inputs"><summary className="min-h-[36px] cursor-pointer font-semibold text-forest">Inputs used</summary><dl className="mt-3 grid gap-x-6 gap-y-1 sm:grid-cols-2 lg:grid-cols-3">{flat(e.inputs).map(([k, v]) => <div key={k} className="flex justify-between gap-3 border-b border-sand/60 py-1"><dt className="capitalize text-ink/55">{k}</dt><dd className="font-mono text-forest" data-testid={`shared-input-${k.replace(/[^a-z0-9]+/gi, "-")}`}>{v}</dd></div>)}</dl></details>
      <ResultView result={e.result} readOnly />
    </div>
  );
}
