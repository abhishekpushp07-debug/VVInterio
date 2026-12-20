import { useCallback, useEffect, useRef, useState } from "react";
import { ChevronLeft, ChevronRight, Heart } from "lucide-react";
import { toast } from "sonner";
import { api, errMsg, media } from "../lib/api";
import { HeartSheet } from "./cards/HeartSheet";
import { around, warm } from "../lib/imageCache";  // INSP5: the shared engine (decoded LRU, ±3, direction first)
import { SafeImg } from "../components/SafeImg";
import { Stage } from "./Stage";

/* GAL1 — Your home player: one photo at a time, full width, black letterbox (object-contain, never stretched), "Living · 1/9",
   swipe / arrow keys, ±2 neighbours fetched and decoded before the swap. Tap → ♥ sheet with the photo's room prefilled. Never a new tab. */

export function usePlayer(items, start, onShow, src = (it) => media(it.asset_id, "large")) {
  const n = items.length;
  const [want, setWant] = useState(Math.min(start || 0, n - 1));
  const [shown, setShown] = useState(want);
  const t0 = useRef(0);
  const [ms, setMs] = useState(null);
  useEffect(() => {
    let live = true;
    t0.current = performance.now();
    warm(src(items[want])).then(() => { if (live) { setShown(want); setMs(Math.round(performance.now() - t0.current)); } });
    around(items, want, src, dir.current, 3);
    return () => { live = false; };
  }, [want, items]);  // eslint-disable-line react-hooks/exhaustive-deps
  const dir = useRef(1);
  const go = useCallback((i) => { const k = (i + n) % n; dir.current = i < want ? -1 : 1; setWant(k); onShow?.(k); }, [n, onShow, want]);
  return { want, shown, go, ms, src: src(items[shown]) };
}

export function GalleryPlayer({ items, start, onShow, onTap, chipOf, testid = "gal", stage }) {
  const p = usePlayer(items, start, onShow);
  const it = items[Math.min(p.shown, items.length - 1)];
  const drag = useRef(null);
  const box = useRef(null);
  useEffect(() => {  // Q-1920: on tablet / TV the first screen is the player, just under the sticky meeting header (the GAL2 stage scrolls itself)
    if (stage || window.innerWidth < 768 || !box.current) return;
    const h = document.querySelector("[data-testid=present-header]")?.getBoundingClientRect().height || 0;
    window.scrollTo({ top: Math.max(0, box.current.getBoundingClientRect().top + window.scrollY - h - 20) });
  }, []);  // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => {
    const key = (e) => {
      if (e.target.closest?.("input,textarea,select,[contenteditable=true],[role=dialog],[data-testid=heart-sheet]") || document.querySelector("[data-testid=heart-sheet]")) return;
      if (e.key === "ArrowRight") { e.preventDefault(); p.go(p.want + 1); } else if (e.key === "ArrowLeft") { e.preventDefault(); p.go(p.want - 1); }
    };
    window.addEventListener("keydown", key);
    return () => window.removeEventListener("keydown", key);
  }, [p]);
  const down = (e) => { drag.current = { x: e.clientX, y: e.clientY }; };
  const up = (e) => {
    const d = drag.current; drag.current = null;
    if (!d) return;
    const dx = e.clientX - d.x;
    if (Math.abs(dx) > 40 && Math.abs(dx) > Math.abs(e.clientY - d.y)) p.go(p.want + (dx < 0 ? 1 : -1));
    else if (Math.abs(dx) < 8) onTap?.(it);
  };
  const chip = chipOf?.(it);
  return <div className={stage ? "absolute inset-0" : "space-y-3"} data-testid={testid}>
    <div ref={box} className={stage ? "absolute inset-0 select-none bg-black" : "relative h-[62vw] max-h-[86vh] min-h-[260px] w-full select-none overflow-hidden rounded-[24px] bg-black md:h-[82vh]"} style={{ touchAction: "pan-y" }}
      onPointerDown={down} onPointerUp={up} data-testid={`${testid}-player`} data-index={p.shown} data-swap-ms={p.ms ?? ""}>
      <SafeImg src={p.src} alt={`${it.label} photo`} title={it.label} draggable={false} className="absolute inset-0 h-full w-full cursor-pointer object-contain" testid={`${testid}-img`} data-index={p.shown} />
      <div className="pointer-events-none absolute left-4 top-4 rounded-full bg-black/55 px-4 py-2 text-sm font-semibold text-white backdrop-blur" data-testid={`${testid}-label`}>{it.label} · {p.shown + 1}/{items.length}</div>
      {chip && <div className={`pointer-events-none absolute right-4 ${stage ? "top-16" : "top-4"} flex items-center gap-1.5 rounded-full bg-white/90 px-4 py-2 text-sm font-semibold text-[#A2384B]`} data-testid={`${testid}-chip`}><Heart className="h-3.5 w-3.5" fill="currentColor" />{chip}</div>}
      {items.length > 1 && <>
        <button type="button" onPointerDown={(e) => e.stopPropagation()} onPointerUp={(e) => e.stopPropagation()} onClick={() => p.go(p.want - 1)} aria-label="Previous photo" data-testid={`${testid}-prev`}
          className="absolute left-3 top-1/2 grid h-14 w-14 -translate-y-1/2 place-items-center rounded-full bg-black/45 text-white backdrop-blur hover:bg-black/65"><ChevronLeft className="h-6 w-6" /></button>
        <button type="button" onPointerDown={(e) => e.stopPropagation()} onPointerUp={(e) => e.stopPropagation()} onClick={() => p.go(p.want + 1)} aria-label="Next photo" data-testid={`${testid}-next`}
          className="absolute right-3 top-1/2 grid h-14 w-14 -translate-y-1/2 place-items-center rounded-full bg-black/45 text-white backdrop-blur hover:bg-black/65"><ChevronRight className="h-6 w-6" /></button></>}
      {stage ? <button type="button" onPointerDown={(e) => e.stopPropagation()} onPointerUp={(e) => e.stopPropagation()} onClick={() => onTap?.(it)} aria-label="Heart this photo"
          className="absolute bottom-24 right-4 z-10 grid h-12 w-12 place-items-center rounded-full bg-white/90 text-[#A2384B] shadow-lg transition-transform hover:scale-105" data-testid={`${testid}-heart`}><Heart className="h-5 w-5" fill={chip ? "currentColor" : "none"} /></button>
        : <p className="pointer-events-none absolute bottom-4 left-1/2 hidden -translate-x-1/2 whitespace-nowrap rounded-full bg-black/45 px-4 py-1.5 text-xs text-white/85 sm:block">Tap the photo to ♥ it for a room</p>}
    </div>
    {items.length > 1 && <div className={stage ? "absolute inset-x-0 bottom-0 z-10 flex gap-2 overflow-x-auto bg-gradient-to-t from-black/70 to-transparent px-4 pb-3 pt-6" : "flex gap-2 overflow-x-auto pb-1"} data-testid={`${testid}-thumbs`}>{items.map((x, i) => <button key={x.id} type="button" onClick={() => p.go(i)} aria-label={`${x.label} photo ${i + 1}`}
      className={`h-16 w-24 shrink-0 overflow-hidden rounded-xl border-2 bg-black transition-colors ${i === p.shown ? (stage ? "border-white" : "border-ink") : "border-transparent opacity-70 hover:opacity-100"}`} data-testid={`${testid}-thumb-${i}`}>
      <SafeImg src={media(x.asset_id, "thumb")} alt="" title={x.label} small className="h-full w-full object-cover" /></button>)}</div>}
  </div>;
}

export function GalleryHome({ sid, s, patch, g, setG }) {
  const [sheet, setSheet] = useState(null);
  const gal = s.gal || {};
  const show = useCallback((i) => patch({ gal: { ...(s.gal || {}), i, tab: "photos" } }), [patch, s.gal]);  // the TV follows
  const card = (it) => ({ key: `gallery:${it.id}`, kind: "gallery_vibe", title: `${it.label} photo`, asset_id: it.asset_id, look_ok: true, look_label: "Use as room vibe", source: "Your home gallery" });
  const chipOf = (it) => g.hearts[`gallery:${it.id}`]?.chip;
  const save = async (it, sel) => {
    const c = card(it);
    const r = await api.post(`/card1/${sid}/heart`, { key: c.key, kind: c.kind, title: c.title, asset_id: c.asset_id, source: c.source, ...sel });
    setG((x) => ({ ...x, hearts: Object.fromEntries(Object.entries(r.data.hearts).filter(([k]) => k.startsWith("gallery:"))) }));
    setSheet(null);
    toast.success("Saved as a vibe");
  };
  const remove = async (it) => {
    try { const r = await api.post(`/card1/${sid}/unheart`, { key: `gallery:${it.id}` }); setG((x) => ({ ...x, hearts: Object.fromEntries(Object.entries(r.data.hearts).filter(([k]) => k.startsWith("gallery:"))) })); setSheet(null); }
    catch (e) { toast.error(errMsg(e)); }
  };
  return <Stage testid="p2-home-stage">  {/* GAL2: full-bleed stage; the ♥ sheet opens inside it, so it also works in full screen */}
    <GalleryPlayer items={g.items} start={gal.tab === "photos" || !gal.tab ? gal.i : undefined} onShow={show} onTap={(it) => setSheet(it)} chipOf={chipOf} stage />
    {sheet && <HeartSheet c={card(sheet)} spaces={g.spaces} current={sheet.space_id} saved={g.hearts[`gallery:${sheet.id}`]} onSave={(sel) => save(sheet, sel)} onRemove={() => remove(sheet)} onClose={() => setSheet(null)} />}
  </Stage>;
}
