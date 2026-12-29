import { useState } from "react";
import { Loader2, RefreshCw, ZoomIn } from "lucide-react";
import { api } from "../../lib/api";
import { useViewer } from "../../components/viewer/Viewer";
import { ask } from "./HomeHeart";
import { homeProblem, withRef } from "./problem";

const FAIL = "Couldn't open zoom — try again";

// HOME H4 REQ-3112–3118: Zoom = `capture` with no save → the shared viewer (pinch / wheel / ± / double tap / drag, up to 4×); the paired TV shows the same picture
export function HomeZoom({ sid, home, frame, dark }) {
  const { open } = useViewer();
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState(null);
  if (!home.connected) return null;
  const go = async () => {
    setBusy(true); setErr(null);
    try {
      const m = await ask(frame.current, home.origin);
      if (typeof m.picture !== "string" || !/^data:image\/(jpeg|png|webp);base64,/.test(m.picture)) throw new Error("bad picture");
      const caption = [m.space?.name, m.title].filter(Boolean).join(" · ") || "Home";
      open([{ src: m.picture, caption }], 0, { onClose: () => api.delete(`/home4/${sid}/zoom`).catch(() => {}) });
      api.put(`/home4/${sid}/zoom`, { picture: m.picture }).catch(() => {});  // memory only, for the TV
    } catch { setErr(withRef(FAIL, await homeProblem(sid, "zoom_failed", home.url))); } finally { setBusy(false); }
  };
  return <>
    {err && <span className={`inline-flex items-center gap-2 text-xs font-semibold ${dark ? "text-white" : "text-[#A2384B]"}`} role="alert" data-testid="home-zoom-error"><span className="max-w-[14rem] truncate max-sm:hidden" title={err}>{err}</span>
      <button type="button" onClick={go} aria-label={err} className="inline-flex min-h-[36px] items-center gap-1 rounded-full bg-white/80 px-3 text-ink" data-testid="home-zoom-retry"><RefreshCw className="h-3.5 w-3.5" />Retry</button></span>}
    <button type="button" onClick={go} disabled={busy} aria-label="Zoom — see this design bigger" aria-busy={busy}
      className={`inline-flex h-10 shrink-0 items-center gap-2 rounded-full px-3 text-sm font-semibold transition-colors duration-150 disabled:opacity-60 motion-reduce:transition-none focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#1C6E9E] focus-visible:ring-offset-2 ${dark ? "bg-white/15 text-white hover:bg-white/25" : "bg-white/70 text-ink ring-1 ring-ink/10 hover:bg-white"}`} data-testid="home-zoom">
      {busy ? <Loader2 className="h-4 w-4 animate-spin motion-reduce:animate-none" /> : <ZoomIn className="h-4 w-4" />}<span className="max-xl:sr-only">Zoom</span></button>
  </>;
}
