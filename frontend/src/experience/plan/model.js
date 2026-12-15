import { catalog, seed, zones, doors } from "./geometry";

const clamp = (n, a, b) => Math.max(a, Math.min(n, b));
export const key = "vv.marine.furniture.v1";
export const mm = 9.78;
export const toPixels = (piece) => ({ x: 126 + piece.x / mm, y: 142 + piece.y / mm });
export const toFeet = (n) =>
  Math.floor(Math.round(n / 25.4) / 12) + "′ " + (Math.round(n / 25.4) % 12) + "″";
export const zoneName = (p) =>
  zones.find(([, rects]) =>
    rects.some(([a, b, c, d]) => p.x >= a && p.x <= c && p.y >= b && p.y <= d),
  )?.[0] || "Check position";

export function parseLayout(text) {
  const obj = JSON.parse(text);
  if (
    obj.plan !== "marine-v1" ||
    (obj.units && obj.units !== "mm") ||
    !Array.isArray(obj.pieces) ||
    obj.pieces.length > 100
  )
    throw Error("Invalid layout");
  return obj.pieces.map(({ kind, x, y, w, d, a }) => {
    if (
      typeof kind !== "string" ||
      !Object.prototype.hasOwnProperty.call(catalog, kind) ||
      ![x, y, w, d, a].every(Number.isFinite) ||
      x < 0 ||
      x > 9555 ||
      y < 0 ||
      y > 7130 ||
      w < 100 ||
      d < 100 ||
      w > 4500 ||
      d > 4500 ||
      a < 0 ||
      a >= 360
    )
      throw Error("Invalid furniture");
    return { kind, x, y, w, d, a };
  });
}

export const encode = (pieces) => JSON.stringify({ plan: "marine-v1", units: "mm", pieces }, null, 2);

export function initial() {
  let items = seed;
  let alert = "";
  try {
    const text = localStorage.getItem(key);
    if (text) items = parseLayout(text);
  } catch {
    alert = "Use Save file to keep your edits.";
  }
  return { items, selected: items.length ? 0 : -1, alert };
}

export function bound(v) {
  const w = clamp(Math.round(v.w), 100, 4500);
  const d = clamp(Math.round(v.d), 100, 4500);
  const a = ((Math.round(v.a) % 360) + 360) % 360;
  const c = Math.abs(Math.cos((a * Math.PI) / 180));
  const s = Math.abs(Math.sin((a * Math.PI) / 180));
  const dx = Math.ceil((w * c + d * s) / 2 - 0.00001);
  const dy = Math.ceil((d * c + w * s) / 2 - 0.00001);
  return {
    ...v,
    w,
    d,
    a,
    x: clamp(Math.round(v.x), dx, 9555 - dx),
    y: clamp(Math.round(v.y), dy, 7130 - dy),
  };
}

const frames = zones.flatMap(([, rects]) => rects);
function corners(v) {
  const c = Math.cos((v.a * Math.PI) / 180),
    s = Math.sin((v.a * Math.PI) / 180);
  return [
    [-1, -1],
    [1, -1],
    [1, 1],
    [-1, 1],
  ].map(([i, j]) => [v.x + (i * v.w * c - j * v.d * s) / 2, v.y + (i * v.w * s + j * v.d * c) / 2]);
}

// Clip a convex footprint against a wall or one side of a door hinge.
function clip(poly, axis, limit, direction) {
  const result = [];
  poly.forEach((a, i) => {
    const b = poly[(i + 1) % poly.length];
    const da = (a[axis] - limit) * direction,
      db = (b[axis] - limit) * direction;
    if (da >= 0) result.push(a);
    if ((da < 0) !== (db < 0)) {
      const t = da / (da - db);
      result.push([a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])]);
    }
  });
  return result;
}

function covered(poly, [l, t, r, b]) {
  const p = clip(clip(clip(clip(poly, 0, l, 1), 1, t, 1), 0, r, -1), 1, b, -1);
  return (
    Math.abs(
      p.reduce((sum, [x, y], i) => {
        const [u, v] = p[(i + 1) % p.length];
        return sum + x * v - y * u;
      }, 0),
    ) / 2
  );
}

function inSwing(poly, [x, y, radius, signX, signY]) {
  const p = clip(clip(poly, 0, x, signX), 1, y, signY);
  return p.some(([u, v], i) => {
    const [a, b] = p[(i + 1) % p.length];
    const dx = a - u,
      dy = b - v;
    const t = clamp(((x - u) * dx + (y - v) * dy) / (dx * dx + dy * dy || 1), 0, 1);
    return Math.hypot(x - u - t * dx, y - v - t * dy) < radius - 3;
  });
}

function overlaps(v, box, other) {
  if (v === other) return false;
  // Chairs can tuck below desktops. Approximate all footprints as oriented rectangles.
  const kinds = [v.kind, other.kind];
  if (kinds.some((k) => k === "chair" || k === "stool") && kinds.some((k) => k === "table" || k === "desk"))
    return false;
  const test = corners(other);
  return ![v.a, v.a + 90, other.a, other.a + 90].some((deg) => {
    const c = Math.cos((deg * Math.PI) / 180),
      s = Math.sin((deg * Math.PI) / 180);
    const dot = ([x, y]) => x * c + y * s;
    const a = box.map(dot),
      b = test.map(dot);
    return Math.max(...a) <= Math.min(...b) + 3 || Math.max(...b) <= Math.min(...a) + 3;
  });
}

export function warning(piece, items) {
  if (!piece) return "";
  const box = corners(piece);
  if (doors.some((door) => inSwing(box, door))) return "Check door swing";
  // Dimensions are rounded to whole millimetres in the reference drawing.
  if (
    frames.reduce((a, rect) => a + covered(box, rect), 0) + Math.max(piece.w, piece.d) <
    piece.w * piece.d
  )
    return "Check wall clearance";
  const conflict = items.find((p) => overlaps(piece, box, p));
  if (conflict) return "Overlaps " + catalog[conflict.kind][0].toLowerCase();
  return "";
}

// Look for a nearby free footprint in the current room before falling back to a
// movable warning. Avoid placing a new piece out of sight in a different room.
export function startingPosition(candidate, items) {
  const start = bound(candidate);
  if (!warning(start, items)) return start;
  const room = zoneName(start);
  for (let radius = 180; radius <= 2700; radius += 180) {
    const count = Math.ceil(radius / 170) * 4;
    for (let i = 0; i < count; i++) {
      const a = (i * Math.PI * 2) / count;
      const p = bound({ ...start, x: start.x + Math.cos(a) * radius, y: start.y + Math.sin(a) * radius });
      if (zoneName(p) === room && !warning(p, items)) return p;
    }
  }
  return start;
}
