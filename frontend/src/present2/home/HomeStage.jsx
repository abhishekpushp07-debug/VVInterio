import { useCallback, useEffect, useRef, useState } from "react";
import { Info, Loader2, Maximize2, Minimize2, RefreshCw } from "lucide-react";
import { HOME_ALLOW, HOME_BLOCKED, HOME_SANDBOX, readMsg } from "../../home/vvConnect";
import { HomeHeart } from "./HomeHeart";
import { HomeZoom } from "./HomeZoom";
import { homeProblem } from "./problem";

const NOT_CONNECTED = "Not connected — ♥ will ask for a screenshot";

const SLOW_MS = 15000;

// HOME H1 REQ-3071/3072: "Home · <space> · <look>" once the site talks VV Connect, else just "Home"
const title = (st) => (st ? ["Home", st.space?.name, st.title].filter(Boolean).join(" · ") : "Home");

function Cover({ slow, onRetry, refId: r }) {
  return <div className="absolute inset-0 z-10 flex flex-col items-center justify-center gap-4 bg-[#F4EFE6]" data-testid={slow ? "home-slow" : "home-loading"}>
    {slow ? <><p className="font-serif text-2xl text-ink">Home is taking long to open</p>{r && <p className="-mt-2 text-xs text-ink/55" data-testid="home-slow-ref">Ref {r}</p>}
      <button type="button" onClick={onRetry} className="inline-flex min-h-[44px] items-center gap-2 rounded-full bg-ink px-5 text-sm font-semibold text-white transition-transform duration-150 hover:-translate-y-0.5 motion-reduce:transition-none focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#1C6E9E] focus-visible:ring-offset-2" data-testid="home-retry"><RefreshCw className="h-4 w-4" />Retry</button></>
      : <><Loader2 className="h-7 w-7 animate-spin text-ink/50 motion-reduce:animate-none" /><p className="text-sm text-ink/60">Opening Home…</p></>}
  </div>;
}

// HOME REQ-3108: Home is the whole page: one slim 48 px bar (chapter switch, title, Notes, ♥, full screen, staff) and the site edge to edge below it
// REQ-3096/3097: mounted from the moment the meeting opens and kept across chapters (hidden, never reloaded): one frame per meeting
export function HomeStage({ home, sid, openLink, active = true, lead = null, tail = null, onState = null }) {
  const tell = useRef(onState);
  tell.current = onState;
  const wrap = useRef(null);
  const frame = useRef(null);
  const [n, setN] = useState(0);
  const [loaded, setLoaded] = useState(false);
  const [slow, setSlow] = useState(false);
  const [st, setSt] = useState(null);
  const [full, setFull] = useState(false);
  const [slowRef, setSlowRef] = useState(null);
  const [online, setOnline] = useState(() => navigator.onLine !== false);
  const loadedNow = useRef(false);
  loadedNow.current = loaded;
  useEffect(() => { const on = () => { setOnline(true); if (!loadedNow.current) setN((x) => x + 1); }, off = () => setOnline(false);  // REQ-3103: back online → open again if it never opened
    window.addEventListener("online", on); window.addEventListener("offline", off);
    return () => { window.removeEventListener("online", on); window.removeEventListener("offline", off); }; }, []);
  useEffect(() => { setSlowRef(null); if (slow && !loaded && online) homeProblem(sid, "frame_timeout", home.url).then(setSlowRef); }, [slow]);  // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => { setLoaded(false); setSlow(false); const t = setTimeout(() => setSlow(true), SLOW_MS); return () => clearTimeout(t); }, [n, home.url]);
  const talks = useRef(false);  // the site has spoken VV Connect since this frame loaded
  const pending = useRef(home.connected ? openLink : null);
  const open = (l) => frame.current?.contentWindow?.postMessage({ vv: "home", v: 1, type: "open", link: l }, home.origin);
  useEffect(() => {  // REQ-3067: Open in Home on that design — sent to the kept frame (no reload)
    if (!openLink || !home.connected) return;
    if (talks.current) open(openLink); else pending.current = openLink;
  }, [openLink, home.connected]);  // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => {
    const on = (e) => { const m = readMsg(e, home.origin, frame.current); if (!m || m.type === "design") return;
      talks.current = true;
      if (pending.current) { open(pending.current); pending.current = null; }
      if (m.type === "state") { setSt(m); tell.current?.(m); } else setSt((x) => x || { space: null, title: null, link: null }); };
    window.addEventListener("message", on);
    return () => window.removeEventListener("message", on);
  }, [home.origin]);  // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => { if (!active && full) { if (document.fullscreenElement) document.exitFullscreen?.().catch(() => {}); setFull(false); } }, [active, full]);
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
  const retry = useCallback(() => { setSt(null); talks.current = false; setN((x) => x + 1); }, []);
  return <main ref={wrap} className={full ? "fixed inset-0 z-[150] flex flex-col bg-ink" : `flex h-[100dvh] w-full flex-col overflow-hidden bg-[#F4EFE6] ${active ? "" : "pointer-events-none invisible fixed inset-0 -z-10"}`}
    aria-hidden={active ? undefined : true} inert={!active} data-testid={active ? "chapter-home" : "chapter-home-standby"} data-active={active ? "true" : "false"}>
    <div className={`flex h-12 shrink-0 items-center gap-1.5 px-2 sm:gap-2 sm:px-3 ${full ? "text-white" : "border-b border-ink/10 bg-[#FBF8F3]"}`} data-testid="home-bar">
      {!full && active && lead}
      <span className="flex-1 sm:hidden" aria-hidden="true" />
      <h1 className={`min-w-0 flex-1 truncate font-serif text-base max-sm:sr-only sm:text-lg md:text-xl ${full ? "text-white" : "text-ink"}`} data-testid="home-title">{title(st)}</h1>
      {!full && active && tail}
      {sid && !home.connected && !home.blocked && <span className="inline-flex shrink-0 items-center gap-1.5 rounded-full bg-ink/5 px-2.5 py-1 text-xs font-medium text-ink/65" title={NOT_CONNECTED} data-testid="home-not-connected">
        <Info className="h-3.5 w-3.5" aria-hidden="true" /><span className="max-lg:sr-only">{NOT_CONNECTED}</span></span>}  {/* REQ-3104: staff only (the TV never mounts this stage) */}
      {sid && !home.blocked && <HomeZoom sid={sid} home={home} frame={frame} dark={full} />}
      {sid && !home.blocked && <HomeHeart sid={sid} home={home} st={st?.link ? st : null} frame={frame} dark={full} />}
      <button type="button" onClick={toggleFull} aria-label={full ? "Close full screen" : "Full screen"}
        className={`inline-flex h-10 shrink-0 items-center gap-2 rounded-full px-3 text-sm font-semibold transition-colors duration-150 motion-reduce:transition-none focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#1C6E9E] focus-visible:ring-offset-2 ${full ? "bg-white text-ink hover:bg-white/85" : "bg-white/70 text-ink ring-1 ring-ink/10 hover:bg-white"}`} data-testid={full ? "home-fullscreen-close" : "home-fullscreen"}>
        {full ? <Minimize2 className="h-4 w-4" /> : <Maximize2 className="h-4 w-4" />}<span className="max-lg:sr-only">{full ? "Close full screen" : "Full screen"}</span></button>
    </div>
    <div className="relative min-h-0 w-full flex-1" data-testid="home-stage" data-full={full ? "true" : "false"}>
      {home.blocked ? <div className="flex h-full flex-col items-center justify-center gap-3 px-6 text-center" data-testid="home-blocked">  {/* REQ-3102: staff only; the TV gets no Home */}
        <p className="max-w-xl font-serif text-2xl text-ink md:text-3xl">{HOME_BLOCKED}</p>
        <a href={home.url} target="_blank" rel="noopener noreferrer" className="text-sm font-semibold text-ink/70 underline underline-offset-4">Open the site in a new tab</a></div> : <>
      <iframe key={n} ref={frame} src={!home.connected && openLink ? openLink : home.url} title="Home" sandbox={HOME_SANDBOX} allow={HOME_ALLOW} referrerPolicy="no-referrer-when-downgrade"
        onLoad={() => { setLoaded(true); setSlow(false); }} className="block h-full w-full border-0" data-testid="home-frame" />
      {!loaded && online && <Cover slow={slow} onRetry={retry} refId={slowRef} />}</>}
      {!online && <div className="absolute inset-0 z-20 flex items-center justify-center bg-[#F4EFE6]/95 px-6 text-center" role="status" data-testid="home-offline"><p className="font-serif text-2xl text-ink">No internet — Home needs a connection</p></div>}
    </div>
  </main>;
}

export function NoHome() {
  return <main className="mx-auto mt-10 max-w-2xl space-y-3" data-testid="chapter-home-none"><h1 className="font-serif text-5xl text-ink">Home</h1>
    <p className="text-lg text-ink/65">This flat's model has no Home site yet. Add its link on the model page.</p></main>;
}
