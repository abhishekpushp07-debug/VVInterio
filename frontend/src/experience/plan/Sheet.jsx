import React, { useEffect, useLayoutEffect, useRef, useState } from "react";
import { Minus, Plus, Scan } from "lucide-react";

const bound = (v, lo, hi) => Math.max(lo, Math.min(v, hi));
const mid = (a, b) => ({ x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 });
const distance = (a, b) => Math.hypot(a.x - b.x, a.y - b.y);
const base = { x: 650, y: 505, zoom: 1 };
const position = (event) => ({ x: event.clientX, y: event.clientY });

/** Both plans use one set of gestures and a 1300 × 1010 drawing plane. */
export default function Sheet({ label, source, tools, children, controls, keyboard, onEnter }) {
  const host = useRef(null);
  const canvas = useRef(null);
  const pointers = useRef(new Map());
  const gesture = useRef(null);
  const view = useRef(base);
  const latest = useRef(null);
  const [broken, setBroken] = useState("");
  const [zoom, setZoom] = useState(1);
  const [unit, setUnit] = useState(1);

  const setView = ({ x, y, zoom: value }) => {
    const z = bound(value, 1, 6);
    const surface = host.current;
    const drawing = canvas.current;
    if (!surface?.isConnected || !drawing?.isConnected) return;
    const box = surface.getBoundingClientRect();
    if (box.width < 1 || box.height < 1) return;
    const scale = Math.min(box.width / 1300, box.height / 1010) * z;
    const halfW = (box.width * 0.5) / scale;
    const halfH = (box.height * 0.5) / scale;
    const cx = halfW >= 650 ? 650 : bound(x, halfW, 1300 - halfW);
    const cy = halfH >= 505 ? 505 : bound(y, halfH, 1010 - halfH);
    view.current = { x: cx, y: cy, zoom: z };
    drawing.setAttribute("viewBox", [cx - halfW, cy - halfH, halfW * 2, halfH * 2].join(" "));
    setZoom(z);
    setUnit(1 / scale);
  };
  const zoomAt = (factor, focus = view.current, delta = { x: 0, y: 0 }) => {
    const prev = view.current;
    const z = bound(prev.zoom * factor, 1, 6);
    setView({
      zoom: z,
      x: focus.x + ((prev.x - focus.x - delta.x) * prev.zoom) / z,
      y: focus.y + ((prev.y - focus.y - delta.y) * prev.zoom) / z,
    });
  };
  latest.current = { tools, onEnter, zoomAt };
  const toSheet = (p) => new DOMPoint(p.x, p.y).matrixTransform(canvas.current.getScreenCTM().inverse());

  useLayoutEffect(() => {
    const el = canvas.current;
    const surface = host.current;
    if (!el || !surface) return;
    // A room pin can unmount the plan while a resize is already queued.
    let active = true;
    const current = () => active && surface === host.current && el === canvas.current &&
      surface.isConnected && el.isConnected;
    const resize = new ResizeObserver(() => {
      if (current()) setView(view.current);
    });
    resize.observe(surface);
    const wheel = (event) => {
      if (!current() || event.ctrlKey || pointers.current.size) return;
      event.preventDefault();
      latest.current.zoomAt(Math.exp(-bound(event.deltaY, -140, 140) * 0.0027), toSheet(position(event)));
    };
    el.addEventListener("wheel", wheel, { passive: false });
    return () => {
      active = false;
      resize.disconnect();
      el.removeEventListener("wheel", wheel);
    };
  }, []);

  useEffect(() => {
    if (!controls) return;
    const api = {
      reveal(point) {
        if (view.current.zoom > 1) setView({ ...view.current, ...point });
      },
      fit() {
        setView(base);
      },
    };
    controls.current = api;
    return () => {
      if (controls.current === api) controls.current = null;
    };
  }, [controls]);

  const down = (event) => {
    if (event.button !== 0 || pointers.current.size >= 2) return;
    const point = position(event);
    pointers.current.set(event.pointerId, point);
    canvas.current.setPointerCapture(event.pointerId);
    if (pointers.current.size === 2) {
      // Pinching above furniture must never displace the furniture.
      if (gesture.current?.kind === "item") latest.current.tools.cancel();
      gesture.current = null;
      return;
    }
    const piece = event.target.closest("[data-vx-piece]");
    const room = event.target.closest("[data-vx-room]");
    if (piece && latest.current.tools) {
      latest.current.tools.begin(Number(piece.dataset.vxPiece));
      gesture.current = { kind: "item", from: point, held: toSheet(point), moved: false };
    } else {
      gesture.current = { kind: "chart", room: room?.dataset.vxRoom, from: point, moved: false };
    }
  };
  const move = (event) => {
    const points = pointers.current;
    if (!points.has(event.pointerId)) return;
    const next = position(event);
    const prev = points.get(event.pointerId);
    if (points.size === 2) {
      const [a, b] = points.values();
      points.set(event.pointerId, next);
      const [c, d] = points.values();
      const start = toSheet(mid(a, b));
      const end = toSheet(mid(c, d));
      zoomAt(distance(c, d) / Math.max(1, distance(a, b)), start, {
        x: end.x - start.x,
        y: end.y - start.y,
      });
      return;
    }
    const g = gesture.current;
    if (!g || (!g.moved && distance(next, g.from) < 5)) return;
    g.moved = true;
    points.set(event.pointerId, next);
    const p = toSheet(next);
    if (g.kind === "item") {
      latest.current.tools.move(p.x - g.held.x, p.y - g.held.y);
    } else {
      const before = toSheet(prev);
      setView({ ...view.current, x: view.current.x + before.x - p.x, y: view.current.y + before.y - p.y });
    }
  };
  const up = (event) => {
    if (!pointers.current.delete(event.pointerId)) return;
    const g = gesture.current;
    gesture.current = null;
    if (pointers.current.size) {
      gesture.current = { kind: "chart", from: pointers.current.values().next().value, moved: true };
    }
    if (!g) return;
    const released = event.type === "pointerup";
    if (g.kind === "item") {
      if (released) latest.current.tools.end();
      else latest.current.tools.cancel();
    } else if (released && g.room && !g.moved && distance(position(event), g.from) < 7) {
      latest.current.onEnter?.(g.room);
    }
  };
  return (
    <div className="vx-pl-drawing">
      <div ref={host} className="vx-pl-surface">
        <svg
          ref={canvas}
          xmlns="http://www.w3.org/2000/svg"
          aria-label={label}
          viewBox="0 0 1300 1010"
          className="vx-pl-art"
          onPointerDown={down}
          onPointerMove={move}
          onPointerUp={up}
          onPointerCancel={up}
          onLostPointerCapture={up}
          onKeyDown={keyboard}
          tabIndex={tools ? 0 : undefined}
          role="group"
        >
          {source && (
            <image
              href={source}
              x="0"
              y="0"
              width="1300"
              height="1010"
              onError={() => setBroken(source)}
              onLoad={() => setBroken("")}
            />
          )}
          {typeof children === "function" ? children(unit) : children}
        </svg>
        {(!source || broken === source) && (
          <div className="vx-pl-failure" role="alert">
            This view is being prepared. Please check back soon.
          </div>
        )}
      </div>
      <div className="vx-pl-under">
        <span className="vx-pl-hint">{tools ? "Drag a piece to move it" : "Pinch or scroll to zoom"}</span>
        <div className="vx-pl-segment vx-pl-zoom">
          <button type="button" aria-label="Zoom out" disabled={zoom <= 1} onClick={() => zoomAt(1 / 1.45)}>
            <Minus />
          </button>
          <button type="button" title="Fit plan" aria-label="Fit plan" onClick={() => setView(base)}>
            <Scan />
            {Math.round(zoom * 100)}%
          </button>
          <button
            type="button"
            aria-label="Zoom in"
            disabled={zoom >= 6}
            onClick={() => zoomAt(1.45, tools?.focus)}
          >
            <Plus />
          </button>
        </div>
      </div>
    </div>
  );
}
