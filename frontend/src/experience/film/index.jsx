import React, { useEffect, useMemo, useRef, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import {
  Aperture, Armchair, Box, Download, Grid2X2, LampCeiling, Layers,
  LoaderCircle, PanelsTopLeft, Play, RotateCcw, Volume2, VolumeX
} from "lucide-react";
import { at, captionsFor, edit, parts, queryFor, readCue, sceneAt, start } from "./timeline";
import { base, thumb, mediaReachable, mediaOn } from "../paths";
import "./film.css";

const icons = [Armchair, Box, LampCeiling];

function play(video) {
  // A browser can require a fresh gesture, especially after switching files with audio on.
  // The native Play control remains available.
  video.play().catch(() => {});
}

function Chapters({ rooms, chapter, jump }) {
  const rail = useRef(null);
  useEffect(() => {
    const list = rail.current;
    const current = list.children[chapter];
    if (!current) return;
    const top = current.offsetTop;
    const bottom = top + current.offsetHeight;
    if (top < list.scrollTop) list.scrollTop = top;
    else if (bottom > list.scrollTop + list.clientHeight) list.scrollTop = bottom - list.clientHeight;
  }, [chapter]);
  return (
    <nav className="vx-fl-index" aria-label="Film chapters">
      <div className="vx-fl-listhead">
        <h2>Chapters</h2>
        <span>{String(chapter + 1).padStart(2, "0")} / 10</span>
      </div>
      <div className="vx-fl-list" ref={rail}>
        {["intro", ...edit, "plan"].map((slug, j) => {
          const room = rooms.find(r => r.slug === slug);
          const title = room?.name ?? (j ? "Furnished plan" : "Opening plan");
          const time = j ? start(j - 1) : 0;
          const Mark = j ? Layers : PanelsTopLeft;
          return (
            <button key={slug} type="button" className="vx-fl-item"
              aria-current={chapter === j ? "true" : undefined} onClick={() => jump(time)}>
              <span className="vx-fl-thumb">
                {room ? <img src={thumb(j - 1)} alt="" width="62" height="42" decoding="async" />
                  : <Mark size={18} strokeWidth={1.5} aria-hidden="true" />}
                {chapter === j && <span className="vx-fl-playing"><Play size={14} fill="currentColor" aria-hidden="true" /></span>}
              </span>
              <span>{title}</span><time>{at(time)}</time>
            </button>
          );
        })}
      </div>
    </nav>
  );
}

export default function Film({ rooms, media, shareRef }) {
  const [params, setParams] = useSearchParams();
  const requested = readCue(params);
  const lastRequest = useRef(requested);
  const pending = useRef({ time: requested, playing: true });
  const player = useRef(null);
  const [quality, setQuality] = useState("1080p");
  const [muted, setMuted] = useState(true);
  const [cue, setCue] = useState(requested);
  const [status, setStatus] = useState(() => mediaOn() ? "loading" : "failed");
  useEffect(() => {
    let live = true;
    if (status === "loading") mediaReachable().then(ok => { if (!ok && live) setStatus("failed"); });
    return () => { live = false; };
  }, [status]);
  const track = useMemo(() => captionsFor(rooms), [rooms]);
  const chapter = Math.floor((cue + 10) / 20);
  const current = chapter > 0 && chapter < 9;
  const i = current ? chapter - 1 : 0;
  const room = rooms.find(r => r.slug === edit[i]);

  function go(time) {
    const video = player.current;
    lastRequest.current = time;
    setCue(time);
    if (!video.readyState || video.error) {
      pending.current = { time, playing: true };
      if (video.error) {
        setStatus("loading");
        video.load();
      }
    } else {
      pending.current = null;
      video.currentTime = time;
    }
    play(video);
  }

  function jump(time) {
    go(time);
    setParams(queryFor(time), { replace: true, preventScrollReset: true });
  }

  // Support in-app links to another cue while Film stays mounted.
  useEffect(() => {
    if (lastRequest.current !== requested) go(requested);
  }, [requested]);

  useEffect(() => {
    const node = player.current;
    // Metadata-only preload can stall before the first frame on mobile. Start the
    // requested file muted and handle an already-cached opening frame as well.
    if (pending.current?.playing) play(node);
    if (node.readyState >= 1) onMetadata({ currentTarget: node });
    return () => {
      // Strict Mode can repeat setup while the same element is still on screen.
      if (!node.isConnected) node.pause();
    };
  }, []);

  useEffect(() => {
    if (!shareRef) return undefined;
    const node = player.current;
    // Prefer the live room over a stale deep link after scrubbing the native timeline.
    const capture = () => ({
      room: "", part: "",
      ...queryFor(pending.current?.time ?? node.currentTime),
    });
    shareRef.current = capture;
    return () => {
      if (shareRef.current === capture) shareRef.current = null;
    };
  }, [shareRef]);

  function selectSource(resolution) {
    const video = player.current;
    if (resolution === quality && !video.error) return;
    if (!pending.current) {
      pending.current = { time: video.currentTime, playing: !video.paused || Boolean(video.error) };
    }
    setStatus("loading");
    if (resolution === quality) video.load();
    else setQuality(resolution);
  }

  function onMetadata(e) {
    const next = pending.current;
    if (!next) return;
    const node = e.currentTarget;
    if (next.time > 0) {
      try { node.currentTime = next.time; }
      catch { return; } // try again on loadeddata or canplay
      if (Math.abs(node.currentTime - next.time) > 0.5) return;
    }
    pending.current = null;
    if (next.playing && node.paused) play(node);
  }

  function sync(e) {
    if (!pending.current) setCue(sceneAt(e.currentTarget.currentTime));
  }

  function toggleSound() {
    const video = player.current;
    video.muted = !muted;
    if (muted && video.volume === 0) video.volume = 1;
    setMuted(video.muted || video.volume === 0);
  }

  const error = status === "failed";
  const Sound = muted ? VolumeX : Volume2;
  return (
    <section className="vx-fl-view" aria-label="Marine walkthrough film">
      <div className="vx-fl-body">
        <div className="vx-fl-main">
          <div className="vx-fl-bar">
            <button type="button" onClick={toggleSound} aria-label={muted ? "Unmute film" : "Mute film"}
              className="vx-fl-sound">
              <Sound size={18} aria-hidden="true" /><span>Sound {muted ? "off" : "on"}</span>
            </button>
            <div className="vx-fl-quality" role="group" aria-label="Video quality">
              {["1080p", "720p"].map(q => (
                <button type="button" key={q} aria-pressed={quality === q}
                  title={q === "720p" ? "Compact · 22.8 MB" : "Full HD · 84 MB"}
                  onClick={() => selectSource(q)}>{q}</button>
              ))}
            </div>
            <Link to={base + "/downloads"} className="vx-fl-save" aria-label="Download film">
              <Download size={17} aria-hidden="true" /><span>Download</span>
            </Link>
          </div>
          <div className="vx-fl-screen">
            <video ref={player} controls playsInline preload="auto" muted={muted}
              poster={media("marine-room-living-pano-poster") || undefined} src={media(`marine-film-${quality}`) || undefined}
              aria-label="Marine walkthrough, three minutes"
              onLoadedMetadata={onMetadata} onLoadedData={onMetadata} onTimeUpdate={sync} onSeeking={sync} onSeeked={sync}
              onVolumeChange={e => setMuted(e.currentTarget.muted || e.currentTarget.volume === 0)}
              onError={() => setStatus("failed")} onPlaying={() => setStatus("ready")}
              onCanPlay={e => { onMetadata(e); setStatus("ready"); }} onWaiting={() => setStatus("loading")}>
              <track kind="captions" srcLang="en" label="Room details" src={track} />
            </video>
            {status === "loading" && <span className="vx-fl-busy" role="status" aria-label="Loading film">
              <LoaderCircle size={23} aria-hidden="true" /></span>}
            {error && <div role="alert" className="vx-fl-error">
              <span>This view is being prepared. Please check back soon.</span>
              {mediaOn() && <><button type="button" onClick={() => selectSource(quality)}><RotateCcw size={15} aria-hidden="true"/>Retry</button>
              <button type="button" onClick={() => selectSource(quality === "1080p" ? "720p" : "1080p")}>
                Try {quality === "1080p" ? "720p" : "1080p"}</button></>}
            </div>}
          </div>
          <div className="vx-fl-summary">
            <div className="vx-fl-info">
              <h2>{current ? room.name : chapter ? "Furnished plan" : "Opening plan"}</h2>
              <p>{current ? room.dims + " · " + room.area + " ft²" : "2 bedrooms · 2 baths · 1 balcony"}</p>
            </div>
            {current ? <Link to={base + "/rooms/" + room.slug} className="vx-fl-action">
              <Aperture size={17} aria-hidden="true" />Explore 360°</Link>
            : <Link to={base + (chapter ? "/model" : "/plan")} className="vx-fl-action">
              <Grid2X2 size={16} aria-hidden="true" />{chapter ? "3D model" : "2D plan"}</Link>}
          </div>
          <div className="vx-fl-parts" role="group" aria-label={room.name + " film moments"}>
            {parts.map(({ label, code, offset }, k) => {
              const Icon = icons[k];
              const time = start(i) + offset;
              return <button type="button" key={code} aria-pressed={cue === time}
                aria-label={room.name + " · " + label + " " + at(time)} onClick={() => jump(time)}>
                <Icon size={16} aria-hidden="true" />
                <span>{!current && !k ? room.short : label}</span><time>{at(time)}</time>
              </button>;
            })}
          </div>
        </div>
        <div className="vx-fl-rail"><Chapters rooms={rooms} chapter={chapter} jump={jump} /></div>
      </div>
    </section>
  );
}
