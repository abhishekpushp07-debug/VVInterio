import { useEffect, useRef, useState } from "react";
import { BrandLogo } from "../components/BrandLogo";
import { api } from "../lib/api";
import { Stage } from "./Stage";

/* PRE1 Welcome / Your home walkthrough: VV-hosted → in-app viewer, external → deep link; failure → hosted fallback → "Walkthrough unavailable — continue" */
export function Walkthrough({ w, view = "auto", mode, onMode, onNext, tv, testid = "p2-walk", sandbox }) {
  const order = [view, w?.fallback && "fallback", "unavailable"].filter(Boolean);
  const [i, setI] = useState(0);
  const loaded = useRef(false);
  const step = mode ? Math.max(0, order.indexOf(mode === "auto" || mode === "gallery" ? view : mode)) : i;
  const cur = order[step];
  const src = cur === "fallback" ? w.fallback : cur === view ? (view === "auto" ? w.auto : w.gallery) : null;
  useEffect(() => { loaded.current = false; if (!src || tv) return undefined; const t = setTimeout(() => { if (!loaded.current) next(); }, 20000); return () => clearTimeout(t); }, [src]);  // eslint-disable-line react-hooks/exhaustive-deps
  const next = () => { const n = Math.min(step + 1, order.length - 1); setI(n); onMode && onMode(order[n] === view ? view : order[n]); };
  if (!w) return null;
  if (!src) return <div className="grid h-full min-h-[50vh] place-items-center bg-ink text-center text-white" data-testid={`${testid}-unavailable`}>
    <div><p className="font-serif text-3xl">Walkthrough unavailable</p>{onNext && !tv && <button onClick={onNext} className="mt-6 rounded-full bg-white px-6 py-3 text-sm font-semibold text-ink" data-testid={`${testid}-continue`}>Continue</button>}</div></div>;
  return <div className="relative h-full w-full bg-ink">
    <iframe key={src} src={src} title="Walkthrough" allow="autoplay; fullscreen; xr-spatial-tracking; gyroscope; accelerometer" allowFullScreen sandbox={sandbox} onLoad={() => { loaded.current = true; }}
      onError={next} className="absolute inset-0 h-full w-full border-0" data-testid={`${testid}-frame`} data-kind={cur === "fallback" ? "fallback" : w.kind} />
    {!tv && <button onClick={next} className="absolute bottom-4 right-4 rounded-full bg-black/40 px-4 py-2 text-[11px] font-semibold text-white/80 backdrop-blur hover:bg-black/60" data-testid={`${testid}-trouble`}>Not loading?</button>}
  </div>;
}

/* Welcome: project + tower names over the flat's walkthrough in Auto walk, full bleed */
export function Welcome({ sid, s, patch, onNext, fallback }) {
  const [d, setD] = useState(null);
  useEffect(() => { api.get(`/present2/${sid}/welcome`).then((r) => setD(r.data)).catch(() => setD({ walkthrough: null })); }, [sid]);
  if (!d) return null;
  if (!d.walkthrough) return fallback;  // no walkthrough anywhere → the existing welcome film stage
  return <main data-testid="p2-welcome"><Stage testid="p2-welcome-stage">  {/* GAL2: the same full-bleed stage as Your home */}
    <Walkthrough w={d.walkthrough} view="auto" mode={s.walk} onMode={(m) => patch({ walk: m })} onNext={onNext} />
    <div className="pointer-events-none absolute left-6 top-6 rounded-full bg-black/35 px-4 py-2 text-white backdrop-blur" data-testid="p2-welcome-names">
      <span className="font-serif text-lg">{d.project || "Welcome"}</span>{d.tower && <span className="ml-2 text-sm text-white/75">· {d.tower}</span>}</div>
    <div className="pointer-events-none absolute right-6 top-6" data-testid="p2-welcome-logo"><BrandLogo variant="dark" className="h-24 sm:h-32" testid="welcome-logo" /></div>
  </Stage></main>;
}
