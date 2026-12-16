import {lens, surface} from "./projection";

const clamp = (v,lo,hi) => Math.max(lo,Math.min(v,hi));
const DEG = Math.PI / 180;
const ZOOM_MIN = 0.8, ZOOM_MAX = 2.5, MAX_TILT = 89 * DEG;

export function poseFromLink(home, params) {
  function read(key, fallback, min, max) {
    const raw = params.get(key);
    return raw && raw.trim() && Number.isFinite(+raw) ? clamp(+raw,min,max) : fallback;
  }
  return {
    yaw: read("yaw",home.yaw / DEG,-180,180) * DEG,
    pitch: read("pitch",home.pitch / DEG,-89,89) * DEG,
    zoom: read("zoom",home.zoom,ZOOM_MIN,ZOOM_MAX)
  };
}

export function poseForLink({yaw,pitch,zoom}) {
  return {
    yaw:(Math.atan2(Math.sin(yaw),Math.cos(yaw))/DEG).toFixed(2),
    pitch:(pitch/DEG).toFixed(2), zoom:zoom.toFixed(3)
  };
}

function placeDoors(pins,width,height,[a,b,s,t,sx,sy]) {
  const visible = [];
  for (const {pin,dx,dy,dz} of pins) {
    const along = a*dx+b*dy;
    const depth = t*along+s*dz;
    const x = (0.5+0.5*(-b*dx+a*dy)/(depth*sx))*width;
    const y = (0.5-0.5*(t*dz-s*along)/(depth*sy))*height;
    if (!(depth >= 0.01 && x >= 63 && x <= width-112 && y >= 80 &&
      y <= height-(width < 760 && height > 430 ? 174 : 102))) {
      pin.hidden = true;
      continue;
    }
    visible.push({pin,x,y,score:(x-width/2)**2+(y-height/2)**2});
  }
  // Aiming at the ensuite must take priority over a nearby Dining label.
  // Sort at most four projected points. Never reorder the accessible links.
  visible.sort((p,q)=>p.score-q.score);
  const used = [];
  for (const point of visible) {
    const {pin,x,y} = point;
    pin.hidden = used.some(p=>Math.abs(x-p.x)<118 && Math.abs(y-p.y)<46);
    if (!pin.hidden) {
      pin.style.transform = `translate3d(${x}px,${y}px,0) translate(-50%,-50%)`;
      used.push(point);
    }
  }
}

// Keep high-frequency touch and rendering state out of React. A single frame
// scheduler sleeps between input events and uses time-based smoothing.
export function controller({view,panel,pins,home,initial,onFailure}) {
  const current = {...initial};
  let target = {...initial};
  let width = view.clientWidth, height = view.clientHeight;
  let raf = 0, last = 0, ready = false, dragging = false, disposed = false;
  let loading, loadId = 0;
  const touches = new Map();
  const fail = () => {
    ready = false;
    pins.forEach(({pin}) => {pin.hidden = true;});
    onFailure();
  };
  const output = surface(panel,fail);
  const soft = !window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
  const listeners = [];
  const listen = (elem,type,handler,options) => {
    elem.addEventListener(type,handler,options);
    listeners.push(()=>elem.removeEventListener(type,handler,options));
  };

  function draw(now) {
    raf = 0;
    if (!ready || !width || !height || disposed) return;
    const elapsed = last ? clamp(now-last,4,75) : 16;
    const blend = soft ? 1 - Math.exp(-elapsed/(touches.size ? 27 : 45)) : 1;
    let moving = false;
    for (const p of ["yaw","pitch","zoom"]) {
      const jump = target[p]-current[p];
      if (Math.abs(jump) < 0.0008 || !soft) current[p] = target[p];
      else { current[p] += jump * blend; moving = true; }
    }
    const {yaw,pitch,zoom} = current;
    const basis = [Math.cos(yaw),Math.sin(yaw),Math.sin(pitch),Math.cos(pitch),...lens(width,height,zoom)];
    output.draw(width,height,basis,moving || dragging);
    placeDoors(pins,width,height,basis);
    last = moving ? now : 0;
    if (moving) paint();
  }
  function paint() {
    if (!raf && !disposed && ready) raf = requestAnimationFrame(draw);
  }
  function resize() {
    width = view.clientWidth;
    height = view.clientHeight;
    paint();
  }
  const observer = typeof ResizeObserver !== "undefined" ? new ResizeObserver(resize) : null;
  observer?.observe(view);
  if (!observer) listen(window,"resize",resize);

  function reset() {
    const delta = home.yaw-current.yaw;
    target = {...home, yaw: current.yaw+Math.atan2(Math.sin(delta),Math.cos(delta))};
    paint();
  }
  function zoom(factor) {
    target.zoom = clamp(target.zoom*factor,ZOOM_MIN,ZOOM_MAX);
    paint();
  }
  function pan(x,y) {
    target.yaw += x;
    target.pitch = clamp(target.pitch+y,-MAX_TILT,MAX_TILT);
    paint();
  }
  function span() {
    const [p,q] = touches.values();
    return Math.max(12,Math.hypot(p.x-q.x,p.y-q.y));
  }
  let blockClick = false;
  listen(view,"pointerdown",e=>{
    if (e.button !== 0 || touches.size >= 2 || !ready) return;
    if (!touches.size) blockClick = false;
    e.target.setPointerCapture(e.pointerId);
    touches.set(e.pointerId,{x:e.clientX,y:e.clientY});
    dragging = touches.size>1;
    if (dragging) blockClick = true;
  });
  listen(view,"pointermove",e=>{
    const p = touches.get(e.pointerId);
    if (!p) return;
    const pinch = touches.size === 2;
    const start = pinch ? span() : 0;
    const dx = e.clientX-p.x, dy = e.clientY-p.y;
    if (!dragging && Math.hypot(dx,dy)<4) return;
    dragging = true;
    blockClick = true;
    p.x=e.clientX;
    p.y=e.clientY;
    if (pinch) { zoom(span()/start); return; }
    const sensitivity = 1.24/clamp(Math.max(width*0.64,height),530,920)/target.zoom;
    pan(-dx*sensitivity,dy*sensitivity*0.93);
  });
  function lift(e) {
    if (touches.delete(e.pointerId) && touches.size===0) {
      dragging=false;
      paint();
    }
  }
  ["pointerup","pointercancel","lostpointercapture"].forEach(type=>listen(view,type,lift));
  // A drag may begin on an in-scene hotspot. Only a deliberate tap can enter it.
  listen(view,"click",e=>{
    if (e.detail && blockClick) { e.preventDefault(); e.stopPropagation(); }
  },true);
  listen(view,"wheel",e=>{
    e.preventDefault();
    zoom(Math.exp(-clamp(e.deltaY*(e.deltaMode?24:1),-120,120)*0.002));
  },{passive:false});
  listen(view,"keydown",e=>{
    if (e.altKey || e.ctrlKey || e.metaKey) return;
    const step = (e.shiftKey ? 18 : 7)*DEG/target.zoom;
    switch (e.key) {
      case "ArrowRight": pan(step,0); break;
      case "ArrowLeft": pan(-step,0); break;
      case "ArrowUp": pan(0,step); break;
      case "ArrowDown": pan(0,-step); break;
      case "+": case "=": zoom(1.22); break;
      case "-": zoom(1/1.22); break;
      case "Home": reset(); break;
      default: return;
    }
    e.preventDefault();
  });
  function stopLoad() {
    loadId++;
    if (loading) {
      loading.onload = loading.onerror = null;
      loading.removeAttribute("src");
      loading = null;
    }
  }
  return {
    share:()=>poseForLink(target), reset, zoom,
    show(src,onReady) {
      stopLoad();
      const id = loadId;
      const image = new Image();
      loading = image;
      image.decoding="async";
      image.crossOrigin="anonymous";
      image.onload = () => {
        if (disposed || id!==loadId) return;
        loading = null;
        try {
          output.load(image);
          ready = true;
          resize();
          onReady();
        } catch { fail(); }
      };
      image.onerror = () => { if (!disposed && id===loadId) fail(); };
      image.src = src;
    },
    dispose() {
      disposed=true;
      stopLoad();
      cancelAnimationFrame(raf);
      observer?.disconnect();
      listeners.forEach(remove=>remove());
      touches.clear();
      output.release();
    }
  };
}

