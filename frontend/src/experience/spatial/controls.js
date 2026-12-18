import { makeGuide, roomAt, step, viewpoint, frameCamera } from './navigation';

const clamp = (x, lo, hi) => Math.min(hi, Math.max(lo, x));
const distance = (a, b) => Math.max(4, Math.hypot(a.x - b.x, a.y - b.y));
const stopKeys = ['w', 'a', 's', 'd', 'arrowup', 'arrowdown', 'arrowleft', 'arrowright'];

// Navigation stays outside React so pointer and render updates don't rerender
// the application. Only changes to room and playback state cross the boundary.
export function wire({
  host,
  base,
  stick,
  knob,
  beacon,
  orbit,
  scene,
  initial,
  recovery,
  onRoom,
  onPlayback,
  onError,
  onInteract,
}) {
  const { canvas, draw, mask, course } = scene;
  const hotkeys = new Set(),
    fingers = new Map(),
    unbind = [];
  // A guide advances its own camera. Keep this pair together on a renderer change.
  let index = recovery?.index ?? initial,
    cam = recovery?.cam ?? viewpoint(initial, orbit),
    frame = 0,
    last = 0,
    dirty = true,
    fast = false,
    closed = false;
  let guide = course ? recovery?.guide ?? null : null,
    paused = !!guide,
    sx = 0,
    sy = 0,
    stickId = null;
  let targetX = 0,
    targetY = 0,
    zoom = cam.zoom,
    panX = 0,
    panY = 0;
  function listen(el, evt, listener, opts) {
    el.addEventListener(evt, listener, opts);
    unbind.push(() => el.removeEventListener(evt, listener, opts));
  }
  function render(moving) {
    const w = canvas.clientWidth,
      h = canvas.clientHeight;
    if (!w || !h) return;
    frameCamera(cam, orbit, w, h);
    if (!orbit) {
      const visible = roomAt(cam.x, cam.y);
      if (index !== visible) {
        index = visible;
        onRoom(visible);
      }
      if (beacon)
        beacon.setAttribute(
          'transform',
          'translate(' + cam.x + ' ' + cam.y + ') rotate(' + (cam.yaw * 180) / Math.PI + ')',
        );
    }
    draw(cam, moving);
  }
  function schedule() {
    if (!closed && !frame) frame = requestAnimationFrame(tick);
  }
  function redraw() {
    dirty = true;
    schedule();
  }
  function stopGuide(pause = false) {
    if (!guide) return;
    if (!pause) guide = null;
    paused = pause;
    onPlayback(pause ? 'paused' : 'idle');
    redraw();
  }
  function clearStick() {
    sx = sy = 0;
    stickId = null;
    if (knob) knob.style.transform = '';
  }
  function release() {
    fingers.clear();
    hotkeys.clear();
    clearStick();
    targetX = targetY = panX = panY = 0;
    zoom = cam.zoom;
    last = 0;
  }
  function reposition(i) {
    release();
    stopGuide();
    index = i;
    onRoom(i);
    cam = viewpoint(i, orbit);
    zoom = 1;
    redraw();
  }
  function toggleGuide() {
    if (!course || orbit) return;
    if (guide && !paused) {
      stopGuide(true);
      return;
    }
    if (!guide) {
      reposition(index);
      guide = makeGuide(cam, course, index);
    }
    paused = document.hidden;
    onPlayback(paused ? 'paused' : 'active');
    last = 0;
    redraw();
  }
  function headerBlur() {
    release();
    if (guide) stopGuide(true);
    redraw();
  }
  function tick(t) {
    frame = 0;
    if (closed) return;
    const dt = last ? clamp((t - last) * 0.001, 0.002, 0.1) : 1 / 60;
    last = t;
    let animate = false,
      wait = false;
    if (guide && !paused) {
      const phase = guide(dt);
      if (phase === 'complete') stopGuide();
      else if (phase === 'pause') wait = true;
      else animate = true;
    } else {
      const rate = 1 - Math.exp(-21 * dt);
      const held = (k) => Number(hotkeys.has(k));
      const dx = targetX * rate,
        dy = targetY * rate;
      if (Math.abs(targetX) + Math.abs(targetY) > 0.00075 || hotkeys.size) {
        cam.yaw += -dx + (held('arrowright') - held('arrowleft')) * dt * 1.15 * (orbit ? -1 : 1);
        cam.lat = clamp(
          cam.lat + dy + (held('arrowup') - held('arrowdown')) * dt * 0.8,
          orbit ? 0.34 : -1.46,
          orbit ? 1.570796 : 1.46,
        );
        targetX -= dx;
        targetY -= dy;
        animate = true;
      }
      if (!orbit && (sx || sy || hotkeys.size)) {
        step(cam, mask, dt, sx + held('d') - held('a'), -sy + held('w') - held('s'));
        animate = true;
      }
      if (Math.abs(cam.zoom - zoom) > 0.001) {
        cam.zoom += (zoom - cam.zoom) * rate;
        animate = true;
      } else cam.zoom = zoom;
      if (orbit && Math.abs(panX) + Math.abs(panY) > 0.05) {
        cam.panX += panX * rate;
        cam.panY += panY * rate;
        panX *= 1 - rate;
        panY *= 1 - rate;
        animate = true;
      }
    }
    if (animate || dirty || fast) {
      try {
        render(animate);
      } catch {
        closed = true;
        onError();
        return;
      }
      dirty = false;
      fast = animate;
    }
    if (animate || wait) schedule();
    else last = 0;
  }
  function magnify(factor) {
    stopGuide();
    onInteract();
    zoom = clamp(zoom * factor, orbit ? 0.7 : 0.78, orbit ? 4 : 2.36);
    schedule();
  }
  function drag(dx, dy) {
    const gain =
      (orbit ? 1.85 : 1.17) / clamp(canvas.clientHeight, 570, 935) / Math.max(0.91, orbit ? 1 : zoom);
    targetX = clamp(targetX + dx * gain, -0.56, 0.56);
    targetY = clamp(targetY + dy * gain * 0.88, -0.46, 0.46);
    schedule();
  }
  function pan(dx, dy) {
    panX += dx;
    panY += dy;
    schedule();
  }
  listen(host, 'pointerdown', (e) => {
    if (e.button !== 0 || fingers.size >= 2) return;
    stopGuide();
    onInteract();
    host.focus({ preventScroll: true });
    host.setPointerCapture(e.pointerId);
    fingers.set(e.pointerId, { x: e.clientX, y: e.clientY });
  });
  listen(host, 'pointermove', (e) => {
    const old = fingers.get(e.pointerId);
    if (!old) return;
    const [a, b] = fingers.values();
    fingers.set(e.pointerId, { x: e.clientX, y: e.clientY });
    const dx = e.clientX - old.x,
      dy = e.clientY - old.y;
    if (b) {
      const [c, d] = fingers.values();
      magnify(distance(c, d) / distance(a, b));
      if (orbit) pan(dx * 0.5, dy * 0.5);
    } else if (orbit && e.shiftKey) pan(dx, dy);
    else drag(dx, dy);
  });
  for (const event of ['pointerup', 'pointercancel', 'lostpointercapture']) {
    listen(host, event, (e) => {
      fingers.delete(e.pointerId);
    });
  }
  listen(
    host,
    'wheel',
    (e) => {
      if (e.ctrlKey || e.metaKey) return;
      e.preventDefault();
      magnify(Math.exp(-clamp(e.deltaY * (e.deltaMode === 1 ? 13 : 1), -220, 220) * 0.0015));
    },
    { passive: false },
  );
  if (stick) {
    const steer = (e) => {
      if (e.pointerId !== stickId) return;
      const r = stick.getBoundingClientRect(),
        x = e.clientX - (r.left + r.width * 0.5),
        y = e.clientY - (r.top + r.height * 0.5);
      const n = Math.hypot(x, y),
        d = Math.min(1, n / (r.width * 0.29));
      const weight = Math.pow(Math.max(0, d - 0.125) / 0.875, 1.4) / Math.max(1, n);
      sx = x * weight;
      sy = y * weight;
      knob.style.transform = 'translate(' + sx * r.width * 0.27 + 'px,' + sy * r.width * 0.27 + 'px)';
      schedule();
    };
    listen(stick, 'pointerdown', (e) => {
      if (e.button !== 0 || stickId !== null) return;
      stopGuide();
      onInteract();
      host.focus({ preventScroll: true });
      stickId = e.pointerId;
      stick.setPointerCapture(stickId);
      steer(e);
    });
    listen(stick, 'pointermove', steer);
    const endSteering = (e) => {
      if (e.pointerId === stickId) clearStick();
    };
    for (const evt of ['pointerup', 'pointercancel', 'lostpointercapture']) listen(stick, evt, endSteering);
  }
  listen(window, 'keydown', (e) => {
    if (e.ctrlKey || e.metaKey || e.altKey || e.defaultPrevented || base.closest('[inert]')) return;
    const target = e.target;
    if (target !== document.body && !base.contains(target)) return;
    if (target?.closest?.('select,textarea,input,[contenteditable=true]')) return;
    const k = e.key.toLowerCase();
    if (k === '0') {
      reposition(index);
      return;
    }
    if (['-', '=', '+'].includes(k)) {
      magnify(k === '-' ? 0.82 : 1.22);
      return;
    }
    if (!stopKeys.includes(k) || (orbit && k.length === 1)) return;
    e.preventDefault();
    stopGuide();
    onInteract();
    hotkeys.add(k);
    schedule();
  });
  listen(window, 'keyup', (e) => hotkeys.delete(e.key.toLowerCase()));
  listen(base, 'focusout', (e) => {
    if (!base.contains(e.relatedTarget)) hotkeys.clear();
  });
  listen(window, 'blur', headerBlur);
  listen(window, 'pagehide', headerBlur);
  listen(document, 'visibilitychange', () => {
    if (document.hidden) headerBlur();
  });
  // A rotation changes the coordinate system even if the platform lost no pointer.
  let wide = canvas.clientWidth >= canvas.clientHeight;
  function resize() {
    if (canvas.clientWidth && canvas.clientHeight) {
      const next = canvas.clientWidth >= canvas.clientHeight;
      if (next !== wide && (stickId !== null || fingers.size || hotkeys.size)) release();
      wide = next;
    }
    redraw();
  }
  listen(window, 'resize', resize);
  const size = typeof ResizeObserver === 'function' ? new ResizeObserver(resize) : null;
  size?.observe(host);
  try {
    render(false);
  } catch {
    dispose();
    throw Error('Could not paint');
  }
  function dispose() {
    closed = true;
    cancelAnimationFrame(frame);
    unbind.forEach((fn) => fn());
    size?.disconnect();
    release();
  }
  return {
    dispose,
    releaseInput: release,
    suspendWalk() {
      // No canvas, pointer ownership or renderer state is transferred.
      dispose();
      return { index, cam, guide };
    },
    magnify,
    toggleGuide,
    stopGuide,
    reposition,
    current: () => index,
    tilt: () => {
      reposition(index);
      cam.yaw = 0;
      cam.lat = Math.PI / 2;
    },
    nudge: (direction) => {
      stopGuide();
      onInteract();
      drag(direction * 143, 0);
    },
  };
}
