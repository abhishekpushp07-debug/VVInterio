import { useRef, useState } from "react";
import { Minus, Plus } from "lucide-react";
import { media } from "../lib/api";

export default function PlanCanvas({ rooms, planAsset, selected, onPick, onPlace, height = 420, testid = "plan-canvas" }) {
  const [zoom, setZoom] = useState(1);
  const box = useRef(null);
  const place = (e) => {
    if (!onPlace || !selected) return;
    const r = box.current.getBoundingClientRect();
    onPlace({ x: Math.min(1, Math.max(0, (e.clientX - r.left) / r.width)), y: Math.min(1, Math.max(0, (e.clientY - r.top) / r.height)) });
  };
  return (
    <div className="glass relative overflow-hidden rounded-[26px] p-3" data-testid={testid}>
      <div className="mb-2 flex justify-end"><div className="flex gap-1 rounded-xl bg-white/85 p-1 shadow">
        <button type="button" aria-label="Zoom out" onClick={() => setZoom(Math.max(1, zoom - 0.5))} className="flex h-10 w-10 items-center justify-center rounded-lg hover:bg-paper-2" data-testid={`${testid}-zoom-out`}><Minus className="h-4 w-4" /></button>
        <span className="flex w-12 items-center justify-center font-mono text-xs" data-testid={`${testid}-zoom`}>{zoom}×</span>
        <button type="button" aria-label="Zoom in" onClick={() => setZoom(Math.min(3, zoom + 0.5))} className="flex h-10 w-10 items-center justify-center rounded-lg hover:bg-paper-2" data-testid={`${testid}-zoom-in`}><Plus className="h-4 w-4" /></button>
      </div></div>
      <div className="max-h-[70vw] overflow-auto rounded-2xl bg-white sm:max-h-none" style={{ height }}>
        <div ref={box} onClick={place} className="relative origin-top-left" style={{ width: `${zoom * 100}%`, aspectRatio: "16 / 10", cursor: onPlace && selected ? "crosshair" : "default" }}>
          {planAsset && <img src={media(planAsset, "large")} alt="Floor plan" className="absolute inset-0 h-full w-full object-contain opacity-80" />}
          <svg viewBox="0 0 1 1" preserveAspectRatio="none" className="absolute inset-0 h-full w-full">
            {rooms.map((r) => r.outline?.length > 2 && (
              <polygon key={r.id} points={r.outline.map((p) => `${p.x},${p.y}`).join(" ")} vectorEffect="non-scaling-stroke"
                fill={selected === r.id ? "rgba(90,180,229,0.16)" : "rgba(31,42,55,0.05)"} stroke="#1F2A37" strokeWidth="1.5"
                onClick={(e) => { if (!onPlace || !selected) { e.stopPropagation(); onPick?.(r.id); } }} style={{ cursor: "pointer" }} data-testid={`${testid}-outline-${r.id}`} />))}
          </svg>
          {rooms.map((r) => r.pin && (
            <button key={r.id} type="button" onClick={(e) => { e.stopPropagation(); onPick?.(r.id); }} data-testid={`${testid}-pin-${r.id}`} data-x={r.pin.x} data-y={r.pin.y}
              className={`absolute -translate-x-1/2 -translate-y-1/2 rounded-full px-2 py-1 text-[11px] font-semibold shadow transition-colors ${selected === r.id ? "bg-brass text-white" : "bg-forest text-paper"}`}
              style={{ left: `${r.pin.x * 100}%`, top: `${r.pin.y * 100}%` }}>{r.id}<span className="hidden font-normal opacity-80 sm:inline"> · {r.display_name || r.name}</span></button>))}
        </div>
      </div>
    </div>
  );
}
