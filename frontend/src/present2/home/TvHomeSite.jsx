import { useEffect, useRef, useState } from "react";
import { BrandMark } from "../../components/BrandLogo";
import "../../pages/vv/vv.css";
import { BASE } from "../../lib/api";
import { HOME_ALLOW, HOME_SANDBOX, has, readMsg, themeFor } from "../../home/vvConnect";

const hashOf = (l) => (l || "").split("#")[1] || "";

// HOME H4 REQ-3094/3095/3070: the TV shows the presenter's Home design full screen — the site only (its own buttons hide when framed), no ♥, notes or staff controls
export function TvHomeSite({ h, token }) {
  const frame = useRef(null);
  const ready = useRef(false);
  const shown = useRef(h.link || h.url);
  const seen = useRef("");
  const want = useRef(h.link);
  want.current = h.link;
  const push = useRef(() => {});
  const [rdy, setRdy] = useState(null);
  const [space, setSpace] = useState(null);
  push.current = () => {
    const w = want.current;
    if (!w || w === shown.current || !frame.current) return;
    shown.current = w;
    if (!(h.connected && ready.current)) { ready.current = false; frame.current.src = w; return; }
    frame.current.contentWindow?.postMessage({ vv: "home", v: 1, type: "open", link: w }, h.origin);
    setTimeout(() => { if (shown.current === w && hashOf(seen.current) !== hashOf(w) && frame.current) { ready.current = false; frame.current.src = w; } }, 1500);  // the site didn't follow `open` → load the link
  };
  useEffect(() => {
    const on = (e) => { const m = readMsg(e, h.origin, frame.current); if (!m) return;
      if (m.type === "state") { seen.current = m.link; setSpace(m.space?.id || null); }
      if (m.type === "ready") { setRdy(m); if (has(m, "theme")) frame.current?.contentWindow?.postMessage({ vv: "home", v: 1, type: "theme", theme: themeFor(frame.current) }, h.origin); }  // REQ-3128: the themed site
      ready.current = true; push.current(); };
    window.addEventListener("message", on);
    return () => window.removeEventListener("message", on);
  }, [h.origin]);
  useEffect(() => { push.current(); }, [h.link]);
  const tabs = has(rdy, "open-space") ? rdy.spaces : [];
  return <div className="vv fixed inset-0 z-20 flex flex-col bg-paper" data-testid="tv-home-site" data-link={h.link || ""}>
    <header className="flex h-[9vh] min-h-[64px] shrink-0 items-center gap-[3vw] border-b border-ink/10 px-[4vw]" data-testid="tv-home-bar">  {/* REQ-3128: our TV chrome + read-only room tabs */}
      <BrandMark className="h-[5vh] w-[5vh]" /><span className="font-serif text-[3.2vh] text-ink">Home</span>
      {tabs.length > 0 && <nav className="flex min-w-0 flex-1 gap-[2.4vw] self-stretch overflow-hidden" aria-label="Rooms" data-testid="tv-home-tabs">{tabs.map((x) => <span key={x.id}
        className={`-mb-px flex items-center whitespace-nowrap border-b-[3px] text-[2.1vh] font-semibold ${space === x.id ? "border-[var(--vv-red)] text-ink" : "border-transparent text-ink/45"}`} data-testid={`tv-home-tab-${x.id}`} data-active={space === x.id ? "true" : "false"}>{x.name}</span>)}</nav>}
    </header>
    <div className="relative min-h-0 flex-1">
    <iframe ref={frame} src={shown.current} title="Home" sandbox={HOME_SANDBOX} allow={HOME_ALLOW} referrerPolicy="no-referrer-when-downgrade" tabIndex={-1}
      className="pointer-events-none block h-full w-full border-0" data-testid="tv-home-frame" /></div>
    {h.zoom && <div className="fixed inset-0 z-30 flex items-center justify-center bg-[#FBF8F3] p-[3vh]" data-testid="tv-home-zoom">  {/* REQ-3117: the presenter's Zoom picture (zoom level isn't synced) */}
      <img src={`${BASE}/api/public/tv/home-zoom?token=${encodeURIComponent(token)}&at=${encodeURIComponent(h.zoom.at)}`} alt="Home design, bigger" className="max-h-full max-w-full rounded-2xl object-contain shadow-[0_30px_80px_rgba(31,42,55,0.18)]" data-testid="tv-home-zoom-image" /></div>}
  </div>;
}
