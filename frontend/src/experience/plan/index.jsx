import React, { Suspense, lazy } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { Box, Camera, ChevronRight, FileDown, PencilRuler, ScanLine } from "lucide-react";
import { base as home } from "../paths";
import Sheet from "./Sheet";
import "./plan.css";

const Editor = lazy(() => import("./Editor"));

function Switch({ label, active, onChange }) {
  return (
    <button type="button" role="switch" aria-checked={active} className="vx-pl-switch" onClick={onChange}>
      <span aria-hidden="true" />
      {label}
    </button>
  );
}

function Marker({ room, units, measured, linked, onEnter }) {
  const [x, y, size] = room.xy;
  // Leave the camera and measurement labels at their plan coordinates.
  // The two bath centres are 136 plan units apart. Expand outwards only
  // at the shared edge. The room list remains usable on short screens.
  const r = Math.max(size / 2, 10 * units);
  const hit = Math.min(106, Math.max(r, 22.05 * units));
  const direction = room.slug === "ensuite" ? -1 : room.slug === "common" ? 1 : 0;
  // Give the neighbouring master target the same 4-unit gap at fit-to-screen.
  const offset = room.slug === "master"
    ? -Math.max(0, 3 * hit - 294)
    : direction * Math.max(0, hit - 66);
  const labelSize = Math.max(16, Math.min(21, 11 * units));
  const drop = linked ? r + 19 : 0;
  return (
    <g transform={`translate(${x} ${y})`}>
      {measured && (
        <g
          pointerEvents="none"
          fontSize={labelSize}
          textAnchor="middle"
          fontFamily="var(--vx-sans)"
          fill="#282321"
        >
          <rect
            rx="6"
            width={labelSize * 6.2}
            height={labelSize * 2.7}
            x={-labelSize * 3.1}
            y={drop - labelSize}
            fill="#fffdf7"
            opacity=".95"
          />
          <text y={drop}>{room.dims}</text>
          <text y={drop + labelSize * 1.2}>{room.area} ft²</text>
        </g>
      )}
      {linked && (
        <g
          data-vx-room={room.slug}
          role="button"
          tabIndex={0}
          aria-label={`Open ${room.name} in 360°`}
          className="vx-pl-hotspot"
          onClick={(event) => {
            if (event.detail === 0) onEnter(room.slug);
          }}
          onKeyDown={(event) => {
            if (event.key === "Enter" || event.key === " ") {
              event.preventDefault();
              onEnter(room.slug);
            }
          }}
        >
          <title>{room.name}</title>
          <rect x={offset - hit} y={-hit} width={2 * hit} height={2 * hit} fill="transparent" />
          <circle className="vx-pl-node" r={r} strokeWidth={units * 1.6} />
          <Camera
            width={r * 1.19}
            height={r * 1.19}
            x={-r * 0.595}
            y={-r * 0.595}
            stroke="#fff"
            strokeWidth="1.8"
            aria-hidden="true"
          />
        </g>
      )}
    </g>
  );
}

function RoomList({ rooms, linked, measured, onEnter }) {
  return (
    <section className="vx-pl-rooms" aria-label="Rooms on the plan">
      <div className="vx-pl-label">
        <span>{measured ? "Room sizes" : "Rooms"}</span>
        {measured && <b>581.36 ft² incl. balcony</b>}
      </div>
      <div className="vx-pl-list">
        {rooms.map((room, i) => {
          const Inner = linked ? "button" : "div";
          const props = linked
            ? { type: "button", onClick: () => onEnter(room.slug), "aria-label": "Tour " + room.name }
            : {};
          return (
            <Inner {...props} className="vx-pl-row" key={room.slug}>
              <span className="vx-pl-numeral">{String(i + 1).padStart(2, "0")}</span>
              <span className="vx-pl-detail">
                <strong>{room.name}</strong>
                {measured && (
                  <small>
                    {room.dims}
                    {room.slug === "master" && " + recess"}
                  </small>
                )}
              </span>
              {measured && <span className="vx-pl-area">{room.area} ft²</span>}
              {linked && <ChevronRight aria-hidden="true" />}
            </Inner>
          );
        })}
      </div>
      <p className="vx-pl-note">
        {linked
          ? "Tap a camera or room to explore it in 360°."
          : "Room links are off. The PDF contains no tour links."}
      </p>
    </section>
  );
}

export default function Plan({ edit, rooms, media, onEnter }) {
  const [params, setParams] = useSearchParams();
  const linked = params.get("links") !== "0";
  const measured = params.get("measure") !== "0";
  const furnished = params.get("style") === "furnished";
  const option = (key, value) => {
    const next = new URLSearchParams(params);
    if (value) next.set(key, value);
    else next.delete(key);
    setParams(next, { replace: true, preventScrollReset: true });
  };
  const query = params.toString() ? "?" + params.toString() : "";
  if (edit)
    return (
      <Suspense
        fallback={
          <div className="vx-pl-loading" role="status">
            Preparing the furniture plan…
          </div>
        }
      >
        <Editor done={home + "/plan" + query} />
      </Suspense>
    );

  const pdf = media(linked ? "marine-pdf-interactive-plan-pdf" : "marine-pdf-measured-plan-pdf");
  const img = furnished ? media("marine-plan-furnished-furnished") : "/experience/plan/" + (measured ? "plan.svg" : "clean.svg");
  return (
    <div className="vx-pl-page" data-mode="view">
      <div className="vx-pl-toolbar">
        <div className="vx-pl-segment" role="group" aria-label="Plan style">
          <button type="button" aria-pressed={!furnished} onClick={() => option("style")}>
            <ScanLine />
            Drawing
          </button>
          <button type="button" aria-pressed={furnished} onClick={() => option("style", "furnished")}>
            <Box />
            Furnished
          </button>
        </div>
        <div className="vx-pl-toggles">
          <Switch
            label="Measurements"
            active={measured}
            onChange={() => option("measure", measured ? "0" : null)}
          />
          <Switch
            label="360° links"
            active={linked}
            onChange={() => option("links", linked ? "0" : null)}
          />
        </div>
        {pdf ? (
          <a
            className="vx-pl-pdf"
            href={pdf}
            target="_blank"
            rel="noopener noreferrer"
            title={linked ? "Measured PDF with room links" : "Measured PDF without room links"}
          >
            <FileDown /> PDF
          </a>
        ) : (
          <button type="button" className="vx-pl-pdf" disabled aria-disabled="true" title="The measured PDF is being prepared">
            <FileDown /> PDF
          </button>
        )}
        <Link className="vx-pl-cta" to={home + "/planner" + query}>
          <PencilRuler /> Edit layout
        </Link>
      </div>
      <div className="vx-pl-content">
        <Sheet label="Marine apartment floor plan" source={img} onEnter={onEnter}>
          {(units) =>
            rooms.map((room) => (
              <Marker
                key={room.slug}
                room={room}
                units={units}
                linked={linked}
                measured={furnished && measured}
                onEnter={onEnter}
              />
            ))
          }
        </Sheet>
        <RoomList rooms={rooms} linked={linked} measured={measured} onEnter={onEnter} />
      </div>
    </div>
  );
}
