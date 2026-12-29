import { useEffect, useRef } from "react";
import { BASE } from "../../lib/api";
import { HOME_ALLOW, HOME_SANDBOX, readMsg } from "../../home/vvConnect";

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
      if (m.type === "state") seen.current = m.link;
      ready.current = true; push.current(); };
    window.addEventListener("message", on);
    return () => window.removeEventListener("message", on);
  }, [h.origin]);
  useEffect(() => { push.current(); }, [h.link]);
  return <div className="fixed inset-0 z-20 bg-[#F4EFE6]" data-testid="tv-home-site" data-link={h.link || ""}>
    <iframe ref={frame} src={shown.current} title="Home" sandbox={HOME_SANDBOX} allow={HOME_ALLOW} referrerPolicy="no-referrer-when-downgrade" tabIndex={-1}
      className="pointer-events-none block h-full w-full border-0" data-testid="tv-home-frame" />
    {h.zoom && <div className="fixed inset-0 z-30 flex items-center justify-center bg-[#FBF8F3] p-[3vh]" data-testid="tv-home-zoom">  {/* REQ-3117: the presenter's Zoom picture (zoom level isn't synced) */}
      <img src={`${BASE}/api/public/tv/home-zoom?token=${encodeURIComponent(token)}&at=${encodeURIComponent(h.zoom.at)}`} alt="Home design, bigger" className="max-h-full max-w-full rounded-2xl object-contain shadow-[0_30px_80px_rgba(31,42,55,0.18)]" data-testid="tv-home-zoom-image" /></div>}
  </div>;
}
