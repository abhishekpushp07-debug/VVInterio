import { useCallback, useEffect, useRef, useState } from "react";
import { ChevronLeft, ChevronRight, Minus, Plus, RotateCcw } from "lucide-react";
import { BASE, api, media } from "../lib/api";
import { SafeImg } from "../components/SafeImg";

/* GAL1 — plans inline under the gallery: "2D · 3D". 2D = the PDF's pages rendered on the server (cached) or the image, zoom / pan, page next/prev.
   3D = a GLB / GLTF in a lazy orbit viewer with Reset, or 3D images. Session-scoped files; the TV follows tab / page / camera. Never a new tab. */
let mvReady = null;
const loadViewer = () => (mvReady = mvReady || import("@google/model-viewer"));

function Pages({ pages, page, onPage, img, tv, testid }) {
  const [z, setZ] = useState(1);
  const [at, setAt] = useState({ x: 0, y: 0 });
  const drag = useRef(null);
  const n = pages.length;
  const k = Math.min(page || 0, n - 1);
  useEffect(() => { setZ(1); setAt({ x: 0, y: 0 }); }, [k]);
  useEffect(() => { pages.forEach((p) => { const i = new Image(); i.src = img(p.asset_id); }); }, [pages, img]);
  const zoom = (d) => { const nz = Math.min(4, Math.max(1, +(z + d).toFixed(2))); setZ(nz); if (nz === 1) setAt({ x: 0, y: 0 }); };
  const move = (e) => { if (!drag.current || z === 1) return; setAt({ x: drag.current.ax + (e.clientX - drag.current.x) / z, y: drag.current.ay + (e.clientY - drag.current.y) / z }); };
  const p = pages[k];
  return <div className="space-y-3" data-testid={testid}>
    <div className={`relative w-full overflow-hidden rounded-[20px] bg-white ${tv ? "h-[78vh]" : "h-[58vw] max-h-[78vh] min-h-[280px] md:h-[72vh]"} ${z > 1 ? "cursor-grab active:cursor-grabbing" : ""}`}
      onPointerDown={(e) => { drag.current = { x: e.clientX, y: e.clientY, ax: at.x, ay: at.y }; }} onPointerMove={move} onPointerUp={() => { drag.current = null; }} onPointerLeave={() => { drag.current = null; }}
      onDoubleClick={() => (z > 1 ? zoom(-10) : zoom(1))} style={{ touchAction: z > 1 ? "none" : "pan-y" }} data-testid={`${testid}-stage`} data-zoom={z}>
      <SafeImg src={img(p.asset_id)} alt={`Plan page ${k + 1}`} draggable={false} className="absolute inset-0 h-full w-full select-none object-contain transition-transform duration-150"
        style={{ transform: `scale(${z}) translate(${at.x}px, ${at.y}px)` }} data-testid={`${testid}-img`} data-page={k} />
    </div>
    {!tv && <div className="flex flex-wrap items-center gap-2">
      <button type="button" onClick={() => zoom(-0.5)} disabled={z === 1} aria-label="Zoom out" className="grid h-11 w-11 place-items-center rounded-full bg-white/80 disabled:opacity-40" data-testid={`${testid}-zoom-out`}><Minus className="h-4 w-4" /></button>
      <button type="button" onClick={() => zoom(0.5)} disabled={z >= 4} aria-label="Zoom in" className="grid h-11 w-11 place-items-center rounded-full bg-white/80 disabled:opacity-40" data-testid={`${testid}-zoom-in`}><Plus className="h-4 w-4" /></button>
      <button type="button" onClick={() => { setZ(1); setAt({ x: 0, y: 0 }); }} className="min-h-[44px] rounded-full bg-white/80 px-4 text-sm font-semibold" data-testid={`${testid}-zoom-reset`}>Fit</button>
      {n > 1 && <span className="ml-auto flex items-center gap-2">
        <button type="button" onClick={() => onPage(k - 1)} disabled={k === 0} aria-label="Previous page" className="grid h-11 w-11 place-items-center rounded-full bg-white/80 disabled:opacity-40" data-testid={`${testid}-prev`}><ChevronLeft className="h-4 w-4" /></button>
        <span className="text-sm font-semibold" data-testid={`${testid}-count`}>Page {k + 1}/{n}</span>
        <button type="button" onClick={() => onPage(k + 1)} disabled={k >= n - 1} aria-label="Next page" className="grid h-11 w-11 place-items-center rounded-full bg-white/80 disabled:opacity-40" data-testid={`${testid}-next`}><ChevronRight className="h-4 w-4" /></button></span>}
    </div>}
    {tv && n > 1 && <p className="text-xl text-ink/60">Page {k + 1}/{n}</p>}
  </div>;
}

export function Orbit({ src, orbit, onOrbit, tv, testid = "plan3d", onPoster }) {
  const ref = useRef(null);
  const [ready, setReady] = useState(false);
  const [err, setErr] = useState(false);
  useEffect(() => { let live = true; loadViewer().then(() => live && setReady(true)).catch(() => live && setErr(true)); return () => { live = false; }; }, []);
  useEffect(() => {
    const mv = ref.current;
    if (!mv || tv || !onOrbit) return undefined;
    let t;
    const ch = (e) => { if (e.detail?.source !== "user-interaction") return; clearTimeout(t); t = setTimeout(() => onOrbit(mv.getCameraOrbit().toString()), 350); };
    mv.addEventListener("camera-change", ch);
    return () => { clearTimeout(t); mv.removeEventListener("camera-change", ch); };
  }, [ready, tv, onOrbit]);
  useEffect(() => { if (tv && ref.current && orbit) ref.current.cameraOrbit = orbit; }, [tv, orbit, ready]);
  useEffect(() => {  // SEL1: the first time staff open a GLB 3D plan, its picture is saved once for the book
    const mv = ref.current;
    if (!mv || !onPoster) return undefined;
    const go = () => setTimeout(async () => {
      try {  // on the viewer's own paper colour (a JPEG straight from the canvas turns the transparent background black)
        const bmp = await createImageBitmap(await mv.toBlob({ mimeType: "image/png" }));
        const c = Object.assign(document.createElement("canvas"), { width: bmp.width, height: bmp.height });
        const x = c.getContext("2d");
        x.fillStyle = "#EFEAE2"; x.fillRect(0, 0, c.width, c.height); x.drawImage(bmp, 0, 0);
        c.toBlob((b) => b && onPoster(b), "image/jpeg", 0.88);
      } catch { /* the book keeps "Your plan appears here" */ }
    }, 600);
    if (mv.loaded) go();
    mv.addEventListener("load", go, { once: true });
    return () => mv.removeEventListener("load", go);
  }, [ready, onPoster]);
  const reset = () => { const mv = ref.current; if (!mv) return; mv.cameraOrbit = "auto auto auto"; mv.cameraTarget = "auto auto auto"; mv.fieldOfView = "auto"; mv.jumpCameraToGoal?.(); onOrbit?.(null); };
  if (err) return <p className="rounded-2xl bg-white/70 p-6 text-sm" data-testid={`${testid}-error`}>The 3D view couldn't start on this screen.</p>;
  return <div className="space-y-3" data-testid={testid}>
    <div className={`relative w-full overflow-hidden rounded-[20px] bg-[#EFEAE2] ${tv ? "h-[78vh]" : "h-[58vw] max-h-[78vh] min-h-[280px] md:h-[72vh]"}`}>
      {ready ? <model-viewer ref={ref} src={src} alt="3D plan" camera-controls={tv ? undefined : ""} with-credentials="" interaction-prompt="none" shadow-intensity="0.6" camera-orbit={tv && orbit ? orbit : undefined}
        style={{ width: "100%", height: "100%" }} data-testid={`${testid}-viewer`} />
        : <div className="grid h-full place-items-center text-sm text-ink/55" data-testid={`${testid}-loading`}>Loading the 3D view…</div>}
    </div>
    {!tv && <button type="button" onClick={reset} className="flex min-h-[44px] items-center gap-2 rounded-full bg-white/80 px-4 text-sm font-semibold" data-testid={`${testid}-reset`}><RotateCcw className="h-4 w-4" />Reset view</button>}
  </div>;
}

export function PlansInline({ sid, gal, onGal, tv, tvToken, plans: given }) {
  const [plans, setPlans] = useState(given || null);
  useEffect(() => { if (!given && sid) api.get(`/present2/${sid}/plans`).then((r) => setPlans(r.data)).catch(() => setPlans({})); }, [sid, given]);
  const tabs = ["2d", "3d"].filter((k) => plans?.[k] && (plans[k].kind === "glb" || plans[k].pages?.length));
  const [local, setLocal] = useState(gal?.tab === "3d" ? "3d" : "2d");
  const [pg, setPg] = useState({ [gal?.tab === "3d" ? "3d" : "2d"]: gal?.page || 0 });
  const glbNoPoster = plans?.["3d"]?.kind === "glb" && !plans["3d"].poster && !tv && !tvToken && sid;
  const onPoster = useCallback((blob) => {
    if (!blob) return;
    const fd = new FormData(); fd.append("file", blob, "plan3d.jpg");
    api.post(`/present2/${sid}/plans/3d-poster`, fd).then((r) => setPlans((x) => ({ ...x, "3d": { ...x["3d"], poster: r.data.asset_id } }))).catch(() => {});
  }, [sid]);
  if (!tabs.length) return null;
  const tab = tabs.includes(tv ? gal?.tab : local) ? (tv ? gal.tab : local) : tabs[0];
  const img = (id) => (tvToken ? `${BASE}/api/public/tv/media/${id}/large?token=${tvToken}` : media(id, "original"));
  const set = (part) => onGal?.({ ...(gal || {}), ...part });
  const p = plans[tab];
  return <section className="space-y-4" data-testid="p2-plans">
    <div className="flex items-center gap-3"><h2 className={`font-serif text-ink ${tv ? "text-4xl" : "text-2xl"}`}>Plans</h2>
      {!tv && <div className="flex gap-1 rounded-full bg-white/60 p-1" role="tablist">{tabs.map((k) => <button key={k} type="button" role="tab" aria-selected={tab === k} onClick={() => { setLocal(k); set({ tab: k, page: pg[k] || 0 }); }}
        className={`min-h-[44px] rounded-full px-5 text-sm font-semibold ${tab === k ? "bg-ink text-white" : "text-ink/70"}`} data-testid={`p2-plans-tab-${k}`}>{k.toUpperCase()}</button>)}</div>}
      <span className="text-sm text-ink/50" data-testid="p2-plans-name">{p.name}</span></div>
    {p.kind === "glb" ? <Orbit src={tvToken ? `${BASE}/api/public/tv/plan3d?token=${tvToken}` : `${BASE}/api/present2/${sid}/plans/3d.glb`} orbit={gal?.orbit} onOrbit={(o) => set({ tab: "3d", orbit: o })} tv={tv} testid={`p2-plans-${tab}`} onPoster={glbNoPoster ? onPoster : undefined} />
      : <Pages key={tab} pages={p.pages} page={tv ? gal?.page : pg[tab] || 0} onPage={(k) => { setPg((x) => ({ ...x, [tab]: k })); set({ tab, page: k }); }} img={img} tv={tv} testid={`p2-plans-${tab}`} />}
  </section>;
}
