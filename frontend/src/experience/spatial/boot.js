import { gpu } from './gpu';
import { route } from './navigation';
import { decoded } from './decode';

async function get(url, signal) {
  const r = await fetch(url, { signal });
  if (!r.ok) throw Error('Marine media unavailable');
  return r;
}
async function collisionData(src, signal) {
  const res = await get(src, signal);
  const rgba = await decoded(await res.blob(), 1300, 1010);
  const mask = new Uint8Array(1300 * 1010);
  for (let i = 0; i < mask.length; i++) mask[i] = rgba[i * 4];
  return mask;
}
export async function boot({ host, orbit, src, signal, contextLost, software }) {
  const [file, sky, mask, course] = await Promise.all([
    get(src.model, signal).then((r) => r.arrayBuffer()),
    !orbit
      ? get(src.sky, signal)
          .then((r) => r.blob())
          .catch(() => null)
      : null,
    !orbit ? collisionData(src.mask, signal) : null,
    !orbit
      ? get(src.route, signal)
          .then((r) => r.json())
          .then(route)
          .catch(() => null)
      : null,
  ]);
  if (signal.aborted) throw Error('Interrupted');
  const newCanvas = () => {
    const el = document.createElement('canvas');
    el.setAttribute('aria-hidden', 'true');
    return el;
  };
  let canvas = newCanvas(),
    surface;
  if (!software && typeof createImageBitmap === 'function') {
    try {
      const gl = canvas.getContext('webgl2', {
        alpha: orbit,
        antialias: true,
        powerPreference: 'high-performance',
      });
      if (gl) surface = await gpu(canvas, gl, orbit, file, sky, signal);
    } catch {
      canvas = newCanvas();
    }
  }
  if (signal.aborted) {
    surface?.release();
    throw Error('Interrupted');
  }
  if (!surface) {
    if (orbit) surface = await (await import('./modelRaster')).cpuModel(canvas, file, signal);
    else surface = await (await import('./walkRaster')).cpuWalk(canvas, file, sky, signal);
  }
  function cleanup() {
    canvas.removeEventListener('webglcontextlost', contextLost);
    surface.release();
    canvas.remove();
    canvas.width = canvas.height = 1;
  }
  if (signal.aborted) {
    cleanup();
    throw Error('Interrupted');
  }
  canvas.addEventListener('webglcontextlost', contextLost);
  host.appendChild(canvas);
  return { draw: surface.draw, canvas, mask, course, cleanup };
}
