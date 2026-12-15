import { decoded } from './decode';
// Perspective software path for VV Interio - Marine. Operates on the same baked walk mesh
// as WebGL. No dependencies, dynamic compilation or separate proxy geometry.
const NEAR = 0.043,
  TILE = 8,
  TEX = 512,
  STEP = 8,
  BLOCK = 48;
const F32 = Float32Array,
  U32 = Uint32Array;
async function load(bytes, signal) {
  const dv = new DataView(bytes);
  if (dv.getUint32(0, true) !== 0x46546c67) throw Error('Invalid walk model');
  const len = dv.getUint32(12, true),
    base = 28 + len;
  const glb = JSON.parse(new TextDecoder().decode(new Uint8Array(bytes, 20, len)));
  const types = { 5121: Uint8Array, 5122: Int16Array, 5123: Uint16Array, 5125: U32, 5126: F32 };
  function attr(i) {
    const a = glb.accessors[i],
      vw = glb.bufferViews[a.bufferView];
    const C = types[a.componentType];
    return new C(
      bytes,
      base + (vw.byteOffset || 0) + (a.byteOffset || 0),
      a.type === 'SCALAR' ? a.count : vw.byteLength / C.BYTES_PER_ELEMENT,
    );
  }
  const scale = glb.nodes[0].scale[0];
  // Decode embedded JPEG albedo maps, bounded in parallel to conserve RAM.
  const textures = [];
  const images = glb.images || [];
  let next = 0;
  async function worker() {
    while (next < images.length && !signal.aborted) {
      const index = next++,
        im = images[index],
        v = glb.bufferViews[im.bufferView];
      const b = new Blob([new Uint8Array(bytes, base + (v.byteOffset || 0), v.byteLength)], {
        type: im.mimeType,
      });
      try {
        textures[index] = await decoded(b, TEX, TEX);
      } catch {
        textures[index] = null;
      }
    }
  }
  const ready = Promise.all([worker(), worker(), worker()]);
  let nv = 0,
    ni = 0;
  const structure = [],
    rooms = [];
  for (const mesh of glb.meshes)
    for (const p of mesh.primitives) {
      const m = glb.materials[p.material];
      // Transparent glazing has separate frames. Retain the unobstructed view.
      if (m.alphaMode === 'BLEND') continue;
      nv += glb.accessors[p.attributes.POSITION].count;
      ni += glb.accessors[p.indices].count;
      (/^(Shell|Foundation|Ceiling|Main door)$/i.test(mesh.name) ? structure : rooms).push(p);
    }
  // Each block's tight 3D box allows whole pieces behind walls to be skipped.
  // The Morton sort takes place once. Never allocate per vertex in the frame loop.
  const attrs = new F32((nv + 2) * STEP),
    indices = new U32(ni),
    blocks = [];
  const morton = new U32(64),
    mortonY = new U32(8);
  for (let i = 0; i < 64; i++)
    for (let b = 0; b < 6; b++) morton[i] |= ((i >> b) & 1) << (b < 3 ? 3 * b : 3 + b * 2);
  for (let i = 0; i < 8; i++) for (let b = 0; b < 3; b++) mortonY[i] |= ((i >> b) & 1) << (b * 3 + 2);
  let offset = 0,
    ip = 0;
  function consume(pr) {
    const at = pr.attributes,
      pos = attr(at.POSITION),
      rgb = attr(at.COLOR_0);
    const uv = at.TEXCOORD_0 != null ? attr(at.TEXCOORD_0) : null;
    const idx = attr(pr.indices),
      n = glb.accessors[at.POSITION].count;
    const mat = glb.materials[pr.material].pbrMetallicRoughness,
      f = mat.baseColorFactor || [1, 1, 1, 1];
    const map = mat.baseColorTexture;
    const page = map && uv ? glb.textures[map.index].source : -1;
    const xf = map?.extensions?.KHR_texture_transform;
    const uvUnit = uv instanceof Uint16Array ? TEX / 65535 : TEX;
    const uvX = (xf?.scale?.[0] ?? 1) * uvUnit,
      uvY = (xf?.scale?.[1] ?? 1) * uvUnit;
    const offX = (((xf?.offset?.[0] ?? 0) % 1) + 1) * TEX,
      offY = (((xf?.offset?.[1] ?? 0) % 1) + 1) * TEX;
    for (let i = 0; i < n; i++) {
      const dst = (offset + i) * STEP,
        j = i * 4;
      attrs[dst] = pos[j] * scale;
      attrs[dst + 1] = pos[j + 1] * scale;
      attrs[dst + 2] = pos[j + 2] * scale;
      attrs[dst + 3] = rgb[j] * f[0];
      attrs[dst + 4] = rgb[j + 1] * f[1];
      attrs[dst + 5] = rgb[j + 2] * f[2];
      if (uv) {
        attrs[dst + 6] = uv[i * 2] * uvX + offX;
        attrs[dst + 7] = uv[i * 2 + 1] * uvY + offY;
      }
    }
    const nt = idx.length / 3;
    const sort = nt <= 131072 ? new U32(nt) : new Float64Array(nt);
    const stride = nt <= 131072 ? 131072 : 16777216;
    for (let i = 0, t = 0; i < nt; i++, t += 3) {
      const a = (offset + idx[t]) * STEP,
        b = (offset + idx[t + 1]) * STEP,
        c = (offset + idx[t + 2]) * STEP;
      const x = Math.max(0, Math.min(63, (32 + (attrs[a] + attrs[b] + attrs[c]) * 1.7) | 0));
      const z = Math.max(0, Math.min(63, (32 + (attrs[a + 2] + attrs[b + 2] + attrs[c + 2]) * 2.35) | 0));
      const y = Math.max(0, Math.min(7, ((attrs[a + 1] + attrs[b + 1] + attrs[c + 1]) * 0.81) | 0));
      sort[i] = (morton[x] | (morton[z] << 1) | mortonY[y]) * stride + i;
    }
    sort.sort();
    for (let first = 0; first < nt; first += BLOCK) {
      const begin = ip,
        end = Math.min(nt, first + BLOCK);
      let lx = Infinity,
        ly = Infinity,
        lz = Infinity,
        hx = -Infinity,
        hy = -Infinity,
        hz = -Infinity;
      for (let i = first; i < end; i++) {
        const j = (sort[i] & (stride - 1)) * 3;
        for (let k = j; k < j + 3; k++) {
          const index = offset + idx[k],
            a = index * STEP;
          indices[ip++] = index;
          lx = Math.min(lx, attrs[a]);
          hx = Math.max(hx, attrs[a]);
          ly = Math.min(ly, attrs[a + 1]);
          hy = Math.max(hy, attrs[a + 1]);
          lz = Math.min(lz, attrs[a + 2]);
          hz = Math.max(hz, attrs[a + 2]);
        }
      }
      blocks.push({
        begin,
        end: ip,
        page,
        x: (lx + hx) * 0.5,
        y: (ly + hy) * 0.5,
        z: (lz + hz) * 0.5,
        ex: (hx - lx) * 0.5 + 0.0002,
        ey: (hy - ly) * 0.5 + 0.0002,
        ez: (hz - lz) * 0.5 + 0.0002,
      });
    }
    offset += n;
  }
  let checkpoint = performance.now();
  for (const p of structure) consume(p);

  for (const p of rooms) {
    if (signal.aborted) return null;
    consume(p);
    if (performance.now() - checkpoint > 24) {
      await new Promise((resolve) => setTimeout(resolve, 0));
      checkpoint = performance.now();
    }
  }
  await ready;
  return { nv, attrs, indices, blocks, textures };
}
function frame(w, h, ctx) {
  const image = ctx.createImageData(w, h),
    tw = Math.ceil(w / TILE),
    th = Math.ceil(h / TILE);
  return {
    w,
    h,
    image,
    pixels: new U32(image.data.buffer),
    depth: new F32(w * h),
    tw,
    th,
    hz: new F32(tw * th),
  };
}
function occlusion(f) {
  const { w, h, depth, hz } = f;
  for (let y = 0, q = 0; y < h; y += TILE) {
    const hi = Math.min(h, y + TILE);
    for (let x = 0; x < w; x += TILE, q++) {
      let d = Infinity;
      const hiX = Math.min(w, x + TILE);
      outer: for (let j = y; j < hi; j++) {
        for (let i = j * w + x, stop = j * w + hiX; i < stop; i++) {
          d = Math.min(d, depth[i]);
          if (!d) break outer;
        }
      }
      hz[q] = d;
    }
  }
}
function skyFill(f, sky, F, yaw, lat) {
  const { w, h, depth, pixels } = f;
  const S = Math.sin(lat),
    C = Math.cos(lat),
    inv = 1 / F,
    ox = (w - 1) * 0.5,
    oy = (h - 1) * 0.5;
  for (let j = 0, k = 0; j < h; j++) {
    const y = (j - oy) * inv,
      Y = S - y * C,
      Z = C + y * S;
    for (let i = 0; i < w; i++, k++)
      if (!depth[k]) {
        if (!sky) {
          pixels[k] = 0xffffeddf;
          continue;
        }
        const x = (i - ox) * inv;
        const u = (1536 + ((yaw + Math.atan2(x, Z)) * 1024) / Math.PI + 8192) & 2047;
        const v =
          Math.min(1023, Math.max(0, 512 - (Math.asin(Y / Math.sqrt(1 + x * x + y * y)) * 1024) / Math.PI)) |
          0;
        pixels[k] = sky[(v << 11) + u];
      }
  }
}
export async function cpuWalk(canvas, file, panorama, signal) {
  const ctx = canvas.getContext('2d', { alpha: false });
  if (!ctx) throw Error('A 2D rendering context is required');
  const [parts, sky] = await Promise.all([
    load(file, signal),
    panorama
      ? decoded(panorama, 2048, 1024)
          .then((data) => new U32(data.buffer))
          .catch(() => null)
      : null,
  ]);
  if (signal.aborted) throw Error('Interrupted');
  const { nv, attrs: A, indices, blocks, textures } = parts;
  const X = new F32(nv + 2),
    Y = new F32(nv + 2),
    Z = new F32(nv + 2),
    seen = new U32(nv);
  const lut = new Uint8Array(65536);
  // Vertex lighting is linear, texture pixels are sRGB. Combine them in linear space.
  for (let j = 0; j < 256; j++) {
    let u = j / 255;
    u = u <= 0.04045 ? u / 12.92 : Math.pow((u + 0.055) / 1.055, 2.4);
    for (let i = 0; i < 256; i++) {
      const l = (i * u) / 255;
      lut[(j << 8) + i] = Math.round(
        255 * (l <= 0.0031308 ? 12.92 * l : 1.055 * Math.pow(l, 1 / 2.4) - 0.055),
      );
    }
  }
  const heads = new Int32Array(40),
    nextIdx = new Int32Array(blocks.length);
  const frames = [null, null];
  let stamp = 0,
    W = 0,
    H = 0,
    cx = 0,
    cy = 0,
    F = 0,
    sx = 0,
    cxA = 0,
    sl = 0,
    cl = 0;
  let eyeX, eyeY, eyeZ, pixels, depth, tex, fast;
  function project(i) {
    seen[i] = stamp;
    const a = i * STEP,
      dx = A[a] - eyeX,
      dy = A[a + 1] - eyeY,
      dz = A[a + 2] - eyeZ;
    const forward = dx * cxA + dz * sx,
      d = forward * cl + dy * sl;
    Z[i] = d;
    const f = F / Math.max(NEAR, d);
    X[i] = cx + f * (dz * cxA - dx * sx);
    Y[i] = cy + f * (forward * sl - dy * cl);
  }
  // Intersection of a visible->hidden edge with the near plane. Two spare
  // slots hold the newly formed vertices, including their colour and UV.
  function cut(a, b, c) {
    const t = (Z[a] - NEAR) / (Z[a] - Z[b]),
      s = 1 - t;
    const w = (s * Z[a]) / NEAR;
    X[c] = cx + (X[a] - cx) * w + (X[b] - cx) * t;
    Y[c] = cy + (Y[a] - cy) * w + (Y[b] - cy) * t;
    Z[c] = NEAR;
    for (let k = 3; k < 8; k++) A[c * STEP + k] = s * A[a * STEP + k] + t * A[b * STEP + k];
  }
  function clipped(a, b, c) {
    const m = nv,
      n = nv + 1;
    if (Z[a] < NEAR) {
      if (Z[b] >= NEAR) {
        const t = a;
        a = b;
        b = c;
        c = t;
      } else {
        const t = a;
        a = c;
        c = b;
        b = t;
      }
    }
    if (Z[b] < NEAR && Z[c] < NEAR) {
      cut(a, b, m);
      cut(a, c, n);
      tri(a, m, n);
    } else {
      if (Z[b] < NEAR) {
        const t = c;
        c = b;
        b = t;
      }
      cut(a, c, m);
      cut(b, c, n);
      tri(a, b, n);
      tri(a, n, m);
    }
  }
  function tri(a, b, c) {
    if ((X[a] < 0 && X[b] < 0 && X[c] < 0) || (X[a] >= W && X[b] >= W && X[c] >= W)) return;

    if (Y[a] > Y[b]) {
      const i = a;
      a = b;
      b = i;
    }
    if (Y[b] > Y[c]) {
      const i = b;
      b = c;
      c = i;
    }
    if (Y[a] > Y[b]) {
      const i = a;
      a = b;
      b = i;
    }
    const y0 = Y[a],
      y1 = Y[b],
      y2 = Y[c];
    const lo = Math.max(0, Math.ceil(y0)),
      hi = Math.min(H - 1, Math.floor(y2));
    if (hi < lo) return;
    const x0 = X[a],
      x1 = X[b],
      x2 = X[c];
    const ax = x1 - x0,
      ay = y1 - y0,
      bx = x2 - x0,
      by = y2 - y0;
    const det = ax * by - ay * bx;
    if (Math.abs(det) < 0.00001 || by === 0) return;
    const top = ay ? ax / ay : 0,
      bot = y2 > y1 ? (x2 - x1) / (y2 - y1) : 0,
      long = bx / by;
    const qa = 1 / Z[a],
      qb = 1 / Z[b],
      qc = 1 / Z[c];
    const du = (by / det) * qb,
      dv = (-ay / det) * qc,
      dw = ((ay - by) / det) * qa;
    const ai = a * STEP,
      bi = b * STEP,
      ci = c * STEP;
    const ar = A[ai + 3],
      ag = A[ai + 4],
      ab = A[ai + 5],
      au = A[ai + 6],
      av = A[ai + 7];
    const br = A[bi + 3],
      bg = A[bi + 4],
      bb = A[bi + 5],
      bu = A[bi + 6],
      bv = A[bi + 7];
    const cr = A[ci + 3],
      cg = A[ci + 4],
      cb = A[ci + 5],
      cu = A[ci + 6],
      cv = A[ci + 7];
    for (let j = lo; j <= hi; j++) {
      const dy = j - y0;
      const lineA = x0 + dy * long,
        lineB = j < y1 || y2 === y1 ? x0 + dy * top : x1 + (j - y1) * bot;
      const start = Math.max(0, Math.ceil(Math.min(lineA, lineB) - 0.00003));
      const end = Math.min(W - 1, Math.floor(Math.max(lineA, lineB) + 0.00003));
      if (end < start) continue;
      const dx = start - x0,
        u0 = (dx * by - dy * bx) / det,
        v0 = (dy * ax - dx * ay) / det;
      let u = u0 * qb,
        v = v0 * qc,
        w = (1 - u0 - v0) * qa;
      for (let p = j * W + start, stop = j * W + end; p <= stop; p++, u += du, v += dv, w += dw) {
        const q = w + u + v;
        if (q <= depth[p]) continue;
        depth[p] = q;
        const k = 1 / q;
        const r = (k * (ar * w + br * u + cr * v) + 0.5) | 0,
          g = (k * (ag * w + bg * u + cg * v) + 0.5) | 0,
          b = (k * (ab * w + bb * u + cb * v) + 0.5) | 0;
        let R = 255,
          G = 255,
          B = 255;
        if (tex) {
          const x = k * (au * w + bu * u + cu * v),
            y = k * (av * w + bv * u + cv * v);
          const tp = (((Math.floor(y) & 511) << 9) + (Math.floor(x) & 511)) << 2;
          R = tex[tp];
          G = tex[tp + 1];
          B = tex[tp + 2];
        }
        pixels[p] = 0xff000000 | (lut[(B << 8) + b] << 16) | (lut[(G << 8) + g] << 8) | lut[(R << 8) + r];
      }
    }
  }
  function draw(x, y, z, yaw, lat, vfov, drag) {
    if (!Number.isFinite(x + y + z + yaw + lat + vfov)) return;
    fast = !!drag;
    const ww = canvas.clientWidth || 1;
    const hh = canvas.clientHeight || 1;
    const scale = Math.min(2.75, Math.sqrt((fast ? 190000 : 1770000) / (ww * hh)));
    W = Math.max(2, Math.round(ww * scale));
    H = Math.max(2, Math.round(hh * scale));
    const id = fast ? 0 : 1;
    let f = frames[id];
    if (!f || f.w !== W || f.h !== H) frames[id] = f = frame(W, H, ctx);
    if (canvas.width !== W) canvas.width = W;
    if (canvas.height !== H) canvas.height = H;
    pixels = f.pixels;
    depth = f.depth;
    depth.fill(0);
    cx = (W - 1) * 0.5;
    cy = (H - 1) * 0.5;
    F = (0.5 * H) / Math.tan(Math.min(3.02, Math.max(0.12, vfov)) * 0.5);
    sx = Math.sin(yaw);
    cxA = Math.cos(yaw);
    sl = Math.sin(lat);
    cl = Math.cos(lat);
    eyeX = (x - 126) * 0.00978 - 4.78;
    eyeY = z;
    eyeZ = (y - 142) * 0.00978 - 3.565;
    stamp++;
    const ax = Math.abs(cxA),
      az = Math.abs(sx),
      al = Math.abs(sl);
    const side = (W * 0.5 + 0.1) / F,
      up = (H * 0.5 + 0.1) / F;
    // Traverse front to back in coarse depth bands. A tile only rejects
    // geometry once every pixel is covered by a closer opaque surface.
    heads.fill(-1);
    for (let j = blocks.length - 1; j >= 0; j--) {
      const b = blocks[j],
        dx = b.x - eyeX,
        dy = b.y - eyeY,
        dz = b.z - eyeZ,
        fw = dx * cxA + dz * sx,
        ef = ax * b.ex + az * b.ez,
        d = fw * cl + dy * sl,
        ez = ef * cl + al * b.ey;
      const far = d + ez;
      if (far < NEAR) continue;
      if (Math.abs(dz * cxA - dx * sx) - az * b.ex - ax * b.ez > side * far) continue;
      if (Math.abs(fw * sl - dy * cl) - ef * al - cl * b.ey > up * far) continue;
      const b0 = Math.min(39, Math.max(0, ((d + 0.075 * ez) * 3.25) | 0));
      nextIdx[j] = heads[b0];
      heads[b0] = j;
    }
    let lastDraw = 0,
      updates = 0,
      seenBlocks = 0;
    for (let layer = 0; layer < heads.length; layer++) {
      if (heads[layer] < 0) continue;
      if (seenBlocks - lastDraw > (fast ? 148 : 600)) {
        occlusion(f);
        lastDraw = seenBlocks;
        updates++;
      }
      for (let j = heads[layer]; j >= 0; j = nextIdx[j]) {
        const b = blocks[j],
          dx = b.x - eyeX,
          dy = b.y - eyeY,
          dz = b.z - eyeZ;
        const fw = dx * cxA + dz * sx,
          ef = ax * b.ex + az * b.ez;
        const d = fw * cl + dy * sl,
          ez = ef * cl + al * b.ey;
        const far = d + ez,
          near = d - ez;
        if (far < NEAR) continue;
        const rx = dz * cxA - dx * sx,
          ex = az * b.ex + ax * b.ez;
        if (Math.abs(rx) - ex > side * far) continue;
        const ry = fw * sl - dy * cl,
          ey = ef * al + cl * b.ey;
        if (Math.abs(ry) - ey > up * far) continue;
        if (updates && near > NEAR) {
          const inv = 1 / near,
            fi = F / far,
            ni = F * inv;
          const x0 = Math.max(0, (cx + (rx - ex) * (rx < ex ? ni : fi) - 1) >> 3);
          const x1 = Math.min(f.tw - 1, (cx + (rx + ex) * (rx > -ex ? ni : fi) + 1) >> 3);
          const y0 = Math.max(0, (cy + (ry - ey) * (ry < ey ? ni : fi) - 1) >> 3);
          const y1 = Math.min(f.th - 1, (cy + (ry + ey) * (ry > -ey ? ni : fi) + 1) >> 3);
          let visible = false;
          outer: for (let iy = y0; iy <= y1; iy++)
            for (let ix = x0; ix <= x1; ix++) {
              if (f.hz[iy * f.tw + ix] <= inv) {
                visible = true;
                break outer;
              }
            }
          if (!visible) continue;
        }
        seenBlocks++;
        tex = b.page < 0 ? null : textures[b.page];
        for (let p = b.begin; p < b.end; p += 3) {
          const i = indices[p],
            k = indices[p + 1],
            l = indices[p + 2];
          if (seen[i] !== stamp) project(i);
          if (seen[k] !== stamp) project(k);
          if (seen[l] !== stamp) project(l);
          if (Z[i] >= NEAR && Z[k] >= NEAR && Z[l] >= NEAR) tri(i, k, l);
          else if (Z[i] >= NEAR || Z[k] >= NEAR || Z[l] >= NEAR) clipped(i, k, l);
        }
      }
    }
    skyFill(f, sky, F, yaw, lat);
    ctx.putImageData(f.image, 0, 0);
  }
  return {
    draw(cam, moving) {
      draw(cam.x, cam.y, 1.46, cam.yaw, cam.lat, 2 * Math.atan(cam.fov), moving);
    },
    release() {
      frames.fill(null);
      textures.length = 0;
    },
  };
}
