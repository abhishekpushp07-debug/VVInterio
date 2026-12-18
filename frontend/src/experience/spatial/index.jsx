import React, { useEffect, useRef, useState } from 'react';
import { mediaReachable, mediaOn } from '../paths';
import {
  ChevronDown,
  Compass,
  Eye,
  Focus,
  Footprints,
  Hand,
  CircleHelp,
  Layers,
  Minus,
  Pause,
  Play,
  Plus,
  RotateCcw,
  RotateCw,
  Scan,
  X,
} from 'lucide-react';
import { boot } from './boot';
import { slugs } from './navigation';
import { wire } from './controls';
import './spatial.css';

function Tool({ name, icon: Icon, action, pressed }) {
  return (
    <button type="button" title={name} aria-label={name} aria-pressed={pressed} onClick={action}>
      <Icon aria-hidden="true" />
    </button>
  );
}

function MiniMap({ marker, go }) {
  return (
    <button
      type="button"
      className="vx-sp-map vx-sp-sheet"
      title="Open floor plan"
      aria-label="Open floor plan"
      onClick={go}
    >
      <svg
        aria-hidden="true"
        viewBox="68 80 1094 852"
        fill="none"
        stroke="currentColor"
        strokeLinejoin="round"
        strokeWidth="20"
      >
        <path opacity=".86" fill="#ede5d7" d="M118 134H561V280H1111V858H720V823H450V879H118Z" />
        <path
          opacity=".84"
          d="M232 134V174M232 252V475M118 475H562M562 280V370M562 450V490M450 879V686M450 610V589H720V610M586 589V822M720 686V823M846 280V373M835 481H1110"
        />
        <g ref={marker}>
          <circle r="70" fill="#b55f2e" opacity=".15" stroke="none" />
          <path d="M105 0L10 -43V43Z" stroke="none" fill="#a84f20" />
          <circle r="42" fill="#ac581f" stroke="#fffcf6" />
        </g>
      </svg>
    </button>
  );
}

export default function Spatial({
  mode,
  room,
  auto = false,
  rooms,
  media,
  onRoom,
  onEnter,
  onPlan,
  shareRef,
}) {
  const orbit = mode === 'model';
  const start = Math.max(0, slugs.indexOf(room));
  const base = useRef(null),
    host = useRef(null),
    stick = useRef(null),
    knob = useRef(null),
    marker = useRef(null);
  const controller = useRef(null),
    initial = useRef({ start, auto }),
    savedWalk = useRef(null);
  const [current, setCurrent] = useState(start),
    [playback, setPlayback] = useState('idle');
  const [status, setStatus] = useState('loading'),
    [hint, setHint] = useState(true),
    [help, setHelp] = useState(false);
  const [guided, setGuided] = useState(false),
    [retry, setRetry] = useState(0),
    [software, setSoftware] = useState(false);
  const model = media(orbit ? 'marine-model-cutaway-cutaway' : 'marine-walkthrough-scene');
  const sky = orbit ? '' : media('marine-walkthrough-sky'),
    mask = orbit ? '' : media('marine-walkthrough-mask'),
    course = orbit ? '' : media('marine-walkthrough-route');
  useEffect(() => {
    const c = controller.current,
      old = initial.current;
    if (start !== old.start || auto !== old.auto) savedWalk.current = null;
    initial.current = { start, auto };
    if (!c) return;
    if (start !== old.start) c.reposition(start);
    if (auto && (auto !== old.auto || start !== old.start) && c.available) c.startTour();
    if (!auto && old.auto) c.stopGuide();
  }, [start, auto]);
  useEffect(() => {
    if (!shareRef) return;
    shareRef.current = () => ({
      room: slugs[controller.current?.current() ?? initial.current.start],
      auto: playback === 'active' ? '1' : null,
    });
    return () => {
      shareRef.current = null;
    };
  }, [shareRef, playback]);
  useEffect(() => {
    const abort = new AbortController(),
      signal = abort.signal;
    let scene, controls, hintTimer;
    // The checkpoint belongs to this mounted walk and these immutable media paths only.
    const saved = savedWalk.current;
    if (!mediaOn() || orbit || (saved && (
      saved.model !== model || saved.mask !== mask || saved.sky !== sky || saved.course !== course
    ))) savedWalk.current = null;
    if (!mediaOn()) { setStatus('error'); return () => abort.abort(); }
    setStatus('loading');
    setHint(true);
    setPlayback('idle');
    setHelp(false);
    setGuided(false);
    const fault = () => {
      if (!signal.aborted) {
        abort.abort();
        controls?.dispose();
        scene?.cleanup();
        controller.current = null;
        setStatus('error');
      }
    };
    let recovering = false;
    const fallback = () => {
      if (!signal.aborted && !recovering) {
        recovering = true;
        if (!orbit && controls) {
          savedWalk.current = { model, sky, mask, course, state: controls.suspendWalk() };
        }
        if (software) fault();
        else setSoftware(true);
      }
    };
    mediaReachable().then(ok => { if (!ok && !signal.aborted) fault(); });
    const interact = () => {
      setHint(false);
      setHelp(false);
    };
    async function build() {
      scene = await boot({
        host: host.current,
        orbit,
        src: { model, sky, mask, route: course },
        signal,
        contextLost: fallback,
        software,
      });
      if (signal.aborted) {
        scene.cleanup();
        return;
      }
      const here = initial.current;
      const recovery = savedWalk.current?.state;
      setCurrent(recovery?.index ?? here.start);
      controls = wire({
        host: host.current,
        base: base.current,
        stick: stick.current,
        knob: knob.current,
        beacon: marker.current,
        orbit,
        scene,
        initial: here.start,
        recovery,
        onRoom: setCurrent,
        onPlayback: setPlayback,
        onError: fallback,
        onInteract: interact,
      });
      const available = !!scene.course;
      controls.available = available;
      controls.startTour = () => {
        if (available) {
          controls.reposition(controls.current());
          controls.toggleGuide();
        }
      };
      savedWalk.current = null;
      controller.current = controls;
      setGuided(available);
      setStatus('ready');
      if (recovery) {
        setHint(false);
        setPlayback(recovery.guide && available ? 'paused' : 'idle');
      } else if (here.auto && available) {
        setHint(false);
        controls.startTour();
      }
      hintTimer = setTimeout(() => setHint(false), 7800);
    }
    build().catch(fault);
    return () => {
      abort.abort();
      clearTimeout(hintTimer);
      if (controller.current) controls?.dispose();
      if (controller.current) scene?.cleanup();
      controller.current = null;
    };
  }, [model, sky, course, mask, orbit, software, retry]);
  const collection = slugs.map((slug) => rooms.find((r) => r.slug === slug));
  const active = collection[current];
  const ready = status === 'ready',
    playing = playback === 'active',
    paused = playback === 'paused';
  const modeHelp = orbit ? 'Drag to rotate · Pinch or scroll to zoom' : 'Joystick to move · Drag to look';
  function change(i) {
    controller.current?.reposition(i);
    setHint(false);
    setHelp(false);
    onRoom(slugs[i]);
  }
  const panel = useRef(null);
  const opener = useRef(null);
  React.useLayoutEffect(() => {
    if (!help || !ready) return;
    const node = panel.current;
    const prior = opener.current;
    node.showModal();
    node.querySelector('button')?.focus({ preventScroll: true });
    return () => {
      if (node.open) node.close();
      if (prior?.isConnected && (document.activeElement === document.body || node.contains(document.activeElement)))
        prior.focus({ preventScroll: true });
    };
  }, [help, ready]);
  function chooseHelp(event) {
    opener.current = event.currentTarget;
    controller.current?.releaseInput?.();
    if (playing) controller.current?.toggleGuide();
    setHint(false);
    setHelp(!help);
  }
  const heading = orbit ? 'Furnished 3D model' : 'Walk through Marine';
  return (
    <section
      ref={base}
      className={'vx-sp-root ' + (orbit ? 'vx-sp-orbit' : 'vx-sp-walk')}
      aria-label={heading}
      aria-busy={!ready && status !== 'error'}
    >
      <div
        className="vx-sp-surface"
        ref={host}
        tabIndex={0}
        role="group"
        aria-label={
          heading + '. ' + modeHelp + (orbit ? '. Use arrow keys to orbit.' : '. Use W A S D to move.')
        }
      />
      {status !== 'ready' && (
        <div className="vx-sp-status" role="status">
          {status === 'loading' ? (
            <>
              <span className="vx-sp-loading" />
              <strong>{orbit ? 'Preparing your model' : 'Preparing your walk'}</strong>
              <span>{orbit ? 'Marine · Furnished apartment' : 'Marine · Eight spaces'}{active?.name ? ` · Starts in ${active.name}` : ''}</span>
            </>
          ) : (
            <>
              <Compass />
              <strong>This view is being prepared</strong>
              <span>Please check back soon.{active?.name ? ` ${orbit ? 'Selected room' : 'Your walk starts in'}: ${active.name}.` : ''}</span>
              <div className="vx-sp-error">
                {mediaOn() && <button type="button" onClick={() => setRetry((x) => x + 1)}>
                  Try again
                </button>}
                <button type="button" onClick={onPlan}>
                  Floor plan
                </button>
              </div>
            </>
          )}
        </div>
      )}
      <div hidden={!ready} className="vx-sp-ui">
        <div className="vx-sp-top">
          <div className="vx-sp-sheet vx-sp-pick">
            <div className="vx-sp-index">{String(current + 1).padStart(2, '0')}</div>
            <div className="vx-sp-text">
              <strong>{active.name}</strong>
              <small>
                {active.dims} · {active.area} ft²
              </small>
            </div>
            <ChevronDown aria-hidden="true" />
            <select aria-label="Choose room" value={current} onChange={(e) => change(Number(e.target.value))}>
              {collection.map((r, i) => (
                <option key={r.slug} value={i}>
                  {r.name}
                </option>
              ))}
            </select>
          </div>
          {orbit ? (
            <button type="button" onClick={onPlan} className="vx-sp-floor vx-sp-sheet">
              <Layers aria-hidden="true" />
              2D plan
            </button>
          ) : (
            <MiniMap marker={marker} go={onPlan} />
          )}
        </div>
        <div className="vx-sp-tools vx-sp-sheet">
          <Tool name="Zoom in" icon={Plus} action={() => controller.current?.magnify(1.28)} />
          <Tool name="Zoom out" icon={Minus} action={() => controller.current?.magnify(1 / 1.28)} />
          <Tool name="Reset view" icon={Focus} action={() => controller.current?.reposition(current)} />
          {!orbit && <Tool name="Walking controls" icon={CircleHelp} action={chooseHelp} pressed={help} />}
        </div>
        {orbit ? (
          <div className="vx-sp-turn vx-sp-sheet">
            <Tool name="Rotate left" icon={RotateCcw} action={() => controller.current?.nudge(1)} />
            <Tool name="Overhead view" icon={Scan} action={() => controller.current?.tilt()} />
            <Tool name="Rotate right" icon={RotateCw} action={() => controller.current?.nudge(-1)} />
            <Tool name="Model controls" icon={CircleHelp} action={chooseHelp} pressed={help} />
          </div>
        ) : (
          <div
            className="vx-sp-stick"
            ref={stick}
            role="group"
            aria-label="Joystick. Drag to move through the home"
          >
            <span ref={knob}>
              <Footprints aria-hidden="true" />
            </span>
          </div>
        )}
        <div className="vx-sp-actions">
          {!orbit && guided && (
            <button
              className="vx-sp-auto vx-sp-sheet"
              type="button"
              onClick={() => {
                setHint(false);
                setHelp(false);
                controller.current?.toggleGuide();
              }}
            >
              {playing ? <Pause aria-hidden="true" /> : <Play aria-hidden="true" />}
              {playing ? 'Pause' : paused ? 'Resume' : 'Auto walk'}
            </button>
          )}
          <button
            className="vx-sp-enter"
            type="button"
            aria-label={'View ' + active.name + ' in 360°'}
            onClick={() => onEnter(active.slug)}
          >
            <Eye aria-hidden="true" />
            {orbit ? 'Enter' : 'View'} 360°
          </button>
        </div>
        {hint && !help && (
          <div className="vx-sp-hint vx-sp-sheet">
            <Hand aria-hidden="true" />
            {modeHelp}
          </div>
        )}
        {help && (
          <dialog ref={panel} className="vx-sp-help vx-sp-sheet" aria-label={orbit ? 'Model controls' : 'Walking controls'}
            onCancel={(e) => { e.preventDefault(); setHelp(false); }}
            onKeyDown={(e) => e.stopPropagation()}
            onClick={(e) => {
              if (e.target !== e.currentTarget) return;
              const r = e.currentTarget.getBoundingClientRect();
              if (e.clientX < r.left || e.clientX >= r.right || e.clientY < r.top || e.clientY >= r.bottom) setHelp(false);
            }}>
            <Tool name="Close controls" icon={X} action={() => setHelp(false)} />
            <div className="vx-sp-copy" tabIndex={0} role="region" aria-label="Control instructions">
            <strong>{orbit ? 'Explore the model' : 'Inside Marine'}</strong>
            <p>
              {orbit
                ? 'Drag to rotate. Pinch or scroll to zoom. Move two fingers together or hold Shift and drag to pan.'
                : 'Move the left joystick and drag anywhere else to look around. You can use W, A, S, D to walk and the arrow keys to look.'}
            </p>
            <p>
              {orbit
                ? 'Select a room above, then choose Enter 360° to step inside.'
                : 'Pick a room to move directly there. ' +
                  (guided
                    ? 'Auto walk makes a circuit from your current room. Dragging the view returns control to you.'
                    : 'The guide is unavailable. You can still walk manually.')}
            </p>
            </div>
          </dialog>
        )}
      </div>
    </section>
  );
}
