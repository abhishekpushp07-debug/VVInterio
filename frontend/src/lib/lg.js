import { useEffect, useRef } from "react";
import { cn } from "./utils";

// LG.04 + LG.05: capability detection, liquid motion engine (stretch → lens → settle), reduced-motion = instant.
const root = () => document.documentElement;

export function lgDetect() {
  const q = new URLSearchParams(window.location.search).get("lg"); // proof overrides: ?lg=solid | norefract | still
  const ua = navigator.userAgentData?.brands?.some((b) => /Chromium|Google Chrome|Microsoft Edge/.test(b.brand));
  const strong = (navigator.hardwareConcurrency || 2) >= 4 && !(navigator.connection && navigator.connection.saveData);
  const lessGlass = window.matchMedia("(prefers-reduced-transparency: reduce)").matches;
  const r = root().classList;
  r.toggle("lg-solid", q === "solid");
  r.toggle("lg-still", q === "still");
  r.toggle("lg-refract", !!ua && strong && !lessGlass && q !== "solid" && q !== "norefract");
  return { refract: r.contains("lg-refract"), solid: r.contains("lg-solid") || lessGlass, still: lgStill() };
}

export const lgStill = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches || root().classList.contains("lg-still");

export function liquidMove(el, dir = 1) {
  if (!el || lgStill() || !el.animate) return;
  const lens = "0 0 0 1px rgba(216,194,154,.9), 0 0 14px rgba(216,194,154,.55)";
  el.animate([
    { transform: "scale(1,1)" },
    { transform: `scale(1.32,.8) translateX(${dir * 2}px)`, offset: 0.28 },
    { transform: "scale(.74,.74)", boxShadow: lens, offset: 0.56 },
    { transform: "scale(1.07,.95)", offset: 0.8 },
    { transform: "scale(1,1)" },
  ], { duration: 400, easing: "cubic-bezier(.3,.7,.4,1)" });
  const host = el.closest(".lg-glint") || el;
  host.classList.remove("lg-glint-run"); void host.offsetWidth; host.classList.add("lg-glint-run");
  setTimeout(() => host.classList.remove("lg-glint-run"), 950);
}

// Runs liquidMove on `ref` whenever `value` changes (not on first render).
export function useLiquid(value, dir = 1) {
  const ref = useRef(null);
  const first = useRef(true);
  useEffect(() => {
    if (first.current) { first.current = false; return; }
    liquidMove(ref.current, dir);
  }, [value]); // eslint-disable-line react-hooks/exhaustive-deps
  return ref;
}

export const GlintRing = () => <span aria-hidden className="lg-glint-ring" />;

// SVG lens used by html.lg-refract .lg-refract (Chromium backdrop-filter: url()).
export const LgDefs = () => (
  <svg aria-hidden width="0" height="0" style={{ position: "absolute" }} focusable="false">
    <filter id="lg-lens" x="0" y="0" width="100%" height="100%" colorInterpolationFilters="sRGB">
      <feTurbulence type="fractalNoise" baseFrequency="0.008 0.012" numOctaves="1" seed="3" result="n" />
      <feGaussianBlur in="n" stdDeviation="2" result="nb" />
      <feDisplacementMap in="SourceGraphic" in2="nb" scale="18" xChannelSelector="R" yChannelSelector="G" />
    </filter>
  </svg>
);

export const lgGlass = (t = 2, className) => cn("lg-glass", `lg-t${t}`, className);

// LG.23 smoothness: pause the background light sweep during any interaction (it would re-blur every glass layer each frame)
export function lgBusyWhileInteracting() {
  let t;
  const busy = () => { root().classList.add("lg-busy"); clearTimeout(t); t = setTimeout(() => root().classList.remove("lg-busy"), 1800); };
  ["pointerdown", "keydown", "wheel", "touchstart", "scroll"].forEach((e) => window.addEventListener(e, busy, { passive: true, capture: true }));
}

// LG.21 per-area silk tint: <html data-area="…"> drives --lg-area-tint (lg.css)
export function useArea(area) {
  useEffect(() => { if (area) root().dataset.area = area; }, [area]);
}

// public-page speed: the silk picture loads after first paint (FCP is the pearl + tint gradient only)
export function lgSilkAfterPaint(src) {
  const go = () => { const i = new Image(); i.onload = () => { root().style.setProperty("--lg-silk", `url("${src}")`); root().classList.add("lg-silk-on"); }; i.src = src; };
  const idle = () => ("requestIdleCallback" in window ? window.requestIdleCallback(go, { timeout: 1200 }) : setTimeout(go, 200));
  if (document.readyState === "complete") requestAnimationFrame(idle);
  else window.addEventListener("load", () => requestAnimationFrame(idle), { once: true });
}
