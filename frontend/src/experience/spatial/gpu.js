/* Marine uses pre-lit, quantised GLBs. We retain the original GPU-ready byte
   strides, linear vertex light and sRGB albedo. Only this asset layout is
   accepted. No scene framework, external buffers or global animation loop. */
const vs = `#version 300 es
precision highp float;
precision highp int;
layout(location=0) in vec3 point;
layout(location=1) in vec4 tint;
layout(location=2) in vec2 uv;
uniform vec3 rightward, upward, forward, eye;
uniform vec2 projection, offset;
uniform float scale;
uniform int pass;
uniform bool orbit;
out vec4 colour;
out vec2 st;
out vec3 direction;
void main(){
  colour=tint;
  st=uv;
  if(pass==2){
    vec2 p=vec2(gl_VertexID==1 ? 3.0:-1.0,gl_VertexID==2 ? 3.0:-1.0);
    direction=forward+rightward*p.x/projection.x+upward*p.y/projection.y;
    gl_Position=vec4(p, 0.999999, 1.0);
    return;
  }
  direction=forward;
  vec3 delta=point*scale-eye;
  vec2 xy=vec2(dot(delta,rightward),dot(delta,upward))*projection;
  float depth=dot(delta,forward);
  if(orbit){
    gl_Position=vec4(xy+offset,depth/12.,1.);
  }else{
    gl_Position=vec4(xy,depth*1.0015-.060045,depth);
  }
}`;
const fs = `#version 300 es
precision highp float;
precision highp int;
in vec4 colour;
in vec2 st;
in vec3 direction;
uniform sampler2D albedo;
uniform vec4 factor;
uniform int pass;
out vec4 fragment;
vec3 srgb(vec3 light){
  return mix(12.92*light,1.055*pow(max(light,vec3(0.)),vec3(1./2.4))-.055,greaterThan(light,vec3(.0031308)));
}
void main(){
  if(pass==2){
    vec3 n=normalize(direction);
    vec2 p=vec2(.75+atan(n.z,n.x)/6.283185307, .5-asin(clamp(n.y,-1.,1.))/3.141592654);
    fragment=vec4(srgb(texture(albedo,p).rgb),1.);
  }else{
    vec4 c=colour*factor;
    if(pass==1)c*=texture(albedo,st);
    fragment=vec4(srgb(c.rgb),c.a);
  }
}`;

// Allocate exactly one GPU attribute buffer and one element buffer per slice.
// This path only consumes the compact data prepared for VV Interio.
export async function gpu(canvas, gl, orbit, file, sky, signal) {
  const clean = [];
  let disposed = false;
  function release() {
    if (disposed) return;
    disposed = true;
    for (let j = clean.length - 1; j >= 0; j--) clean[j]();
    clean.length = 0;
  }
  function own(resource, remove) {
    if (!resource) throw Error('WebGL allocation failed');
    clean.push(() => remove.call(gl, resource));
    return resource;
  }
  function current() {
    if (signal.aborted || gl.isContextLost() || disposed) throw Error('Interrupted');
  }
  function compile(kind, src) {
    const s = own(gl.createShader(kind), gl.deleteShader);
    gl.shaderSource(s, src);
    gl.compileShader(s);
    if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw Error(gl.getShaderInfoLog(s));
    return s;
  }
  try {
    current();
    const program = own(gl.createProgram(), gl.deleteProgram);
    gl.attachShader(program, compile(gl.VERTEX_SHADER, vs));
    gl.attachShader(program, compile(gl.FRAGMENT_SHADER, fs));
    gl.linkProgram(program);
    if (!gl.getProgramParameter(program, gl.LINK_STATUS)) throw Error(gl.getProgramInfoLog(program));
    gl.useProgram(program);
    const u = {};
    for (const key of [
      'projection',
      'scale',
      'orbit',
      'eye',
      'rightward',
      'upward',
      'forward',
      'pass',
      'factor',
      'offset',
    ])
      u[key] = gl.getUniformLocation(program, key);
    gl.uniform1i(u.orbit, orbit ? 1 : 0);
    const dv = new DataView(file);
    if (dv.getUint32(0, true) !== 0x46546c67) throw Error('Invalid model');
    const len = dv.getUint32(12, true),
      base = 28 + len;
    const doc = JSON.parse(new TextDecoder().decode(new Uint8Array(file, 20, len)));
    gl.uniform1f(u.scale, doc.nodes[0].scale[0]);
    const ext = gl.getExtension('EXT_texture_filter_anisotropic');
    const textures = [];
    // Bound transient decoded-image memory. Uploaded image sources are closed
    // immediately and never retained as part of the interactive scene.
    for (let j = 0; j < doc.images.length + (sky ? 1 : 0); j++) {
      const ref = doc.images[j],
        v = ref && doc.bufferViews[ref.bufferView];
      const blob = ref
        ? new Blob([new Uint8Array(file, base + (v.byteOffset || 0), v.byteLength)], { type: ref.mimeType })
        : sky;
      const bitmap = await createImageBitmap(blob);
      try {
        current();
        const tex = own(gl.createTexture(), gl.deleteTexture);
        gl.bindTexture(gl.TEXTURE_2D, tex);
        gl.texImage2D(gl.TEXTURE_2D, 0, gl.SRGB8_ALPHA8, gl.RGBA, gl.UNSIGNED_BYTE, bitmap);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
        if (!ref) gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
        if (ext)
          gl.texParameterf(
            gl.TEXTURE_2D,
            ext.TEXTURE_MAX_ANISOTROPY_EXT,
            Math.min(4, gl.getParameter(ext.MAX_TEXTURE_MAX_ANISOTROPY_EXT)),
          );
        gl.generateMipmap(gl.TEXTURE_2D);
        textures[j] = tex;
      } finally {
        bitmap.close();
      }
    }
    function buffer(target, i) {
      const a = doc.accessors[i],
        v = doc.bufferViews[a.bufferView];
      gl.bindBuffer(target, own(gl.createBuffer(), gl.deleteBuffer));
      gl.bufferData(target, new Uint8Array(file, base + (v.byteOffset || 0), v.byteLength), gl.STATIC_DRAW);
      return [a, v];
    }
    function attr(i, location, count) {
      const [a, v] = buffer(gl.ARRAY_BUFFER, i);
      gl.enableVertexAttribArray(location);
      gl.vertexAttribPointer(
        location,
        count,
        a.componentType,
        !!a.normalized,
        v.byteStride || 0,
        a.byteOffset || 0,
      );
    }
    const parts = [];
    for (const mesh of doc.meshes)
      for (const prim of mesh.primitives) {
        const mat = doc.materials[prim.material],
          m = mat.pbrMetallicRoughness;
        const vao = own(gl.createVertexArray(), gl.deleteVertexArray);
        gl.bindVertexArray(vao);
        attr(prim.attributes.POSITION, 0, 3);
        attr(prim.attributes.COLOR_0, 1, 4);
        if (m.baseColorTexture) attr(prim.attributes.TEXCOORD_0, 2, 2);
        const [index] = buffer(gl.ELEMENT_ARRAY_BUFFER, prim.indices);
        parts.push({
          vao,
          texture: m.baseColorTexture ? textures[doc.textures[m.baseColorTexture.index].source] : null,
          factor: m.baseColorFactor || [1, 1, 1, 1],
          glass: mat.alphaMode === 'BLEND',
          count: index.count,
          type: index.componentType,
          offset: index.byteOffset || 0,
        });
      }
    parts.sort((a, b) => Number(a.glass) - Number(b.glass));
    gl.bindVertexArray(null);
    gl.enable(gl.DEPTH_TEST);
    gl.blendFuncSeparate(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA, gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    gl.clearColor(0.969, 0.958, 0.93, orbit ? 0 : 1);
    if (gl.getError() !== gl.NO_ERROR) throw Error('GPU memory unavailable');
    function draw(cam, moving) {
      const w = canvas.clientWidth || 1,
        h = canvas.clientHeight || 1;
      const density = Math.min(
        window.devicePixelRatio || 1,
        2.25,
        Math.sqrt((moving ? 1470000 : 2950000) / (w * h)),
      );
      const width = Math.round(w * density),
        height = Math.round(h * density);
      if (canvas.width !== width || canvas.height !== height) {
        canvas.width = width;
        canvas.height = height;
        gl.viewport(0, 0, width, height);
      }
      const { yaw, lat, x, y, fov } = cam,
        sy = Math.sin(yaw),
        cy = Math.cos(yaw),
        sp = Math.sin(lat),
        cp = Math.cos(lat);
      if (orbit) {
        gl.uniform3f(u.eye, 0, 1.31, 0);
        gl.uniform3f(u.rightward, cy, 0, -sy);
        gl.uniform3f(u.upward, -sy * sp, cp, -cy * sp);
        gl.uniform3f(u.forward, -sy * cp, -sp, -cy * cp);
        gl.uniform2f(u.projection, (2 * cam.scale) / w, (2 * cam.scale) / h);
        gl.uniform2f(u.offset, (2 * cam.panX) / w, (-2 * cam.panY) / h);
      } else {
        gl.uniform3f(u.eye, (x - 126) * 0.00978 - 4.78, 1.46, (y - 142) * 0.00978 - 3.565);
        gl.uniform3f(u.rightward, -sy, 0, cy);
        gl.uniform3f(u.upward, -cy * sp, cp, -sy * sp);
        gl.uniform3f(u.forward, cy * cp, sp, sy * cp);
        gl.uniform2f(u.projection, h / (w * fov), 1 / fov);
      }
      gl.depthMask(true);
      gl.disable(gl.BLEND);
      gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
      if (!orbit && sky) {
        gl.uniform1i(u.pass, 2);
        gl.bindVertexArray(null);
        gl.bindTexture(gl.TEXTURE_2D, textures[textures.length - 1]);
        gl.drawArrays(gl.TRIANGLES, 0, 3);
      }
      for (const p of parts) {
        if (p.glass) {
          gl.enable(gl.BLEND);
          gl.depthMask(false);
        }
        gl.bindVertexArray(p.vao);
        gl.uniform1i(u.pass, p.texture ? 1 : 0);
        gl.uniform4fv(u.factor, p.factor);
        if (p.texture) gl.bindTexture(gl.TEXTURE_2D, p.texture);
        gl.drawElements(gl.TRIANGLES, p.count, p.type, p.offset);
      }
    }
    return { draw, release };
  } catch (error) {
    release();
    throw error;
  }
}
