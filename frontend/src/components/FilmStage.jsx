import { useEffect, useMemo, useRef, useState } from "react";
import { BrandLogo } from "./BrandLogo";
import { BASE, media } from "../lib/api";

// ID3.13: s.live = a design picture shown live (Unsplash hotlink or the gated public picture route) — never baked into the MP4
const liveSrc = (l) => (l.src.startsWith("/api/") ? `${BASE}${l.src}` : l.src);

const XF = 0.8;
export const timeline = (m) => { let t = 0; const st = m.slides.map((s) => { const a = t; t += s.dur - XF; return a; }); return { starts: st, total: m.total_s }; };
export const idxAt = (starts, t) => Math.max(0, starts.reduce((k, s, i) => (s <= t ? i : k), 0));
const reduced = () => typeof window !== "undefined" && window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;

function Panel({ s, full, pref }) {
  if (s.kind === "end") return <div className="absolute inset-0 flex flex-col items-center justify-center gap-[2.5cqw] bg-[#F8F3EA]">
    <BrandLogo className="h-[13cqw] w-auto" testid="film-end-logo" /><span className="h-px w-[5cqw] bg-[#B08D57]" /><p className="font-sans text-[max(10px,1.7cqw)] text-[#6E6058]" data-testid="film-end-sub">{s.sub}</p></div>;
  return <div ref={pref} style={{ willChange: "opacity" }} className={`absolute right-0 top-0 flex h-full flex-col justify-center gap-[0.8cqw] ${full ? "w-full items-center px-[8cqw] text-center" : "w-[30%] pr-[3cqw]"}`}>
    <span className="h-[2px] w-[4cqw] bg-[#B08D57]" />
    {s.eyebrow && <p className="font-sans text-[max(9px,1.15cqw)] font-semibold uppercase tracking-[0.18em] text-[#86693C]">{s.eyebrow}</p>}
    <h3 className="font-serif text-[4.6cqw] leading-[1.02] text-[#6B1F2A]" data-testid={`film-title-${s.kind}`}>{s.title}</h3>
    {s.kind === "room" && s.caption?.includes("·") && <p className="font-sans text-[max(11px,2cqw)] font-semibold text-ink" data-testid="film-room-size">{s.caption.split("·")[1].trim()}</p>}
    {s.kind === "palette" && <div className="mt-[1cqw] grid w-fit grid-cols-3 gap-[1.2cqw]" data-testid="film-palette">{s.colors.map((c) => <span key={c} className="h-[5.2cqw] w-[5.2cqw] rounded-full border-[3px] border-[#E6DED2]" style={{ background: c }} />)}</div>}
    {s.sub && <p className="font-sans text-[max(10px,1.6cqw)] text-[#6E6058]">{s.sub}</p>}
  </div>;
}

function Shot({ s, src, layer, imgRef, textRef }) {
  const im = s.live || s.image;
  const credit = s.live?.credit || s.credit;
  return <div ref={layer} className="absolute inset-0 bg-[#F8F3EA]" style={{ opacity: 0, willChange: "opacity" }} data-testid={`film-slide-${s.kind}`}>
    {im && <div className="absolute left-[2%] top-[3.7%] flex h-[92.6%] w-[65.6%] items-center justify-center overflow-hidden">
      <img ref={imgRef} src={s.live ? liveSrc(s.live) : src(im.asset_id)} alt={s.caption || s.title} draggable={false} className="h-auto w-auto max-h-full max-w-full object-contain"
        style={{ maxWidth: `min(100%, ${im.w}px)`, maxHeight: `min(100%, ${im.h}px)`, willChange: "transform", transform: "translateZ(0)" }} /></div>}
    {im && credit && <p className="absolute bottom-[1%] left-[2%] max-w-[65%] truncate font-sans text-[max(8px,0.8cqw)] text-[#6E6058]" data-testid="film-credit">{credit}</p>}
    <Panel s={s} full={!im} pref={textRef} />
  </div>;
}

export function FilmStage({ m, src = (id) => media(id, "large"), t, still, stageRef }) {
  const { starts } = useMemo(() => timeline(m), [m]);
  const layers = useRef([]);
  const imgs = useRef([]);
  const texts = useRef([]);
  const i = idxAt(starts, t);
  useEffect(() => {
    m.slides.forEach((s, k) => {
      const el = layers.current[k];
      if (!el) return;
      const on = t >= starts[k] && t < starts[k] + s.dur + 0.05;
      el.style.opacity = !on ? 0 : still || k === 0 ? 1 : Math.min(1, (t - starts[k]) / XF);
      el.style.zIndex = k;
      const tx = texts.current[k];
      if (tx) {
        // staggered captions: old one fades out in the first half of the cross-fade, the new one fades in during the second half
        const inA = still || k === 0 ? 1 : Math.min(1, Math.max(0, ((t - starts[k]) / XF - 0.5) * 2));
        const nx = starts[k + 1];
        const outA = still || nx === undefined || t < nx ? 1 : Math.max(0, 1 - ((t - nx) / XF) * 2) / Math.max(0.001, 1 - Math.min(1, (t - nx) / XF));
        tx.style.opacity = Math.min(1, inA * outA);
      }
      const im = imgs.current[k];
      if (im && on) {
        const u = Math.min(1, Math.max(0, (t - starts[k]) / s.dur)); const e = u * u * (3 - 2 * u);
        const sc = still ? 1 : (1 / 1.06) + (1 - 1 / 1.06) * (k % 2 === 0 ? e : 1 - e);
        const dx = still ? 0 : (-0.7 + 1.4 * e) * (k % 2 ? 1 : -1);
        im.style.transform = `translate3d(${dx}%,0,0) scale(${sc.toFixed(4)})`;
      }
    });
  }, [t, m, starts, still]);
  useEffect(() => { const n = m.slides[i + 1]; if (n?.live || n?.image) { const p = new Image(); p.src = n.live ? liveSrc(n.live) : src(n.image.asset_id); } }, [i, m, src]);
  return <div ref={stageRef} className="relative aspect-video w-full overflow-hidden rounded-[22px] bg-[#F8F3EA] [container-type:inline-size]" data-testid="film-stage">
    {m.slides.map((s, k) => (Math.abs(k - i) <= 1 ? <Shot key={k} s={s} src={src} layer={(el) => { layers.current[k] = el; }} imgRef={(el) => { imgs.current[k] = el; }} textRef={(el) => { texts.current[k] = el; }} /> : null))}
    <p className="sr-only" aria-live="polite" data-testid="film-caption">{m.slides[i]?.caption || m.slides[i]?.title}</p>
  </div>;
}

export function useFilmClock(m, { sync } = {}) {
  const [t, setT] = useState(0);
  const [playing, setPlaying] = useState(false);
  const still = useMemo(reduced, []);
  const ref = useRef({ t: 0, last: 0 });
  useEffect(() => {
    if (!playing || still) return undefined;
    let raf; ref.current.last = performance.now();
    const step = (now) => { ref.current.t = Math.min(m.total_s, ref.current.t + (now - ref.current.last) / 1000); ref.current.last = now; setT(ref.current.t);
      if (ref.current.t >= m.total_s) { setPlaying(false); return; } raf = requestAnimationFrame(step); };
    raf = requestAnimationFrame(step);
    return () => cancelAnimationFrame(raf);
  }, [playing, still, m.total_s]);
  useEffect(() => { if (!sync) return; setPlaying(!!sync.playing); if (Math.abs(sync.pos - ref.current.t) > 0.6) { ref.current.t = sync.pos; setT(sync.pos); } }, [sync]);
  const seek = (v) => { ref.current.t = Math.max(0, Math.min(m.total_s, v)); setT(ref.current.t); };
  return { t, playing, setPlaying, seek, still };
}
