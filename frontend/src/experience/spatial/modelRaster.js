import { decoded } from './decode';
// Software rendering path for browsers that don't expose a GPU context.
// The mesh is the same quantized glTF used in the accelerated path.
export async function cpuModel(canvas, file, signal) {
  const size = new DataView(file).getUint32(12, true),
    base = 28 + size;
  const doc = JSON.parse(new TextDecoder().decode(new Uint8Array(file, 20, size)));
  function attribute(i) {
    const a = doc.accessors[i],
      v = doc.bufferViews[a.bufferView],
      type = {
        5120: Int8Array,
        5121: Uint8Array,
        5122: Int16Array,
        5123: Uint16Array,
        5125: Uint32Array,
        5126: Float32Array,
      }[a.componentType];
    return new type(
      file,
      base + (v.byteOffset || 0) + (a.byteOffset || 0),
      a.type === 'SCALAR' ? a.count : v.byteLength / type.BYTES_PER_ELEMENT,
    );
  }
  const ctx = canvas.getContext('2d', { alpha: true }),
    data = [],
    mul = doc.nodes[0].scale[0];
  const planes = await Promise.all(
    (doc.images || []).map(async (ref) => {
      const v = doc.bufferViews[ref.bufferView],
        bytes = new Uint8Array(file, base + (v.byteOffset || 0), v.byteLength);
      return decoded(new Blob([bytes], { type: 'image/jpeg' }), 512, 512);
    }),
  );
  if (signal.aborted) throw Error('Interrupted');
  for (const mesh of doc.meshes)
    for (const p of mesh.primitives) {
      const mat = doc.materials[p.material],
        f = mat.pbrMetallicRoughness.baseColorFactor || [1, 1, 1, 1];
      if (mat.alphaMode === 'BLEND') continue;
      const pos = attribute(p.attributes.POSITION),
        color = attribute(p.attributes.COLOR_0),
        idx = attribute(p.indices);
      const tex = mat.pbrMetallicRoughness.baseColorTexture,
        uv = tex ? Float32Array.from(attribute(p.attributes.TEXCOORD_0)) : null,
        texture = tex ? planes[doc.textures[tex.index].source] : null;
      if (uv) {
        const xf = tex.extensions?.KHR_texture_transform,
          u = doc.accessors[p.attributes.TEXCOORD_0].componentType === 5123 ? 1 / 65535 : 1;
        for (let j = 0; j < uv.length; j++)
          uv[j] = (uv[j] * u * (xf?.scale?.[j % 2] ?? 1) + (xf?.offset?.[j % 2] ?? 0)) * 512;
      }
      const n = pos.length / 4,
        r = new Float32Array(n),
        g = new Float32Array(n),
        b = new Float32Array(n);
      for (let i = 0; i < n; i++) {
        const j = i * 4;
        const ch = (k) => Math.min(255, Math.round(255 * Math.pow((color[j + k] / 255) * f[k], 0.45455)));
        r[i] = ch(0);
        g[i] = ch(1);
        b[i] = ch(2);
      }
      data.push({
        pos,
        idx,
        n,
        r,
        g,
        b,
        uv,
        texture,
        x: new Float32Array(n),
        y: new Float32Array(n),
        z: new Float32Array(n),
      });
    }
  function paint(cam, moving) {
    const yaw = cam.yaw,
      pitch = cam.lat;
    const ww = canvas.clientWidth || 1,
      hh = canvas.clientHeight || 1;
    const dpr = Math.min(moving ? 1 : 2.25, Math.sqrt((moving ? 322000 : 2850000) / (ww * hh)));
    const w = Math.round(ww * dpr),
      h = Math.round(hh * dpr);
    const a = Math.sin(yaw),
      b = Math.cos(yaw),
      s = Math.sin(pitch),
      c = Math.cos(pitch);
    const scale = cam.scale * dpr;
    const y0 = h * 0.5 + cam.panY * dpr;
    canvas.width = w;
    canvas.height = h;
    const fr = ctx.createImageData(w, h),
      pix = new Uint32Array(fr.data.buffer),
      depth = new Float32Array(w * h);
    depth.fill(-100);
    for (const { pos, idx, n, r, g, b: blue, uv, texture, x, y, z } of data) {
      for (let i = 0; i < n; i++) {
        const u = pos[i * 4] * mul,
          v = pos[i * 4 + 1] * mul - 1.31,
          t = pos[i * 4 + 2] * mul,
          k = a * u + b * t;
        x[i] = w * 0.5 + cam.panX * dpr + scale * (b * u - a * t);
        y[i] = y0 + scale * (s * k - c * v);
        z[i] = c * k + s * v;
      }
      for (let k = 0; k < idx.length; k += 3) {
        const i0 = idx[k],
          i1 = idx[k + 1],
          i2 = idx[k + 2],
          x0 = x[i0],
          y1 = y[i1],
          x1 = x[i1],
          y2 = y[i2],
          x2 = x[i2],
          yy = y[i0];
        const ax = x1 - x0,
          ay = y1 - yy,
          bx = x2 - x0,
          by = y2 - yy,
          det = ax * by - bx * ay;
        if (Math.abs(det) < 0.03) continue;
        const xlo = Math.max(0, Math.ceil(Math.min(x0, x1, x2))),
          xhi = Math.min(w - 1, Math.floor(Math.max(x0, x1, x2)));
        const ylo = Math.max(0, Math.ceil(Math.min(yy, y1, y2))),
          yhi = Math.min(h - 1, Math.floor(Math.max(yy, y1, y2)));
        const du = by / det,
          dv = -ay / det;
        for (let j = ylo; j <= yhi; j++) {
          let u = ((xlo - x0) * by - (j - yy) * bx) / det,
            v = ((j - yy) * ax - (xlo - x0) * ay) / det;
          for (let i = xlo, t = j * w + i; i <= xhi; i++, t++, u += du, v += dv) {
            const a0 = 1 - u - v;
            if (a0 < 0 || u < 0 || v < 0) continue;
            const d = z[i0] * a0 + z[i1] * u + z[i2] * v;
            if (depth[t] >= d) continue;
            depth[t] = d;
            let rr = (r[i0] * a0 + r[i1] * u + r[i2] * v) | 0,
              gg = (g[i0] * a0 + g[i1] * u + g[i2] * v) | 0,
              bb = (blue[i0] * a0 + blue[i1] * u + blue[i2] * v) | 0;
            if (texture) {
              const uu = uv[i0 * 2] * a0 + uv[i1 * 2] * u + uv[i2 * 2] * v;
              const vv = uv[i0 * 2 + 1] * a0 + uv[i1 * 2 + 1] * u + uv[i2 * 2 + 1] * v;
              const tpos = ((Math.floor(vv) & 511) * 512 + (Math.floor(uu) & 511)) * 4;
              rr = (rr * texture[tpos]) / 255;
              gg = (gg * texture[tpos + 1]) / 255;
              bb = (bb * texture[tpos + 2]) / 255;
            }
            pix[t] = 0xff000000 | (bb << 16) | (gg << 8) | rr;
          }
        }
      }
    }
    ctx.putImageData(fr, 0, 0);
  }
  return {
    draw: paint,
    release() {
      data.length = 0;
      planes.length = 0;
    },
  };
}
