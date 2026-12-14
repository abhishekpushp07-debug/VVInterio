import { useEffect, useRef, useState } from "react";
import { BASE, api } from "./api";

export const FLOWS = {
  kitchen: { name: "Kitchen", path: "kitchen", blurb: "Shape, wall lengths and finishes — with a live plan." },
  wardrobe: { name: "Bedroom & wardrobe", path: "wardrobe", blurb: "Swing, sliding or walk-in, with loft and bedroom extras." },
  living: { name: "Living & dining", path: "living", blurb: "TV wall, crockery, foyer, puja, ceiling and furniture." },
  ceiling: { name: "False ceiling", path: "ceiling", blurb: "Price any of 325 VV Ceiling Studio designs by area." },
  full_home: { name: "Full home", path: "full-home", blurb: "BHK, carpet area and rooms — one level or mix per room." },
};
export const PATH_FLOW = Object.fromEntries(Object.entries(FLOWS).map(([k, v]) => [v.path, k]));
export const LEVELS = [
  { key: "minimal", theme: "Minimal", word: "Essentials" },
  { key: "modern", theme: "Modern", word: "Premium" },
  { key: "royal", theme: "Luxe", word: "Luxury" },
];

export const DEFAULTS = {
  kitchen: { shape: "l", walls: { a: 10, b: 8, c: 8 }, island: false, island_length: 6, loft: false, tall_units: 0, countertop: true, accessories: {}, appliances: {}, services: {}, level: "modern", city: "pune", contingency: 0, gst: false },
  wardrobe: { room_type: "master", wardrobe_type: "swing", width: 7, height: "standard", loft: false, level: "modern", core: "", finish: "", accessories: {}, bed: "", side_tables: false, dresser: false, study_table: false, tv_unit: false, tv_width: 6, tv_height: 2, false_ceiling: false, paint: false, L: 12, W: 14, city: "pune", contingency: 0, gst: false },
  living: { L: 14, W: 18, tv_style: "wall_panel", tv_width: 8, crockery_width: 0, shoe_width: 0, puja: "", panelling: 0, lighting_points: 0, false_ceiling: false, ceiling_design: "", paint: false, loose: {}, level: "modern", city: "pune", contingency: 0, gst: false },
  ceiling: { mode: "size", L: 10, W: 15, area: "", ceiling_design: "", lighting_points: 0, level: "modern", city: "pune", contingency: 0, gst: false },
  full_home: { bhk: "2", carpet: 900, rooms: {}, level_mode: "one", level: "modern", room_levels: {}, city: "pune", contingency: 0, gst: false },
};

export function inr(paise) {
  const r = Math.round((paise || 0) / 100);
  return `₹${r.toLocaleString("en-IN")}`;
}
export const range = (t) => (t ? `${inr(t.low)} – ${inr(t.high)}` : "—");
export const qty = (n) => Number(n).toLocaleString("en-IN", { maximumFractionDigits: 2 });
export const publicImg = (url) => (url ? `${BASE}${url}` : null);
export const FT_PER_M = 1 / 0.3048;

export const calcKey = (flow, staff, revise) => `vv-calc-${staff ? "staff-" : ""}${revise ? `rev-${revise}-` : ""}${flow}`;
const key = calcKey;
export function useSavedInputs(flow, staff, revise) {
  const [inputs, setInputs] = useState(() => {
    try { return { ...DEFAULTS[flow], ...(JSON.parse(localStorage.getItem(key(flow, staff, revise))) || {}) }; } catch { return { ...DEFAULTS[flow] }; }
  });
  useEffect(() => { localStorage.setItem(key(flow, staff, revise), JSON.stringify(inputs)); }, [flow, staff, revise, inputs]);
  return [inputs, setInputs];
}

export function useQuote(flow, inputs) {
  const [state, setState] = useState({ result: null, error: null, field: null, ms: null, loading: true });
  const ctrl = useRef(null);
  useEffect(() => {
    const t0 = performance.now();
    const id = setTimeout(async () => {
      ctrl.current?.abort();
      const ac = new AbortController(); ctrl.current = ac;
      try {
        const { data } = await api.post("/public/calc", { flow, inputs: clean(inputs) }, { signal: ac.signal, withCredentials: false });
        setState({ result: data, error: null, field: null, ms: Math.round(performance.now() - t0), loading: false, for: inputs });
      } catch (e) {
        if (ac.signal.aborted) return;
        const er = e?.response?.data?.error;
        setState((s) => ({ ...s, error: er?.message || "Could not price this right now — try again", field: er?.fields?.[0] || null, loading: false, for: inputs }));
      }
    }, 60);
    return () => clearTimeout(id);
  }, [flow, inputs]);
  return state;
}

export function clean(inputs) {
  const out = { ...inputs };
  delete out.mode;
  if (inputs.mode === "area") { delete out.L; delete out.W; } else if ("mode" in inputs) delete out.area;
  return out;
}
