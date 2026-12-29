import { useCallback, useEffect, useLayoutEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { Loader2, Maximize2, Minimize2, RefreshCw } from "lucide-react";
import { HOME_ALLOW, HOME_SANDBOX, readMsg } from "../../home/vvConnect";
import { HomeHeart } from "./HomeHeart";

const SLOW_MS = 15000;

// HOME H1 REQ-3071/3072: "Home · <space> · <look>" once the site talks VV Connect, else just "Home"
const title = (st) => (st ? ["Home", st.space?.name, st.title].filter(Boolean).join(" · ") : "Home");

function useStageHeight(ref, full, gap) {
  const [h, setH] = useState(560);
  useLayoutEffect(() => {
    const fit = () => { const el = ref.current; if (!el) return; setH(Math.max(360, Math.floor(window.innerHeight - (el.getBoundingClientRect().top + window.scrollY) - gap))); };
    fit(); window.addEventListener("resize", fit);
    const t = setTimeout(fit, 300);  // the sticky header settles (chapter bar wraps below 1280)
    return () => { window.removeEventListener("resize", fit); clearTimeout(t); };
  }, [ref, full, gap]);
  return h;
}

function Cover({ slow, onRetry }) {
  return <div className="absolute inset-0 z-10 flex flex-col items-center justify-center gap-4 bg-[#F4EFE6]" data-testid={slow ? "home-slow" : "home-loading"}>
    {slow ? <><p className="font-serif text-2xl text-ink">Home is taking long to open</p>
      <button type="button" onClick={onRetry} className="inline-flex min-h-[44px] items-center gap-2 rounded-full bg-ink px-5 text-sm font-semibold text-white transition-transform duration-150 hover:-translate-y-0.5" data-testid="home-retry"><RefreshCw className="h-4 w-4" />Retry</button></>
      : <><Loader2 className="h-7 w-7 animate-spin text-ink/50" /><p className="text-sm text-ink/60">Opening Home…</p></>}
  </div>;
}

export function HomeStage({ home, fold = false, sid, openLink }) {
  const wrap = useRef(null);
  const frame = useRef(null);
  const [n, setN] = useState(0);
  const [loaded, setLoaded] = useState(false);
  const [slow, setSlow] = useState(false);
  const [st, setSt] = useState(null);
  const [full, setFull] = useState(false);
  const h = useStageHeight(wrap, full, fold ? 8 : 20);
  const slot = fold && !full ? document.getElementById("vv-meet-bar-slot") : null;  // REQ-3075: on a 1024 VV tablet the title row moves into the red bar
  useEffect(() => { setLoaded(false); setSlow(false); const t = setTimeout(() => setSlow(true), SLOW_MS); return () => clearTimeout(t); }, [n, home.url]);
  useEffect(() => {
    let opened = !openLink || !home.connected;
    const on = (e) => { const m = readMsg(e, home.origin, frame.current); if (!m || m.type === "design") return;
      if (!opened) { opened = true; frame.current?.contentWindow?.postMessage({ vv: "home", v: 1, type: "open", link: openLink }, home.origin); }  // REQ-3067: Open in Home on that design
      if (m.type === "state") setSt(m); else setSt((x) => x || { space: null, title: null, link: null }); };
    window.addEventListener("message", on);
    return () => window.removeEventListener("message", on);
  }, [home.origin, home.connected, openLink]);
  useEffect(() => {
    if (!full) return undefined;
    const k = (e) => { if (e.key === "Escape" && !document.fullscreenElement) { e.stopPropagation(); setFull(false); } };
    window.addEventListener("keydown", k, true);
    return () => window.removeEventListener("keydown", k, true);
  }, [full]);
  useEffect(() => {  // native full screen: the browser's own Esc works even while the site (a frame) has the keyboard
    const on = () => { if (!document.fullscreenElement) setFull(false); };
    document.addEventListener("fullscreenchange", on);
    return () => document.removeEventListener("fullscreenchange", on);
  }, []);
  const toggleFull = () => {
    if (full) { if (document.fullscreenElement) document.exitFullscreen?.().catch(() => {}); setFull(false); return; }
    setFull(true);
    wrap.current?.requestFullscreen?.().catch(() => {});  // iPhone Safari: no element full screen → the fixed overlay alone
  };
  const retry = useCallback(() => { setSt(null); setN((x) => x + 1); }, []);
  const bar = <div className={`flex min-h-[44px] shrink-0 items-center gap-3 ${full ? "px-4 py-2 text-white" : ""} ${slot ? "text-white" : ""}`}>
        <h1 className={`min-w-0 flex-1 truncate font-serif ${slot ? "text-lg text-white" : `text-2xl md:text-3xl ${full ? "text-white" : "text-ink"}`}`} data-testid="home-title">{title(st)}</h1>
        {sid && <HomeHeart sid={sid} home={home} st={st?.link ? st : null} frame={frame} dark={full || !!slot} />}
        <button type="button" onClick={toggleFull} aria-label={full ? "Close full screen" : "Full screen"}
          className={`inline-flex min-h-[44px] shrink-0 items-center gap-2 rounded-full px-4 text-sm font-semibold transition-colors duration-150 ${full ? "bg-white text-ink hover:bg-white/85" : slot ? "bg-white/15 text-white hover:bg-white/25" : "glass text-ink hover:bg-white/80"}`} data-testid={full ? "home-fullscreen-close" : "home-fullscreen"}>
          {full ? <Minimize2 className="h-4 w-4" /> : <Maximize2 className="h-4 w-4" />}<span className="max-sm:sr-only">{full ? "Close full screen" : "Full screen"}</span></button>
      </div>;
  return <main className={`mx-auto w-full max-w-[1800px] ${fold ? "mt-2" : "mt-5"}`} data-testid="chapter-home">
    <div ref={wrap} style={full ? undefined : { height: h }} className={full ? "fixed inset-0 z-[150] flex flex-col bg-ink" : `flex flex-col ${slot ? "" : "gap-3"}`} data-testid="home-stage" data-full={full ? "true" : "false"}>
      {slot ? createPortal(bar, slot) : bar}
      <div className={`relative min-h-0 flex-1 overflow-hidden bg-[#F4EFE6] ${full ? "" : "rounded-[26px] shadow-[0_18px_50px_-30px_rgba(40,30,20,.45)] ring-1 ring-ink/10"}`}>
        <iframe key={n} ref={frame} src={!home.connected && openLink ? openLink : home.url} title="Home" sandbox={HOME_SANDBOX} allow={HOME_ALLOW} referrerPolicy="no-referrer-when-downgrade"
          onLoad={() => { setLoaded(true); setSlow(false); }} className="block h-full w-full border-0" data-testid="home-frame" />
        {!loaded && <Cover slow={slow} onRetry={retry} />}
      </div>
    </div>
  </main>;
}

export function NoHome() {
  return <main className="mx-auto mt-10 max-w-2xl space-y-3" data-testid="chapter-home-none"><h1 className="font-serif text-5xl text-ink">Home</h1>
    <p className="text-lg text-ink/65">This flat's model has no Home site yet. Add its link on the model page.</p></main>;
}
