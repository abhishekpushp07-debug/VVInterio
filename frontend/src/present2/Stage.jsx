import { useEffect, useRef, useState } from "react";
import { Maximize2, Minimize2 } from "lucide-react";

/* GAL2 stage — one immersive frame for the Welcome walkthrough and Your home (photos or embed): edge to edge (100vw),
   the whole viewport below the meeting bar, no card frame. "Full screen" (or F) → browser fullscreen on this element; Esc exits. */
const barHeight = () => document.querySelector("[data-testid=present-header]")?.getBoundingClientRect().height || 0;

export function useFullscreen(ref) {
  const [on, setOn] = useState(false);
  useEffect(() => {
    const sync = () => setOn(document.fullscreenElement === ref.current);
    document.addEventListener("fullscreenchange", sync);
    return () => document.removeEventListener("fullscreenchange", sync);
  }, [ref]);
  const toggle = () => (document.fullscreenElement ? document.exitFullscreen() : ref.current?.requestFullscreen?.())?.catch?.(() => {});
  return { on, toggle };
}

export function Stage({ children, testid, full = true, className = "", fsAt = "right-4 top-4" }) {
  const ref = useRef(null);
  const [bar, setBar] = useState(barHeight());
  const fs = useFullscreen(ref);
  useEffect(() => {
    const fit = () => setBar(barHeight());
    fit();
    window.addEventListener("resize", fit);
    if (window.innerWidth >= 768 && ref.current) window.scrollTo({ top: Math.max(0, ref.current.getBoundingClientRect().top + window.scrollY - barHeight()) });
    return () => window.removeEventListener("resize", fit);
  }, []);
  useEffect(() => {
    if (!full) return undefined;
    const key = (e) => {
      if (e.target.closest?.("input,textarea,select,[contenteditable=true]") || document.querySelector("[data-testid=heart-sheet]")) return;
      if (e.key === "f" || e.key === "F") { e.preventDefault(); fs.toggle(); }
    };
    window.addEventListener("keydown", key);
    return () => window.removeEventListener("keydown", key);
  }, [full, fs]);
  return <div ref={ref} className={`relative left-1/2 w-screen max-w-none -translate-x-1/2 overflow-hidden bg-black ${className}`}
    style={{ height: fs.on ? "100vh" : `max(420px, calc(100vh - ${bar}px))` }} data-testid={testid} data-fullscreen={fs.on ? "on" : "off"}>
    {children}
    {full && <button type="button" onClick={fs.toggle} onPointerDown={(e) => e.stopPropagation()} onPointerUp={(e) => e.stopPropagation()}
      className={`absolute ${fsAt} z-20 flex items-center gap-2 rounded-full bg-black/50 px-4 py-2 text-xs font-semibold text-white backdrop-blur transition-colors hover:bg-black/70`}
      data-testid={`${testid}-fullscreen`}>{fs.on ? <Minimize2 className="h-3.5 w-3.5" /> : <Maximize2 className="h-3.5 w-3.5" />}{fs.on ? "Exit full screen" : "Full screen"}</button>}
  </div>;
}
