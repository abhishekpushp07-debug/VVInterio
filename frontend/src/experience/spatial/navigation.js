/* Plan-space units and named viewpoints are tied to the Marine model.
   Angles are radians, with +x pointing right on the reference floor plan. */
export const slugs = ['living', 'dining', 'kitchen', 'guest', 'balcony', 'master', 'ensuite', 'common'];
export const starts = [
  [1043, 537],
  [704, 530],
  [872, 446],
  [319, 428],
  [157, 188],
  [413, 780],
  [477, 635],
  [690, 635],
];
const headings = [2.11662, -1.62644, -0.43255, -0.72684, 1.30116, -2.17436, 0.75819, 2.35914];
const elevations = [-0.09, -0.13, -0.035, -0.082, -0.068, -0.073, -0.21, -0.22];
const clamp = (x, a, b) => Math.min(b, Math.max(a, x));
export function roomAt(px, py) {
  const x = (px - 126) * 0.00978,
    y = (py - 142) * 0.00978;
  if (x < 4.26 && y <= 3.25) return x < 1.032 ? 4 : 3;
  if (y >= 4.37 && x < 5.814) return x < 3.159 ? 5 : x < 4.489 ? 6 : 7;
  if (x < 4.26) return 5;
  if (y < 3.33 && x > 7.041) return 2;
  if (y >= 3.33 && x >= 5.897) return 0;
  return 1;
}
export function viewpoint(i, orbit) {
  return {
    x: starts[i][0],
    y: starts[i][1],
    zoom: 1,
    yaw: orbit ? -0.235 : headings[i],
    lat: orbit ? 1.266 : elevations[i],
    panX: 0,
    panY: 0,
    scale: 1,
    fov: 0.68,
  };
}
export function frameCamera(c, orbit, w, h) {
  if (orbit) {
    const A = Math.abs(Math.sin(c.yaw)),
      B = Math.abs(Math.cos(c.yaw));
    const sx = A * 7.54 + B * 9.95,
      sy = (B * 7.54 + A * 9.95) * Math.sin(c.lat) + 3.24 * Math.cos(c.lat);
    const width = w < 590 ? w * 0.945 : w - 118;
    const height = h - Math.min(h * 0.32, h < 420 ? 55 : 131);
    c.scale = Math.min(width / sx, height / sy) * c.zoom;
    c.panX = clamp(c.panX, -c.scale * sx * 0.45, c.scale * sx * 0.45);
    c.panY = clamp(c.panY, -c.scale * sy * 0.45, c.scale * sy * 0.45);
  } else {
    c.fov = clamp(0.94 * Math.pow(h / w, 0.534), 0.539, 1.19) / c.zoom;
  }
}
export function canStand(mask, x, y) {
  const i = Math.round(x),
    j = Math.round(y);
  return i >= 0 && j >= 0 && i < 1300 && j < 1010 && mask[j * 1300 + i] > 127;
}
export function step(c, mask, dt, side, front) {
  const speed = (dt * 85) / Math.max(1, Math.hypot(side, front));
  const a = Math.cos(c.yaw),
    b = Math.sin(c.yaw);
  const n = Math.max(1, Math.ceil((speed * Math.hypot(side, front)) / 1.23));
  const dx = ((front * a - side * b) * speed) / n,
    dy = ((front * b + side * a) * speed) / n;
  for (let j = 0; j < n; j++) {
    if (canStand(mask, c.x + dx, c.y + dy)) {
      c.x += dx;
      c.y += dy;
      continue;
    }
    if (canStand(mask, c.x + dx, c.y)) c.x += dx;
    if (canStand(mask, c.x, c.y + dy)) c.y += dy;
  }
}
const smooth = (v) => v * v * (3 - 2 * v);
const angle = (a) => Math.atan2(Math.sin(a), Math.cos(a));
function pathFrom(pts, i) {
  const dist = [0],
    end = starts[(i + 1) % starts.length];
  for (let j = 1; j < pts.length; j++) {
    const p = pts[j],
      q = pts[j - 1];
    dist.push(dist[j - 1] + Math.hypot(p[0] - q[0], p[1] - q[1]));
  }
  const len = dist[dist.length - 1];
  if (
    !(len > 0) ||
    !Number.isFinite(len) ||
    pts[0].some((v, k) => Math.abs(v - starts[i][k]) > 1) ||
    pts[pts.length - 1].some((v, k) => Math.abs(v - end[k]) > 1)
  )
    throw Error('Unexpected walk route');
  function pos(s) {
    if (s <= 0) return pts[0];
    if (s >= len) return pts[pts.length - 1];
    let l = 0,
      r = dist.length - 1;
    while (r - l > 1) {
      let k = (l + r) >> 1;
      if (dist[k] < s) l = k;
      else r = k;
    }
    const t = (s - dist[l]) / (dist[r] - dist[l] || 1);
    return [pts[l][0] * (1 - t) + pts[r][0] * t, pts[l][1] * (1 - t) + pts[r][1] * t];
  }
  function facing(s) {
    const a = pos(s - 17),
      b = pos(s + 56);
    return Math.atan2(b[1] - a[1], b[0] - a[0]);
  }
  return { len, pos, facing };
}
export function route(raw) {
  return starts.map((p, i) => pathFrom(raw[i], i));
}

// One circuit starts and ends at the selected room. Ease into turns before
// walking and wait at each destination before setting out again.
export function makeGuide(c, paths, from) {
  let i = from,
    travel = 0,
    pace = 0,
    hold = 0,
    phase = 'turn',
    initial = c.yaw,
    initLat = c.lat;
  return function run(dt) {
    const path = paths[i],
      to = (i + 1) % starts.length;
    hold += dt;
    if (phase === 'turn' || phase === 'arrival') {
      const turn = phase === 'turn',
        target = turn ? path.facing(0) : headings[to];
      const arc = angle(target - initial);
      const u = Math.min(1, hold / (0.45 + Math.abs(arc) * 1.29)),
        t = smooth(u);
      c.yaw = initial + arc * t;
      c.lat = initLat + ((turn ? -0.073 : elevations[to]) - initLat) * t;
      if (u >= 1) {
        phase = turn ? 'walk' : 'pause';
        hold = 0;
      }
    } else if (phase === 'walk') {
      const ahead = path.facing(travel),
        delta = angle(ahead - c.yaw);
      c.yaw += clamp(delta * (1 - Math.exp(-5.2 * dt)), -0.97 * dt, 0.97 * dt);
      const bend = Math.abs(angle(path.facing(travel + 28) - ahead));
      const speed =
        clamp(Math.sqrt(Math.max(0, path.len - travel) * 227), 21, 82) /
        (1 + 0.91 * bend + 1.1 * Math.abs(delta));
      pace = clamp(speed, pace - 195 * dt, pace + 119 * dt);
      travel = Math.min(path.len, travel + pace * dt);
      [c.x, c.y] = path.pos(travel);
      if (travel >= path.len) {
        phase = 'arrival';
        initial = c.yaw;
        initLat = c.lat;
        hold = 0;
      }
    } else if (hold > 1.65) {
      if (to === from) return 'complete';
      i = to;
      travel = 0;
      pace = 0;
      hold = 0;
      phase = 'turn';
      initial = c.yaw;
      initLat = c.lat;
    }
    return phase;
  };
}
