import React, { memo } from "react";
import { catalog } from "./geometry";
import { mm, toPixels } from "./model";

function Piece({ item: v, order, active, issue }) {
  const { x, y } = toPixels(v);
  const w = v.w / mm,
    d = v.d / mm;
  const bone = "#fffbf0",
    brass = "#ba9357",
    clay = "#946a54",
    linen = "#e6d4b8",
    oak = "#ba9067";
  const parts = [];
  const rect = (u, t, a, b, r, fill, stroke = "#504540") =>
    parts.push(
      <rect
        key={parts.length}
        x={w * u}
        y={d * t}
        width={w * a}
        height={d * b}
        rx={Math.min((w * a) / 2, (d * b) / 2, r)}
        fill={fill}
        stroke={stroke}
      />,
    );
  const line = (u, t, end, bottom, col = "#6b5440") =>
    parts.push(<line key={parts.length} x1={w * u} y1={d * t} x2={w * end} y2={d * bottom} stroke={col} />);
  const oval = (u, t, a, b, fill, stroke = "#685441") =>
    parts.push(
      <ellipse
        key={parts.length}
        cx={w * u}
        cy={d * t}
        rx={w * a}
        ry={d * b}
        fill={fill}
        stroke={stroke}
      />,
    );
  const type = v.kind;
  if (type === "sofa" || type === "bench" || type === "chair") {
    const tinted = type === "chair" || type === "bench";
    rect(0, 0, 1, 1, 7, tinted ? clay : linen);
    if (type !== "bench") rect(0.02, 0.03, 0.96, 0.19, 5, tinted ? "#bd927a" : "#ebdac2");
    const n = type === "sofa" ? 3 : 1;
    for (let j = 0; j < n; j++)
      rect(
        0.08 + (j * 0.84) / n,
        type === "bench" ? 0.09 : 0.23,
        0.83 / n,
        type === "bench" ? 0.82 : 0.74,
        4,
        tinted ? "#e6caba" : "#f1e8d8",
        tinted ? "#815c49" : oak,
      );
    if (type === "sofa") for (const x of [0.1, 0.74]) rect(x, 0.2, 0.16, 0.32, 5, "#dfba80");
  } else if (type === "bed" || type === "bunk") {
    const accent = v.y < 3300 ? "#a8b4b4" : "#c9ac88";
    rect(0, 0, 1, 1, 4, oak);
    rect(0.025, 0.055, 0.95, 0.93, 4, bone);
    const n = type === "bed" ? 2 : 1;
    for (let j = 0; j < n; j++) rect(0.08 + j * 0.43, 0.082, 0.84 / n, 0.15, 6, linen, "#bba88d");
    rect(0.03, 0.272, 0.94, 0.68, 3, accent);
    rect(0.03, 0.262, 0.94, 0.085, 2, "#e6e0cd");
    rect(0.03, 0.766, 0.94, 0.109, 2, linen);
    line(0.03, 0.888, 0.97, 0.888, bone);
    if (type === "bunk") for (const y of [0.66, 0.72, 0.78, 0.84, 0.9]) line(0.9, y, 1.04, y, "#594633");
  } else if (type === "round" || type === "plant") {
    oval(0.5, 0.5, 0.49, 0.49, type === "plant" ? "#e5ccb5" : bone);
    oval(0.5, 0.5, 0.425, 0.425, type === "plant" ? "#735340" : linen, brass);
    if (type === "plant")
      for (let j = 0; j < 8; j++)
        oval(
          0.5 + Math.cos(0.785 * j) * 0.26,
          0.5 + Math.sin(0.785 * j) * 0.26,
          0.125,
          0.125,
          j % 2 ? "#b28160" : "#d2aa8a",
          "#87644f",
        );
    else oval(0.55, 0.46, 0.13, 0.13, brass);
  } else if (type === "wc") {
    oval(0.5, 0.56, 0.48, 0.435, bone);
    oval(0.5, 0.58, 0.33, 0.28, "#d5e3e7");
    rect(0, 0, 1, 0.26, 2, bone);
  } else if (type === "pouf" || type === "stool") {
    oval(0.5, 0.5, 0.49, 0.49, type === "pouf" ? "#866752" : "#756a59");
    oval(0.5, 0.5, 0.41, 0.41, type === "pouf" ? "#b78e6a" : "#ad9c83");
  } else if (type === "hob") {
    rect(0, 0, 1, 1, 2, linen);
    rect(0.32, 0.15, 0.56, 0.7, 2, "#514d46");
    for (const x of [0.46, 0.74])
      for (const y of [0.34, 0.66]) oval(x, y, 0.048, 0.11, "#25231e", "#b0aaa0");
  } else if (type === "fridge") {
    rect(0, 0, 1, 1, 2, "#cec8bd");
    rect(0.03, 0.02, 0.94, 0.86, 3, "#e9e4db");
    line(0.12, 0.955, 0.53, 0.955);
  } else if (type === "sink" || type === "vanity") {
    rect(0, 0, 1, 1, 2, linen);
    rect(0.18, 0.19, 0.64, 0.71, 6, bone);
    oval(0.5, 0.26, 0.034, 0.063, brass);
  } else if (type === "table" || type === "coffee") {
    rect(0, 0, 1, 1, 50, bone);
    rect(0.025, 0.05, 0.95, 0.9, 44, "#f4ecdf", brass);
    if (w > 115)
      for (let j = 0; j < 4; j++) oval(j % 2 ? 0.72 : 0.28, j < 2 ? 0.27 : 0.73, 0.09, 0.156, bone, brass);
    oval(0.5, 0.5, 0.087, 0.15, "#d7aa66");
  } else if (type === "desk") {
    rect(0, 0, 1, 1, 3, oak);
    rect(0.24, 0.2, 0.41, 0.58, 2, linen);
    rect(0.7, 0.11, 0.19, 0.44, 2, bone);
  } else {
    rect(0, 0, 1, 1, 2, type === "run" ? "#bfc2bf" : oak);
    const n = Math.max(1, Math.round(v.w / 500));
    for (let j = 0; j < n; j++) {
      rect((j + 0.025) / n, 0.05, 0.95 / n, 0.88, 1, type === "run" ? "#e7e6df" : linen);
      if (type === "wardrobe") {
        line(j / n, 0.06, (j + 1) / n, 0.94);
        line((j + 1) / n, 0.06, j / n, 0.94);
      }
    }
  }

  return (
    <g
      data-vx-piece={order}
      transform={`translate(${x} ${y}) rotate(${v.a}) translate(${-w / 2} ${-d / 2})`}
      strokeWidth="1.4"
      strokeLinejoin="round"
    >
      <title>
        {catalog[type][0]} · {v.w} × {v.d} mm
      </title>
      <rect width={w} height={d} fill="none" pointerEvents="all" />
      {parts}
      {active && (
        <rect
          data-vx-guide=""
          x="-3"
          y="-3"
          width={w + 6}
          height={d + 6}
          rx="5"
          fill="none"
          stroke={issue ? "#b43724" : "#925125"}
          vectorEffect="non-scaling-stroke"
          strokeWidth="2.4"
        />
      )}
    </g>
  );
}

export default memo(Piece);
