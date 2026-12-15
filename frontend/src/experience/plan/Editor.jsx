import React, { useRef, useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertCircle,
  Check,
  Copy,
  Download,
  FolderOpen,
  ImageDown,
  Plus,
  Redo2,
  RotateCcw,
  RotateCw,
  Trash2,
  Undo2,
} from "lucide-react";
import { catalog, seed } from "./geometry";
import {
  bound,
  encode,
  initial,
  key,
  mm,
  parseLayout,
  startingPosition,
  toFeet,
  toPixels,
  warning,
  zoneName,
} from "./model";
import Piece from "./Piece";
import Sheet from "./Sheet";

const paper = "/experience/plan/edit-plan.svg";

function download(blob, name) {
  const a = document.createElement("a");
  const url = URL.createObjectURL(blob);
  a.href = url;
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 45000);
}

async function exportImage(group) {
  const drawing = group.cloneNode(true);
  drawing.querySelectorAll("[data-vx-guide]").forEach((n) => n.remove());
  const pieces = new XMLSerializer().serializeToString(drawing);
  const file = await fetch(paper);
  if (!file.ok) throw Error("Plan unavailable");
  const markup = (await file.text()).replace("</svg>", pieces + "</svg>");
  const url = URL.createObjectURL(new Blob([markup], { type: "image/svg+xml;charset=utf-8" }));
  try {
    const image = new Image();
    image.src = url;
    await image.decode();
    const canvas = document.createElement("canvas");
    canvas.width = 2600;
    canvas.height = 2020;
    canvas.getContext("2d").drawImage(image, 0, 0, canvas.width, canvas.height);
    const blob = await new Promise((resolve) => canvas.toBlob(resolve, "image/png"));
    if (!blob) throw Error("Image unavailable");
    download(blob, "Marine-Layout.png");
  } finally {
    URL.revokeObjectURL(url);
  }
}

function Field({ name, value, change, min, max }) {
  return (
    <label>
      {name}
      <input
        type="number"
        inputMode="numeric"
        min={min}
        max={max}
        step={1}
        defaultValue={value ?? ""}
        disabled={value === undefined}
        onKeyDown={(event) => {
          if (event.key === "Enter" || event.key === "Escape") {
            if (event.key === "Escape") event.currentTarget.value = String(value);
            event.currentTarget.blur();
          }
        }}
        onBlur={(event) => {
          const n = event.currentTarget.valueAsNumber;
          if (Number.isFinite(n) && n !== value) {
            const next = Math.max(min, Math.min(max, Math.round(n)));
            change(next);
            event.currentTarget.value = String(next);
          } else event.currentTarget.value = String(value);
        }}
      />
    </label>
  );
}

export default function Editor({ done }) {
  const [model, setModel] = useState(initial);
  const [message, setMessage] = useState(model.alert || "Edits save on this device");
  const [busy, setBusy] = useState(false);
  const [preview, setPreview] = useState(null);
  const history = useRef({ undo: [], redo: [] });
  const live = useRef(model);
  const dragging = useRef(null);
  const controls = useRef(null);
  const input = useRef(null);
  const group = useRef(null);
  const items = preview || model.items;
  const selected = model.selected;
  const piece = items[selected];
  const issue = warning(piece, items);
  const selectModel = (state) => {
    live.current = state;
    setModel(state);
  };
  const persist = (next) => {
    selectModel(next);
    try {
      localStorage.setItem(key, encode(next.items));
      setMessage("Saved on this device");
    } catch {
      setMessage("Use Save file to keep changes");
    }
  };
  const commit = (next, selection = live.current.selected) => {
    const h = history.current;
    h.undo.push(live.current);
    if (h.undo.length > 70) h.undo.shift();
    h.redo = [];
    persist({ items: next, selected: Math.min(next.length - 1, Math.max(0, selection)) });
  };
  const restore = (from, to) => {
    const h = history.current;
    if (!h[from].length || dragging.current) return;
    h[to].push(live.current);
    const next = h[from].pop();
    persist(next);
    if (next.items[next.selected]) controls.current?.reveal(toPixels(next.items[next.selected]));
  };
  const select = (i, focus) => {
    selectModel({ ...live.current, selected: i });
    if (focus) controls.current?.reveal(toPixels(live.current.items[i]));
  };
  const alter = (fn) => {
    const { items: all, selected: i } = live.current;
    if (!all[i] || dragging.current) return;
    const next = [...all];
    next[i] = bound(fn(next[i]));
    commit(next);
    controls.current?.reveal(toPixels(next[i]));
  };
  const add = (p) => {
    const all = live.current.items;
    if (all.length >= 100) {
      setMessage("Limit of 100 pieces reached");
      return;
    }
    const item = startingPosition(p, all);
    commit([...all, item], all.length);
    controls.current?.reveal(toPixels(item));
  };
  const remove = () => {
    const { items: all, selected: i } = live.current;
    if (i >= 0 && !dragging.current) commit(all.filter((p, n) => n !== i));
  };
  const tools = {
    focus: piece ? toPixels(piece) : undefined,
    begin(i) {
      select(i, false);
      dragging.current = { index: i, start: live.current.items, draft: null };
    },
    move(dx, dy) {
      const g = dragging.current;
      if (!g) return;
      const p = g.start[g.index];
      g.draft = [...g.start];
      g.draft[g.index] = bound({ ...p, x: p.x + dx * mm, y: p.y + dy * mm });
      setPreview(g.draft);
    },
    end() {
      const g = dragging.current;
      if (g?.draft) commit(g.draft, g.index);
      dragging.current = null;
      setPreview(null);
    },
    cancel() {
      dragging.current = null;
      setPreview(null);
    },
  };
  const fromFile = async (event) => {
    const file = event.target.files[0];
    if (!file) return;
    event.target.value = "";
    try {
      if (file.size > 150000) throw Error("Too large");
      const next = parseLayout(await file.text());
      commit(next, 0);
      controls.current?.fit();
      setMessage("Layout opened");
    } catch {
      setMessage("Choose a valid Marine layout JSON file");
    }
  };
  const image = async () => {
    setBusy(true);
    setMessage("Preparing image…");
    try {
      await exportImage(group.current);
      setMessage("PNG exported at 2600 × 2020");
    } catch {
      setMessage("PNG export failed. Try Save file");
    } finally {
      setBusy(false);
    }
  };
  const keys = (event) => {
    if (event.target.closest("input, select")) return;
    if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "z") {
      event.preventDefault();
      if (event.shiftKey) restore("redo", "undo");
      else restore("undo", "redo");
    }
    if (!piece) return;
    if (event.key === "Delete") remove();
    if (event.key.startsWith("Arrow")) {
      event.preventDefault();
      const delta = event.shiftKey ? 100 : 20;
      const dx = (Number(event.key === "ArrowRight") - Number(event.key === "ArrowLeft")) * delta;
      const dy = (Number(event.key === "ArrowDown") - Number(event.key === "ArrowUp")) * delta;
      alter((p) => ({ ...p, x: p.x + dx, y: p.y + dy }));
    }
  };
  const h = history.current;
  const sizeKey = [selected, piece?.w, piece?.d, piece?.a].join(":");
  return (
    <div className="vx-pl-page" data-mode="edit" onKeyDown={keys}>
      <div className="vx-pl-toolbar">
        <div className="vx-pl-segment">
          <button
            type="button"
            aria-label="Undo"
            title="Undo"
            disabled={!h.undo.length}
            onClick={() => restore("undo", "redo")}
          >
            <Undo2 />
            <span>Undo</span>
          </button>
          <button
            type="button"
            aria-label="Redo"
            title="Redo"
            disabled={!h.redo.length}
            onClick={() => restore("redo", "undo")}
          >
            <Redo2 />
            <span>Redo</span>
          </button>
        </div>
        <button
          type="button"
          className="vx-pl-reset"
          title="Reset layout"
          onClick={() => {
            commit(seed, 0);
            controls.current?.fit();
            setMessage("Layout reset · Undo to restore");
          }}
        >
          <RotateCcw /> Reset
        </button>
        <span className="vx-pl-message" role="status">
          {message}
        </span>
        <Link className="vx-pl-cta" to={done}>
          <Check />
          Done
        </Link>
      </div>
      <div className="vx-pl-content">
        <Sheet
          label="Move furniture on the plan. Use arrows to nudge a selected piece."
          source={paper}
          tools={tools}
          controls={controls}
        >
          <g ref={group}>
            {items.map((p, i) => (
              <Piece key={i} item={p} order={i} active={selected === i} issue={!!issue} />
            ))}
          </g>
        </Sheet>
        <section className="vx-pl-bench" aria-label="Furniture controls">
          <div className="vx-pl-label">
            <span>Furniture</span>
            <b>{items.length} pieces</b>
          </div>
          <div className="vx-pl-controls">
            <div className="vx-pl-pickers">
              <select
                value={selected}
                disabled={!piece}
                aria-label="Select a piece"
                onChange={(e) => select(Number(e.target.value), true)}
              >
                {!piece && <option value="-1">Empty plan</option>}
                {items.map((p, i) => (
                  <option key={i} value={i}>
                    {i + 1} · {catalog[p.kind][0]} · {zoneName(p)}
                  </option>
                ))}
              </select>
              <label className="vx-pl-add">
                <Plus /> Add
                <select
                  value=""
                  aria-label="Add furniture"
                  onChange={(e) => {
                    const kind = e.target.value;
                    if (!kind) return;
                    const [, w, d] = catalog[kind];
                    add({
                      kind,
                      w,
                      d,
                      a: 0,
                      x: piece ? piece.x + 250 : 6720,
                      y: piece ? piece.y + 250 : 3900,
                    });
                  }}
                >
                  <option value="" disabled>
                    Add furniture
                  </option>
                  {Object.entries(catalog).map(([k, [name]]) => (
                    <option key={k} value={k}>
                      {name}
                    </option>
                  ))}
                </select>
              </label>
            </div>
            <div key={sizeKey} className="vx-pl-fields">
              <Field
                name="Width, mm"
                min={100}
                max={4500}
                value={piece?.w}
                change={(w) => alter((p) => ({ ...p, w }))}
              />
              <Field
                name="Depth, mm"
                min={100}
                max={4500}
                value={piece?.d}
                change={(d) => alter((p) => ({ ...p, d }))}
              />
              <Field
                name="Angle, °"
                min={0}
                max={359}
                value={piece?.a}
                change={(a) => alter((p) => ({ ...p, a }))}
              />
            </div>
            <div className="vx-pl-check" data-warning={!!issue} role="status">
              {issue ? (
                <>
                  <AlertCircle /> {issue}
                </>
              ) : piece ? (
                <>
                  {zoneName(piece)} · {toFeet(piece.w)} × {toFeet(piece.d)}
                </>
              ) : (
                "Use Add to place furniture"
              )}
            </div>
            <div className="vx-pl-actions">
              <button
                type="button"
                aria-label="Rotate 90°"
                disabled={!piece}
                onClick={() => alter((p) => ({ ...p, a: p.a + 90 }))}
              >
                <RotateCw />
                Rotate
              </button>
              <button
                type="button"
                disabled={!piece}
                onClick={() => {
                  const p = live.current.items[live.current.selected];
                  add({ ...p, x: p.x + 230, y: p.y + 230 });
                }}
              >
                <Copy />
                Duplicate
              </button>
              <button type="button" disabled={!piece} onClick={remove}>
                <Trash2 />
                Remove
              </button>
            </div>
            <div className="vx-pl-files">
              <button type="button" disabled={busy} onClick={image}>
                <ImageDown />
                Export PNG
              </button>
              <button
                type="button"
                onClick={() =>
                  download(
                    new Blob([encode(live.current.items)], { type: "application/json" }),
                    "Marine-Layout.json",
                  )
                }
              >
                <Download />
                Save file
              </button>
              <button type="button" onClick={() => input.current?.click()}>
                <FolderOpen />
                Open file
              </button>
              <input hidden type="file" accept=".json,application/json" ref={input} onChange={fromFile} />
            </div>
            <p className="vx-pl-note">
              Edits stay on this device. The 3D tour stays as designed. Check clearances on site before
              ordering.
            </p>
          </div>
        </section>
      </div>
    </div>
  );
}
