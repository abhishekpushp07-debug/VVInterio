import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { Maximize2 } from "lucide-react";
import { BrandLogo } from "../components/BrandLogo";

// TOUR1 REQ-1112: while the media base is empty and the Owner set a Hosted tour link, /experience/marine embeds that tour (FM1 frame rules)
export const VIEWS = [["pano", "360° tour", "?view=pano"], ["guided", "Guided walk", "?view=walk&auto=1"], ["walk", "Free walk", "?view=walk"],
  ["plan", "Measured plan", "?view=plan"], ["planner", "Furniture planner", "?view=plan&edit=1"], ["model", "3D cutaway", "?view=model"],
  ["gallery", "Room gallery", "?view=gallery"], ["film", "Walkthrough film", "?view=video"], ["downloads", "Downloads", "download.html"]];
const SANDBOX = "allow-scripts allow-same-origin allow-downloads"; // never allow-popups / allow-top-navigation
const ALLOW = "fullscreen; gyroscope; accelerometer; xr-spatial-tracking; autoplay";

const viewUrl = (root, q) => new URL(q, root.endsWith("/") || root.includes("?") ? root : `${root}/`).href;

export default function HostedTour({ url }) {
  const [sp, setSp] = useSearchParams();
  const cur = VIEWS.find((v) => v[0] === sp.get("view")) || VIEWS[0];
  const src = viewUrl(url, cur[2]);
  const [loaded, setLoaded] = useState(false);
  const [slow, setSlow] = useState(false);
  useEffect(() => { setLoaded(false); setSlow(false); const t = setTimeout(() => setSlow(true), 12000); return () => clearTimeout(t); }, [src]);
  useEffect(() => { const old = document.title; document.title = `${cur[1]} · Marine | VV Interio`; return () => { document.title = old; }; }, [cur]);
  return <div className="flex h-[100dvh] flex-col bg-[#FBF8F3] text-[#282321]" data-testid="hosted-tour">
    <header className="flex items-center justify-between gap-3 px-4 py-2 sm:px-6">
      <a href="/" className="flex min-h-[44px] min-w-0 items-center gap-3" data-testid="hosted-tour-home"><BrandLogo className="h-8 shrink-0" testid="hosted-tour-brand" />
        <span className="truncate font-serif text-lg sm:text-xl">Marine · 2 BHK</span></a>
      <a href={src} target="_blank" rel="noopener noreferrer" className="inline-flex min-h-[44px] shrink-0 items-center gap-2 rounded-full bg-white/80 px-4 text-sm font-semibold shadow-sm" data-testid="hosted-tour-open">
        <Maximize2 className="h-4 w-4" /><span className="hidden sm:inline">Open full screen</span></a>
    </header>
    <nav className="flex flex-wrap gap-1.5 px-3 pb-2 sm:gap-2 sm:px-6" aria-label="Marine views" data-testid="hosted-tour-views">
      {VIEWS.map(([k, label]) => <button key={k} type="button" onClick={() => setSp({ view: k }, { replace: true })} aria-pressed={cur[0] === k}
        className={`min-h-[44px] whitespace-nowrap rounded-full px-3 text-[13px] font-semibold transition-colors sm:px-4 sm:text-sm ${cur[0] === k ? "bg-[#1C6E9E] text-white" : "bg-white/80 text-[#282321]"}`}
        data-testid={`hosted-tour-view-${k}`}>{label}</button>)}
    </nav>
    <main className="relative min-h-0 flex-1 px-2 pb-2 sm:px-4 sm:pb-4">
      <iframe key={src} src={src} title={`Marine · ${cur[1]}`} sandbox={SANDBOX} allow={ALLOW} allowFullScreen referrerPolicy="no-referrer"
        onLoad={() => setLoaded(true)} className="h-full w-full rounded-[22px] border-0 bg-[#F1EBE3]" data-testid="hosted-tour-frame" />
      {slow && !loaded && <div className="absolute inset-0 flex items-center justify-center p-6" data-testid="hosted-tour-fallback">
        <div className="max-w-md space-y-3 rounded-[26px] bg-white/90 p-6 text-center shadow-lg"><div className="font-serif text-2xl">Taking a while to load</div>
          <p className="text-sm text-[#5c524b]">Open the tour full screen to walk through.</p>
          <a href={src} target="_blank" rel="noopener noreferrer" className="inline-flex min-h-[44px] items-center gap-2 rounded-full bg-[#1C6E9E] px-5 text-sm font-semibold text-white" data-testid="hosted-tour-fallback-open"><Maximize2 className="h-4 w-4" />Open full screen</a></div></div>}
    </main>
  </div>;
}
