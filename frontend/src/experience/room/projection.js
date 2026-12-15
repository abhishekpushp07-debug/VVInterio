// Marine's equirectangular images are +Z up, with the UV seam a quarter-turn from +X.
const TAU = Math.PI * 2;

export function lens(width, height, zoom) {
  const aspect = width / height;
  const y = Math.min(1.18, Math.max(0.66, 0.91 / aspect), 1.18 / aspect) / zoom;
  return [y * aspect, y];
}

function resized(image, limit) {
  if (image.width <= limit) return image;
  const copy = document.createElement("canvas");
  copy.width = limit;
  copy.height = limit / 2;
  copy.getContext("2d").drawImage(image, 0, 0, copy.width, copy.height);
  return copy;
}

function gpu(gl) {
  const program = gl.createProgram();
  function shader(type, body) {
    const stage = gl.createShader(type);
    gl.shaderSource(stage, "#version 300 es\n" + body);
    gl.compileShader(stage);
    gl.attachShader(program, stage);
    gl.deleteShader(stage);
  }
  shader(gl.VERTEX_SHADER, `
    out vec2 q;
    void main() {
      q = vec2((gl_VertexID << 1) & 2, gl_VertexID & 2) * 2.0 - 1.0;
      gl_Position = vec4(q, 0., 1.);
    }`);
  shader(gl.FRAGMENT_SHADER, `
    precision highp float;
    uniform mat3 camera;
    uniform vec2 scale;
    uniform sampler2D panorama;
    in vec2 q;
    out vec4 color;
    void main() {
      vec3 ray = normalize(camera * vec3(q * scale, 1.));
      vec2 uv = vec2(atan(ray.y, ray.x) / 6.283185307 + .75,
                     .5 - asin(clamp(ray.z, -1., 1.)) / 3.141592654);
      // Correct the seam's finite differences before choosing mip levels.
      vec2 x = dFdx(uv), y = dFdy(uv);
      x.x -= round(x.x);
      y.x -= round(y.x);
      color = vec4(textureGrad(panorama, uv, x, y).rgb, 1.);
    }`);
  gl.linkProgram(program);
  if (!gl.getProgramParameter(program, gl.LINK_STATUS)) {
    gl.deleteProgram(program);
    throw new Error("Panorama projection unavailable");
  }
  const camera = gl.getUniformLocation(program,"camera");
  const scale = gl.getUniformLocation(program,"scale");
  const limit = gl.getParameter(gl.MAX_TEXTURE_SIZE);
  const texture = gl.createTexture();
  gl.useProgram(program);
  gl.bindTexture(gl.TEXTURE_2D,texture);
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.REPEAT);
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);
  return {
    hardware: true,
    load(image) {
      gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,resized(image,limit));
      gl.generateMipmap(gl.TEXTURE_2D);
      if (gl.getError() !== gl.NO_ERROR) throw new Error("Panorama texture unavailable");
    },
    draw(w,h,a,b,s,t,x,y) {
      gl.viewport(0,0,w,h);
      gl.uniformMatrix3fv(camera,false,[-b,a,0,-a*s,-b*s,t,a*t,b*t,s]);
      gl.uniform2f(scale,x,y);
      gl.drawArrays(gl.TRIANGLES,0,3);
    },
    release() {
      gl.deleteTexture(texture);
      gl.deleteProgram(program);
      gl.getExtension("WEBGL_lose_context")?.loseContext();
    }
  };
}

// Low-memory and WebGL-disabled browsers can still pan. Interpolate projected
// coordinates along short scanline runs, shrinking the runs near either pole.
function blend(x,y,w) {
  // Interpolate two channels in parallel. Both source pixels are opaque.
  const pair = ((x & 0xff00ff) * (256-w) + (y & 0xff00ff) * w) >>> 8;
  const mid = ((x & 0xff00) * (256-w) + (y & 0xff00) * w) >>> 8;
  return 0xff000000 | (mid & 0xff00) | (pair & 0xff00ff);
}
function software(ctx) {
  let source, stride, rows, frame, pixels;
  return {
    hardware: false,
    load(image) {
      const offscreen = document.createElement("canvas");
      offscreen.width = stride = Math.min(3072,image.width);
      offscreen.height = rows = stride / 2;
      const tmp = offscreen.getContext("2d");
      tmp.drawImage(image,0,0,stride,rows);
      source = new Uint32Array(tmp.getImageData(0,0,stride,rows).data.buffer);
      offscreen.width = offscreen.height = 1;
    },
    draw(w,h,a,b,s,t,sx,sy) {
      if (!frame || frame.width !== w || frame.height !== h) {
        frame = ctx.createImageData(w,h);
        pixels = new Uint32Array(frame.data.buffer);
      }
      const step = 2 * sx / w, base = Math.atan2(b,a) / TAU + 0.75;
      let pos = 0;
      for (let j=0; j<h; j++) {
        const y = (1 - (2*j+1)/h)*sy;
        const z = s+t*y, f = t-s*y;
        let x = -sx + 0.5*step;
        let u = (base + Math.atan2(x,f) / TAU) * stride - 0.5;
        let v = (0.5 - Math.atan2(z,Math.sqrt(x*x+f*f)) / Math.PI) * rows - 0.5;
        for (let i=0;i<w;) {
          const run = Math.min(w-i, x*x+f*f < 0.01 ? 1 : 8);
          x += run*step;
          const end = (base + Math.atan2(x,f) / TAU) * stride - 0.5;
          const high = (0.5 - Math.atan2(z,Math.sqrt(x*x+f*f)) / Math.PI) * rows - 0.5;
          const du = (end-u)/run, dv = (high-v)/run;
          for (let k=0;k<run;k++) {
            const col = ((u + stride)|0) % stride;
            const row = Math.min(rows-1,Math.max(0,v|0));
            const a = row*stride + col;
            const b = col === stride-1 ? a+1-stride : a+1;
            const below = row < rows-1 ? stride : 0;
            const wx = ((u+stride)*256) & 255;
            const wy = (Math.max(v,0)*256) & 255;
            pixels[pos++] = blend(blend(source[a],source[b],wx),blend(source[a+below],source[b+below],wx),wy);
            u += du;
            v += dv;
          }
          u = end;
          v = high;
          i += run;
        }
      }
      ctx.putImageData(frame,0,0);
    },
    release() { source = frame = pixels = null; }
  };
}

export function surface(container, onLoss) {
  function makeCanvas() {
    const panel = document.createElement("canvas");
    panel.setAttribute("aria-hidden","true");
    panel.style.visibility = "hidden";
    container.replaceChildren(panel);
    return panel;
  }
  let canvas = makeCanvas();
  let renderer;
  const gl = canvas.getContext("webgl2", {alpha:false, antialias:false, depth:false, powerPreference:"low-power"});
  if (gl) {
    try { renderer = gpu(gl); }
    catch { canvas = makeCanvas(); }
  }
  if (!renderer) renderer = software(canvas.getContext("2d", {alpha:false}));
  canvas.addEventListener("webglcontextlost",onLoss);

  return {
    load(image) {
      try { renderer.load(image); }
      catch (error) {
        if (!renderer.hardware) throw error;
        renderer.release();
        canvas.removeEventListener("webglcontextlost",onLoss);
        canvas = makeCanvas();
        renderer = software(canvas.getContext("2d", {alpha:false}));
        renderer.load(image);
      }
    },
    draw(width,height,basis,busy) {
      const maxPixels = renderer.hardware ? 3500000 : busy ? 205000 : 1600000;
      const ratio = Math.min(window.devicePixelRatio || 1,renderer.hardware ? 2 : 1.2,
        Math.sqrt(maxPixels / (width * height)));
      const w = Math.max(1,Math.round(width * ratio)), h = Math.max(1,Math.round(height * ratio));
      if (canvas.width !== w || canvas.height !== h) {
        canvas.width=w;
        canvas.height=h;
      }
      renderer.draw(w,h,...basis);
      canvas.style.visibility = "visible";
    },
    release() {
      canvas.removeEventListener("webglcontextlost",onLoss);
      renderer.release();
      canvas.remove();
    }
  };
}

