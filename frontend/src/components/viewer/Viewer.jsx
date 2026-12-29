import { BASE as API_BASE } from "../../lib/api";
import { createContext, lazy, Suspense, useCallback, useContext, useEffect, useRef, useState } from "react";

const ViewerDialog = lazy(() => import("./ViewerDialog"));

const BASE = API_BASE;
// staff images use the signed-in route; public pages only ever pass public-eligible ids
export const imgUrl = (id, variant = "large", pub = false) => (id ? `${BASE}/api/${pub ? "public/" : ""}media/${id}/${variant}` : null);
export const AI_LABEL = { concept: "AI concept — VV Interio", visual: "AI visualisation" };

const Ctx = createContext({ open: () => {} });
export const useViewer = () => useContext(Ctx);

/** Wrap any image: makes it a keyboard-reachable button that opens the shared viewer at `index` of `items`. */
export function ViewTrigger({ items, index = 0, label, className = "", children, onOpen, testid }) {
  const { open } = useViewer();
  return (
    <button type="button" onClick={(e) => { e.stopPropagation(); e.preventDefault(); open(items, index); onOpen?.(items[index]); }} aria-label={label || `Open image: ${items[index]?.caption || "full screen"}`}
      className={`group/vt relative block cursor-zoom-in overflow-hidden text-left focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#1C6E9E] ${className}`} data-testid={testid || "view-trigger"}>
      {children}
    </button>
  );
}

export function ViewerProvider({ children }) {
  const [st, setSt] = useState(null);
  const mirror = useRef(null);
  const back = useRef(null);
  const seen = useRef(false);
  const open = useCallback((items, index = 0, opts = {}) => { if (items?.length) { seen.current = true; back.current = document.activeElement; setSt({ items: items.map((x) => (x.src || !x.asset_id ? x : { ...x, src: imgUrl(x.asset_id) })), i: index, opts }); } }, []);  // an item may come as an asset id only (Home ♥ boards)
  const close = useCallback(() => setSt(null), []);
  const setI = useCallback((f) => setSt((s) => ({ ...s, i: typeof f === "function" ? f(s.i) : f })), []);
  const cur = st ? st.items[st.i] : null;
  const last = useRef(null);
  useEffect(() => { const prev = last.current; last.current = st; if (prev?.opts?.onClose && (!st || st.opts !== prev.opts)) prev.opts.onClose(); }, [st]);  // HOME H4 Zoom: tell the opener it closed
  // Present → paired TV: mirror only the asset id, caption and AI label (never prices, notes or names)
  useEffect(() => { cur?.track?.(); }, [cur]);  // ID3.22: picture views
  useEffect(() => { mirror.current?.(cur ? { asset_id: cur.asset_id || null, picture_id: cur.picture_id || null, caption: cur.caption || "", label: cur.label || null } : null); }, [cur]);
  const setMirror = useCallback((fn) => { mirror.current = fn; }, []);
  return (
    <Ctx.Provider value={{ open, close, setMirror }}>
      {children}
      {(st || seen.current) && <Suspense fallback={null}><ViewerDialog st={st} setI={setI} close={close} back={back} /></Suspense>}
    </Ctx.Provider>
  );
}
