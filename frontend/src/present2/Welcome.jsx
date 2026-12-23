import { useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { BrandLogo } from "../components/BrandLogo";
import { api } from "../lib/api";
import { Stage } from "./Stage";

/* PRE1 Welcome / Your home walkthrough: VV-hosted → in-app viewer, external → deep link; failure → hosted fallback → "Walkthrough unavailable — continue" */
export function Walkthrough({ w, view = "auto", mode, onMode, onNext, tv, testid = "p2-walk", sandbox, slot }) {
  const order = [view, w?.fallback && "fallback", "unavailable"].filter(Boolean);
  const [i, setI] = useState(0);
  const loaded = useRef(false);
  const [bar, setBar] = useState(null);  // LIVE3: "Not loading?" lives in the WalkBar above the embed, never on it
  useEffect(() => { setBar(slot ? document.getElementById(slot) : null); }, [slot]);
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
    {!tv && (bar ? createPortal(<button onClick={next} className="min-h-[36px] shrink-0 whitespace-nowrap rounded-full bg-white/10 px-3 text-[11px] font-semibold text-white/80 transition-colors hover:bg-white/20" data-testid={`${testid}-trouble`}>Not loading?</button>, bar)
      : <button onClick={next} className="absolute bottom-4 right-4 rounded-full bg-black/40 px-4 py-2 text-[11px] font-semibold text-white/80 backdrop-blur hover:bg-black/60" data-testid={`${testid}-trouble`}>Not loading?</button>)}
  </div>;
}

/* LIVE3: a slim bar above the walkthrough — VV logo at the left, the project · tower name beside it (one line, "…"), the full-screen button at its right.
   Nothing sits on the walkthrough itself, so its own logo, mode bar and 2D mini-plan stay fully visible. */
export function WalkBar({ project, tower, testid, children }) {
  return <div className="absolute inset-x-0 top-0 z-10 flex h-14 items-center gap-3 bg-ink pl-4 pr-44 text-white" data-testid={testid}>
    <BrandLogo variant="dark" className="h-9 w-auto shrink-0" testid={`${testid}-logo`} />
    <span className="min-w-0 truncate whitespace-nowrap" data-testid={`${testid}-name`}><span className="font-serif text-lg">{project || "Welcome"}</span>{tower && <span className="ml-2 text-sm text-white/75">· {tower}</span>}</span>
    <span id={`${testid}-slot`} className="ml-auto flex shrink-0 items-center gap-2">{children}</span>
  </div>;
}
export const WALK_BELOW_BAR = "absolute inset-x-0 bottom-0 top-14";

/* Welcome: project + tower names above the flat's walkthrough in Auto walk, full bleed */
export function Welcome({ sid, s, patch, onNext, fallback }) {
  const [d, setD] = useState(null);
  useEffect(() => { api.get(`/present2/${sid}/welcome`).then((r) => setD(r.data)).catch(() => setD({ walkthrough: null })); }, [sid]);
  if (!d) return null;
  if (!d.walkthrough) return fallback;  // no walkthrough anywhere → the existing welcome film stage
  return <main data-testid="p2-welcome"><Stage testid="p2-welcome-stage" fsAt="right-3 top-2.5">  {/* GAL2: the same full-bleed stage as Your home */}
    <WalkBar project={d.project} tower={d.tower} testid="p2-welcome-names" />
    <div className={WALK_BELOW_BAR}><Walkthrough w={d.walkthrough} view="auto" mode={s.walk} onMode={(m) => patch({ walk: m })} onNext={onNext} slot="p2-welcome-names-slot" /></div>
  </Stage></main>;
}
